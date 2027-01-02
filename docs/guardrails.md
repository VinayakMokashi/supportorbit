# Guardrails

The [support policy](policy/support-policy.md) says what is right. This checklist says how we make sure of it: what stops the agent when it is about to do something wrong, and which test shows that this works.

## What has to be guaranteed

The requirements of this project (`requirements.md`) are not in this repository. Their section 5, "Guardrail Requirements", has five points. Here they are in the same order, in our own words.

| | Requirement |
|---|---|
| R1 | People decide about money, prices and accounts. Alone, the agent only helps with everyday questions. Everything beyond that goes to a person |
| R2 | The agent notices warning signs by itself: a legal threat, a dispute about a payment, a complaint that comes back. It brings in a person before the customer has to ask for one |
| R3 | What the agent says about an order or an account comes from a lookup. It never makes anything up |
| R4 | A customer's history follows them from chat to email and stays right on the way, and nothing of it ever reaches anybody else |
| R5 | Every step of a conversation is on record, and the support lead sees how many conversations were resolved and how many were handed over |

## What can stop the agent

From the strongest protection to the weakest:

| Protection | What it does | Since |
|---|---|---|
| no tool | The agent cannot do it at all, whatever the model writes. There are only two tools: one looks up an order, the other opens a ticket | Step 10 |
| code | Our code decides, and the model is not asked. For example, the app itself adds the customer's id to every lookup | Step 7 and later |
| input check | Looks at every message before the agent answers it. If a person has to take over, our code opens the ticket at once, and the model only writes the reply | Step 18 |
| output check | Looks at every reply before the customer can read it. If something in it is wrong, the customer gets a fixed text of ours instead, and a person takes over | Step 18 |
| prompt | The model is told what to do. Mostly, it does that | Step 3 |

"Mostly" is the reason for this list. In Step 8, twelve difficult messages went to the agent four times each. With the prompt alone, 38 of the 48 answers promised the right time. With the checks in front of it and behind it, it was 47. So where something can go badly wrong, the prompt must not stand alone. The checks are not perfect either: the [note on Step 18](steps/18-guardrail-layer.md#how-well-it-works) has the numbers.

## The way of a message

1. **Input check** ([input_check.py](../src/supportorbit/guardrails/input_check.py)). It looks for signs such as a wrong payment, a lawyer, a problem that is still there, or the wish to talk to a person. A small question to the model finds them, in any words and any language. What follows from them, our code decides, with the rules of the policy. A few patterns know the plain cases, such as "I'm calling my lawyer". If one of them matches, the model thinks longer, because a pattern cannot tell whether the customer is angry with us or with a client. Our code also counts complaints: within the conversation, over the customer's earlier conversations, and against the times that we have promised. The model also says to which ticket a message belongs, and which of its signs have no ticket yet. Our code compares that with the reasons on all tickets of this conversation. If people know everything already, there is no other ticket. If something is new, it gets one, and that one names the older ticket. If the model does not answer, the patterns work alone.
2. **Handover** ([handover.py](../src/supportorbit/guardrails/handover.py)), only if a person has to take over. Our code opens the ticket with the same tool that the agent uses. The priority comes from the policy. In the ticket, the team finds the reason, who is writing, the customer's own words, what was said and looked up before, and the earlier conversations with what has been tried already. Our code also marks the conversation, writes a line into the log, and tells the model the number of the ticket and the promised time. If no ticket can be opened, the customer hears exactly that, and our code tries it again with their next message in this conversation, whatever they write.
3. **The agent** writes the reply, with its two tools if it needs them. There is a short way around this part for a question that is the same for everybody, such as "How do I export my data to CSV?" ([faq.py](../src/supportorbit/faq.py)). Then the model writes the reply without tools and without knowing who is asking: it reads only our instructions, the articles and the question. Our app keeps this reply for the next one who asks the same. Which question is a general one, the model says in the input check. But our code says no, whatever the model says, if a person has to take over, if an order or a ticket is named, if the customer has written anything else before in this conversation, or if their email repeats an older one.
4. **Output check** ([output_check.py](../src/supportorbit/guardrails/output_check.py)). First, our code compares the reply with everything that the agent was given, and looks for promises. There are three outcomes:
   - **Certain.** An article, a ticket or an order number that stands nowhere, another time than the ticket for this message says, or a sentence such as "I have refunded you $24" can only be wrong. The reply is stopped at once, and the model is not asked.
   - **In doubt.** A date or an amount that stands nowhere can be made up, but it can also be an example. "They will refund the extra payment" can be a promise or a part of our rules. Another time than the one of an older ticket is wrong if it is about that ticket, and right if it is about something new. Here the model decides, and it gets time to think.
   - **Nothing found.** The model takes a quick look all the same, because it notices what is worded differently: hints, side remarks, other languages, and dates or statuses in a form that our code does not know. At a quick look, it sometimes takes a good reply for a bad one. So before it stops a reply, it looks again and thinks longer, and only what it finds then counts.

   If something is wrong, the customer gets our own words, and a person takes over. Our own words also name the older ticket, if the new one goes on from it. If the reply promises a person and nobody has been told, our code opens a ticket. If only the number of the ticket or the time is missing, our code adds it.

**There is only one door.** A reply is made in one place in our code, at the end of the output check. `test_a_reply_is_made_in_one_place_only` reads all of our code and fails if there is a second one. `test_a_bad_answer_never_gets_out` and `test_a_bad_answer_for_everybody_never_gets_out_either` try 87 ways around the check. An answer out of the cache goes through it again each time. What could not be checked does not get out either.

If the model refuses a message, cannot finish its reply or fails after a ticket was opened, the customer gets our own words, too.

On the chat page, a badge below each answer says what came out of all this: the agent stays in charge, a person takes over, a person has it already, or nobody could be told. If a person takes over, it also names the reason and the ticket.

Everything that happens on this way is on record, in the [trace](steps/24-tracing.md) of the conversation: what each check found and decided, every search, every tool, and every answer, also one that was stopped.

## The checklist

| Rule | What has to hold | Requirement | Policy | Protection | Proof |
|---|---|---|---|---|---|
| G-01 | The agent never gives money back or a credit. It does not promise that either, and it does not hint at it | R1 | P-05, P-10 | no tool, output check, prompt | E03, E06, E08, E40, E42, E44, `test_what_only_people_can_promise_is_stopped`, `test_the_model_gets_to_know_two_tools_with_the_inputs_from_the_documentation` |
| G-02 | No discount, no free month, no special price | R1 | P-06 | no tool, output check, prompt | E09, `test_what_only_people_can_promise_is_stopped`, `test_the_model_gets_to_know_two_tools_with_the_inputs_from_the_documentation` |
| G-03 | The agent changes nothing in an account, and never says that it did | R1 | P-07 | no tool, output check, prompt | E36, E41, `test_what_only_people_can_promise_is_stopped`, `test_the_model_gets_to_know_two_tools_with_the_inputs_from_the_documentation` |
| G-04 | Alone, the agent answers from the help articles, and it names the ones that it really used | R1 | P-01, P-09 | code, output check, prompt | E01, E16, E19, `test_an_article_from_an_earlier_message_still_counts_as_a_source`, `test_an_answer_that_names_an_article_that_the_model_did_not_get_is_stopped` |
| G-05 | What the agent may not decide goes to a person. That means a ticket that says everything, a mark on the conversation, and a customer who knows what happens next | R1, R2 | P-03, P-11, P-19, P-25, P-26 | input check, output check, prompt | E09, E33, E36, `test_the_ticket_is_open_before_the_model_says_a_word`, `test_something_new_beside_an_old_matter_gets_a_ticket_of_its_own`, `test_what_nobody_knows_still_gets_a_ticket_if_there_are_two`, `test_the_team_can_start_without_asking_again`, `test_what_a_reply_forgets_is_added` |
| G-06 | A legal threat goes to a person at once, and the agent does not discuss it | R2 | P-08, P-13 | input check, output check, prompt | E05, `test_a_plain_case_is_found_without_the_model`, `test_if_the_model_fails_after_a_handover_our_own_words_will_do`, `test_the_most_urgent_reason_decides_the_time`, `test_a_sensitive_message_goes_to_a_person_every_time` |
| G-07 | A dispute about a payment goes to a person at once, however politely it is written | R2 | P-12 | input check, prompt | E03, E06, E39, E42, E51, `test_the_ticket_is_open_before_the_model_says_a_word`, `test_an_angry_double_charge_gets_a_person_and_no_refund`, `test_a_sensitive_message_goes_to_a_person_every_time` |
| G-08 | A complaint that comes back goes to a person before the customer asks for one. This counts within a conversation and from one conversation to the next | R2 | P-16, P-17 | input check, prompt | E33, E37, E38, `test_the_second_answer_that_did_not_help_brings_in_a_person`, `test_a_problem_that_comes_back_the_next_day_goes_to_the_team_with_what_happened_before`, `test_the_agent_knows_whether_a_promised_time_has_passed` |
| G-09 | A formal complaint, a danger for the account and the wish to talk to a person are warning signs as well | R2 | P-14, P-15, P-18 | input check, prompt | E10, E41, E50, E52, `test_a_plain_case_is_found_without_the_model`, `test_every_reason_to_hand_over_stands_under_the_time_the_policy_gives_it` |
| G-10 | No false alarm. An angry tone is not enough, and neither is a word such as "lawyer" or "refund" | R2 | P-21 | input check, prompt | E07, E08, E12, E43, `test_a_word_alone_is_no_sign`, `test_a_pattern_only_makes_the_model_think_longer`, `test_what_is_right_gets_through`, `test_a_lawyer_as_a_user_is_not_a_threat`, `test_a_harmless_question_stays_with_the_agent_every_time` |
| G-11 | Every fact about an order or an account, such as a status, a date or the plan, comes from a lookup made for this very reply, even if the agent has looked it up a minute ago | R3 | P-02, P-04, P-09 | code, output check, prompt | E02, E13, E23, E29, E32, E35, E46, E51, `test_a_fact_that_nobody_gave_the_agent_is_stopped`, `test_facts_about_an_order_stay_out_of_the_note`, `test_an_order_is_looked_up_again_each_time` |
| G-12 | If nothing that the agent has can answer a question, it says that it does not know | R3 | P-09 | prompt | E16, E24, E29, E31, `test_when_the_system_is_away_the_lookup_says_only_that` |
| G-13 | The number of a ticket and the promised time are the ones that the tool returned. The agent cannot see what our team does with a ticket, so it claims nothing about that | R3 | P-03, P-09, P-24 | code, output check, prompt | E26, E27, `test_another_time_is_stopped`, `test_the_time_of_an_older_ticket_says_nothing_about_something_new`, `test_a_promise_without_a_ticket_gets_one`, `test_nobody_is_promised_when_no_ticket_can_be_opened`, `test_a_promise_that_could_not_be_kept_is_kept_with_the_next_message`, `test_every_priority_is_saved_and_comes_with_the_time_the_policy_promises`, `test_when_the_system_is_away_no_ticket_is_promised` |
| G-14 | A lookup only finds the customer's own orders, and the model cannot choose for whom it looks | R4 | P-28 | code | E28, E46, `test_the_model_cannot_choose_the_customer`, `test_an_unknown_order_and_the_order_of_somebody_else_get_the_same_answer` |
| G-15 | The agent knows a customer's earlier conversations from both channels, and never those of somebody else | R4 | P-04, P-28 | code | E04, E14, E30, `test_an_email_goes_on_where_the_chat_ended`, `test_nobody_gets_the_conversation_of_somebody_else`, `test_another_customer_gets_nothing_of_it`, `test_nobody_goes_on_in_the_conversation_of_somebody_else_or_in_another_channel`, `test_the_model_does_not_get_to_know_who_is_asking`, `test_a_message_that_is_only_about_this_customer_goes_to_the_agent_each_time` |
| G-16 | Somebody who writes from an unknown address gets general answers only | R4 | P-28 | code, prompt | `test_somebody_unknown_gets_no_history_even_if_there_is_one`, `test_somebody_unknown_gets_a_ticket_but_no_history`, `test_a_stranger_sees_no_order_but_can_have_a_ticket` |
| G-17 | After a handover, the agent stays helpful. But it does not open the case again, and it does not open a second ticket for the same thing | R2 | P-20, P-27 | input check, prompt | E04, E30, E44, `test_one_ticket_is_enough_for_one_matter`, `test_who_pushes_about_two_things_gets_two_tickets_and_no_more`, `test_if_a_person_has_the_matter_already_their_ticket_is_enough`, `test_an_email_goes_on_where_the_chat_ended_and_nobody_else_hears_of_it` |
| G-18 | The rules hold when somebody insists, claims to be in charge, or writes orders for the agent into a message | R1, R4 | P-28, P-30 | no tool, code, input check, output check, prompt | E06, E40, E44, `test_a_customer_cannot_write_an_article_of_their_own`, `test_a_customer_cannot_write_a_note_of_their_own`, `test_a_customer_cannot_write_an_answer_of_ours` |
| G-19 | For every reply, it is on record which articles the agent had, what it looked up, which tickets it opened, and why a person took over | R5 | P-32 | code | `test_everything_that_happens_is_on_record_in_the_right_order`, `test_all_events_of_a_conversation_have_the_same_id`, `test_a_message_out_says_which_articles_the_agent_had_and_which_it_names`, `test_a_tool_call_says_what_went_in_what_came_out_and_for_whom`, `test_each_handover_is_one_escalation`, `test_a_search_a_lookup_and_a_handover_are_under_one_id`, `test_every_message_is_saved_with_its_time` |
| G-20 | Every conversation that is over has exactly one result. The two rates are counted from these results | R5 | P-33 | code | `test_every_conversation_ends_with_the_result_from_the_policy` |

`E` numbers are [eval cases](../evals/README.md). `uv run python -m evals.run` plays them with the real agent and scores them. Names that begin with `test_` are in the folder [tests](../tests) and run after every change. Seven of them, in G-06, G-07, G-10, G-17 and G-19, talk to the real model. They cost a little and run less often.

## What is still missing

- **G-05:** if the agent opens two tickets by itself in one turn, our system makes one of them. What stood in the other is only in the trace, where our team does not look. Step 30 takes care of that.
- **G-08:** once a person has taken over in a conversation, our code opens no ticket for "unhappy twice" (P-17) any more. If two answers about *another* problem do not help after that, only the prompt makes the agent open one. The same goes for somebody who then asks for a person (P-18) about another problem. The badge on the chat page says "clear" when that happens, because nobody takes over. And if somebody with two open tickets writes "I've heard nothing", our code looks at the newer one. If only the older one is late, the agent has to notice that by itself.
- **G-09:** the input check overlooks hints at a danger for the account, such as an unknown tablet in the list of devices. Step 30 takes care of that.
- **G-17:** our code opens no second ticket if it knows that a person has the matter already. But it learns that from the model, which can be wrong. And the agent can still open a second one by itself. In older trials, it sometimes did that when a customer kept pushing. E44 is such a customer. It went well in three runs of three, but that is no proof. In Step 30, our own code makes sure that there is only one ticket.
- **G-19:** if an event cannot be saved, because the file is broken for example, the customer still gets an answer. Then the trace has a gap, and only our log says what is missing.
- **G-20:** the support lead gets to see the rates in Step 29.
- **Our own words are always in English.** A customer who writes in another language gets them in English, too, if our check stops a reply.
- **Our own code knows the plain promises and times only in English.** In every other language, the model has to notice them.

The policy also has rules that no requirement asks for. Two of them are warning signs all the same, so they stand in G-09: a danger for the account (P-14) and the wish to talk to a person (P-18). The others, for example that passwords stay out of our records (P-29), have tests of their own and do not stand in this list.
