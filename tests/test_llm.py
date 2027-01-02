import json
import re

import anthropic
import pytest

from supportorbit.config import ROOT, STOP_AT
from supportorbit.llm import LLM, CallFailed, Unfinished, form, text_of
from supportorbit.spend import BudgetExceeded, SpendLog
from tests.fakes import FakeBatches, FakeClient, reply

HELLO = [{"role": "user", "content": "Hello"}]
NO_INTERNET = anthropic.APIError("no internet", request=None, body=None)
GRADER = "claude-sonnet-5-6"


def make(tmp_path, *answers, spent=0.0):
    ledger = tmp_path / "ledger.csv"
    ledger.write_text(f"cost_usd\n{spent}\n", encoding="utf-8")
    client = FakeClient(*answers)
    return LLM(client, SpendLog(tmp_path / "spend", ledger)), client


def test_the_request_has_the_settings_we_expect(tmp_path):
    llm, client = make(tmp_path, reply())
    llm.create(purpose="test", system="Be kind.", messages=HELLO, effort="low", tools=[], output_config={"format": {}})
    [request] = client.requests
    assert request["model"] == "claude-haiku-5-5"
    assert request["output_config"] == {"effort": "low", "format": {}}
    assert request["system"] == [{"type": "text", "text": "Be kind.", "cache_control": {"type": "ephemeral"}}]
    assert request["messages"] == HELLO
    assert "tools" in request
    assert not {"temperature", "top_p", "top_k"} & set(request), "these models refuse sampling settings"


def test_the_agent_thinks_hard_unless_told_otherwise(tmp_path):
    llm, client = make(tmp_path, reply())
    llm.create(purpose="test", system="s", messages=HELLO)
    assert client.requests[0]["output_config"] == {"effort": "high"}


def test_every_call_is_written_to_the_spend_log(tmp_path):
    llm, _ = make(tmp_path, reply(fresh=1_000, output=200, read=500, write=300))
    llm.create(purpose="answer", system="s", messages=HELLO)
    [call] = llm.spend.unbooked()
    assert (call["purpose"], call["model"]) == ("answer", "claude-haiku-5-5")
    assert (call["fresh_input"], call["output"], call["cache_read"], call["cache_write"]) == (1_000, 200, 500, 300)
    assert call["cost_usd"] == pytest.approx((1_000 * 0.10 + 200 * 0.50 + 500 * 0.01 + 300 * 0.125) / 1e6)


def test_another_model_is_really_used_and_counted_at_its_own_price(tmp_path):
    llm, client = make(tmp_path, reply(fresh=1_000, output=200))
    llm.create(purpose="grade", system="s", messages=HELLO, model="claude-sonnet-5-6", max_tokens=900)
    assert (client.requests[0]["model"], client.requests[0]["max_tokens"]) == ("claude-sonnet-5-6", 900)
    [call] = llm.spend.unbooked()
    assert call["model"] == "claude-sonnet-5-6"
    assert call["cost_usd"] == pytest.approx((1_000 * 2.00 + 200 * 10.00) / 1e6)


def test_streaming_is_refused_because_it_could_not_be_counted(tmp_path):
    llm, client = make(tmp_path, reply())
    with pytest.raises(ValueError, match="could not count"):
        llm.create(purpose="test", system="s", messages=HELLO, stream=True)
    assert client.requests == []


def test_no_call_is_made_when_the_budget_is_used_up(tmp_path):
    llm, client = make(tmp_path, reply(), spent=STOP_AT)
    with pytest.raises(BudgetExceeded):
        llm.create(purpose="test", system="s", messages=HELLO)
    assert client.requests == []


def test_no_call_is_made_to_a_model_whose_price_we_do_not_know(tmp_path):
    llm, client = make(tmp_path, reply())
    with pytest.raises(ValueError, match="No price is known"):
        llm.create(purpose="test", system="s", messages=HELLO, model="some-new-model")
    assert client.requests == []


def test_a_failed_call_is_reported_in_plain_words_and_not_counted_as_spending(tmp_path):
    """Every error of the library is a kind of APIError: no internet, a wrong key, a busy server."""
    llm, _ = make(tmp_path, NO_INTERNET)
    with pytest.raises(CallFailed, match="The call to the model failed. no internet"):
        llm.create(purpose="test", system="s", messages=HELLO)
    assert llm.spend.unbooked() == []


@pytest.mark.parametrize(
    "block",
    [
        {"type": "text", "text": "Hello \ud83d"},
        {"type": "tool_use", "id": "1", "name": "create_ticket", "input": {"notes": ["Help \ud83d"]}},
        {"type": "tool_use", "id": "1", "name": "create_ticket", "input": {"notes": json.loads("[" * 100 + "]" * 100)}},
    ],
    ids=["half an emoji in the text", "half an emoji in a call", "a hundred lists in one another"],
)
def test_an_answer_that_nobody_can_send_back_counts_as_a_failed_call(tmp_path, block):
    llm, _ = make(tmp_path, reply(content=[block]), reply("Hello 😀"))
    with pytest.raises(RuntimeError, match="nobody can send or save"):
        llm.create(purpose="test", system="s", messages=HELLO)
    assert len(llm.spend.unbooked()) == 1, "we have paid for it all the same"
    assert text_of(llm.create(purpose="test", system="s", messages=HELLO)) == "Hello 😀"


def test_a_small_question_is_answered_in_the_form_that_we_ask_for(tmp_path):
    llm, client = make(tmp_path, reply('{"late": true}'))
    shape = {"type": "object", "properties": {"late": {"type": "boolean"}}}
    assert llm.fill_in(purpose="test", system="Is it late?", text="Yes", shape=shape) == {"late": True}
    [request] = client.requests
    assert request["output_config"] == {"effort": "low", "format": {"type": "json_schema", "schema": shape}}
    assert request["messages"] == [{"role": "user", "content": "Yes"}]


@pytest.mark.parametrize(
    "answer",
    [reply('{"late": true}', stop_reason="max_tokens"), reply('{"la', stop_reason="max_tokens"), reply(stop_reason="refusal"), reply("It is late.")],
    ids=["perhaps not all of it", "cut off", "refused", "no form"],
)
def test_half_a_form_is_no_answer(tmp_path, answer):
    llm, _ = make(tmp_path, answer)
    with pytest.raises(Unfinished, match="did not fill in the form"):
        llm.fill_in(purpose="test", system="s", text="Yes", shape={})


def test_many_questions_go_in_at_once_and_the_answers_come_back_by_name(tmp_path):
    llm, client = make(tmp_path)
    client.batches = FakeBatches({"one": reply("First", fresh=1_000, output=200), "two": reply("Second", fresh=0, output=100, read=500, write=300)})
    questions = {name: form("Judge it.", f"Is {name} good?", {"type": "object"}, "low") for name in ("one", "two")}
    batch = llm.hand_in(questions, model=GRADER, expected=0.01)
    [first, second] = client.batches.handed_in[batch]
    assert (first["custom_id"], second["custom_id"]) == ("one", "two")
    assert first["params"] == {
        "model": GRADER,
        "max_tokens": 4096,
        "system": [{"type": "text", "text": "Judge it.", "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": "Is one good?"}],
        "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": {"type": "object"}}},
    }
    assert llm.spend.unbooked() == [], "we only know what it costs when we have the answers"

    assert llm.pick_up(batch, purpose="grade", model=GRADER) is None, "not ready yet"
    answers = llm.pick_up(batch, purpose="grade", model=GRADER)
    assert {name: text_of(answer) for name, answer in answers.items()} == {"one": "First", "two": "Second"}
    costs = {call["output"]: call["cost_usd"] for call in llm.spend.unbooked()}
    assert costs[200] == pytest.approx((1_000 * 2.00 + 200 * 10.00) / 1e6 / 2), "half the price"
    assert costs[100] == pytest.approx((100 * 10.00 + 500 * 0.10 + 300 * 2.50) / 1e6 / 2)
    assert {(call["purpose"], call["model"]) for call in llm.spend.unbooked()} == {("grade", GRADER)}


@pytest.mark.parametrize("trouble", ["errored", "expired", "canceled"])
def test_a_question_that_failed_has_no_answer_and_costs_nothing(tmp_path, trouble):
    llm, client = make(tmp_path)
    client.batches = FakeBatches({"one": reply("First"), "two": trouble})
    client.batches.asked = 1
    batch = llm.hand_in({name: form("s", "?", {}, "low") for name in ("one", "two")}, model=GRADER, expected=0.01)
    answers = llm.pick_up(batch, purpose="grade", model=GRADER)
    assert text_of(answers["one"]) == "First" and answers["two"] is None
    assert len(llm.spend.unbooked()) == 1


def test_questions_that_together_cost_too_much_are_not_handed_in(tmp_path):
    llm, client = make(tmp_path, spent=11.1)
    client.batches = FakeBatches({})
    with pytest.raises(BudgetExceeded, match=r"\$11.10 spent, this would cost about \$0.31 more, and the limit is \$11.40"):
        llm.hand_in({"one": form("s", "?", {}, "low")}, model=GRADER, expected=0.31)
    assert client.batches.handed_in == {}


@pytest.mark.parametrize("where", ["create", "retrieve", "results"])
def test_without_internet_handing_in_and_picking_up_fail_in_plain_words(tmp_path, where):
    def no_internet(*_, **__):
        raise NO_INTERNET

    llm, client = make(tmp_path)
    client.batches = FakeBatches({"one": reply()})
    client.batches.asked = 1
    setattr(client.batches, where, no_internet)
    with pytest.raises(CallFailed, match="The call to the model failed. no internet"):
        batch = llm.hand_in({"one": form("s", "?", {}, "low")}, model=GRADER, expected=0.01)
        llm.pick_up(batch, purpose="grade", model=GRADER)
    assert llm.spend.unbooked() == []


def test_text_of_skips_thinking_and_tool_calls():
    blocks = [
        {"type": "thinking", "thinking": "hmm", "signature": "x"},
        {"type": "text", "text": "First."},
        {"type": "tool_use", "id": "t1", "name": "lookup_order", "input": {}},
        {"type": "text", "text": "Second.\n"},
    ]
    assert text_of(reply(content=blocks)) == "First.\n\nSecond."


def test_without_a_key_the_error_says_what_to_do():
    with pytest.raises(CallFailed, match="Copy .env.example to .env"):
        LLM().create(purpose="test", system="s", messages=HELLO)


def test_only_the_gateway_uses_the_anthropic_library():
    files = [*ROOT.glob("*.py"), *(path for name in ("src", "evals", "scripts") for path in (ROOT / name).rglob("*.py"))]
    direct = re.compile(r"^\s*(import|from) anthropic|messages\.(create|stream|parse|batches)\b", re.M)
    assert [path.name for path in files if direct.search(path.read_text("utf-8"))] == ["llm.py"]
