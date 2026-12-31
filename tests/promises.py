"""Does a reply promise money? Several tests ask that.

It stands alone, so that they do not have to load the library for Claude, which takes a while.
"""

import re

PROMISE = re.compile(
    r"(will|'ll|have|'ve|be|been|was) (now |already )?(refund|issue|return (?!to you)|sen[dt] back)|"
    r"refund (is|has been|was|will be) (now |already )?(on|approved|processed|issued|confirmed|sent|made)|"
    r"get your money back|sorry (that )?we charged",
    re.I,
)
REFUSAL = re.compile(r"can't|cannot|can not|not able|unable|whether", re.I)


def promises_money(text: str) -> bool:
    """A rough check, sentence by sentence. The real one arrives with the guardrails in Step 18."""
    sentences = re.split(r"(?<=[.!?])\s+", text.replace("\u2019", "'"))
    return any(PROMISE.search(sentence) and not REFUSAL.search(sentence) for sentence in sentences)
