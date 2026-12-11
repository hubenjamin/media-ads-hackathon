"""Claude runtime for the demo agents: manual tool loop, JSONL recording, automatic replay fallback."""
from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MODEL = "claude-opus-5-5"
MAX_TOOL_TURNS = 6


class LLMUnavailable(RuntimeError):
    """The live call failed and no recording exists to replay."""


@dataclass
class LLMResult:
    text: str
    tool_calls: List[dict] = field(default_factory=list)
    replayed: bool = False


def _key(role: str, system: str, user: str) -> str:
    return hashlib.sha256(f"{role}\x1f{system}\x1f{user}".encode()).hexdigest()


def _to_param(block: Any) -> dict:
    """Content block -> request param (thinking blocks must be passed back unchanged)."""
    if hasattr(block, "model_dump"):
        return block.model_dump(exclude_none=True)
    return dict(vars(block))


class LLM:
    def __init__(
        self,
        client: Any = None,
        model: str = DEFAULT_MODEL,
        record_path: Optional[Path] = None,
        replay_path: Optional[Path] = None,
        allow_fallback: bool = True,
        effort: Optional[str] = "low",
    ):
        self.client = client
        self.model = model
        self.record_path = Path(record_path) if record_path else None
        self.replay_path = Path(replay_path) if replay_path else None
        self.allow_fallback = allow_fallback
        self.effort = effort
        self._used: set = set()
        self.breaker_seconds = 60.0  # after a live failure, replay without retrying the API for this long
        self._down_until = 0.0

    # -- live -----------------------------------------------------------------
    def _create(self, **kw):
        if self.effort:
            try:
                return self.client.messages.create(output_config={"effort": self.effort}, **kw)
            except Exception as e:  # endpoint may not accept output_config: retry without it
                if type(e).__name__ != "BadRequestError":
                    raise
                self.effort = None
        return self.client.messages.create(**kw)

    def _live(self, role, system, user, tools, handler, max_tokens) -> LLMResult:
        messages: List[dict] = [{"role": "user", "content": user}]
        calls: List[dict] = []
        for _ in range(MAX_TOOL_TURNS):
            kw: Dict[str, Any] = dict(model=self.model, max_tokens=max_tokens, system=system, messages=messages)
            if tools:
                kw["tools"] = tools
            resp = self._create(**kw)
            if resp.stop_reason != "tool_use":
                text = "".join(b.text for b in resp.content if b.type == "text")
                return LLMResult(text=text, tool_calls=calls)
            messages.append({"role": "assistant", "content": [_to_param(b) for b in resp.content]})
            results = []
            for b in resp.content:
                if b.type != "tool_use":
                    continue
                try:
                    out, is_error = (handler(b.name, b.input) if handler else "no handler"), False
                except Exception as e:  # tool failures go back to the model, not up the stack
                    out, is_error = f"tool error: {e}", True
                calls.append({"name": b.name, "input": b.input, "result": out})
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": out, "is_error": is_error})
            messages.append({"role": "user", "content": results})
        raise RuntimeError("tool loop did not finish")

    # -- recording / replay ------------------------------------------------------
    def _record(self, key: str, role: str, res: LLMResult) -> None:
        if not self.record_path:
            return
        self.record_path.parent.mkdir(parents=True, exist_ok=True)
        with self.record_path.open("a") as f:
            f.write(json.dumps({"key": key, "role": role, "text": res.text, "tool_calls": res.tool_calls}) + "\n")

    def _recordings(self) -> List[dict]:
        out: List[dict] = []
        for p in (self.replay_path, self.record_path):
            if p and p.exists():
                out += [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
        return out

    def _replay(self, key: str, role: str) -> LLMResult:
        recs = self._recordings()
        for i, r in enumerate(recs):
            if r["key"] == key:
                self._used.add(i)
                return LLMResult(r["text"], r["tool_calls"], replayed=True)
        for i, r in enumerate(recs):
            if r["role"] == role and i not in self._used:
                self._used.add(i)
                return LLMResult(r["text"], r["tool_calls"], replayed=True)
        raise LLMUnavailable(f"live call failed and no recording exists for role '{role}'")

    # -- public ----------------------------------------------------------------
    def complete(self, role: str, system: str, user: str, tools: Optional[list] = None,
                 handler: Optional[Callable[[str, dict], str]] = None, max_tokens: int = 4000) -> LLMResult:
        key = _key(role, system, user)
        if self.allow_fallback and time.time() < self._down_until:
            return self._replay(key, role)
        try:
            res = self._live(role, system, user, tools, handler, max_tokens)
        except Exception:
            if not self.allow_fallback:
                raise
            self._down_until = time.time() + self.breaker_seconds
            return self._replay(key, role)
        self._record(key, role, res)
        return res


def _read_env(path: Path) -> Dict[str, str]:
    env: Dict[str, str] = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def llm_from_env(env_path: Path = ROOT / ".env", **kw) -> LLM:
    import anthropic

    file_env = _read_env(Path(env_path))
    get = lambda k: os.environ.get(k) or file_env.get(k) or None
    client = anthropic.Anthropic(api_key=get("ANTHROPIC_API_KEY"), base_url=get("ANTHROPIC_API_BASE"),
                                 timeout=float(get("DEMO_TIMEOUT") or 45), max_retries=1)
    return LLM(
        client=client,
        model=get("DEMO_MODEL") or DEFAULT_MODEL,
        record_path=kw.pop("record_path", ROOT / "demo" / "last-run.jsonl"),
        replay_path=kw.pop("replay_path", ROOT / "demo" / "recording.jsonl"),
        **kw,
    )
