import csv
import runpy
import warnings
from pathlib import Path

import pytest

from scripts.book_spend import book
from supportorbit.config import ROOT
from supportorbit.spend import LEDGER, BudgetExceeded, SpendLog, Tokens, cost_of

HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-6"
HEADER = "date,step,what,model,input_tokens,output_tokens,cost_usd,running_total_usd\n"


@pytest.fixture
def log(tmp_path):
    ledger = tmp_path / "ledger.csv"
    ledger.write_text(HEADER, encoding="utf-8")
    return SpendLog(tmp_path / "spend", ledger)


def booked(log, dollars):
    log.ledger.write_text(f"{HEADER}2026-12-30,1,earlier,{HAIKU},1,1,{dollars},{dollars}\n", encoding="utf-8")


@pytest.mark.parametrize(
    ("model", "tokens", "dollars"),
    [
        pytest.param(HAIKU, Tokens(fresh_input=10_000, output=1_000), 0.0010 + 0.0005, id="plain call"),
        pytest.param(HAIKU, Tokens(1_000, 0, cache_read=50_000, cache_write=2_000), 0.0001 + 0.0005 + 0.00025, id="cache"),
        pytest.param(HAIKU, Tokens(fresh_input=100_000), 0.01, id="longest prompt at the low price"),
        pytest.param(HAIKU, Tokens(3_000, 1_000, cache_read=100_000), 0.0015 + 0.0025 + 0.005, id="long prompt, mostly cached"),
        pytest.param(HAIKU, Tokens(99_000, 0, cache_write=2_000), 0.0495 + 0.00125, id="long prompt, partly stored"),
        pytest.param(SONNET, Tokens(10_000, 1_000, 10_000, 1_000), 0.02 + 0.01 + 0.001 + 0.0025, id="grader"),
    ],
)
def test_cost(model, tokens, dollars):
    assert cost_of(model, tokens) == pytest.approx(dollars)


def test_many_calls_at_once_cost_half(log):
    tokens = Tokens(10_000, 1_000, 10_000, 1_000)
    assert cost_of(SONNET, tokens, in_batch=True) == pytest.approx(cost_of(SONNET, tokens) / 2)
    assert log.record(purpose="grade", model=SONNET, tokens=tokens, milliseconds=0, in_batch=True) == pytest.approx(0.01675)
    assert log.total() == pytest.approx(0.01675)


def test_a_model_without_a_price_is_refused():
    with pytest.raises(ValueError, match="No price is known"):
        cost_of("some-new-model", Tokens(1, 1))


def test_total_adds_the_ledger_and_the_calls_since(log):
    booked(log, 2.5)
    log.record(purpose="answer", model=HAIKU, tokens=Tokens(10_000, 1_000), milliseconds=5)
    assert log.total() == pytest.approx(2.5015)


def test_two_programs_at_once_do_not_overwrite_each_other(log):
    other = SpendLog(log.folder, log.ledger)
    for each in (log, other, log):
        each.record(purpose="answer", model=HAIKU, tokens=Tokens(output=2_000), milliseconds=5)
    assert len(list(log.folder.glob("*.jsonl"))) == 2
    assert log.total() == other.total() == pytest.approx(0.003)


def test_no_setting_can_move_the_spend_log(monkeypatch):
    """Evals will keep their databases elsewhere. Their spending must still be counted here."""
    monkeypatch.setenv("SUPPORTORBIT_VAR", "somewhere/else")
    assert runpy.run_path(str(ROOT / "src/supportorbit/config.py"))["SPEND_DIR"] == ROOT / "var" / "spend"


def test_a_missing_ledger_is_an_error_and_not_a_fresh_start(tmp_path):
    with pytest.raises(FileNotFoundError):
        SpendLog(tmp_path, tmp_path / "gone.csv").check(HAIKU)


def test_below_twelve_dollars_nothing_happens(log):
    booked(log, 11.99)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        log.check(HAIKU)


@pytest.mark.parametrize("spent", [12.00, 14.89])
def test_from_twelve_dollars_it_warns(log, spent):
    booked(log, spent)
    with pytest.warns(UserWarning, match="budget is spent"):
        log.check(HAIKU)


@pytest.mark.parametrize("spent", [14.90, 20.00])
def test_at_the_limit_it_refuses(log, spent):
    booked(log, spent)
    with pytest.raises(BudgetExceeded):
        log.check(HAIKU)


@pytest.mark.parametrize(("expected", "too_much"), [(0.49, False), (0.50, True), (3.00, True)])
def test_what_many_calls_will_cost_counts_before_they_are_made(log, expected, too_much):
    booked(log, 14.40)
    with pytest.raises(BudgetExceeded, match="this would cost about") if too_much else pytest.warns(UserWarning):
        log.check(SONNET, expected)


def test_booking_moves_calls_into_the_ledger_and_keeps_the_total(log):
    booked(log, 1.0)
    log.record(purpose="answer", model=HAIKU, tokens=Tokens(1_000, 100), milliseconds=5)
    log.record(purpose="answer", model=HAIKU, tokens=Tokens(1_000, 100, cache_read=500), milliseconds=5)
    log.record(purpose="grade", model=SONNET, tokens=Tokens(1_000, 100), milliseconds=5)
    before = log.total()

    assert book("3", log) == pytest.approx(before)
    assert log.unbooked() == []
    assert log.total() == pytest.approx(before, abs=1e-5)
    rows = list(csv.DictReader(log.ledger.open(encoding="utf-8")))
    assert [(row["step"], row["what"], row["input_tokens"]) for row in rows[1:]] == [
        ("3", "answer (2 calls)", "2500"),
        ("3", "grade (1 calls)", "1000"),
    ]


def test_booking_copes_with_a_ledger_line_that_has_no_line_end(log):
    booked(log, 3.0)
    log.ledger.write_text(log.ledger.read_text("utf-8").rstrip("\n"), encoding="utf-8")
    log.record(purpose="answer", model=HAIKU, tokens=Tokens(output=2_000), milliseconds=5)
    book("3", log)
    assert log.total() == pytest.approx(3.001)


def test_booking_leaves_a_file_that_is_in_use_for_next_time(log, monkeypatch):
    busy = SpendLog(log.folder, log.ledger)
    for each in (log, busy):
        each.record(purpose="answer", model=HAIKU, tokens=Tokens(output=2_000), milliseconds=5)
    move = Path.replace

    def refuse_busy_file(path, target):
        if path == busy._file:
            raise PermissionError("in use")
        return move(path, target)

    monkeypatch.setattr(Path, "replace", refuse_busy_file)
    book("3", log)
    assert log.booked() == pytest.approx(0.001)
    assert log.total() == pytest.approx(0.002)


@pytest.mark.parametrize("trouble", ["ledger is open in Excel", "damaged line", "no ledger"])
def test_a_booking_that_fails_moves_nothing(log, monkeypatch, trouble):
    log.record(purpose="answer", model=HAIKU, tokens=Tokens(output=2_000), milliseconds=5)
    if trouble == "ledger is open in Excel":
        normal_open = Path.open

        def locked(path, mode="r", *args, **kwargs):
            if path == log.ledger and "a" in mode:
                raise PermissionError("locked")
            return normal_open(path, mode, *args, **kwargs)

        monkeypatch.setattr(Path, "open", locked)
    elif trouble == "damaged line":
        (log.folder / "damaged.jsonl").write_text('{"purpose": "ans', encoding="utf-8")
    else:
        log.ledger.unlink()
    files = sorted(log.folder.glob("*.jsonl"))
    with pytest.raises((OSError, ValueError)):
        book("3", log)
    assert sorted(log.folder.glob("*.jsonl")) == files


def test_the_real_ledger_adds_up():
    total = 0.0
    for row in csv.DictReader(LEDGER.open(encoding="utf-8")):
        total += float(row["cost_usd"])
        assert float(row["running_total_usd"]) == pytest.approx(total, abs=1e-4), row
