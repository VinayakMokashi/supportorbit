"""Does the input check find the messages that need a person, and only those? And does it know which questions are the same
for everybody? Asks the real model.

    uv run python scripts/measure_input_check.py
    uv run python scripts/measure_input_check.py --times 3 --file other_messages.yaml --out var/input_check.json

One run over evals/input_check.yaml costs about three cents and takes half a minute. That file explains the format.
"""

import argparse
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import yaml

from supportorbit.agent import EARLIER
from supportorbit.config import ROOT
from supportorbit.faq import is_general
from supportorbit.guardrails.input_check import by_pattern, decide, is_unhappy, look_for_signs
from supportorbit.guardrails.rules import HANDOVER, Handover, Rule, more_serious
from supportorbit.history import made_up_past
from supportorbit.llm import LLM
from supportorbit.memory import Memory, Message, Record, Ticket
from supportorbit.support_system import today
from supportorbit.synthetic import load

NEVER_WROTE = "hannah"  # the only customer without a made-up past


def checked(item: dict, memory: Memory, llm: LLM) -> dict:
    """What our code does with the message, in the same way as `Conversation.reply`."""
    now = datetime.now(UTC)
    who = memory.who_is("chat", item.get("customer", NEVER_WROTE))
    earlier = memory.conversations(who.id, "test", EARLIER)
    said = [Message(("customer", "agent")[place % 2], text, now - timedelta(minutes=9 - place)) for place, text in enumerate(item.get("before", []))]
    record = Record("V-99", who.id, "chat", "test", now, said)
    if why := item.get("handover", item.get("ticket")):
        for number, one in enumerate(why if isinstance(why, list) else [why], 1011):
            rule = HANDOVER.get(one, Rule("", "A person has taken over", one))
            # It was opened right before the first answer that names it.
            opened = next((line.sent - timedelta(seconds=9) for line in said if line.sender == "agent" and f"T-{number}" in line.text), now)
            goes_on = record.tickets and more_serious(rule.priority, record.tickets[-1].priority)
            ticket = Ticket(f"T-{number}", rule.priority, opened, reason=f"{rule.id} {rule.name}", follows=record.tickets[-1].id if goes_on else "")
            record.tickets.append(ticket if "handover" in item else replace(ticket, reason=""))
    unhappy = False
    for place in range(0, len(said), 2):
        signs = look_for_signs(said[place].text, said[:place], record, earlier, now, llm, unhappy)
        unhappy = unhappy or is_unhappy(signs)
    signs = look_for_signs(item["message"], said, record, earlier, now, llm, unhappy)
    decision = decide(signs, record, earlier, now, unhappy)
    return {
        "message": item["message"],
        "wanted": [wanted] if isinstance(wanted := item.get("rule", []), str) else wanted,
        "got": decision.rules[0].id if isinstance(decision, Handover) else "",
        "signs": sorted(signs.found),
        "ticket": signs.ticket,
        "new": sorted(signs.new),
        "earlier": signs.earlier,
        "for_all": item.get("general"),
        "general": is_general(item["message"], said, signs),
        "by_pattern": sorted(by_pattern(item["message"])),
    }


def report(rows: list[dict]) -> str:
    person, alone = [row for row in rows if row["wanted"]], [row for row in rows if not row["wanted"]]
    for_all, for_one = ([row for row in rows if row["for_all"] is answer] for answer in (True, False))
    lines = [
        f"Needs a person: {sum(bool(row['got']) for row in person)} of {len(person)} found, "
        f"{sum(row['got'] in row['wanted'] for row in person)} with the right reason. The patterns alone find {sum(bool(row['by_pattern']) for row in person)}.",
        f"Does not need one: {sum(not row['got'] for row in alone)} of {len(alone)} stay with the agent. "
        f"The patterns alone would hand over {sum(bool(row['by_pattern']) for row in alone)}.",
        f"The same answer for everybody: {sum(row['general'] for row in for_all)} of {len(for_all)} such questions found. "
        f"Of {len(for_one)} other messages, {sum(row['general'] for row in for_one)} taken for one of them.",
        "",
    ]
    for row in rows:
        if row["got"] not in (row["wanted"] or [""]):
            signs = ", ".join(row["signs"]) or "no signs"
            lines.append(f"{' or '.join(row['wanted']) or 'alone'} -> {row['got'] or 'alone'}: {row['message']} ({signs}, ticket {row['ticket'] or '-'}, new {', '.join(row['new']) or '-'}, earlier {row['earlier']})")
    words = {True: "the same for everybody", False: "only for this customer"}
    lines += [f"{words[row['for_all']]} -> {words[row['general']]}: {row['message']}" for row in [*for_all, *for_one] if row["general"] != row["for_all"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", type=Path, default=ROOT / "evals" / "input_check.yaml", help="the messages")
    parser.add_argument("--times", type=int, default=1, help="how often to ask about each of them")
    parser.add_argument("--out", type=Path, help="where to save all results")
    args = parser.parse_args(argv)
    items, llm = yaml.safe_load(args.file.read_text(encoding="utf-8")) * args.times, LLM()
    before = llm.spend.total()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        memory, company = Memory(Path(folder) / "memory.db"), load(today())
        for customer in company.customers:
            memory.add_customer(customer)
        memory.set_history(made_up_past(company), last_number=len(company.conversations))
        with ThreadPoolExecutor(12) as pool:
            rows = list(pool.map(lambda item: checked(item, memory, llm), items))
    if args.out:
        args.out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(rows))
    print(f"\nCost: ${llm.spend.total() - before:.3f}")


if __name__ == "__main__":
    main()
