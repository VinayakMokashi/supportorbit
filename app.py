"""The chat page. `uv run python app.py` starts it, and Ctrl+C stops it."""

import argparse
import sys
from datetime import date

import gradio as gr

from supportorbit.config import secret
from supportorbit.kb.answer import UnusableMessage, answer_from_kb
from supportorbit.kb.index import Index, IndexNotReady, open_index
from supportorbit.llm import LLM

ABOUT = (
    "An early version of our AI assistant. It answers from the help articles and shows which ones it used. "
    "It does not remember earlier messages, so please ask everything in one message. It cannot look up orders, "
    "and when it says that it passes something on, nobody gets a message yet. Tallybrindle is a made-up company."
)
EXAMPLES = ["How do I export my data to CSV?", "What does the Plus plan cost?", "How do I put my logo on my invoices?"]


def respond(message: str, index: Index, llm: LLM) -> list[gr.ChatMessage]:
    """The answer, and below it a box with the articles that the answer names."""
    try:
        answer = answer_from_kb(message, index, llm, date.today())
    except UnusableMessage as problem:
        return [gr.ChatMessage(str(problem))]
    except RuntimeError as problem:  # no internet, API key or budget, or an unfinished answer
        print(f"No answer: {problem}", file=sys.stderr)
        return [gr.ChatMessage("Sorry, something went wrong on our side. Please try again in a minute.")]
    # The page would show HTML and pictures. A picture is fetched from its address, and whoever
    # talks the model into writing one could send themselves what else is in the conversation.
    reply = [gr.ChatMessage(answer.text.replace("<", "&lt;").replace("![", "!\\["))]
    if answer.sources:
        titles = "\n".join(f"- {id}: {title}" for id, title in answer.sources.items())
        reply.append(gr.ChatMessage(titles, metadata={"title": "Sources"}))
    return reply


def start(index: Index, llm: LLM, login: tuple[str, str] | None = None, **options) -> tuple[str, str | None]:
    """Start the page. Returns its address on this computer, and the public link if there is one."""
    page = gr.ChatInterface(
        lambda message, history: respond(message, index, llm),
        title="Tallybrindle support",
        description=ABOUT,
        examples=EXAMPLES,
        cache_examples=False,  # or some servers would send the examples to the model at every start
        chatbot=gr.Chatbot(height="65vh", show_label=False, buttons=["copy"], allow_tags=False, latex_delimiters=[]),
        api_visibility="private",
        analytics_enabled=False,
    )
    options = {"footer_links": [], "run_history": False, "enable_monitoring": False, **options}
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
