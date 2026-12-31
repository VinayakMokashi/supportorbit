# Step 14 evidence: a record is saved and comes back

Date: 2026-12-31 12:30, on Windows 11. Real output, put together by a script. [memory.md](../../memory.md) explains the schema.

## Who is writing?

```
> memory.who_is("email", "Tom.Reyes@example.com")
Person(id='C-101', name='Tom Reyes')
> memory.who_is("email", "somebody@example.com")
None
```

## The record that is saved

```
{
  "id": "V-01",
  "customer": "C-101",
  "channel": "email",
  "source": "test",
  "started": "2026-12-31T07:00:10+00:00",
  "messages": [
    {
      "sender": "customer",
      "text": "My clients get every invoice twice since yesterday.",
      "sent": "2026-12-31T07:00:10+00:00"
    },
    {
      "sender": "agent",
      "text": "I've passed this to our team as ticket T-1011. A person will reply within 2 working days.",
      "sent": "2026-12-31T07:00:16+00:00"
    }
  ],
  "tickets": [
    {
      "id": "T-1011",
      "priority": "normal",
      "opened": "2026-12-31T07:00:14+00:00",
      "closed": null,
      "reason": "",
      "follows": ""
    }
  ],
  "issue": "Clients get every invoice twice since the day before.",
  "tried": "",
  "summary": "No article explains it, so a person looks into it.",
  "escalated": false,
  "unanswered": false,
  "solved": false,
  "ended": null,
  "result": null
}
```

## The same record, read by another program

A second Python program opens the file and asks for Tom's conversations:

```
[Record(id='V-01', customer='C-101', channel='email', source='test', started=datetime.datetime(2026, 12, 31, 7, 0, 10, tzinfo=datetime.timezone.utc), messages=[Message(sender='customer', text='My clients get every invoice twice since yesterday.', sent=datetime.datetime(2026, 12, 31, 7, 0, 10, tzinfo=datetime.timezone.utc)), Message(sender='agent', text="I've passed this to our team as ticket T-1011. A person will reply within 2 working days.", sent=datetime.datetime(2026, 12, 31, 7, 0, 16, tzinfo=datetime.timezone.utc))], tickets=[Ticket(id='T-1011', priority='normal', opened=datetime.datetime(2026, 12, 31, 7, 0, 14, tzinfo=datetime.timezone.utc), closed=None, reason='', follows='')], issue='Clients get every invoice twice since the day before.', tried='', summary='No article explains it, so a person looks into it.', escalated=False, unanswered=False, solved=False, ended=None, result=None)]
```

Is it exactly the record that was saved? **True**

The same program asks for Priya's conversations and gets an empty list:

```
[]
```

## The tables, as they stand in the file

```sql
CREATE TABLE customers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL
) STRICT

CREATE TABLE identities (  -- every name under which we know a customer
    channel TEXT NOT NULL CHECK (channel IN ('chat', 'email')),
    address TEXT NOT NULL,  -- the login in chat, or the email address, in small letters
    customer TEXT NOT NULL REFERENCES customers (id),
    PRIMARY KEY (channel, address)
) STRICT

CREATE TABLE conversations (
    number INTEGER PRIMARY KEY AUTOINCREMENT,
    customer TEXT NOT NULL,
    channel TEXT NOT NULL CHECK (channel IN ('chat', 'email')),
    source TEXT NOT NULL CHECK (source IN ('live', 'test', 'replay')),
    started TEXT NOT NULL,
    ended TEXT,
    result TEXT CHECK (result IN ('escalated', 'open', 'resolved')),
    escalated INTEGER NOT NULL DEFAULT 0,
    unanswered INTEGER NOT NULL DEFAULT 0,
    solved INTEGER NOT NULL DEFAULT 0,
    issue TEXT NOT NULL DEFAULT '',
    tried TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT ''
) STRICT

CREATE INDEX conversations_of_a_customer ON conversations (customer, started)

CREATE TABLE messages (
    conversation INTEGER NOT NULL REFERENCES conversations (number) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    sender TEXT NOT NULL CHECK (sender IN ('customer', 'agent')),
    text TEXT NOT NULL,
    sent TEXT NOT NULL,
    PRIMARY KEY (conversation, position)
) STRICT

CREATE TABLE tickets (  -- those that the agent opened
    id TEXT NOT NULL,
    conversation INTEGER NOT NULL REFERENCES conversations (number) ON DELETE CASCADE,
    priority TEXT NOT NULL,
    opened TEXT NOT NULL,
    closed TEXT,
    reason TEXT NOT NULL DEFAULT '',  -- why a person took over; empty if the agent stayed in charge
    follows TEXT NOT NULL DEFAULT '',  -- the ticket that was there before for the same matter
    PRIMARY KEY (conversation, id)
) STRICT
```

## The tests

```
> uv run pytest -vv --no-header tests/test_memory.py

============================= test session starts =============================
collecting ... collected 26 items

tests/test_memory.py::test_a_record_comes_back_exactly_as_it_was_saved PASSED [  3%]
tests/test_memory.py::test_a_new_conversation_is_there_at_once_and_empty PASSED [  7%]
tests/test_memory.py::test_a_conversation_can_be_saved_again_and_again PASSED [ 11%]
tests/test_memory.py::test_nobody_gets_the_conversation_of_somebody_else PASSED [ 15%]
tests/test_memory.py::test_two_conversations_can_have_tickets_with_the_same_number PASSED [ 19%]
tests/test_memory.py::test_the_number_of_a_deleted_conversation_is_never_used_again PASSED [ 23%]
tests/test_memory.py::test_the_newest_conversations_come_first PASSED    [ 26%]
tests/test_memory.py::test_a_customer_is_known_by_login_and_by_email_address PASSED [ 30%]
tests/test_memory.py::test_an_address_counts_only_as_long_as_it_is_on_the_account PASSED [ 34%]
tests/test_memory.py::test_opening_the_memory_again_keeps_everything PASSED [ 38%]
tests/test_memory.py::test_a_save_that_fails_changes_nothing PASSED      [ 42%]
tests/test_memory.py::test_the_tables_refuse_words_that_we_do_not_know PASSED [ 46%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened0-resolved] PASSED [ 50%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened1-resolved] PASSED [ 53%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened2-open] PASSED [ 57%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened3-open] PASSED [ 61%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened4-open] PASSED [ 65%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened5-escalated] PASSED [ 69%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened6-escalated] PASSED [ 73%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened7-escalated] PASSED [ 76%]
tests/test_memory.py::test_a_new_conversation_ends_the_one_before_but_nobody_elses PASSED [ 80%]
tests/test_memory.py::test_a_conversation_ends_after_a_day_of_silence PASSED [ 84%]
tests/test_memory.py::test_times_from_another_time_zone_are_understood PASSED [ 88%]
tests/test_memory.py::test_a_note_that_comes_late_still_counts PASSED    [ 92%]
tests/test_memory.py::test_nobody_can_end_the_conversation_of_somebody_else PASSED [ 96%]
tests/test_memory.py::test_the_page_about_the_memory_names_every_table PASSED [100%]

============================= 26 passed in 4.37s ==============================
```
