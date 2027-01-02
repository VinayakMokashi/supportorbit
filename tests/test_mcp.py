"""The two tools through MCP: a real server in a program of its own, and our client."""

import json
import logging
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import anyio
import pytest
from mcp import Client

from supportorbit.mcp_client import LONGEST_WAIT, open_tools
from supportorbit.mcp_server import CREATE_TICKET, LOOKUP_ORDER, PRIORITY, SUMMARY, answer, make_server
from supportorbit.support_system import refresh, today
from supportorbit.tools import REPLY_WITHIN, UNAVAILABLE, lookup_order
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
    lookup, ticket = [tool["input_schema"]["properties"] for tool in tools.descriptions]
    assert lookup["order_id"]["description"] == "The order number: five digits"
    assert [ticket[name]["description"] for name in ("summary", "priority")] == [SUMMARY, PRIORITY]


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

    before = len(tickets(system))
    call = tools.call("create_ticket", {"summary": "Für Käufer ist der Export leer 😀", "priority": "normal"}, PRIYA, "V-12")
    answer, saved = json.loads(call.output), tickets(system)[-1]
    assert answer == {"ticket_id": f"T-{saved['number']}", "priority": "normal", "reply_within": "2 working days"}
    assert (saved["customer"], saved["conversation"], saved["opened"]) == (PRIYA, "V-12", today().isoformat())
    assert saved["summary"] == "Für Käufer ist der Export leer 😀"
    assert len(tickets(system)) == before + 1, "one call, one ticket"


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


NESTED = [[]]
for _ in range(200):
    NESTED = [NESTED]


@pytest.mark.parametrize(
    ("name", "input", "customer", "error"),
    [
        ("create_ticket", {"summary": "Half an emoji: \ud83d", "priority": "low"}, TOM, None),
        ("create_ticket", {"summary": "Help.", "priority": "low"}, "unverified: ann\ud83d@example.com", None),
        ("look\ud83d", {}, TOM, "invalid_call"),
        ("lookup_order", {"order_id": NESTED}, TOM, "unavailable"),
    ],
    ids=["in the text", "in the address", "in the name", "nested"],
)
def test_no_message_can_turn_the_tools_off(tools, name, input, customer, error):
    """Half an emoji cannot be sent. It used to end the connection to the server, and that for all customers."""
    call = tools.call(name, input, customer)
    assert (json.loads(call.output).get("error"), call.failed) == (error, bool(error))
    json.dumps([call.name, call.input, call.output], ensure_ascii=False).encode()  # nobody could save the other half
    call = tools.call("lookup_order", {"order_id": "48213"}, TOM)
    assert json.loads(call.output)["status"] == "active"


def test_a_broken_address_does_not_turn_into_the_address_of_somebody_else(tools, system):
    from tests.test_tools import tickets

    tools.call("create_ticket", {"summary": "Help.", "priority": "low"}, "unverified: ann\ud83d@example.com")
    assert tickets(system)[-1]["customer"] == "unverified: ann?@example.com"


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


def test_a_crash_is_logged_and_the_agent_hears_nothing_of_the_reason(tmp_path, monkeypatch, caplog):
    def crash(*_):
        raise ValueError("a secret part of our code")

    file = tmp_path / "system.db"
    refresh(today(), file)
    server = make_server(file)
    monkeypatch.setattr("supportorbit.tools.lookup_order", crash)

    async def look_up():
        async with Client(server) as client:
            result = await client.call_tool("lookup_order", {"order_id": "48213"}, meta={"customer_id": TOM})
            assert (json.loads(result.content[0].text), result.is_error) == (UNAVAILABLE, True)

    with caplog.at_level(logging.ERROR):
        anyio.run(look_up)
    assert "The tool lookup_order crashed" in caplog.text and "a secret part of our code" in caplog.text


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


def test_a_server_that_hangs_at_the_start_does_not_stop_us_for_ever(tmp_path, monkeypatch):
    start_instead(monkeypatch, "time.sleep(60)")
    monkeypatch.setattr("mcp.client.session.DISCOVER_TIMEOUT_SECONDS", 1)
    monkeypatch.setattr("supportorbit.mcp_client.LONGEST_START", 1)
    with pytest.raises(RuntimeError, match="does not start"), open_tools(tmp_path / "system.db"):
        pass


def test_an_error_in_our_own_code_comes_out_as_it_is(tmp_path):
    """Whoever holds a conversation wants to catch a lost connection to the model, and not a group of errors."""
    with pytest.raises(RuntimeError, match="no internet"), open_tools(tmp_path / "system.db"):
        raise RuntimeError("no internet")


def test_a_broken_connection_does_not_hide_an_error_in_our_own_code(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr("supportorbit.mcp_client.without_half_emojis", lambda value: value)
    with pytest.raises(RuntimeError, match="no internet"), open_tools(tmp_path / "system.db") as tools:
        call = tools.call("lookup_order", {"order_id": "\ud83d"}, TOM)
        assert (json.loads(call.output)["error"], call.failed) == ("unavailable", True)
        raise RuntimeError("no internet")
    assert "The tool lookup_order gave no answer" in caplog.text and "had broken" in caplog.text


def count(file) -> str:
    """Code for the server: one more letter in this file."""
    return f"open({str(file)!r}, 'a').write('x')"  # closed at once, because nothing holds on to it


@pytest.mark.parametrize(
    ("trouble", "started"),
    [("1 / 0", 1), ("os._exit(1)", 2), ("time.sleep(60)", 1)],
    ids=["bug", "crash", "silence"],
)
def test_whatever_goes_wrong_in_the_server_the_agent_hears_that_it_is_unavailable(tmp_path, monkeypatch, trouble, started):
    starts, calls = tmp_path / "starts.txt", tmp_path / "calls.txt"
    start_instead(monkeypatch, f"{count(starts)}\ntools.lookup_order = lambda *_: ({count(calls)}, {trouble})")
    with open_tools(tmp_path / "system.db") as tools:
        for _ in range(2):
            monkeypatch.setattr("supportorbit.mcp_client.LONGEST_WAIT", LONGEST_WAIT if started == 2 else 1.5)
            start = time.monotonic()
            call = tools.call("lookup_order", {"order_id": "48213"}, TOM)
            assert (json.loads(call.output)["error"], call.failed) == ("unavailable", True)
            assert time.monotonic() - start < 30
    assert calls.read_text() == "xx", "a call is never repeated: it could open a second ticket"
    assert starts.read_text() == "x" * started, "only a server that has ended is started again"


def test_if_the_server_ends_it_is_started_again_once_for_all(system, tmp_path, monkeypatch, caplog):
    """It serves all customers. Here, four of them are waiting for an answer when it ends, and four write again at the same time."""
    starts = tmp_path / "starts.txt"
    change = f"""
{count(starts)}
look_up, waiting = tools.lookup_order, []
def ends_once(*order):
    waiting.append(order)
    while open({str(starts)!r}).read() == "x":
        if len(waiting) == 4:
            os._exit(1)
        time.sleep(0.01)
    return look_up(*order)
tools.lookup_order = ends_once"""
    start_instead(monkeypatch, change)
    with open_tools(system) as tools, ThreadPoolExecutor(4) as pool:

        def look_up(_) -> dict:
            return json.loads(tools.call("lookup_order", {"order_id": "48213"}, TOM).output)

        assert [answer.get("error") for answer in pool.map(look_up, range(4))] == ["unavailable"] * 4
        assert [answer.get("status") for answer in pool.map(look_up, range(4))] == ["active"] * 4
    assert starts.read_text() == "xx"
    assert caplog.messages.count("The program with the tools has ended. Our app starts it again.") == 1


@pytest.mark.parametrize("trouble", ["1 / 0", "time.sleep(60)"], ids=["it ends at once", "it hangs"])
def test_if_the_server_does_not_start_again_the_next_call_gives_it_another_try(system, tmp_path, monkeypatch, trouble):
    """The customer must not wait for long until they hear that it does not work."""
    starts, well_again = tmp_path / "starts.txt", tmp_path / "well again"
    change = f"""
{count(starts)}
if open({str(starts)!r}).read() == "x":
    tools.lookup_order = lambda *_: os._exit(1)
elif not os.path.exists({str(well_again)!r}):
    {trouble}"""
    start_instead(monkeypatch, change)
    with open_tools(system) as tools:

        def look_up() -> dict:
            return json.loads(tools.call("lookup_order", {"order_id": "48213"}, TOM).output)

        with monkeypatch.context() as quick:
            quick.setattr("mcp.client.session.DISCOVER_TIMEOUT_SECONDS", 1)
            quick.setattr("supportorbit.mcp_client.LONGEST_WAIT", 1)
            start = time.monotonic()
            assert [look_up()["error"] for _ in range(3)] == ["unavailable"] * 3 and time.monotonic() - start < 30
        well_again.touch()
        assert look_up()["status"] == "active"
    assert len(starts.read_text()) >= 4, "every call tries it again"


def test_the_page_names_the_longest_wait():
    assert f"The app waits {LONGEST_WAIT} seconds for an answer." in DOC
