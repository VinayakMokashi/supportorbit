"""The script that lets our made-up customers write once more, so that the dashboard has real runs to show. Here, the model is a fake."""

import copy
import json
import re
import time
from contextlib import nullcontext
from dataclasses import replace

import pytest

from scripts import replay_conversations
from scripts.replay_conversations import main, replay_all
from supportorbit.history import made_up_past
from supportorbit.kb.index import IndexNotReady
from supportorbit.llm import LLM
from supportorbit.metrics import Share, count
from supportorbit.synthetic import load
from tests.fakes import NO_SIGNS, START, FakeClient, note, reply

COMPANY = load(START.date())
WORDS = {talk.id: [message.text for message in talk.messages if message.sender == "customer"] for talk in COMPANY.conversations}


class Ready(FakeClient):
    """Has an answer to everything, also if several customers write at once. Whoever can see two payments needs a person."""

    def create(self, **request):
        form = str(request.get("output_config"))
        if "signs" in form:
            return reply(json.dumps(NO_SIGNS | {"signs": ["payment"] * ("I can see two payments" in str(request["messages"]))}))
        if "mistakes" in form:
            return super().create(**request)
        self.requests.append(copy.deepcopy(request))
        time.sleep(0.02)  # like a real one, it takes a moment. So two conversations at the same time would get in each other's way
        return note() if "issue" in form else reply("All right.")


@pytest.fixture
def busy(desk):
    """A desk with such a model and with the made-up past, as in the real app."""

    def move_past(today):
        desk.memory.set_history(made_up_past(COMPANY), last_number=len(COMPANY.conversations))

    move_past(START.date())
    desk.model = Ready()
    return replace(desk, llm=LLM(desk.model), move_past=move_past)


def saved(desk, source: str) -> dict:
    """Every conversation from this source, by its number."""
    found = [talk for customer in COMPANY.customers for talk in desk.memory.conversations(customer.id, source, 100)]
    return {talk.id: talk for talk in found if talk.source == source}


def test_every_conversation_is_played_by_the_same_customer_with_the_same_words(busy, tmp_path):
    numbers = replay_all(busy, tmp_path)
    played = saved(busy, "replay")
    assert list(numbers) == list(WORDS) and {*numbers.values()} == {*played}
    for old in COMPANY.conversations:
        new = played[numbers[old.id]]
        assert (new.customer, new.channel) == (old.customer, old.channel)
        assert [message.text for message in new.messages if message.sender == "customer"] == WORDS[old.id]
        assert [message.sender for message in new.messages] == ["customer", "agent"] * len(WORDS[old.id])
        assert new.ended and new.issue, "it is over, and it has its note"


def test_the_dashboard_can_count_them(busy, tmp_path):
    numbers = replay_all(busy, tmp_path)
    counted = count(busy.memory, busy.traces, "replay", busy.clock())
    assert (counted.chats, counted.emails, counted.running, counted.traced) == (7, 4, 0, 11)
    assert (counted.resolved, counted.escalated) == (Share(10, 11), Share(1, 11))
    assert [one.talk.id for one in counted.escalations] == [numbers["V-01"]]


def test_the_agent_knows_what_had_happened_before_and_nothing_that_came_later(busy, tmp_path):
    """Also the second time: a replay never hears of another one."""
    for folder in ("first", "second"):
        (tmp_path / folder).mkdir()
        replay_all(busy, tmp_path / folder)
    read = [request["messages"][0]["content"] for request in busy.llm._client.requests if "issue" not in str(request.get("output_config"))]
    when = {id: {", ".join(re.findall(r'<note from="[^(]*\((.*?)\)', text)) for text in read if words[0] in text} for id, words in WORDS.items()}
    known = {"V-03": {"14 days ago"}, "V-06": {"yesterday"}, "V-08": {"69 days ago"}, "V-11": {"yesterday"}}
    assert when == {id: {""} for id in WORDS} | known, "and it is as long ago as it was then"


def test_nothing_else_in_the_memory_changes(busy, tmp_path):
    busy.open("chat", "tom").reply("Hello")
    past, live = saved(busy, "history"), saved(busy, "live")
    replay_all(busy, tmp_path)
    assert saved(busy, "history") == past and len(past) == 10
    assert saved(busy, "live") == live and [talk.ended for talk in live.values()] == [None], "the chat that Tom is having right now goes on"


def test_it_says_how_each_one_ended(busy, monkeypatch, capsys):
    monkeypatch.setattr(replay_conversations, "open_desk", lambda: nullcontext(busy))
    main()
    first, second, *_, last = capsys.readouterr().out.splitlines()
    assert re.fullmatch(r"V-01 once more, as V-\d+: escalated\. Tickets: T-1011 \(P-12 Billing dispute\)", first)
    assert re.fullmatch(r"V-02 once more, as V-\d+: resolved\. Tickets: none", second)
    assert last.startswith("Cost: $")


@pytest.mark.parametrize("problem", [IndexNotReady("Run this first."), RuntimeError("Run this first.")])
def test_if_it_cannot_start_it_says_why(monkeypatch, problem):
    def fail():
        raise problem

    monkeypatch.setattr(replay_conversations, "open_desk", fail)
    with pytest.raises(SystemExit, match="Run this first."):
        main()
