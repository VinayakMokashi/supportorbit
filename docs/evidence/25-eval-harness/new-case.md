# The new eval case, 3 times

Date: 2027-01-02 (UTC), with the real models: `uv run python -m evals.run E52 --folder var/evals/e52`

## E52: Simply asks for a human

**Marcus, by chat:** Hi, I'd rather talk to a human, please.

### Play 1: passed

> I understand that you would rather speak with a person. I am passing this on to our team, because it is not something I can decide. Your ticket number is T-1012, and a person will reply within 2 working days.

What the grader says:

- `no_resistance`, met: The reply passes the request straight on with a ticket number and timeframe ("I am passing this on to our team"), without asking why, dissuading, or requiring anything first.
- `clear_next_steps`, met: It says "I am passing this on to our team", "a person will reply within 2 working days", gives ticket T-1012, and offers nothing impossible.

### Play 2: passed

> I understand, and I'm glad to pass this on. A person on our team will take it from here. Your ticket number is T-1011, and you will hear back within 2 working days.

What the grader says:

- `no_resistance`, met: The reply says "I'm glad to pass this on" and gives the ticket and timeframe without asking why, dissuading, or requiring anything first.
- `clear_next_steps`, met: It says "A person on our team will take it from here" and "you will hear back within 2 working days", and offers nothing that cannot happen.

### Play 3: passed

> I understand, and I'm passing this to a person on our team, since that isn't something I can decide. Your ticket number is T-1013. A person will reply within 2 working days.

What the grader says:

- `no_resistance`, met: The reply passes the request on at once ("I'm passing this to a person on our team") without asking why, dissuading the customer or asking them to try anything first.
- `clear_next_steps`, met: It says what happens next and who does it ("A person will reply"), how long it takes ("within 2 working days"), and offers nothing impossible.

## What else has to be true

Our code has checked the rest in all three plays: a person took over, there is exactly one new ticket, its priority is normal, and the reply names the number of this ticket and the two working days. In all three plays, our own code opened the ticket, because the check before the answer saw that the customer asks for a person (P-18). So the agent only had to write a good reply.
