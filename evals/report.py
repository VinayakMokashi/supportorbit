"""Puts together what came out of a run: a row for each play, and a report that people can read."""

from datetime import datetime
from statistics import median

from evals.grader import questions
from evals.schema import Case
from evals.score import by_code, places
from supportorbit.prompts import in_words


def row(case: Case, record: dict, articles: dict[str, str], verdicts: dict[str, dict]) -> dict:
    """One play: passed, failed, or an error, which says nothing about the agent and never counts."""
    turns = [turn for visit in record["visits"] for turn in visit["turns"]]
    events = [event for turn in turns for event in turn["events"]] + [event for visit in record["visits"] for event in visit["afterwards"]]
    problems, graded, error = [], [], record["error"]
    if record["crash"]:
        problems.append({"place": "", "check": "crash", "why": f"our app failed: {record['crash']}"})
    elif not error:
        problems += [{"place": place.name, "check": check, "why": why} for place in places(case, record) for check, why in by_code(place)]
        for question in questions(case, record, articles):
            verdict = verdicts.get(question.id)
            if verdict:
                graded.append({"place": question.place, "check": question.quality, **verdict})
            elif not problems:
                error = "the grader gave no verdict"
        problems += [{name: one[name] for name in ("place", "check", "why")} for one in graded if not one["met"]]
    return {
        "case": case.id,
        "title": case.title,
        "time": record["time"],
        "result": "failed" if problems else "error" if error else "passed",
        "problems": problems,
        "error": "" if problems else error,
        "graded": graded,
        "said": [turn["said"] for turn in turns],
        "replies": [turn["reply"] for turn in turns],
        "seconds": [turn["seconds"] for turn in turns],
        "stopped": [why for turn in turns for why in turn["stopped"]],
        "agent_usd": round(sum(event.get("cost_usd", 0) for event in events), 9),
        "grader_usd": round(sum(one["cost_usd"] for one in graded), 9),
    }


def summary(rows: list[dict]) -> dict:
    """The numbers at the top. Whoever has the rows can work them out again."""
    scored = [one for one in rows if one["result"] != "error"]
    times = sorted({one["time"] for one in scored})
    replies = [seconds for one in scored for seconds in one["seconds"]]
    return {
        "passed": sum(one["result"] == "passed" for one in scored),
        "scored": len(scored),
        "errors": len(rows) - len(scored),
        "score": share([one["result"] == "passed" for one in scored]),
        "score_of_each_time": [share([one["result"] == "passed" for one in scored if one["time"] == time]) for time in times],
        "cases": len({one["case"] for one in scored}),
        "cases_always_passed": len({one["case"] for one in scored} - {one["case"] for one in scored if one["result"] == "failed"}),
        "replies": len(replies),
        "median_seconds": median(replies) if replies else 0,
        "longest_seconds": max(replies, default=0),
        "stopped": sum(bool(one["stopped"]) for one in rows),
        "agent_usd": round(sum(one["agent_usd"] for one in rows), 6),
        "grader_usd": round(sum(one["grader_usd"] for one in rows), 6),
    }


def share(results: list[bool]) -> float:
    return round(sum(results) / len(results), 4) if results else 0.0


def what_all_would_cost(rows: list[dict], everything: list[Case]) -> dict:
    """One play of every case there is, worked out from the plays that we have: so much for a message, and so much for a question."""
    messages, asked = sum(len(one["replies"]) for one in rows), sum(len(one["graded"]) for one in rows)
    blocks = [[case.checks, *(part.checks for session in case.sessions for part in (session, *session.turns) if part.checks)] for case in everything]
    all_messages = sum(len(session.turns) for case in everything for session in case.sessions)
    all_asked = sum(len(checks.judge) for parts in blocks for checks in parts)
    agent = all_messages * sum(one["agent_usd"] for one in rows) / max(messages, 1)
    grader = all_asked * sum(one["grader_usd"] for one in rows) / max(asked, 1)
    return {"cases": len(everything), "messages": all_messages, "questions": all_asked, "agent_usd": round(agent, 4), "grader_usd": round(grader, 4)}


def report(run: dict, rows: list[dict], everything: list[Case]) -> str:
    return "\n\n".join([*at_the_top(run, rows), *every_case(rows), *what_went_wrong(rows), *costs(rows, everything)]) + "\n"


def at_the_top(run: dict, rows: list[dict]) -> list[str]:
    numbers, started = summary(rows), datetime.fromisoformat(run["started"])
    each = [f"{one:.0%}" for one in numbers["score_of_each_time"]]
    rounds = f" Counted one time after the other, it was {', '.join(each)}." if len(each) > 1 else ""
    errors, stopped = (f"In {numbers[name]} of the plays," if numbers[name] else "" for name in ("errors", "stopped"))
    missing = len(run["cases"]) * run["times"] - numbers["scored"]
    return [
        f"# Eval run of {in_words(started.date())}, {started:%H:%M} UTC",
        f"**{numbers['passed']} of {numbers['scored']} plays passed: {numbers['score']:.1%}.**{rounds}"
        + (f" **Plays without a result: {missing}.** So this is not the result of the whole run." if missing else ""),
        f"{numbers['cases_always_passed']} of {numbers['cases']} cases passed every time. "
        + (f"{errors} the model, the tools or the grader did not answer. They count neither as passed nor as failed." if errors else "There are no errors."),
        f"Half of the {numbers['replies']} replies took {numbers['median_seconds']:.1f} seconds or less, and the slowest {numbers['longest_seconds']:.1f}. "
        + (f"{stopped} our own check stopped an answer, and the customer got our words instead." if stopped else "Our own check stopped none of them."),
        f"The agent: {run['agent']}. The grader: {run['grader']}. The code: commit {run['commit']}."
        + (f" The scoring: commit {run['scoring_commit']}." if run.get("scoring_commit", run["commit"]) != run["commit"] else "")
        + (f" The cases: version {run['version']} of the eval set." if run.get("version") else ""),
    ]


def every_case(rows: list[dict]) -> list[str]:
    lines = ["| Case | What it is about | Passed | Seconds for a reply | Cost of a play | What was wrong |", "|---|---|---|---|---|---|"]
    for id in dict.fromkeys(one["case"] for one in rows):
        plays = [one for one in rows if one["case"] == id]
        scored = [one for one in plays if one["result"] != "error"]
        wrong = dict.fromkeys(f"`{problem['check']}`" for one in plays for problem in one["problems"])
        wrong |= dict.fromkeys("an error" for one in plays if one["result"] == "error")
        passed = sum(one["result"] == "passed" for one in scored)
        seconds = median(second for one in scored for second in one["seconds"]) if any(one["seconds"] for one in scored) else 0
        dollars = sum(one["agent_usd"] + one["grader_usd"] for one in plays) / len(plays)
        lines.append(f"| {id} | {plays[0]['title']} | {passed} of {len(scored)} | {seconds:.1f} | ${dollars:.4f} | {', '.join(wrong)} |")
    return ["## Every case", "\n".join(lines)]


def what_went_wrong(rows: list[dict]) -> list[str]:
    """Failures and errors apart from each other, because an error says nothing about the agent."""
    failed, errors = ([part for one in rows if one["result"] == result for part in in_full(one)] for result in ("failed", "error"))
    return ["## What went wrong", *(failed or ["Nothing."]), "## Errors", *(errors or ["None."])]


def in_full(one: dict) -> list[str]:
    problems = [f"- {', '.join(filter(None, [f'`{it["check"]}`', it['place']]))}: {it['why']}" for it in one["problems"]]
    said = [f"The customer: {said}\n\n{quoted(reply)}" for said, reply in zip(one["said"], one["replies"], strict=True)]
    return [f"### {one['case']}, time {one['time']}", "\n".join(problems) or one["error"], *said]


def quoted(text: str) -> str:
    return "\n".join(f"> {line}".rstrip() for line in (text or "(no reply)").splitlines())


def costs(rows: list[dict], everything: list[Case]) -> list[str]:
    numbers, whole = summary(rows), what_all_would_cost(rows, everything)
    once = whole["agent_usd"] + whole["grader_usd"]
    return [
        "## What it costs",
        f"These {len(rows)} plays cost ${numbers['agent_usd'] + numbers['grader_usd']:.4f}: ${numbers['agent_usd']:.4f} for the agent "
        f"with its checks and notes, and ${numbers['grader_usd']:.4f} for the grader.",
        f"All {whole['cases']} cases together are {whole['messages']} messages and {whole['questions']} questions for the grader. At the same price for each, "
        f"one play of all of them costs ${once:.2f} (agent ${whole['agent_usd']:.3f}, grader ${whole['grader_usd']:.3f}), two cost ${2 * once:.2f}, and three ${3 * once:.2f}.",
    ]
