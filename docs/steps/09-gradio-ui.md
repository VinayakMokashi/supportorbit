# Step 9: Chat page

Date: 2026-12-31. Spec task 9.

## What we built

![The chat page](../evidence/09-gradio-ui/chat-page.png)

- [app.py](../../app.py): the agent from Step 8 as a chat page. Below each answer, a box shows the articles that the answer names.
- A public link, if you ask for one. Visitors have to log in first. **On this computer, the link does not work yet:** the virus scanner blocks it. See "What went wrong".
- [photograph_app.py](../../scripts/photograph_app.py): opens the page in a browser, asks a question and takes the picture above.
- Tests that use the page the way a person does, in a real browser.
- Eval case E22: two questions in one message. Both need an answer, and each answer needs its own source.

The picture, the answer as text and the story of the link are in the [evidence](../evidence/09-gradio-ui/run.md).

## Why

Nobody wants to talk to a terminal. A page also makes the agent easy to show to other people, and it is the place where the next steps become visible: order lookups, tickets and the handover to a person.

## How it works

**The page.** Gradio is a Python library for small web pages. We give it one function, which gets a message and returns a reply. Gradio draws the chat, sends the messages back and forth, and shows a clock while the model is thinking.

**One message.** Our function `respond` hands the message to the agent from Step 8. Three things can come back:

1. An answer. The page shows it, and below it the box with the sources.
2. A note that the message cannot be answered, because it is empty or far too long. It is written for the customer, so the page shows it as it is.
3. A failure, for example no internet. The customer reads a short apology. The real reason appears in the terminal, where only we can see it.

**What it cannot do yet.** The page says it at the top: every question stands alone, orders cannot be looked up, and nobody gets a message when the agent "passes something on". Until Step 16, the page uses the simple agent from Step 8. Then it gets the full one.

**Starting.** The program reads the index into memory and runs one search for nothing. The search model needs about two seconds to load, and without that first search, the first customer would have to wait for it.

**The public link.** Your computer cannot be reached from the internet, and that is good. With `--share`, the program opens a connection to a server of Gradio and keeps it open. The server gets a public address and passes everything through that connection. This is called a tunnel. When the program stops, the tunnel is gone.

**The login.** Everyone who has the link could ask questions, and we would pay. So `--share` does not work without a name and a password in `.env`. A test starts the page with a login and tries to get in without it: the page answers with 401, which means "no entry".

**No HTML and no pictures.** A chat page turns the text of the model into a web page. If the text contains HTML or a picture, the browser would show it, and to show a picture, it has to ask the server where the picture lies. That is a known trick for stealing data: somebody gets the model to write a picture address that contains private details, such as `https://example.com/x.png?name=...`, and then reads them on their own server. So we change two signs in every answer, and it stays plain text with bold words and lists.

## How to run it

```
uv run supportorbit ingest
uv run python app.py
uv run python app.py --share
uv run pytest tests/test_app.py tests/test_app_in_browser.py
uv run python -m scripts.photograph_app "How do I export my data to CSV?" picture.png
```

The page and the last command need an API key. The last one also needs a browser for tests: `uv run playwright install --only-shell chromium`. For `--share`, make up a name and a password first, and put them into `.env` as `APP_USERNAME` and `APP_PASSWORD`.

## What went wrong

- **The virus scanner stopped the public link.** For the tunnel, Gradio downloads a small helper program. The virus scanner on this computer refused to start it. The program is not a virus, but a tunnel through the firewall is exactly what an attacker wants as well, so many scanners block such tools. I did not try to get around the scanner. So the picture above was taken on this computer, and the shareable link that the spec asks for is still missing. There are two ways to get it: Vinayak allows the program in the scanner, and then `--share` works. Or we wait for Step 32, when the page moves to a server of Hugging Face, which needs no tunnel.
- **Gradio's error message pointed the wrong way.** It said "check your internet connection". The connection was fine. The real reason only showed up when I started the helper program by hand. An error message tells you what its author expected to go wrong, and not always what happened.
- **My test page fetched three pictures.** Gradio removes programs from the text, so I thought that was enough. Then I let the fake model write three kinds of pictures and watched which addresses the browser asked for. It asked for all three. Now it asks for none.
- **A command that cleans up more than you expect.** `playwright install` downloads a browser for tests, and it also deletes older ones that it thinks nobody needs. This computer had some from other work. The option `--no-remove` keeps them.
- **The first picture showed an empty box.** The box with the sources slides open, and my program took the picture in the middle of it. The program had found the text on the page, so for the program all was well. I only saw it because I looked at the picture. Now it waits a second. Look at your evidence before you use it.

## Key terms

- **Gradio:** a Python library that turns a function into a web page.
- **localhost, 127.0.0.1:** the address of your own computer. Nobody else can open it.
- **Port:** the number after the colon, such as 7860. It says which program on the computer is meant.
- **Tunnel:** a connection from your computer to a public server that lets visitors in through that server.
- **Status code:** the number a web server answers with. 200 means fine, 401 means that a login is missing.
- **Headless browser:** a browser without a window, controlled by a program.
- **End-to-end test:** a test that goes the whole way, from the click to the answer on the screen.
- **Exfiltration:** getting data out of a system in secret.
