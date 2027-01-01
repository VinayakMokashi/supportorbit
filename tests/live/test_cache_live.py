"""The cache with the real model. What everybody may hear comes out of it, and what is only for one customer never does.

All three tests together cost less than one cent.
"""

import logging

import pytest

from supportorbit.desk import open_desk

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def desk(index, tmp_path_factory):
    """With an empty cache."""
    folder = tmp_path_factory.mktemp("cache-desk")
    with open_desk(None, *(folder / f"{name}.db" for name in ("system", "memory", "cache"))) as desk:
        yield desk


def test_the_same_question_is_a_miss_and_then_a_hit(desk, caplog):
    caplog.set_level(logging.INFO, "supportorbit")
    first = desk.open("chat", "hannah", source="test").reply("How do I export my data to CSV?")
    second = desk.open("chat", "lena", source="test").reply("how do i export my data to CSV?")
    log = [line.split(": ")[1] for line in caplog.messages if " cache " in line]
    assert log == ["search cache miss.", "answer cache miss.", "search cache hit.", "answer cache hit."]
    assert "Reports" in first.text and second.text == first.text


def test_an_order_is_looked_up_each_time(desk):
    for _ in range(2):
        reply = desk.open("chat", "marcus", source="test").reply("What's the status of my order #45110?")
        assert [call.name for call in reply.calls] == ["lookup_order"] and reply.cache == ""


def test_an_email_about_an_earlier_chat_goes_to_the_agent_who_knows_that_chat(desk):
    reply = desk.open("email", "tom.reyes@example.com", source="test").reply("Following up on my chat from yesterday about the export issue.")
    assert reply.cache == "" and "T-1010" in reply.text
