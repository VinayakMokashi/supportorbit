"""The chat page. `uv run python app.py` starts it, and Ctrl+C stops it."""

import argparse
import re
import string
import sys
import traceback

import gradio as gr

from supportorbit.config import secret
from supportorbit.kb.answer import UnusableMessage, answer_from_kb
from supportorbit.kb.index import Index, IndexNotReady, open_index
from supportorbit.llm import LLM
from supportorbit.support_system import today

ABOUT = (
    "An early version of our AI assistant. It answers from the help articles and shows which ones it used. "
    "It does not remember earlier messages, so please ask everything in one message. It cannot look up orders, "
    "and when it says that it passes something on, nobody gets a message yet. Tallybrindle is a made-up company."
)
EXAMPLES = ["How do I export my data to CSV?", "What does the Plus plan cost?", "How do I put my logo on my invoices?"]
AT_ONCE = 4  # answers at the same time. Whoever comes fifth has to wait

# The page turns signs into content: links, pictures, diagrams, HTML. A picture is fetched from its
# address, and whoever talks the model into writing one could send themselves what else is in the
# conversation. So every sign becomes plain text, except the stars around bold words and what
# begins a line of a list. Even a dot can do harm: "www.example.com" would become a link.
ALLOWED = r"^[ \t]*(?:[-*]|\d+\.)(?=[ \t]+\S)|\*"
SIGN = re.compile(rf"({ALLOWED})|[{re.escape(string.punctuation)}]", re.MULTILINE)
# In case something gets through all the same: the browser may load pictures and films only from this page.
OWN_MEDIA = """<meta http-equiv="Content-Security-Policy" content="img-src 'self' data: blob:; media-src 'self' data: blob:">"""


def respond(message: str, index: Index, llm: LLM) -> list[gr.ChatMessage]:
    """The answer, and below it a box with the articles that the answer names."""
    try:
        answer = answer_from_kb(message, index, llm, today())
    except UnusableMessage as problem:
        return [gr.ChatMessage(str(problem))]
    except Exception:  # no internet, no budget, a mistake of ours: the customer gets an answer, and we get the reason
        traceback.print_exc()
        return [gr.ChatMessage("Sorry, something went wrong on our side. Please try again in a minute.")]
    reply = [gr.ChatMessage(as_text(answer.text))]
    if answer.sources:
        titles = "\n".join(f"- {id}: {title}" for id, title in answer.sources.items())
        reply.append(gr.ChatMessage(titles, metadata={"title": "Sources"}))
    return reply


def as_text(answer: str) -> str:
    """A backslash in front of a sign means: show it, and do nothing else with it."""
    return SIGN.sub(lambda sign: sign[1] or f"\\{sign[0]}", answer)


def start(index: Index, llm: LLM, login: tuple[str, str] | None = None, **options) -> tuple[str, str | None]:
    """Start the page. Returns its address on this computer, and the public link if there is one."""
    page = gr.ChatInterface(
        lambda message, history: respond(message, index, llm),
        title="Tallybrindle support",
        description=ABOUT,
        examples=EXAMPLES,
        cache_examples=False,  # or some servers would send the examples to the model at every start
        chatbot=gr.Chatbot(height="65vh", show_label=False, buttons=[], allow_tags=False, latex_delimiters=[]),
        stop_btn=False,  # it would throw the answer away, but we would still pay for it
        concurrency_limit=AT_ONCE,
        api_visibility="private",
        analytics_enabled=False,
    )
    options = {"head": OWN_MEDIA, "footer_links": [], "run_history": False, "enable_monitoring": False, **options}
    _, address, link = page.launch(auth=login, **options)
    return address, link


def main(argv: list[str] | None = None, **options) -> tuple[str, str | None]:
    """Runs until someone stops it, unless `options` say otherwise."""
    parser = argparse.ArgumentParser(description="Starts the chat page of the support agent.")
    parser.add_argument("--share", action="store_true", help="also make a public link, protected by the login in .env")
    share = parser.parse_args(argv).share
    login = (secret("APP_USERNAME"), secret("APP_PASSWORD")) if share else None
    if login and not all(login):
        sys.exit("A public link needs a login. Fill in APP_USERNAME and APP_PASSWORD in .env first.")
    try:
        index = open_index()
    except IndexNotReady as problem:
        sys.exit(str(problem))
    index.search("Hello")  # loads the search model now, so that the first customer does not have to wait
    return start(index, LLM(), login, share=share, **options)


if __name__ == "__main__":
    main()
