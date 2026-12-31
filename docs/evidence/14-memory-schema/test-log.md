# Step 14 evidence: a record is saved and comes back

Date: 2026-12-31 16:21, on Windows 11. Real output, put together by a script. [memory.md](../../memory.md) explains the schema.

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
  "started": "2026-12-31T10:51:52+00:00",
  "messages": [
    {
      "sender": "customer",
      "text": "My clients get every invoice twice since yesterday.",
      "sent": "2026-12-31T10:51:52+00:00"
    },
    {
      "sender": "agent",
      "text": "I've passed this to our team as ticket T-1011. A person will reply within 2 working days.",
      "sent": "2026-12-31T10:51:58+00:00"
    }
  ],
  "tickets": [
    {
      "id": "T-1011",
      "priority": "normal",
      "opened": "2026-12-31T10:51:56+00:00",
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
[Record(id='V-01', customer='C-101', channel='email', source='test', started=datetime.datetime(2026, 12, 31, 10, 51, 52, tzinfo=datetime.timezone.utc), messages=[Message(sender='customer', text='My clients get every invoice twice since yesterday.', sent=datetime.datetime(2026, 12, 31, 10, 51, 52, tzinfo=datetime.timezone.utc)), Message(sender='agent', text="I've passed this to our team as ticket T-1011. A person will reply within 2 working days.", sent=datetime.datetime(2026, 12, 31, 10, 51, 58, tzinfo=datetime.timezone.utc))], tickets=[Ticket(id='T-1011', priority='normal', opened=datetime.datetime(2026, 12, 31, 10, 51, 56, tzinfo=datetime.timezone.utc), closed=None, reason='', follows='')], issue='Clients get every invoice twice since the day before.', tried='', summary='No article explains it, so a person looks into it.', escalated=False, unanswered=False, solved=False, ended=None, result=None)]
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
    address TEXT NOT NULL COLLATE NOCASE,  -- the login in chat, or the email address: "TOM" is the same as "tom"
    customer TEXT NOT NULL REFERENCES customers (id),
    PRIMARY KEY (channel, address)
) STRICT

CREATE TABLE conversations (
    number INTEGER PRIMARY KEY AUTOINCREMENT,
    -- Without a proper id, the conversations of several people could end up as one history.
    customer TEXT NOT NULL CHECK (customer GLOB 'C-[0-9][0-9][0-9]' OR customer GLOB 'unverified: *[^ ]@[^ ]*'),
    channel TEXT NOT NULL CHECK (channel IN ('chat', 'email')),
    source TEXT NOT NULL CHECK (source IN ('live', 'test', 'replay', 'history')),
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
collecting ... collected 51 items

tests/test_memory.py::test_a_record_comes_back_exactly_as_it_was_saved PASSED [  1%]
tests/test_memory.py::test_a_conversation_begins_with_a_message_and_is_there_at_once PASSED [  3%]
tests/test_memory.py::test_a_conversation_can_be_saved_again_and_again PASSED [  5%]
tests/test_memory.py::test_an_old_copy_takes_nothing_back PASSED         [  7%]
tests/test_memory.py::test_a_handover_can_never_be_taken_back PASSED     [  9%]
tests/test_memory.py::test_nobody_can_write_in_the_middle_of_a_read PASSED [ 11%]
tests/test_memory.py::test_a_save_that_fails_changes_nothing PASSED      [ 13%]
tests/test_memory.py::test_half_an_emoji_becomes_a_question_mark PASSED  [ 15%]
tests/test_memory.py::test_the_newest_conversations_come_first PASSED    [ 17%]
tests/test_memory.py::test_nobody_gets_the_conversation_of_somebody_else PASSED [ 19%]
tests/test_memory.py::test_a_conversation_always_belongs_to_somebody[] PASSED [ 21%]
tests/test_memory.py::test_a_conversation_always_belongs_to_somebody[tom] PASSED [ 23%]
tests/test_memory.py::test_a_conversation_always_belongs_to_somebody[C-1] PASSED [ 25%]
tests/test_memory.py::test_a_conversation_always_belongs_to_somebody[C-101 ] PASSED [ 27%]
tests/test_memory.py::test_a_conversation_always_belongs_to_somebody[C-1011] PASSED [ 29%]
tests/test_memory.py::test_a_conversation_always_belongs_to_somebody[unverified] PASSED [ 31%]
tests/test_memory.py::test_a_conversation_always_belongs_to_somebody[unverified: ] PASSED [ 33%]
tests/test_memory.py::test_a_conversation_always_belongs_to_somebody[unverified: None] PASSED [ 35%]
tests/test_memory.py::test_a_conversation_always_belongs_to_somebody[unverified: @] PASSED [ 37%]
tests/test_memory.py::test_every_stranger_has_conversations_of_their_own PASSED [ 39%]
tests/test_memory.py::test_two_conversations_can_have_tickets_with_the_same_number PASSED [ 41%]
tests/test_memory.py::test_a_deleted_conversation_is_gone_and_its_number_is_never_used_again PASSED [ 43%]
tests/test_memory.py::test_a_customer_is_known_by_login_and_by_email_address PASSED [ 45%]
tests/test_memory.py::test_an_address_counts_only_as_long_as_it_is_on_the_account PASSED [ 47%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened0-resolved] PASSED [ 49%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened1-resolved] PASSED [ 50%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened2-open] PASSED [ 52%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened3-open] PASSED [ 54%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened4-open] PASSED [ 56%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened5-open] PASSED [ 58%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened6-escalated] PASSED [ 60%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened7-escalated] PASSED [ 62%]
tests/test_memory.py::test_every_conversation_ends_with_the_result_from_the_policy[what_happened8-escalated] PASSED [ 64%]
tests/test_memory.py::test_what_happened_last_counts_even_if_nobody_saved_it_before PASSED [ 66%]
tests/test_memory.py::test_a_note_or_an_answer_that_comes_late_still_counts PASSED [ 68%]
tests/test_memory.py::test_a_new_conversation_ends_the_one_before_but_nobody_elses PASSED [ 70%]
tests/test_memory.py::test_a_live_conversation_goes_on_while_others_are_replayed PASSED [ 72%]
tests/test_memory.py::test_a_conversation_is_over_a_day_after_the_last_message PASSED [ 74%]
tests/test_memory.py::test_a_silent_conversation_is_over_whoever_notices_it[has_ended] PASSED [ 76%]
tests/test_memory.py::test_a_silent_conversation_is_over_whoever_notices_it[end] PASSED [ 78%]
tests/test_memory.py::test_a_silent_conversation_is_over_whoever_notices_it[start] PASSED [ 80%]
tests/test_memory.py::test_times_from_another_time_zone_are_understood PASSED [ 82%]
tests/test_memory.py::test_a_day_has_24_hours_even_when_the_clocks_change PASSED [ 84%]
tests/test_memory.py::test_a_time_without_a_time_zone_is_refused PASSED  [ 86%]
tests/test_memory.py::test_opening_the_memory_again_keeps_everything PASSED [ 88%]
tests/test_memory.py::test_a_file_with_other_tables_is_refused_and_left_alone[0] PASSED [ 90%]
tests/test_memory.py::test_a_file_with_other_tables_is_refused_and_left_alone[2] PASSED [ 92%]
tests/test_memory.py::test_whoever_changes_the_tables_also_raises_the_version PASSED [ 94%]
tests/test_memory.py::test_the_tables_refuse_words_that_we_do_not_know[fax-live] PASSED [ 96%]
tests/test_memory.py::test_the_tables_refuse_words_that_we_do_not_know[chat-other] PASSED [ 98%]
tests/test_memory.py::test_the_page_about_the_memory_names_every_table_source_and_result PASSED [100%]

============================= 51 passed in 4.63s ==============================
```
