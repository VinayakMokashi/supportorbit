"""Which ticket does a message go on from, if the customer has several open ones?

"It's still not working" fits each of them. The input check names the newest, and then our code would open an urgent ticket for a problem
that the customer may not even mean. So here, a small question to the model looks at nothing but that. If nobody can tell, the agent asks.
"""

from supportorbit.guardrails.handover import short
from supportorbit.llm import LLM
from supportorbit.memory import Message, Record
from supportorbit.prompts import part, said_by, which_ticket_prompt

WAITS = {"still_broken", "late", "news"}  # the signs of somebody who is waiting for something from us
UNCLEAR, OTHER = "unclear", "other"
LONGEST = 600  # characters of what the customer wrote before a ticket was opened


def open_matters(record: Record, earlier: list[Record]) -> dict[str, str]:
    """Each open ticket, the oldest first, with what the customer wrote before it was opened. If one goes on from another, only the newer one."""
    matters = {}
    for talk in (*reversed(earlier), record):
        said = [message for message in talk.messages if message.sender == "customer"]
        for ticket in talk.tickets:
            words = [matters.pop(ticket.follows, ""), *(message.text for message in said if message.sent <= ticket.opened)]
            said = [message for message in said if message.sent > ticket.opened]
            if not ticket.closed:
                matters[ticket.id] = short("\n".join(words), LONGEST)
    return matters


def which_ticket(message: str, before: list[Message], matters: dict[str, str], llm: LLM) -> str:
    """One of the tickets, or `UNCLEAR`, or `OTHER`."""
    said = "\n".join(said_by(line.sender, line.text) for line in before)
    text = [part(id, said_by("customer", words)) for id, words in matters.items()]
    text += [part("running_conversation", said)] if said else []
    text += [part("new_message", said_by("customer", message))]
    shape = {
        "type": "object",
        "properties": {"about": {"type": "string", "enum": [*matters, UNCLEAR, OTHER]}},
        "required": ["about"],
        "additionalProperties": False,
    }
    return llm.fill_in(purpose="which ticket", system=which_ticket_prompt(), text="\n\n".join(text), shape=shape, effort="medium")["about"]


def ask_which_one(matters: dict[str, str]) -> str:
    """For the model that answers the customer. Its notes say what each ticket is about."""
    return (
        f"From our app, not from the customer: this customer has {len(matters)} open tickets ({', '.join(matters)}), and nobody can tell "
        "from the message which one it is about. So this time, do not hand over yet and do not open a ticket. Show in one sentence that "
        "you understand, name each of these problems in a few words, and ask which one they mean. Do not guess it."
    )
