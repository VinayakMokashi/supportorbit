"""The two tools through MCP: a real server in a program of its own, and our client."""

import json
import sqlite3
import time
from datetime import timedelta

import anyio
import pytest
from mcp import Client

from supportorbit.mcp_client import LONGEST_WAIT, open_tools
from supportorbit.mcp_server import CREATE_TICKET, LOOKUP_ORDER, answer, make_server
from supportorbit.support_system import refresh, today
from supportorbit.tools import REPLY_WITHIN, lookup_order
from tests.test_tools_doc import DOC, LOOKUP, TICKET, examples, table

TOM, PRIYA = "C-101", "C-102"


@pytest.fixture(scope="module")
def system(tmp_path_factory):
    return tmp_path_factory.mktemp("system") / "system.db"


@pytest.fixture(scope="module")
def tools(system):
    with open_tools(system) as tools:
        yield tools


def test_the_model_gets_to_know_two_tools_with_the_inputs_from_the_documentation(tools):
    inputs = {tool["name"]: tool["input_schema"] for tool in tools.descriptions}
    assert {name: list(schema["properties"]) for name, schema in inputs.items()} == {
        "lookup_order": list(table(LOOKUP.split("### Input")[1], "Name")),
        "create_ticket": list(table(TICKET.split("### Input")[1], "Name")),
    }
    assert all(set(schema["required"]) == set(schema["properties"]) for schema in inputs.values())
    assert inputs["create_ticket"]["properties"]["priority"]["enum"] == list(REPLY_WITHIN)


def test_the_model_reads_what_each_tool_and_each_input_is_for(tools):
    assert [tool["description"] for tool in tools.descriptions] == [LOOKUP_ORDER, CREATE_TICKET]
    assert all(input["description"] for tool in tools.descriptions for input in tool["input_schema"]["properties"].values())


def test_the_model_never_reads_about_the_customer_id(tools):
    assert "customer_id" not in json.dumps(tools.descriptions) and "conversation_id" not in json.dumps(tools.descriptions)


def test_the_promised_times_stand_in_the_description(tools):
    [ticket] = [tool for tool in tools.descriptions if tool["name"] == "create_ticket"]
    for priority, promised in REPLY_WITHIN.items():
        assert f"{priority} means within {promised}" in json.dumps(ticket)


def test_a_lookup_gives_the_same_answer_as_the_function_behind_it(tools, system):
    call = tools.call("lookup_order", {"order_id": "#48213"}, TOM)
    assert json.loads(call.output) == lookup_order("48213", TOM, system)
    assert (call.name, call.input, call.failed) == ("lookup_order", {"order_id": "#48213"}, False)


def test_a_new_ticket_belongs_to_the_customer_and_the_conversation(tools, system):
    from tests.test_tools import tickets

    call = tools.call("create_ticket", {"summary": "The export is empty.", "priority": "normal"}, PRIYA, "V-12")
    answer, saved = json.loads(call.output), tickets(system)[-1]
    assert answer == {"ticket_id": f"T-{saved['number']}", "priority": "normal", "reply_within": "2 working days"}
    assert (saved["customer"], saved["conversation"], saved["opened"]) == (PRIYA, "V-12", today().isoformat())


def test_an_order_that_is_not_there_is_an_answer_and_not_a_failure(tools):
    call = tools.call("lookup_order", {"order_id": "48999"}, TOM)
    assert (json.loads(call.output), call.failed) == (examples(LOOKUP)[2], False)


def test_a_stranger_sees_no_order_but_can_have_a_ticket(tools):
    stranger = "unverified: ann@example.com"
    call = tools.call("lookup_order", {"order_id": "48213"}, stranger)
    assert (json.loads(call.output)["error"], call.failed) == ("not_verified", False)
    call = tools.call("create_ticket", {"summary": "Wants a person.", "priority": "normal"}, stranger)
    assert json.loads(call.output)["ticket_id"] and not call.failed


def test_the_page_says_which_errors_count_as_failures():
    [names] = [line for line in DOC.splitlines() if "are proper answers" in line]
    for error in {**table(LOOKUP, "`error`"), **table(TICKET, "`error`")}:
        assert answer({"error": error, "message": "..."}).is_error == (f"`{error}`" not in names), error
    assert answer({"status": "active"}).is_error is False


@pytest.mark.parametrize(
    ("name", "input"),
    [("lookup_order", {"order_id": "48213"}), ("create_ticket", {"summary": "Help.", "priority": "low"})],
)
def test_a_call_without_a_customer_is_refused(tools, name, input):
    call = tools.call(name, input, customer_id=None)
    assert (json.loads(call.output)["error"], call.failed) == ("no_customer", True)


@pytest.mark.parametrize("extra", [{"customer_id": TOM}, {"_meta": {"customer_id": TOM}}, {"meta": {"customer_id": TOM}}])
def test_the_model_cannot_choose_the_customer(tools, extra):
    call = tools.call("lookup_order", {"order_id": "48213", **extra}, PRIYA)
    assert "Plus" not in call.output and "active" not in call.output
    call = tools.call("lookup_order", {"order_id": "48213", **extra}, customer_id=None)
    assert "Plus" not in call.output and "active" not in call.output


@pytest.mark.parametrize(
    ("name", "input"),
    [
        ("lookup_order", {}),
        ("lookup_order", {"order_id": None}),
        ("lookup_order", {"order_id": 48213}),
        ("create_ticket", {"summary": "Help."}),
        ("create_ticket", {"summary": ["Help."], "priority": "low"}),
        ("refund_payment", {"amount": 200}),
    ],
)
def test_a_call_in_the_wrong_form_gets_an_error_from_the_page(tools, name, input):
    call = tools.call(name, input, TOM)
    assert (json.loads(call.output)["error"], call.failed) == ("invalid_call", True)
    assert "pydantic" not in call.output, "the library's own words show how the server is built"


def test_the_dates_stay_right_when_the_server_runs_for_days(tmp_path, monkeypatch):
    file, dates = tmp_path / "system.db", []
    refresh(today(), file)
    server = make_server(file)

    async def look_up():
        async with Client(server) as client:
            result = await client.call_tool("lookup_order", {"order_id": "48390"}, meta={"customer_id": PRIYA})
            dates.append(json.loads(result.content[0].text)["date"])

    anyio.run(look_up)
    monkeypatch.setattr("supportorbit.mcp_server.today", lambda: today() + timedelta(days=3))
    anyio.run(look_up)
    assert dates == [(today() + timedelta(days=days)).isoformat() for days in (3, 6)]


def test_if_the_new_dates_cannot_be_saved_the_next_call_tries_again(tmp_path, monkeypatch):
    file, dates, problems = tmp_path / "system.db", [], [sqlite3.OperationalError("database is locked")]
    refresh(today(), file)
    server = make_server(file)

    def refresh_at_the_second_try(*args):
        if problems:
            raise problems.pop()
        refresh(*args)

    async def look_up_twice():
        async with Client(server) as client:
            for _ in range(2):
                result = await client.call_tool("lookup_order", {"order_id": "48390"}, meta={"customer_id": PRIYA})
                dates.append(json.loads(result.content[0].text)["date"])

    monkeypatch.setattr("supportorbit.mcp_server.today", lambda: today() + timedelta(days=3))
    monkeypatch.setattr("supportorbit.mcp_server.refresh", refresh_at_the_second_try)
    anyio.run(look_up_twice)
    assert dates == [(today() + timedelta(days=days)).isoformat() for days in (3, 6)]


OTHER_SERVER = """
import os, sys, time
from pathlib import Path
from supportorbit import mcp_server, tools
{change}
mcp_server.make_server(Path(sys.argv[1])).run()
"""


def start_instead(monkeypatch, change: str) -> None:
    """From now on, `open_tools` starts a server in which something is different."""
    monkeypatch.setattr("supportorbit.mcp_client.SERVER", ["-c", OTHER_SERVER.format(change=change)])


def test_a_server_that_starts_slowly_still_works(system, monkeypatch):
    """The library gives up its first try after a while and starts again. Only the second try has our limit."""
    start_instead(monkeypatch, "time.sleep(4)")
    monkeypatch.setattr("mcp.client.session.DISCOVER_TIMEOUT_SECONDS", 1)
    monkeypatch.setattr("supportorbit.mcp_client.LONGEST_WAIT", 1)
    with open_tools(system) as tools:
        monkeypatch.setattr("supportorbit.mcp_client.LONGEST_WAIT", LONGEST_WAIT)
        call = tools.call("lookup_order", {"order_id": "48213"}, TOM)
    assert json.loads(call.output) == lookup_order("48213", TOM, system)


def test_a_server_that_cannot_start_says_so_in_plain_words(tmp_path):
    file = tmp_path / "system.db"
    file.write_text("not a database" * 100)
    with pytest.raises(RuntimeError, match="does not start"), open_tools(file):
        pass


def test_an_error_in_our_own_code_comes_out_as_it_is(tmp_path):
    """Whoever holds a conversation wants to catch a lost connection to the model, and not a group of errors."""
    with pytest.raises(RuntimeError, match="no internet"), open_tools(tmp_path / "system.db"):
        raise RuntimeError("no internet")


@pytest.mark.parametrize("trouble", ["1 / 0", "os._exit(1)", "time.sleep(60)"], ids=["bug", "crash", "silence"])
def test_whatever_goes_wrong_in_the_server_the_agent_hears_that_it_is_unavailable(tmp_path, monkeypatch, trouble):
    start_instead(monkeypatch, f"tools.lookup_order = lambda *_: {trouble}")
    monkeypatch.setattr("supportorbit.mcp_client.LONGEST_WAIT", 1.5)
    with open_tools(tmp_path / "system.db") as tools:
        for _ in range(2):
            start = time.monotonic()
            call = tools.call("lookup_order", {"order_id": "48213"}, TOM)
            assert (json.loads(call.output)["error"], call.failed) == ("unavailable", True)
            assert time.monotonic() - start < 30


def test_the_page_names_the_longest_wait():
    assert f"The app waits {LONGEST_WAIT} seconds for an answer." in DOC
