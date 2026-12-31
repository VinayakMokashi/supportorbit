# Step 12 evidence: a ticket and its number

Date: 2026-12-31 12:03, on Windows 11. Real output, put together by a script. `C-101` is Tom and `C-102` is Priya.

## A ticket is opened, and its number comes back

```
> create_ticket('Sends the same invoice twice to every client since yesterday. No article explains it.', 'normal', customer_id='C-102')
{
  "ticket_id": "T-1011",
  "priority": "normal",
  "reply_within": "2 working days"
}
```

This is what the database holds afterwards:

```
{
  "number": 1011,
  "customer": "C-102",
  "priority": "normal",
  "status": "open",
  "opened": "2026-12-31",
  "closed": null,
  "summary": "Sends the same invoice twice to every client since yesterday. No article explains it.",
  "outcome": null,
  "conversation": null
}
```

## The next one gets the next number

```
> create_ticket('Wants to talk to a person.', 'normal', customer_id='C-101')
{
  "ticket_id": "T-1012",
  "priority": "normal",
  "reply_within": "2 working days"
}
```

## An unknown priority opens nothing

```
> create_ticket('Sends the same invoice twice to every client since yesterday. No article explains it.', 'asap', customer_id='C-102')
{
  "error": "unknown_priority",
  "message": "The priority has to be low, normal, high or urgent."
}
```

## An empty summary opens nothing

```
> create_ticket(' ', 'low', customer_id='C-102')
{
  "error": "invalid_summary",
  "message": "The summary is empty or longer than 2,000 characters."
}
```

## The tests

```
> uv run pytest -vv --no-header tests/test_tools.py tests/test_tools_doc.py

============================= test session starts =============================
collecting ... collected 124 items

tests/test_tools.py::test_the_example_in_the_documentation_is_real PASSED [  0%]
tests/test_tools.py::test_every_order_is_found_by_its_own_customer_with_its_status_and_date PASSED [  1%]
tests/test_tools.py::test_an_order_number_may_be_written_in_different_ways[48213] PASSED [  2%]
tests/test_tools.py::test_an_order_number_may_be_written_in_different_ways[#48213] PASSED [  3%]
tests/test_tools.py::test_an_order_number_may_be_written_in_different_ways[ # 48 213\n] PASSED [  4%]
tests/test_tools.py::test_an_order_number_may_be_written_in_different_ways[48\xa0213] PASSED [  4%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[] PASSED [  5%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[#] PASSED [  6%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[4821] PASSED [  7%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[482130] PASSED [  8%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[4821a] PASSED [  8%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[48213#] PASSED [  9%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[my last order] PASSED [ 10%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[T-1010] PASSED [ 11%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[\u0664\u0668\u0662\u0661\u0663] PASSED [ 12%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[' OR 1=1 --] PASSED [ 12%]
tests/test_tools.py::test_an_unknown_order_and_the_order_of_somebody_else_get_the_same_answer PASSED [ 13%]
tests/test_tools.py::test_a_stranger_gets_the_same_answer_for_every_number[48213] PASSED [ 14%]
tests/test_tools.py::test_a_stranger_gets_the_same_answer_for_every_number[48999] PASSED [ 15%]
tests/test_tools.py::test_a_stranger_gets_the_same_answer_for_every_number[my last order] PASSED [ 16%]
tests/test_tools.py::test_an_odd_address_is_still_a_stranger PASSED      [ 16%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[None] PASSED [ 17%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[] PASSED [ 18%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[tom] PASSED [ 19%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[C-1] PASSED [ 20%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[C-101 ] PASSED [ 20%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[C-101' OR '1'='1] PASSED [ 21%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[unverified: ] PASSED [ 22%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[101] PASSED [ 23%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[nobody8] PASSED [ 24%]
tests/test_tools.py::test_a_number_that_is_not_text_is_a_wrong_call[48213] PASSED [ 25%]
tests/test_tools.py::test_a_number_that_is_not_text_is_a_wrong_call[None] PASSED [ 25%]
tests/test_tools.py::test_a_number_that_is_not_text_is_a_wrong_call[wrong2] PASSED [ 26%]
tests/test_tools.py::test_the_page_lists_every_way_in_which_a_lookup_can_fail PASSED [ 27%]
tests/test_tools.py::test_when_the_system_is_away_the_lookup_says_only_that PASSED [ 28%]
tests/test_tools.py::test_a_folder_that_we_may_not_open_counts_as_away PASSED [ 29%]
tests/test_tools.py::test_no_lookup_finds_the_system_half_done PASSED    [ 29%]
tests/test_tools.py::test_five_days_later_the_dates_have_moved_too PASSED [ 30%]
tests/test_tools.py::test_an_order_that_left_the_data_leaves_the_system_as_well PASSED [ 31%]
tests/test_tools.py::test_the_company_works_in_utc PASSED                [ 32%]
tests/test_tools.py::test_the_ticket_example_in_the_documentation_is_real PASSED [ 33%]
tests/test_tools.py::test_a_new_ticket_is_saved_with_everything_a_person_needs PASSED [ 33%]
tests/test_tools.py::test_a_stranger_gets_a_ticket_that_keeps_the_address[ann@example.com] PASSED [ 34%]
tests/test_tools.py::test_a_stranger_gets_a_ticket_that_keeps_the_address[x'); DROP TABLE tickets; --@example.com] PASSED [ 35%]
tests/test_tools.py::test_the_old_tickets_are_there_too PASSED           [ 36%]
tests/test_tools.py::test_a_restart_keeps_the_tickets_of_the_agent_and_never_gives_a_number_twice PASSED [ 37%]
tests/test_tools.py::test_every_priority_is_saved_and_comes_with_the_time_the_policy_promises[low] PASSED [ 37%]
tests/test_tools.py::test_every_priority_is_saved_and_comes_with_the_time_the_policy_promises[normal] PASSED [ 38%]
tests/test_tools.py::test_every_priority_is_saved_and_comes_with_the_time_the_policy_promises[high] PASSED [ 39%]
tests/test_tools.py::test_every_priority_is_saved_and_comes_with_the_time_the_policy_promises[urgent] PASSED [ 40%]
tests/test_tools.py::test_a_number_is_never_given_twice PASSED           [ 41%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[-low-C-101-invalid_summary] PASSED [ 41%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[ \n-low-C-101-invalid_summary] PASSED [ 42%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[\u200b-low-C-101-invalid_summary] PASSED [ 43%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[...-low-C-101-invalid_summary] PASSED [ 44%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[summary4-low-C-101-invalid_summary] PASSED [ 45%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-asap-C-101-unknown_priority] PASSED [ 45%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.--C-101-unknown_priority] PASSED [ 46%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low-None-no_customer] PASSED [ 47%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low--no_customer] PASSED [ 48%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low-tom-no_customer] PASSED [ 49%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low-C-101 -no_customer] PASSED [ 50%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low-unverified: -no_customer] PASSED [ 50%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low-unverified:   -no_customer] PASSED [ 51%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low-101-no_customer] PASSED [ 52%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[None-low-C-101-invalid_call] PASSED [ 53%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[summary15-low-C-101-invalid_call] PASSED [ 54%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-None-C-101-invalid_call] PASSED [ 54%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-priority17-C-101-invalid_call] PASSED [ 55%]
tests/test_tools.py::test_a_summary_is_kept_as_it_is_in_every_language[summary0] PASSED [ 56%]
tests/test_tools.py::test_a_summary_is_kept_as_it_is_in_every_language[Herr M\xfcller:\n\u201cDer Export ist leer\u201d \U0001f641] PASSED [ 57%]
tests/test_tools.py::test_half_an_emoji_does_not_stop_a_ticket PASSED    [ 58%]
tests/test_tools.py::test_while_another_program_blocks_the_system_no_ticket_is_promised[writes] PASSED [ 58%]
tests/test_tools.py::test_while_another_program_blocks_the_system_no_ticket_is_promised[reads] PASSED [ 59%]
tests/test_tools.py::test_when_the_system_is_away_no_ticket_is_promised PASSED [ 60%]
tests/test_tools.py::test_the_page_lists_every_way_in_which_a_ticket_can_fail PASSED [ 61%]
tests/test_tools.py::test_the_example_of_an_error_in_the_documentation_is_real PASSED [ 62%]
tests/test_tools_doc.py::test_it_describes_both_tools_and_no_third_one PASSED [ 62%]
tests/test_tools_doc.py::test_every_way_to_fail_is_listed PASSED         [ 63%]
tests/test_tools_doc.py::test_the_examples_have_exactly_the_fields_from_the_tables[lookup_order] PASSED [ 64%]
tests/test_tools_doc.py::test_the_examples_have_exactly_the_fields_from_the_tables[create_ticket] PASSED [ 65%]
tests/test_tools_doc.py::test_the_example_of_a_lookup_is_true PASSED     [ 66%]
tests/test_tools_doc.py::test_the_example_of_a_ticket_is_true PASSED     [ 66%]
tests/test_tools_doc.py::test_every_status_and_every_priority_is_explained PASSED [ 67%]
tests/test_tools_doc.py::test_a_date_means_what_the_help_article_says PASSED [ 68%]
tests/test_tools_doc.py::test_the_promised_times_are_the_ones_in_the_policy PASSED [ 69%]
tests/test_tools_doc.py::test_other_files_use_the_same_names PASSED      [ 70%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[There is no tool that pays money back, gives a discount or changes an account.] PASSED [ 70%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[| `order_id`, `summary`, `priority` | the model | Yes |] PASSED [ 71%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[| `customer_id` | our app | No |] PASSED [ 72%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[| `conversation_id`, only for tickets, may be missing | our app | No |] PASSED [ 73%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[three digits, such as `C-101`.] PASSED [ 74%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[The model never sees this place and cannot change it.] PASSED [ 75%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[the tool still looks only among the orders of the person who is signed in.] PASSED [ 75%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[words7] PASSED [ 76%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[A call with any other customer id, or with none, is refused.] PASSED [ 77%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[| `order_id` | text | The order number: five digits.] PASSED [ 78%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[Look it up again for every answer] PASSED [ 79%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[But if a person has to take over anyway, that comes first, and it never waits for a number.] PASSED [ 79%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[An order that belongs to somebody else also gives `order_not_found`, in exactly the same words.] PASSED [ 80%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[`not_verified` comes before the tool looks at the number, so it is the same for every number.] PASSED [ 81%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[or to sign in to chat. It says nothing about the order |] PASSED [ 82%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[| Says that the number is not among their orders, and asks them to check it |] PASSED [ 83%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[| `unavailable` | The company's system does not answer | Says that the lookup did not work] PASSED [ 83%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there["message": "This customer has no order with the number] PASSED [ 84%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[when the customer only presses for something that a ticket already covers.] PASSED [ 85%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[**One message leads to one ticket at most.**] PASSED [ 86%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[gets the highest priority that fits one of them (P-20).] PASSED [ 87%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[words21] PASSED [ 87%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[words22] PASSED [ 88%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[If it only adds facts, it keeps the priority of the first.] PASSED [ 89%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[text, up to 2,000 characters] PASSED [ 90%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[whether the customer wrote in chat or by email] PASSED [ 91%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[stands there as the customer's claim, and not as a fact.] PASSED [ 91%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[Never a password, a card number or a security code] PASSED [ 92%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[The agent promises exactly this.] PASSED [ 93%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[| `unavailable` | The company's system does not answer | Says that it could not open a ticket] PASSED [ 94%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[words30] PASSED [ 95%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[This includes every error.] PASSED [ 95%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[never shows how our system is built or anything about another customer.] PASSED [ 96%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[If it answers with an error, nothing was saved.] PASSED [ 97%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[the app never repeats a call by itself.] PASSED [ 98%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[`not_verified`, `invalid_order_id` and `order_not_found` are proper answers: the tool did its job] PASSED [ 99%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[A call with any other error counts as failed.] PASSED [100%]

============================= 124 passed in 4.91s =============================
```
