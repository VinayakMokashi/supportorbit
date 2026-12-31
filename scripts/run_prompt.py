"""Send one message to the agent's system prompt and save what comes back.

    uv run python scripts/run_prompt.py "How do I add my logo?" --save docs/evidence/03-system-prompt/calm.md

Costs a fraction of a cent per run.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from supportorbit.config import AGENT_EFFORT, AGENT_MODEL
from supportorbit.llm import LLM, text_of
from supportorbit.prompts import system_prompt
from supportorbit.spend import Tokens, cost_of
from supportorbit.support_system import today

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("message", help="what the customer writes")
parser.add_argument("--effort", choices=["low", "medium", "high"], default=AGENT_EFFORT)
parser.add_argument("--save", type=Path, help="also write a transcript to this file")
args = parser.parse_args()

message = LLM().create(
    purpose="try the system prompt",
    system=system_prompt(today()),
    messages=[{"role": "user", "content": args.message}],
    effort=args.effort,
)
tokens = Tokens.from_usage(message.usage)
transcript = f"""# Transcript of one prompt run

- Date: {datetime.now():%Y-%m-%d %H:%M}
- Model: {message.model}, effort {args.effort}
- Tokens: {tokens.fresh_input + tokens.cache_read + tokens.cache_write} in, {tokens.output} out (thinking included)
- Cost: ${cost_of(AGENT_MODEL, tokens):.6f}
- Stop reason: {message.stop_reason}

## Customer

{args.message}

## Agent

{text_of(message)}
"""
if args.save:
    args.save.parent.mkdir(parents=True, exist_ok=True)
    args.save.write_text(transcript, encoding="utf-8", newline="\n")
sys.stdout.reconfigure(errors="replace")  # some Windows consoles cannot show every character
print(transcript)
