"""/api/ask end to end with the model faked: notes reach the prompt, both tools run, and cited notes come back.

No API key or network is needed. The fake models script their replies: search the notes, run SQL, then answer.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from google.genai import types as gtypes

import agent.server as server

QUESTION = "How is fair value calculated, and who was the most underpaid player in 2025-26?"
SQL = "SELECT player_name, surplus FROM model.fair_value WHERE season_label = '2025-26' ORDER BY surplus DESC LIMIT 1"


def call(name: str, query: str) -> gtypes.GenerateContentResponse:
    part = gtypes.Part(function_call=gtypes.FunctionCall(name=name, args={"query": query}))
    return gtypes.GenerateContentResponse(candidates=[gtypes.Candidate(content=gtypes.Content(role="model", parts=[part]))])


def reply(text: str) -> gtypes.GenerateContentResponse:
    return gtypes.GenerateContentResponse(
        candidates=[gtypes.Candidate(content=gtypes.Content(role="model", parts=[gtypes.Part(text=text)]))])


class FakeGemini:
    def __init__(self, script):
        self.script, self.seen = list(script), []
        self.models = SimpleNamespace(generate_content=self.generate_content)

    def generate_content(self, model, contents, config):
        self.seen.append(list(contents))
        return self.script.pop(0)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(server, "ASK_LIMIT", server.RateLimiter(per_visitor=100, window_s=600, per_instance_hour=100))
    return TestClient(server.app)


def test_gemini_answer_is_grounded_in_notes_and_sql(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    fake = FakeGemini([
        call("search_notes", "how the projections were validated"),
        call("run_sql", SQL),
        reply("Fair value prices production at the market rate for a win [N1]. The projections were tested "
              "out of time [N4]. The top surplus is in the table below."),
    ])
    monkeypatch.setattr(server, "gemini_client", lambda: fake)

    r = client.post("/api/ask", json={"question": QUESTION})
    assert r.status_code == 200, r.text
    body = r.json()

    # The question reached the model with retrieved notes in front of it.
    first_turn = fake.seen[0][-1].parts[0].text
    assert first_turn.startswith("Notes retrieved for this question:")
    assert "[N1] The fair-value model:" in first_turn
    assert first_turn.endswith(f"Question: {QUESTION}")

    # The search_notes tool answered with newly labeled passages, which the model saw.
    tool_result = fake.seen[1][-1].parts[0].function_response.response
    assert "[N4] How the projections were validated" in tool_result["passages"]

    # The SQL ran in the sandbox, and only the notes the answer cites are returned.
    assert body["queries"][0]["sql"] == SQL and body["queries"][0]["rows"]
    assert [n["label"] for n in body["notes"]] == ["N1", "N4"]
    assert body["notes"][0]["title"] == "The fair-value model"


def test_plain_greeting_gets_no_notes(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    fake = FakeGemini([reply("Hi! Ask me about player pay or value.")])
    monkeypatch.setattr(server, "gemini_client", lambda: fake)
    body = client.post("/api/ask", json={"question": "hello"}).json()
    assert fake.seen[0][-1].parts[0].text == "hello"
    assert body["notes"] == []


def test_claude_gets_the_same_notes_and_tools(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "claude")
    captured = {}

    def tool_runner(**kwargs):
        captured.update(kwargs)
        # Exercise both tools the way the SDK's runner would.
        tools = {t.name: t for t in kwargs["tools"]}
        assert "[N4]" in tools["search_notes"].call({"query": "how the projections were validated"})
        tools["run_sql"].call({"query": SQL})
        text = SimpleNamespace(type="text", text="Market price of a win [N1].")
        return iter([SimpleNamespace(content=[text], stop_reason="end_turn")])

    fake = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(tool_runner=tool_runner)))
    monkeypatch.setattr(server, "client", lambda: fake)

    body = client.post("/api/ask", json={"question": QUESTION}).json()
    assert {t.name for t in captured["tools"]} == {"run_sql", "search_notes"}
    assert captured["messages"][-1]["content"].startswith("Notes retrieved for this question:")
    assert body["notes"] == [{"label": "N1", "title": "The fair-value model"}]
    assert body["queries"][0]["sql"] == SQL
