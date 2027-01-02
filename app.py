"""The page with the chat and the numbers for the support lead. `uv run python app.py` starts it, and Ctrl+C stops it."""

import argparse
import json
import re
import string
import sys
import traceback
from collections.abc import Callable
from html import escape
from time import perf_counter

import gradio as gr

from supportorbit import dashboard
from supportorbit.agent import Conversation, ConversationOver, Reply
from supportorbit.briefing import ENDED, day_of, what_we_know
from supportorbit.config import secret, show_log
from supportorbit.desk import BadAddress, Desk, open_desk
from supportorbit.kb.answer import UnusableMessage, titles
from supportorbit.kb.index import IndexNotReady
from supportorbit.mcp_client import ToolCall
from supportorbit.memory import Channel, Source
from supportorbit.metrics import count
from supportorbit.support_system import today
from supportorbit.synthetic import load

ABOUT = (
    "This is the AI assistant of Tallybrindle, a made-up company with an invoicing app. Choose which customer you want "
    "to be, and write a message. Under each answer, the first badge says whether a person takes over (\"escalated\") or the "
    "assistant stays in charge (\"clear\"). It also stays in charge if it opens a ticket for our team, about a bug for "
    "example. The second badge says whether the answer came from our cache (\"hit\"), because somebody had asked the same "
    "before. The agent trace shows what the assistant knew and did. \"Support lead\" shows how all conversations went. "
    "Everybody who opens this page shares the same made-up customers, so please type nothing private. The tickets are saved, "
    "but no person reads them."
)
SORRY = "Sorry, something went wrong on our side. Please try again in a minute."
OVER = "This conversation has ended. Your next message starts a new one."
NEW = "Your last conversation had already ended, so this message started a new one."
AT_ONCE = 4  # answers at the same time. Whoever comes fifth has to wait

# The page turns signs into content: links, pictures, diagrams, HTML. A picture is fetched from its
# address, and whoever talks the model into writing one could send themselves what else is in the
# conversation. So every sign becomes plain text, except the stars around bold words and what
# begins a line of a list. Even a dot can do harm: "www.example.com" would become a link.
ALLOWED = r"^[ \t]*(?:[-*]|\d+\.)(?=[ \t]+\S)|\*"
SIGN = re.compile(rf"({ALLOWED})|[{re.escape(string.punctuation)}]", re.MULTILINE)
# In case something gets through all the same: the browser may load pictures and films only from this page.
OWN_MEDIA = """<meta http-equiv="Content-Security-Policy" content="img-src 'self' data: blob:; media-src 'self' data: blob:">"""
STYLE = """
#chat .badges { font-size: 14px; }
#chat .badges span { display: inline-block; margin: 2px 0; }
#chat .badge { padding: 1px 10px; border-radius: 12px; color: #374151; background: #e5e7eb; }
#chat .badge.clear { color: #14532d; background: #bbf7d0; }
#chat .badge.escalated { color: #7c2d12; background: #fed7aa; }
#chat .badge.hit { color: #1e3a8a; background: #bfdbfe; }
#chat pre, #chat code { white-space: pre-wrap; word-break: break-word; }  /* or one would have to scroll sideways */
#chat .top-panel { display: none; }  /* a bin that empties the chat, even while the agent is thinking. We have "New session" */
"""
WRITE_ON = "() => document.querySelector('#message textarea').focus()"


def page(desk: Desk) -> gr.Blocks:
    company = load(today())
    customers = {customer.login: customer for customer in company.customers}
    first = company.customers[0]

    def orders_of(login: str) -> list[str]:
        return [f"{order.id} ({order.item})" for order in company.orders if order.customer == customers[login].id]

    def orders_to_ask_about(login: str) -> str:
        return f"Orders to ask about: {', '.join(orders_of(login))}"

    def examples(channel: Channel, login: str) -> list[dict]:
        newest = orders_of(login)[-1][:5]
        chat = ["How do I export my data to CSV?", f"What's the status of my order #{newest}?", "My clients get every invoice twice."]
        return [{"text": text} for text in (chat if channel == "chat" else ["Hi, is there any news about my problem?"])]

    # --- one message: show it, answer it, write the note ---

    def pick(example: gr.SelectData) -> str:
        return example.value["text"]

    def show(message: str, talk: Conversation | None, chat: list) -> tuple:
        """The customer sees the message at once. Until the answer is there, nothing else can be pressed."""
        return "", message, [*(chat if talk else []), {"role": "user", "content": as_text(message)}], *switches(talk, busy=True)

    def answer(message: str, talk: Conversation | None, channel: Channel, login: str, sender: str, chat: list) -> tuple:
        talk, said = respond(message, talk, channel, login if channel == "chat" else sender, desk)
        return talk, None, [*chat, *said], *switches(talk)

    # --- the buttons ---
    # Right after a message, one can press them before the lock is there. But if a message is `waiting` for its answer,
    # they do nothing. Otherwise, the page would be open while the agent works, and the answer could vanish.

    def lock() -> list[dict]:
        """First of all, because the end has to wait for the note. Until then, nobody should write or change anything."""
        return switches(None, busy=True)

    def end(talk: Conversation | None, waiting: str | None, chat: list) -> tuple | dict:
        if waiting:
            return gr.skip()
        noted(talk and talk.end)
        return None, [*chat, gr.ChatMessage(OVER)], *switches(None)

    def start_again(talk: Conversation | None, waiting: str | None) -> tuple | dict:
        if waiting:
            return gr.skip()
        noted(talk and talk.end)
        return None, [], *switches(None)

    def other_sender(channel: Channel, login: str) -> tuple:
        """Only possible between two conversations, so the old one can go from the screen."""
        chat = channel == "chat"
        clean = gr.Chatbot([], examples=examples(channel, login))
        return clean, gr.Dropdown(visible=chat), gr.Textbox(visible=not chat), gr.Markdown(orders_to_ask_about(login), visible=chat)

    # --- the numbers for the support lead ---

    def count_again(source: Source) -> str:
        """Each time that somebody opens them, or asks for other conversations."""
        now = desk.clock()
        try:
            return dashboard.as_html(count(desk.memory, desk.traces, source, now), source, now)
        except Exception:  # without this, the numbers from before would stay there, below the new choice
            traceback.print_exc()
            return dashboard.NOT_NOW

    with gr.Blocks(title="Tallybrindle support", analytics_enabled=False) as page:
        gr.Markdown("# Tallybrindle support")
        with gr.Tab("Chat"):
            gr.Markdown(ABOUT)
            talk, waiting = gr.State(), gr.State()  # the running conversation, and the message that needs an answer
            with gr.Row():
                with gr.Column(scale=1, min_width=240):
                    channel = gr.Radio([("Chat", "chat"), ("Email", "email")], value="chat", label="How do you write to us?")
                    login = gr.Dropdown([(person.name, person.login) for person in company.customers], value=first.login, label="Signed in as")
                    sender = gr.Textbox(first.email, label="From", info="Any address. We know only those of our customers.", visible=False)
                    orders = gr.Markdown(orders_to_ask_about(first.login))
                    new_button = gr.Button("New session")
                    end_button = gr.Button("End conversation", interactive=False)
                with gr.Column(scale=4, min_width=320):
                    chat = gr.Chatbot(
                        examples=examples("chat", first.login),
                        height="60vh",
                        show_label=False,
                        buttons=[],
                        allow_tags=False,
                        latex_delimiters=[],
                        elem_id="chat",
                    )
                    box = gr.Textbox(
                        placeholder="Type a message...", show_label=False, max_lines=10, submit_btn=True, autofocus=True, elem_id="message"
                    )
        with gr.Tab("Support lead") as lead:
            source = gr.Radio([(name, source) for source, (name, _) in dashboard.SOURCES.items()], value="live", label="Which conversations?")
            numbers = gr.HTML(elem_id="numbers")

        controls = [channel, login, sender, box, new_button, end_button]
        private = {"api_visibility": "private", "concurrency_limit": AT_ONCE}
        quiet = {**private, "show_progress": "hidden"}
        for sent in (box.submit, chat.example_select(pick, None, box, **quiet).then):
            shown = sent(show, [box, talk, chat], [box, waiting, chat, *controls], **quiet)
            answered = shown.then(answer, [waiting, talk, channel, login, sender, chat], [talk, waiting, chat, *controls], **private)
            answered.then(None, js=WRITE_ON, **quiet)
            answered.then(lambda talk: noted(talk and talk.write_note), talk, None, **quiet)
        new_button.click(lock, None, controls, **quiet).then(start_again, [talk, waiting], [talk, chat, *controls], **quiet)
        end_button.click(lock, None, controls, **quiet).then(end, [talk, waiting, chat], [talk, chat, *controls], **quiet)
        login.change(lambda login: customers[login].email, login, sender, **quiet)
        gr.on([channel.change, login.change], other_sender, [channel, login], [chat, login, sender, orders], **quiet)
        # Whoever opens the tab can choose at once. Otherwise, a click while we count would be lost, and the numbers would belong to something else.
        gr.on([lead.select, source.change], count_again, source, numbers, trigger_mode="always_last", **quiet)
    return page


def respond(
    message: str, before: Conversation | None, channel: Channel, address: str, desk: Desk
) -> tuple[Conversation | None, list[gr.ChatMessage]]:
    """The conversation that the message belongs to, if one has begun, and what the page shows.

    `before` is the one that was running. The message goes on in it only if the same customer writes in the same
    channel. The page locks these fields, but somebody can still change them in the moment before the lock is there.
    """
    begun = perf_counter()
    talk, old = before, len(before.calls) if before else 0  # the old calls stand in the trace of an earlier apology
    try:
        new = desk.open(channel, address)
        if talk is None or (talk.customer_id, talk.channel) != (new.customer_id, new.channel):
            talk, old = new, 0
        try:
            said = as_messages(talk.reply(message), talk, begun)
        except ConversationOver:  # they have started another one elsewhere, or were silent for a day, or the model refused
            talk, old = new, 0
            said = as_messages(talk.reply(message), talk, begun)
    except (BadAddress, UnusableMessage) as problem:
        said = [gr.ChatMessage(as_text(str(problem)))]
    except Exception:  # no internet, no budget, a mistake of ours: the customer gets an answer, and we get the reason
        traceback.print_exc()
        said = [gr.ChatMessage(SORRY)]
        if talk and (calls := talk.calls[old:]):  # what they have done stays done
            said.append(trace_box(f"{names(calls)}, but no answer", used(calls)))
    if not (talk and talk.record):
        return None, said
    return talk, [gr.ChatMessage(NEW), *said] if before and talk is not before else said


def noted(write: Callable[[], None] | None) -> None:
    """The customer does not get to know if a note fails. The next conversation has to do without it."""
    try:
        if write:
            write()
    except Exception:
        traceback.print_exc()


def switches(talk: Conversation | None, busy: bool = False) -> list[dict]:
    """What can be used right now. Who is writing is fixed for as long as a conversation runs."""
    who = [gr.update(interactive=talk is None and not busy)] * 3
    return [*who, gr.update(interactive=not busy), gr.update(interactive=not busy), gr.update(interactive=talk is not None and not busy)]


def as_text(text: str) -> str:
    """A backslash in front of a sign means: show it, and do nothing else with it."""
    return SIGN.sub(lambda sign: sign[1] or f"\\{sign[0]}", text)


def as_messages(reply: Reply, talk: Conversation, begun: float) -> list[gr.ChatMessage]:
    """The answer, and below it the badges and two boxes: its sources, and for us what the agent did and knew."""
    messages = [gr.ChatMessage(as_text(reply.text)), badges(reply, talk, perf_counter() - begun)]
    if reply.sources:
        messages.append(gr.ChatMessage(as_list(reply.sources), metadata={"title": "Sources"}))
    number = len(talk.earlier)
    knew = "a general question" if reply.cache else f"{number} earlier conversation{'s' * (number != 1)}"
    messages.append(trace_box(f"{names(reply.calls) or 'no tools'}, {knew}", trace(reply, talk)))
    return messages


def badges(reply: Reply, talk: Conversation, seconds: float) -> gr.ChatMessage:
    """What came out of our checks, whether the cache had the answer, and how long it took."""
    status = guardrails(reply, talk)
    shown = {
        f"Guardrails: {status}": "clear" if status == "clear" else "escalated",
        f"Cache: {reply.cache or 'not cacheable'}": reply.cache,
    }
    html = " ".join(f'<span class="badge {kind}">{escape(text)}</span>' for text, kind in shown.items())
    # This is HTML, and nothing makes it harmless. So only words of ours may get in here.
    return gr.ChatMessage(gr.HTML(f'<div class="badges">{html} <span>Answered in {seconds:.1f} s</span></div>'))


def guardrails(reply: Reply, talk: Conversation) -> str:
    """Whether a person takes over. A ticket alone does not mean that: some of them stay with the agent (rule P-22)."""
    if reply.handover:
        return f"escalated · {reply.handover} · ticket {reply.ticket}"
    if talk.owed:
        return f"could not escalate · {talk.owed.reason} · no ticket"
    return f"already escalated · ticket {reply.already}" if reply.already else "clear"


def trace_box(summary: str, content: str) -> gr.ChatMessage:
    return gr.ChatMessage(content, metadata={"title": "Agent trace", "log": summary, "status": "done"})


def names(calls: list[ToolCall]) -> str:
    return ", ".join(call.name for call in calls)


def as_list(articles: dict[str, str]) -> str:
    return "\n".join(f"- {id}: {title}" for id, title in articles.items())


def trace(reply: Reply, talk: Conversation) -> str:
    """The notes and the news are in the same words that the model got."""
    earlier = [
        f"- **{record.id}**, {record.channel}, {day_of(record.started, talk.begun)}, {ENDED[record.result]}\n"
        # In one line each, so nothing in a note can look like a part of the trace.
        + "\n".join(f"  - {as_text(' '.join(line.split()))}" for line in what_we_know(record, talk.begun, talk.earlier[:place]))
        for place, record in enumerate(talk.earlier)
        if not reply.cache  # an answer for everybody is written without them
    ]
    named = {id: f"{title} (named in the answer)" for id, title in reply.sources.items()}
    return "\n\n".join(
        [
            used(reply.calls),
            "**Earlier conversations that it knew about**",
            "\n".join(earlier) or "None.",
            *(["**What our app told it**", *map(as_text, reply.news)] if reply.news else []),
            "**Help articles that it was given**",
            as_list(titles(reply.hits) | named),
        ]
    )


def used(calls: list[ToolCall]) -> str:
    """Every call as it was."""
    shown = [
        f"**{as_text(call.name)}**: {'failed' if call.failed else 'worked'}\n\n"
        f"```json\n{json.dumps({'input': call.input, 'output': json.loads(call.output)}, indent=2, ensure_ascii=False)}\n```"
        for call in calls
    ]
    return "\n\n".join(["**Tools that it used**", *(shown or ["None."])])


def start(desk: Desk, login: tuple[str, str] | None = None, **options) -> tuple[str, str | None]:
    """Start the page. Returns its address on this computer, and the public link if there is one."""
    options = {"head": OWN_MEDIA, "css": STYLE + dashboard.STYLE, "footer_links": [], "run_history": False, "enable_monitoring": False, **options}
    _, address, link = page(desk).launch(auth=login, **options)
    return address, link


def main(argv: list[str] | None = None) -> None:
    """Runs until someone stops it."""
    parser = argparse.ArgumentParser(description="Starts the chat page of the support agent.")
    parser.add_argument("--share", action="store_true", help="also make a public link, protected by the login in .env")
    share = parser.parse_args(argv).share
    show_log()
    login = (secret("APP_USERNAME"), secret("APP_PASSWORD")) if share else None
    if login and not all(login):
        sys.exit("A public link needs a login. Fill in APP_USERNAME and APP_PASSWORD in .env first.")
    try:
        with open_desk() as desk:
            desk.index.search("Hello")  # loads the search model now, so that the first customer does not have to wait
            start(desk, login, share=share)
    except (IndexNotReady, RuntimeError) as problem:
        sys.exit(str(problem))


if __name__ == "__main__":
    main()
