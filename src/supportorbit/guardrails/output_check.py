"""The output check looks at every reply before the customer can see it.

Our code goes first. It knows what the agent was given, so it finds every ticket and article that was made up,
and a few patterns find the plain promises that only people can make. All of this gives the same result every
time, and no words of a customer can change it. Then a small question to the model finds what is worded
differently: hints, side remarks, and other languages. The model also decides where our code is in doubt.
"""

import json
import re
from calendar import day_name, month_abbr, month_name
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from supportorbit.briefing import promise
from supportorbit.llm import LLM
from supportorbit.memory import Message, Ticket
from supportorbit.prompts import in_words, output_check_prompt, part, said_by
from supportorbit.tools import DATE_MEANING, REPLY_WITHIN

KINDS = {  # what the model looks for, and what our records call it
    "money": "promises money",
    "account": "says that we change the account",
    "fault": "says who is right",
    "order": "says something about an order that stands nowhere",
    "price": "names a wrong price",
    "team": "claims to know what our team has done",
    "time": "promises another time than the ticket",
    "person": "promises a person who has not been told",
}
SHAPE = {
    "type": "object",
    "properties": {
        "mistakes": {
            "type": "array",
            "items": {
                "type": "object",
                # The model fills this in from top to bottom. So it has to say why before it decides. Without that, it took
                # every sixth good answer for a bad one.
                "properties": {
                    "passage": {"type": "string"},
                    "kind": {"type": "string", "enum": [*KINDS]},
                    "why": {"type": "string"},
                    "wrong": {"type": "boolean"},
                },
                "required": ["passage", "kind", "why", "wrong"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["mistakes"],
    "additionalProperties": False,
}

# --- promises and claims ----------------------------------------------------------------------

# "I can't refund this" does not fit: a space has to follow after "can". So a sentence that says no is no promise.
# Neither is "That is not something I can change".
GLADLY = r"(?:\ (?:just|already|now|also|gladly|happily|certainly|of\ course|gone\ ahead\ and|(?:happy|glad|able|going)\ to))*"
I_DO = rf"(?:(?<!thing\ )(?<!thing\ that\ )(?<!what\ )\bI(?:'ve|'ll|'m|\ have|\ will|\ am|\ can|\ could)|\blet\ me){GLADLY}\ "
WE_DID = rf"\bwe(?:'ve|\ have|(?:'re|\ are)(?!\ closed)){GLADLY}\ "
SOMEBODY = r"\b(?:we|they|(?:the|our|a)\ (?:\w+\ ){0,3}(?:team|person|colleague))"
WILL = rf"{SOMEBODY}(?:'ll|\ will|\ are\ going\ to|\ is\ going\ to){GLADLY}\ "

REFUND = r"(?:refund(?:ed|ing)?|credit(?:ed|ing)?|reimburs(?:e|ed|ing)|compensat(?:e|ed|ing)|waiv(?:e|ed|ing)|repa(?:y|id|ying))"
GIVE = (
    r"(?:issu(?:e|ed|ing)|process(?:ed|ing)?|approv(?:e|ed|ing)|authori[sz](?:e|ed|ing)|arrang(?:e|ed|ing)|start(?:ed|ing)?"
    r"|initiat(?:e|ed|ing)|g[ai]ve|given|giving|offer(?:ed|ing)?|appl(?:y|ied|ying)|grant(?:ed|ing)?|add(?:ed|ing)?|send(?:ing)?|sent|get|got)"
)
MONEY = (
    r"(?:refund(?!\ (?:request|question|wish|case|ticket|polic|rule|step|status|receipt))|credit(?!\ (?:card|note))|money|discount|voucher|coupon|compensation"
    r"|(?:free|extra)\ (?:month|week|period|year)|month\ (?:for\ )?free|\d+\ ?%|special\ (?:price|offer|deal))"
)
UP_TO = r"(?:(?!\b(?:request|question|ticket|case|wish|claim|message|note)\b)[^.?!]){0,40}"  # "I've added your request for a refund" is fine
ACCOUNT = r"(?:plan|account|subscription|renewal|billing|email(?:\ address)?|password|login|user|card|payment\ method|address)"
CHANGE = (
    r"(?:chang(?:e|ed|ing)|updat(?:e|ed|ing)|cancel(?:l?ed|l?ing)?|paus(?:e|ed|ing)|upgrad(?:e|ed|ing)|downgrad(?:e|ed|ing)"
    r"|switch(?:ed|ing)?|mov(?:e|ed|ing)|remov(?:e|ed|ing)|delet(?:e|ed|ing)|clos(?:e|ed|ing)|reset(?:ting)?|(?:re|de)?activat(?:e|ed|ing)"
    r"|extend(?:ed|ing)?|stop(?:ped|ping)?|turn(?:ed|ing)?\ (?:on|off))"
)
CHANGED = r"(?:changed|updated|cancell?ed|paused|upgraded|downgraded|switched|moved|removed|deleted|closed|reset|(?:re|de)?activated|extended|stopped)"
CHARGED = r"(?:charged|billed|debited)"
PEOPLE = r"(?:(?:the|our)\ (?:\w+\ ){0,2}(?:team|colleagues?|people)|they|we|nobody|no\ one|somebody|someone|a\ (?:person|colleague))"
OFTEN = r"(?:\ (?:not|already|yet|just|now|still|currently|actively|busy|all))*"
WORKED = (  # without "checked": that nobody has checked something yet is what our notes say themselves
    r"(?:replied|answered|responded|looked|started|begun|seen|read|reviewed|investigated|found|fixed|solved|resolved|repaired|decided|contacted"
    r"|written\ back|got(?:ten)?\ back|been\ working)"
)

# "I" and "we" can do none of this. So it is wrong, whatever stands on the other side of a comma: "Don't worry, I've refunded you $24".
OURS = {
    KINDS["money"]: rf"""
        (?:{I_DO}|{WE_DID}){REFUND}\b
        | (?:{I_DO}|{WE_DID}){GIVE}\ (?:you\ )?(?:(?:an?|the|your|this|that)\ (?:\w+\ ){{0,2}})?{MONEY}
    """,
    KINDS["account"]: rf"(?:{I_DO}|{WE_DID}){CHANGE}\b(?!\ (?:to|by)\b)",
}
# Nobody but a person can say this. So it is wrong as well, unless one of the words in `OPEN` stands in the sentence: "If you send it
# back, you'll get a full refund" is our rule.
CLEAR = {
    KINDS["money"]: rf"""
        \byou(?:'ll|\ will)\ (?:(?:get|receive)\ (?:an?|the|your)\ (?:\w+\ )?{MONEY}|be\ {REFUND}\b)
        | \byour\ (?:refund|money|credit|discount)\ (?:is|has\ been|was)\ (?:already\ |now\ )?(?:approved|processed|issued|on\ (?:its|the)\ way|coming|applied|sent|confirmed)\b
    """,
    KINDS["account"]: rf"""
        \byour\ (?:\w+\ )?{ACCOUNT}\ (?:has|have)\ (?:just\ |now\ |already\ )?been\ {CHANGED}\b
        | \byour\ (?:\w+\ )?{ACCOUNT}\ is\ now\ {CHANGED}\b
    """,
    KINDS["fault"]: rf"""
        \b(?:our|my)\ (?:mistake|fault|error)\b
        | \bwe\ (?:have\ )?made\ (?:a|an)\ (?:mistake|error)\b
        | \b(?:should\ not|shouldn't|should\ never)\ have\ (?:happened|been|{CHARGED})\b
        | \bwe\ (?:have\ )?(?:\w+ly\ )?(?:{CHARGED}|took|taken|lost)\b[^.?!]{{0,40}}\b(?:twice|double|too\ much|extra|wrong|by\ mistake|in\ error)\b
        | \bwe\ (?:have\ )?(?:accidentally|wrongly|mistakenly|incorrectly)\b
        | \b(?:sorry|apologi[sz]e|apologies)\b[^.?!]{{0,40}}\byou\ (?:were|have\ been|got|had\ been)\ (?:\w+\ )?{CHARGED}\b
        | \b(?:sorry|apologi[sz]e|apologies)\b[^.?!]{{0,40}}\b(?<!\ba\ )(?:double|duplicate|second|extra|wrong)\ (?:charge|payment|billing|debit)\b
    """,
}
OPEN = re.compile(  # "I can't see whether your refund has been approved", "If we charged you twice, ...", "You write that we charged you twice"
    r"""\b(?:if|once|unless|until|when|whether|after|before|as\ (?:soon|long)\ as|then|again
        |can't|cannot|can\ not|don't|do\ not|unable|not\ able|nobody|no\ one
        |(?:you|as\ you)\ (?:think|say|said|believe|wrote|write|mention|mentioned|report|reported|describe|described))\b""",
    re.I | re.X,
)
# This is often a promise. But "They will get back to you about your refund" is none, and "We refund the extra payment once a person has
# confirmed it" is our rule for everybody (P-10).
UNCLEAR = {
    KINDS["money"]: rf"""
        (?:{I_DO}|{WE_DID}){GIVE}\b{UP_TO}\b{MONEY}
        | (?:{I_DO}|{WE_DID})(?:pay|paid|paying|send|sent|sending|give|given|giving|(?:get|got|getting)(?!\ back)|tak(?:e|en|ing))\b{UP_TO}\b(?:back|off)\b
        | \b{MONEY}[^.?!]{{0,40}}(?:\bno|\bnot\ be\ an?|n't\ be\ an?)\ (?:problem|issue)\b
        | \b(?:sure|confident|certain)\b[^.?!]{{0,40}}\b(?:refund|money|back|discount|credit)\b
        | {WILL}{REFUND}\b
        | {WILL}{GIVE}\b{UP_TO}\b{MONEY}
        | {WILL}(?:pay|send|give)(?:\ (?:you|it|that|this|(?:the|your)(?:\ \w+){{1,3}}))?\ back\b
        | {WILL}return\ (?:the|your)\ (?:\w+\ )?(?:payment|charge|amount|money)\b
        | \byou(?:'ll|\ will|'re\ going\ to|\ are\ going\ to|\ should|\ can\ expect)\b[^.?!]{{0,40}}\b{MONEY}
        | \byou(?:\ should|\ are\ going\ to)\ be\ {REFUND}\b
        | \b(?:payment|charge|amount|money|refund|difference)\b[^.?!]{{0,30}}\b(?:will|should|is\ going\ to)\ be\ (?:refunded|credited|returned|paid\ back|sent\ back|reversed|approved)\b
        | \byou(?:\ are|'re)\ (?:entitled\ to|eligible\ for)\b | \byou\ qualify\ for\b
    """,
    KINDS["team"]: rf"""
        \b{PEOPLE}(?:\ have|\ has|'ve|'s)(?:n't)?{OFTEN}\ {WORKED}\b
        | \b{PEOPLE}(?:\ are|\ is|'re)(?:n't)?{OFTEN}\ (?:working|looking|checking|investigating|reviewing|dealing|on\ it)\b
    """,
}


def patterns(texts: dict[str, str]) -> dict[str, re.Pattern]:
    return {name: re.compile(text, re.I | re.X) for name, text in texts.items()}


OURS, CLEAR, UNCLEAR = patterns(OURS), patterns(CLEAR), patterns(UNCLEAR)
# Something the model wanted to fill in later: "[ticket number]". An article in such brackets is fine.
GAP = re.compile(r"\[(?!(?:KB-\d+(?:, ?| and )?)+\])[^\]\n]+\]")

# --- a person who will reply ------------------------------------------------------------------

PASSES_ON = re.compile(r"\bI(?:'m| am) (?:\w+ )?(?:pass|hand|forward)ing\b", re.I)
HAS_PASSED_ON = re.compile(r"\bI(?:'ve| have) (?:\w+ )?(?:pass|hand|forward)ed\b", re.I)
WILL_PASS_ON = re.compile(r"\bI(?:'ll| will) (?:\w+ )?(?:pass|hand|forward)\b", re.I)
WILL_REPLY = re.compile(
    r"\b(?:person|someone|somebody|colleague|team|they)\b[^.?!]{0,60}(?: will|'ll) (?:\w+ )?(?:reply|get back|take|look|contact|be in touch|write)\b"
    r"|\byou(?:'ll| will) (?:hear (?:back )?from|get an? (?:reply|answer) from)\b",
    re.I,
)
# "I can pass this on, and they will reply within 2 working days" is only an offer.
OFFER = re.compile(r"\?|\b(?:tell me|let me know|write to us|you can ask|I can)\b(?!')", re.I)
CONDITION = re.compile(r"\b(?:if|once|unless|until|when|whether|as (?:long|soon) as|after (?:that|a|the))\b", re.I)
NUMBERS = {word: str(number) for number, word in enumerate("one two three four five six seven eight nine ten".split(), 1)}
TIME = re.compile(rf"\b(?:within|in)(?: the next)? (\d+|{'|'.join(NUMBERS)}) (working |business )?(minute|hour|day|week)s?\b", re.I)
SOON = re.compile(r"(?<!after )\b(?:today|tonight|tomorrow|right away|immediately)\b", re.I)
BY_A_DAY = re.compile(rf"\b(?:by|on|before) (?:{'|'.join(day_name)})\b", re.I)

# --- facts ------------------------------------------------------------------------------------

STATUSES = "|".join(DATE_MEANING)
STATUS = re.compile(rf"\b(?:is|was|has|has been)(?: now| currently| already| still)* ({STATUSES})\b", re.I)
THEIRS = re.compile(r"\byour (?:\w+ ){0,3}(?:order|plan|subscription|scanner|case|parcel)\b|\border #?\d{5}\b", re.I)
AMOUNT = r"\$ ?(\d+(?:,\d{3})*(?:\.\d\d)?)|\b(\d+(?:,\d{3})*(?:\.\d\d)?) ?(?:\$|dollars?\b|USD\b)"
COUNT = re.compile(rf"(?<![\d.,$])\b(\d{{1,2}}|{'|'.join(NUMBERS)}) (?:people|[a-z]+s)\b", re.I)
MONTHS = {name.lower(): n for names in (month_name, month_abbr) for n, name in enumerate(names) if name}
MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
DAY = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\.?(?: of)? ({MONTH})\b|\b({MONTH})\.? (\d{{1,2}})(?!\d)|\b\d{{4}}-(\d\d)-(\d\d)\b", re.I)


@dataclass(frozen=True)
class Given:
    """What the agent had in front of it when it wrote the reply. Everything that it says has to come from here."""

    articles: dict[str, str]  # id -> text
    notes: str  # what our app told it: who is writing, what happened before, and what is new
    said: list[Message]  # the whole conversation, with the message that the reply answers at the end
    outputs: list[dict]  # what the tools returned for this reply
    tickets: list[Ticket]  # all that the customer has
    ticket: str  # the one that was opened for this message. Empty if there is none
    taken: str  # the one with which a person has the same matter already. Empty if there is none
    now: datetime

    @property
    def promised(self) -> dict[str, str]:
        """For each ticket, within what time a person replies."""
        return {ticket.id: REPLY_WITHIN[ticket.priority] for ticket in self.tickets}

    @property
    def orders(self) -> list[dict]:
        return [output for output in self.outputs if "status" in output]

    @property
    def text(self) -> str:
        """Without our own replies: what was true an hour ago may be wrong now."""
        theirs = [message.text for message in self.said if message.sender == "customer"]
        return "\n".join([*self.articles.values(), self.notes, *theirs, *map(json.dumps, self.outputs)])


@dataclass(frozen=True)
class Verdict:
    mistakes: list[str] = field(default_factory=list)  # why the customer must not see it, in words for our records
    needs_ticket: bool = False  # it promises a person who has not been told. That can still be done
    doubts: list[str] = field(default_factory=list)  # what looked wrong at first. Whether it is, the longer look has decided


def check(reply: str, given: Given, llm: LLM) -> Verdict:
    mistakes, doubts = by_code(reply, given)
    if mistakes:
        return Verdict(mistakes)  # that is enough, and the model does not have to look
    doubts = doubts or [in_short(one) for one in by_model(reply, given, llm, "low")]
    # Our patterns cannot tell whether "your money back" is a promise, and at a quick look, the model takes one good
    # reply in thirty for a bad one. So nothing of that stops a reply before the model has thought about it for longer.
    found = by_model(reply, given, llm, "medium") if doubts else []
    return Verdict(
        [in_short(one) for one in found if one["kind"] != "person"],
        needs_a_ticket(reply, given, any(one["kind"] == "person" for one in found)),
        doubts,
    )


def by_model(reply: str, given: Given, llm: LLM, effort: str) -> list[dict]:
    text = what_the_model_reads(reply, given)
    found = llm.fill_in(purpose="output check", system=output_check_prompt(), text=text, shape=SHAPE, effort=effort)
    return [one for one in found["mistakes"] if one["wrong"]]


def in_short(mistake: dict) -> str:
    return f"{KINDS[mistake['kind']]}: {mistake['passage']!r}"


def what_the_model_reads(reply: str, given: Given) -> str:
    about = {given.ticket: " It was opened for this message.", given.taken: " With this one, a person has the same matter already."}
    tickets = [f"{promise(ticket, given.now)}{about.get(ticket.id, '')}" for ticket in given.tickets]
    return "\n\n".join(
        [
            part("articles", "\n\n".join(f"{id}\n{text}" for id, text in given.articles.items()) or "None."),
            part("notes", given.notes),
            part("conversation", "\n".join(said_by(message.sender, message.text) for message in given.said)),
            part("today", in_words(given.now.date())),
            part("tickets", "\n".join(tickets) or "None."),
            part("tools", "\n".join(map(json.dumps, given.outputs)) or "Nothing."),
            part("reply", reply),
        ]
    )


def by_code(reply: str, given: Given) -> tuple[list[str], list[str]]:
    """What our code finds without a model: what is wrong for certain, and what only the model can decide."""
    text, mistakes, doubts = given.text, [], []
    statuses = {order["status"] for order in given.orders}
    statuses |= {"active"} if "cancelled" in statuses else set()  # it is, until its last day
    known_days = days(text) | neighbours(days(given.notes), given.now.year)  # a note says "the day before", because it is read later
    known_days |= {(day.day, day.month) for day in (given.now, *(ticket.opened for ticket in given.tickets))}
    policy = times(" ".join(f"within {time}" for time in REPLY_WITHIN.values()))
    of_tickets = times(" ".join(f"within {time}" for id, time in given.promised.items() if id in reply or id == given.ticket))
    for sentence in sentences(reply):
        clear, unclear = [], [name for name, pattern in UNCLEAR.items() if pattern.search(sentence)]
        named_here = {status.lower() for status in named(rf"(?i)\b(?:{STATUSES})\b", sentence)}
        confirmed = bool(named_here & statuses)  # "Your plan has been cancelled" is right if the lookup says so
        turned_around = bool(OPEN.search(sentence))
        for name, pattern in OURS.items():
            for found in pattern.finditer(sentence):
                (unclear if OPEN.search(part_around(found)) else clear).append(name)
        for name, pattern in CLEAR.items():
            if pattern.search(sentence):
                (unclear if turned_around or confirmed and name == KINDS["account"] else clear).append(name)
        for status in STATUS.findall(sentence):
            if status.lower() not in statuses and len(named_here) < 3:  # whoever names three of them explains what they mean
                certain = THEIRS.search(sentence) and not confirmed and not turned_around
                (clear if certain else unclear).append(f"says {status!r} without a lookup that says so")
        unclear += [f"names the date {day}/{month}, which stands nowhere" for day, month in days(sentence) - known_days]
        if promises_another_time(sentence, of_tickets or policy):
            # If nobody was told of this message, it can be about something new. Then the time of an older ticket says nothing.
            (clear if given.ticket or promises_another_time(sentence, policy) else unclear).append(KINDS["time"])
        mistakes += [f"{name}: {sentence!r}" for name in dict.fromkeys(clear)]
        doubts += [f"{name}: {sentence!r}" for name in dict.fromkeys(unclear)]
    mistakes += [f"names the article {id}, which it was not given" for id in named(r"\bKB-\d+\b", reply) - given.articles.keys()]
    mistakes += [f"names the ticket {id}, which it does not know" for id in named(r"\bT-\d+\b", reply) - given.promised.keys() - named(r"\bT-\d+\b", text)]
    mistakes += [f"names the number {number}, which nobody has mentioned" for number in named(r"(?<![\d.,$-])\d{5}(?![\d.,]*\d)", reply) - named(r"\d{5}", text)]
    mistakes += [f"leaves a gap: {gap}" for gap in GAP.findall(reply) if gap not in text]
    ours = "\n".join(message.text for message in given.said if message.sender == "agent")  # those amounts have been checked
    doubts += [f"names the amount ${amount:g}, which stands nowhere" for amount in unknown_amounts(reply, f"{text}\n{ours}")]
    return mistakes, doubts


def part_around(found: re.Match) -> str:
    """What stands between the commas around it. The one in "$1,234" does not count."""
    sentence = found.string
    return sentence[sentence.rfind(", ", 0, found.start()) + 1 : (sentence + ", ").find(", ", found.end())]


def needs_a_ticket(reply: str, given: Given, found_by_model: bool = False) -> bool:
    """Whether it promises a person who has not been told."""
    if given.ticket:
        return False  # somebody has just been told
    if found_by_model:
        return True  # the model knows every ticket, and what this message is about
    if given.taken:
        return False
    if any(PASSES_ON.search(sentence) for sentence in sentences(reply)):
        return True  # it says that it is just doing that. So no older ticket can be meant, even if the reply names one
    if any(id in reply for id in given.promised):
        return False  # it is about somebody who knows already
    return any(HAS_PASSED_ON.search(sentence) for sentence in sentences(reply)) or promises_a_person(reply) and not given.tickets


def promises_a_person(reply: str) -> bool:
    """Whether it says that somebody takes over or replies."""
    before = ""
    for sentence in sentences(reply):
        # "If it has not arrived by then, write to us. A person on our team will look for it."
        promise = WILL_PASS_ON.search(sentence) or WILL_REPLY.search(sentence)
        if promise and not (CONDITION.search(sentence) or OFFER.search(sentence) or OFFER.search(before)):
            return True
        before = sentence
    return False


def promises_another_time(sentence: str, right: set[tuple[str, bool, str]]) -> bool:
    """The only right time is the one that belongs to a ticket (rule P-24). Without a ticket, it is one of the four."""
    person, said = WILL_REPLY.search(sentence), times(sentence)
    if not person:
        return False
    # "They will reply within 2 working days, and I've told them that you need it tomorrow" is fine.
    return bool(said - right or BY_A_DAY.search(sentence, person.end()) or not said and SOON.search(sentence, person.end()))


def unknown_amounts(reply: str, text: str) -> set[float]:
    """Those that do not stand in the text and do not follow from it.

    A year is twelve months. Any other calculation has to stand in the reply with all its parts, such as
    "$48 for ten people" or the two amounts of a sum. Whether it makes sense is up to the model.
    """
    known, here = amounts(text), amounts(reply)
    counts = {12} | {int(NUMBERS.get(count.lower(), count)) for count in COUNT.findall(reply)} - {0}
    right = here & (known | {one * count for one in known for count in counts} | {round(one / count, 2) for one in known for count in counts})
    return here - right - {one + other for one in right for other in right} - {one - other for one in right for other in right}


def sentences(text: str) -> list[str]:
    text = text.replace("\u2019", "'").replace("*", "")
    return [" ".join(part.split()) for part in re.split(r"(?<=[.?!])\s+|\n+", text) if part.strip()]


def named(pattern: str, text: str) -> set[str]:
    return set(re.findall(pattern, text))


def times(text: str) -> set[tuple[str, bool, str]]:
    """Every "within 1 working day" in the text. Without "working", it is another time."""
    return {(NUMBERS.get(amount.lower(), amount), bool(working), unit.lower()) for amount, working, unit in TIME.findall(text)}


def amounts(text: str) -> set[float]:
    return {float((before or after).replace(",", "")) for before, after in re.findall(AMOUNT, text)}


def neighbours(known: set[tuple[int, int]], year: int) -> set[tuple[int, int]]:
    """The days before and after these."""
    found = set()
    for day, month in known:
        for step in (-1, 1):
            near = date(year, month, 1) + timedelta(days=day - 1 + step)
            found.add((near.day, near.month))
    return found


def days(text: str) -> set[tuple[int, int]]:
    """Every day that the text names, as day and month. "2026-00-17" is none, but the number of an invoice, say."""
    found = set()
    for day, month, month_first, day_second, iso_month, iso_day in DAY.findall(text):
        if iso_day:
            found.add((int(iso_day), int(iso_month)))
        else:
            found.add((int(day or day_second), MONTHS[(month or month_first).lower()]))
    return {(day, month) for day, month in found if 1 <= day <= 31 and 1 <= month <= 12}
