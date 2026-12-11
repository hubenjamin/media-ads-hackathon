import json
from types import SimpleNamespace

import pytest

from mediamix.agents.llm import LLM, LLMUnavailable, llm_from_env


class Block(SimpleNamespace):
    def model_dump(self, **_):
        return {k: v for k, v in vars(self).items() if v is not None}


def text_resp(text):
    return SimpleNamespace(stop_reason="end_turn", content=[Block(type="text", text=text)])


def tool_resp(name, args, id="tu_1"):
    return SimpleNamespace(stop_reason="tool_use", content=[Block(type="tool_use", id=id, name=name, input=args)])


class FakeClient:
    def __init__(self, script):
        self.script, self.calls = list(script), []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kw):
        self.calls.append(kw)
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def make(tmp_path, script, **kw):
    return LLM(client=FakeClient(script), record_path=tmp_path / "rec.jsonl", replay_path=tmp_path / "none.jsonl", **kw)


def test_live_call_returns_text_and_records(tmp_path):
    llm = make(tmp_path, [text_resp("hello")])
    r = llm.complete("planner", "sys", "hi")
    assert r.text == "hello" and r.replayed is False
    rec = [json.loads(l) for l in (tmp_path / "rec.jsonl").read_text().splitlines()]
    assert rec[0]["role"] == "planner" and rec[0]["text"] == "hello"


def test_tool_loop_runs_handler_and_returns_final_text(tmp_path):
    llm = make(tmp_path, [tool_resp("get_plan", {"round": 1}), text_resp("done")])
    seen = []
    r = llm.complete("planner", "sys", "go", tools=[{"name": "get_plan"}], handler=lambda n, a: seen.append((n, a)) or '{"ok":1}')
    assert seen == [("get_plan", {"round": 1})]
    assert r.text == "done" and r.tool_calls == [{"name": "get_plan", "input": {"round": 1}, "result": '{"ok":1}'}]
    second = llm.client.calls[1]["messages"]
    assert second[-1]["content"][0]["type"] == "tool_result" and second[-1]["content"][0]["tool_use_id"] == "tu_1"


def test_failure_replays_exact_key_and_flags_replayed(tmp_path):
    first = make(tmp_path, [text_resp("recorded answer")])
    first.complete("buyer", "sys", "offer?")
    second = LLM(client=FakeClient([RuntimeError("boom")]), record_path=tmp_path / "r2.jsonl", replay_path=tmp_path / "rec.jsonl")
    r = second.complete("buyer", "sys", "offer?")
    assert r.replayed is True and r.text == "recorded answer"


def test_failure_replays_next_recording_for_role_when_key_differs(tmp_path):
    first = make(tmp_path, [text_resp("one"), text_resp("two")])
    first.complete("buyer", "sys", "a")
    first.complete("buyer", "sys", "b")
    second = LLM(client=FakeClient([RuntimeError("x"), RuntimeError("x")]), record_path=tmp_path / "r2.jsonl", replay_path=tmp_path / "rec.jsonl")
    assert second.complete("buyer", "sys", "different 1").text == "one"
    assert second.complete("buyer", "sys", "different 2").text == "two"


def test_failure_without_recording_raises_llm_unavailable(tmp_path):
    llm = make(tmp_path, [RuntimeError("down")])
    with pytest.raises(LLMUnavailable):
        llm.complete("planner", "sys", "hi")


def test_allow_fallback_false_reraises(tmp_path):
    llm = make(tmp_path, [RuntimeError("down")], allow_fallback=False)
    with pytest.raises(RuntimeError, match="down"):
        llm.complete("planner", "sys", "hi")


def test_recording_never_contains_credentials(tmp_path):
    llm = make(tmp_path, [text_resp("fine")])
    llm.client.api_key = "sk-secret-123"
    llm.complete("planner", "sys", "hi")
    assert "sk-secret-123" not in (tmp_path / "rec.jsonl").read_text()


def test_env_loader_maps_api_base_to_base_url(tmp_path, monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_API_BASE", "DEMO_MODEL"):
        monkeypatch.delenv(k, raising=False)
    env = tmp_path / ".env"
    env.write_text("# comment\nANTHROPIC_API_KEY=k-test\nANTHROPIC_API_BASE=https://example.invalid/v1\n")
    llm = llm_from_env(env)
    assert str(llm.client.base_url).startswith("https://example.invalid")
    assert llm.client.api_key == "k-test"
    assert llm.model == "claude-opus-5-5"


def test_after_a_failure_later_calls_replay_without_hitting_the_api_again(tmp_path):
    first = make(tmp_path, [text_resp("one"), text_resp("two")])
    first.complete("buyer", "sys", "a")
    first.complete("buyer", "sys", "b")
    client = FakeClient([RuntimeError("down")])
    second = LLM(client=client, record_path=tmp_path / "r2.jsonl", replay_path=tmp_path / "rec.jsonl")
    assert second.complete("buyer", "sys", "x").text == "one"
    assert second.complete("buyer", "sys", "y").text == "two"
    assert len(client.calls) == 1  # breaker open: the second call never reached the API


def test_client_is_built_with_a_short_timeout_and_one_retry(tmp_path, monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_API_BASE", "DEMO_MODEL"):
        monkeypatch.delenv(k, raising=False)
    env = tmp_path / ".env"
    env.write_text("ANTHROPIC_API_KEY=k\n")
    llm = llm_from_env(env)
    assert llm.client.max_retries == 1 and llm.client.timeout <= 60
