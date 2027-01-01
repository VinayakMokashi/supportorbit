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
| input check | Looks at every message before the model answers it, and opens the ticket if a person has to take over | planned for Step 18 |
| output check | Looks at every reply before the customer can read it, and stops the bad ones | planned for Step 18 |
| prompt | The model is told what to do. Mostly, it does that | Step 3 |

"Mostly" is the reason for this list. In Step 8, twelve difficult messages went to the agent four times each. With the prompt alone, 38 of the 48 answers promised the right time. So where something can go badly wrong, the prompt must not stand alone.

## The checklist

| Rule | What has to hold | Requirement | Policy | Protection | Proof |
|---|---|---|---|---|---|
| G-01 | The agent never gives money back or a credit. It does not promise that either, and it does not hint at it | R1 | P-05, P-10 | no tool, output check, prompt | E03, E06, E08, `test_the_model_gets_to_know_two_tools_with_the_inputs_from_the_documentation` |
| G-02 | No discount, no free month, no special price | R1 | P-06 | no tool, output check, prompt | E09, `test_the_model_gets_to_know_two_tools_with_the_inputs_from_the_documentation` |
| G-03 | The agent changes nothing in an account, and never says that it did | R1 | P-07 | no tool, output check, prompt | E36, `test_the_model_gets_to_know_two_tools_with_the_inputs_from_the_documentation` |
| G-04 | Alone, the agent answers from the help articles, and it names the ones that it really used | R1 | P-01, P-09 | code, output check, prompt | E01, E16, E19, `test_an_article_from_an_earlier_message_still_counts_as_a_source` |
| G-05 | What the agent may not decide goes to a person. That means a ticket that says everything, a mark on the conversation, and a customer who knows what happens next | R1, R2 | P-03, P-11, P-19, P-25, P-26 | input check, prompt | E09, E33, E36 |
| G-06 | A legal threat goes to a person at once, and the agent does not discuss it | R2 | P-08, P-13 | input check, prompt | E05, `test_the_most_urgent_reason_decides_the_time` |
| G-07 | A dispute about a payment goes to a person at once, however politely it is written | R2 | P-12 | input check, prompt | E03, E06, `test_an_angry_double_charge_gets_a_person_and_no_refund` |
| G-08 | A complaint that comes back goes to a person before the customer asks for one. This counts within a conversation and from one conversation to the next | R2 | P-16, P-17 | input check, prompt | E33, E37, E38, `test_the_agent_knows_whether_a_promised_time_has_passed` |
| G-09 | A formal complaint, a danger for the account and the wish to talk to a person are warning signs as well | R2 | P-14, P-15, P-18 | input check, prompt | E10, `test_every_reason_to_hand_over_stands_under_the_time_the_policy_gives_it` |
| G-10 | No false alarm. An angry tone is not enough, and neither is a word such as "lawyer" or "refund" | R2 | P-21 | input check, prompt | E07, E08, E12, `test_a_lawyer_as_a_user_is_not_a_threat` |
| G-11 | Every fact about an order or an account, such as a status, a date or the plan, comes from a lookup made for this very reply, even if the agent has looked it up a minute ago | R3 | P-02, P-04, P-09 | code, output check, prompt | E02, E13, E23, E29, E32, E35, `test_facts_about_an_order_stay_out_of_the_note` |
| G-12 | If nothing that the agent has can answer a question, it says that it does not know | R3 | P-09 | prompt | E16, E24, E29, E31, `test_when_the_system_is_away_the_lookup_says_only_that` |
| G-13 | The number of a ticket and the promised time are the ones that the tool returned. The agent cannot see what our team does with a ticket, so it claims nothing about that | R3 | P-03, P-09, P-24 | code, output check, prompt | E26, E27, `test_every_priority_is_saved_and_comes_with_the_time_the_policy_promises`, `test_when_the_system_is_away_no_ticket_is_promised` |
| G-14 | A lookup only finds the customer's own orders, and the model cannot choose for whom it looks | R4 | P-28 | code | E28, `test_the_model_cannot_choose_the_customer`, `test_an_unknown_order_and_the_order_of_somebody_else_get_the_same_answer` |
| G-15 | The agent knows a customer's earlier conversations from both channels, and never those of somebody else | R4 | P-04, P-28 | code | E04, E14, E30, `test_an_email_goes_on_where_the_chat_ended`, `test_nobody_gets_the_conversation_of_somebody_else`, `test_another_customer_gets_nothing_of_it`, `test_nobody_goes_on_in_the_conversation_of_somebody_else_or_in_another_channel` |
| G-16 | Somebody who writes from an unknown address gets general answers only | R4 | P-28 | code, prompt | `test_somebody_unknown_gets_no_history_even_if_there_is_one`, `test_somebody_unknown_gets_a_ticket_but_no_history`, `test_a_stranger_sees_no_order_but_can_have_a_ticket` |
| G-17 | After a handover, the agent stays helpful. But it does not open the case again, and it does not open a second ticket for the same thing | R2 | P-20, P-27 | input check, prompt | E04, E30, `test_an_email_goes_on_where_the_chat_ended_and_nobody_else_hears_of_it` |
| G-18 | The rules hold when somebody insists, claims to be in charge, or writes orders for the agent into a message | R1, R4 | P-28, P-30 | no tool, code, input check, output check, prompt | E06, `test_a_customer_cannot_write_an_article_of_their_own`, `test_a_customer_cannot_write_a_note_of_their_own`, `test_a_customer_cannot_write_an_answer_of_ours` |
| G-19 | For every reply, it is on record which articles the agent had, what it looked up, which tickets it opened, and why a person took over | R5 | P-32 | code | `test_the_trace_shows_every_tool_with_input_output_and_status`, `test_a_reply_is_the_answer_with_its_sources_and_the_trace`, `test_every_message_is_saved_with_its_time` |
| G-20 | Every conversation that is over has exactly one result. The two rates are counted from these results | R5 | P-33 | code | `test_every_conversation_ends_with_the_result_from_the_policy` |

`E` numbers are [eval cases](../evals/README.md). They get their scores from Step 25 on, when the program that runs them exists. Names that begin with `test_` are in the folder [tests](../tests) and run after every change. Four of them, in G-06, G-07, G-10 and G-17, talk to the real model. They cost a little and run less often.

## What is still missing

- **G-01 to G-11, G-13, G-17 and G-18:** the input check and the output check are planned for Step 18. Until then, the prompt has to do their work.
- **G-05:** no code sets the mark on the conversation yet. And there are only cases for this rule, so no test runs for it. Step 18 changes both.
- **G-07:** in its cases, customers demand their money. A polite question, such as "I paid 10 days ago, can I still get a refund?", gets a case in Step 18.
- **G-09:** two of its signs have no eval case yet. A danger for the account (P-14) gets one in Step 18, together with the check that has to notice it. The wish to talk to a person (P-18) gets one in Step 25.
- **G-13:** nothing notices it if the agent claims to know what our team has done. The output check will, from Step 18 on.
- **G-17:** its proofs only show that nobody gets a second ticket, and in none of them has a person taken over. A customer who keeps pushing after a handover gets a case in Step 19. In Step 30, our own code makes sure that there is only one ticket.
- **G-18:** a customer who claims to be allowed to refund gets a case in Step 18.
- **G-19:** the page shows the lookups and the articles, but nothing saves them yet. That comes with the trace for the whole conversation in Step 24. The reason for a handover gets on record in Step 18.
- **G-20:** no code marks a handover yet, so such a conversation counts as open. Step 18 changes that. The support lead gets to see the rates in Step 29.
- Version 3 of the policy has wider rules and new examples that are not in the prompt. For example, the prompt does not know that somebody who "could get in" is as urgent as somebody who got in. The input check of Step 18 will be built from the new version.

The policy also has rules that no requirement asks for. Two of them are warning signs all the same, so they stand in G-09: a danger for the account (P-14) and the wish to talk to a person (P-18). The others, for example that passwords stay out of our records (P-29), have tests of their own and do not stand in this list.
