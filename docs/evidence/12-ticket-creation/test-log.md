# Step 12 evidence: a ticket and its number

Date: 2026-12-31 10:02, on Windows 11. Real output, put together by a script. `C-101` is Tom and `C-102` is Priya.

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
  "message": "The summary needs 1 to 2,000 characters."
}
```

## The tests

```
> uv run pytest -vv tests/test_tools.py tests/test_tools_doc.py

============================= test session starts =============================
collecting ... collected 92 items

tests/test_tools.py::test_the_example_in_the_documentation_is_real PASSED [  1%]
tests/test_tools.py::test_every_order_is_found_by_its_own_customer_with_its_status_and_date PASSED [  2%]
tests/test_tools.py::test_an_order_number_may_be_written_in_different_ways[48213] PASSED [  3%]
tests/test_tools.py::test_an_order_number_may_be_written_in_different_ways[#48213] PASSED [  4%]
tests/test_tools.py::test_an_order_number_may_be_written_in_different_ways[ # 48 213\n] PASSED [  5%]
tests/test_tools.py::test_an_order_number_may_be_written_in_different_ways[48\xa0213] PASSED [  6%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[] PASSED [  7%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[#] PASSED [  8%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[4821] PASSED [  9%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[482130] PASSED [ 10%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[4821a] PASSED [ 11%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[48213#] PASSED [ 13%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[my last order] PASSED [ 14%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[T-1010] PASSED [ 15%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[\u0664\u0668\u0662\u0661\u0663] PASSED [ 16%]
tests/test_tools.py::test_something_that_is_not_an_order_number_is_refused[' OR 1=1 --] PASSED [ 17%]
tests/test_tools.py::test_an_unknown_order_and_the_order_of_somebody_else_get_the_same_answer PASSED [ 18%]
tests/test_tools.py::test_a_stranger_gets_the_same_answer_for_every_number[48213] PASSED [ 19%]
tests/test_tools.py::test_a_stranger_gets_the_same_answer_for_every_number[48999] PASSED [ 20%]
tests/test_tools.py::test_a_stranger_gets_the_same_answer_for_every_number[my last order] PASSED [ 21%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[None] PASSED [ 22%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[] PASSED [ 23%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[tom] PASSED [ 25%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[C-1] PASSED [ 26%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[C-101 ] PASSED [ 27%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[C-101' OR '1'='1] PASSED [ 28%]
tests/test_tools.py::test_without_a_proper_customer_id_nothing_is_looked_up[unverified: ] PASSED [ 29%]
tests/test_tools.py::test_the_page_lists_every_way_in_which_a_lookup_can_fail PASSED [ 30%]
tests/test_tools.py::test_when_the_system_is_away_the_lookup_says_so PASSED [ 31%]
tests/test_tools.py::test_five_days_later_the_dates_have_moved_too PASSED [ 32%]
tests/test_tools.py::test_an_order_that_left_the_data_leaves_the_system_as_well PASSED [ 33%]
tests/test_tools.py::test_the_company_works_in_utc PASSED                [ 34%]
tests/test_tools.py::test_the_ticket_example_in_the_documentation_is_real PASSED [ 35%]
tests/test_tools.py::test_a_new_ticket_is_saved_with_everything_a_person_needs PASSED [ 36%]
tests/test_tools.py::test_a_stranger_gets_a_ticket_that_keeps_the_address[ann@example.com] PASSED [ 38%]
tests/test_tools.py::test_a_stranger_gets_a_ticket_that_keeps_the_address[x'); DROP TABLE tickets; --@example.com] PASSED [ 39%]
tests/test_tools.py::test_the_old_tickets_are_there_too PASSED           [ 40%]
tests/test_tools.py::test_a_restart_keeps_the_tickets_of_the_agent_and_never_gives_a_number_twice PASSED [ 41%]
tests/test_tools.py::test_every_priority_comes_with_the_time_the_policy_promises[low] PASSED [ 42%]
tests/test_tools.py::test_every_priority_comes_with_the_time_the_policy_promises[normal] PASSED [ 43%]
tests/test_tools.py::test_every_priority_comes_with_the_time_the_policy_promises[high] PASSED [ 44%]
tests/test_tools.py::test_every_priority_comes_with_the_time_the_policy_promises[urgent] PASSED [ 45%]
tests/test_tools.py::test_a_number_is_never_given_twice PASSED           [ 46%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[-low-C-101-invalid_summary] PASSED [ 47%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[ \n-low-C-101-invalid_summary] PASSED [ 48%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[summary2-low-C-101-invalid_summary] PASSED [ 50%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-asap-C-101-unknown_priority] PASSED [ 51%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.--C-101-unknown_priority] PASSED [ 52%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low-None-no_customer] PASSED [ 53%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low--no_customer] PASSED [ 54%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low-tom-no_customer] PASSED [ 55%]
tests/test_tools.py::test_a_wrong_call_opens_no_ticket_and_says_what_is_wrong[Help.-low-unverified: -no_customer] PASSED [ 56%]
tests/test_tools.py::test_a_long_summary_is_kept_whole PASSED            [ 57%]
tests/test_tools.py::test_when_the_system_is_away_no_ticket_is_promised PASSED [ 58%]
tests/test_tools.py::test_the_page_lists_every_way_in_which_a_ticket_can_fail PASSED [ 59%]
tests/test_tools.py::test_the_example_of_an_error_in_the_documentation_is_real PASSED [ 60%]
tests/test_tools_doc.py::test_it_describes_both_tools_and_no_third_one PASSED [ 61%]
tests/test_tools_doc.py::test_every_way_to_fail_is_listed PASSED         [ 63%]
tests/test_tools_doc.py::test_the_examples_have_exactly_the_fields_from_the_tables[lookup_order] PASSED [ 64%]
tests/test_tools_doc.py::test_the_examples_have_exactly_the_fields_from_the_tables[create_ticket] PASSED [ 65%]
tests/test_tools_doc.py::test_the_example_of_a_lookup_is_true PASSED     [ 66%]
tests/test_tools_doc.py::test_the_example_of_a_ticket_is_true PASSED     [ 67%]
tests/test_tools_doc.py::test_every_status_and_every_priority_is_explained PASSED [ 68%]
tests/test_tools_doc.py::test_a_date_means_what_the_help_article_says PASSED [ 69%]
tests/test_tools_doc.py::test_the_promised_times_are_the_ones_in_the_policy PASSED [ 70%]
tests/test_tools_doc.py::test_other_files_use_the_same_names PASSED      [ 71%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[There is no tool that pays money back, gives a discount or changes an account.] PASSED [ 72%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[| `order_id`, `summary`, `priority` | the model | Yes |] PASSED [ 73%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[| `customer_id` | our app | No |] PASSED [ 75%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[three digits, such as `C-101`.] PASSED [ 76%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[The model never sees this place and cannot change it.] PASSED [ 77%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[words5] PASSED [ 78%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[A call with any other customer id, or with none, is refused.] PASSED [ 79%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[| `order_id` | text | The order number: five digits.] PASSED [ 80%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[But if a person has to take over anyway, that comes first, and it never waits for a number.] PASSED [ 81%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[An order that belongs to somebody else also gives `order_not_found`, in exactly the same words.] PASSED [ 82%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[`not_verified` comes before the tool looks at the number, so it is the same for every number.] PASSED [ 83%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there["message": "This customer has no order with the number] PASSED [ 84%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[when the customer only presses for something that a ticket already covers.] PASSED [ 85%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[**One message leads to one ticket at most.**] PASSED [ 86%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[gets the highest priority that fits one of them (P-20).] PASSED [ 88%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[**Nobody can change an open ticket.** So open a second one, which names the first, if] PASSED [ 89%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[words16] PASSED [ 90%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[text, up to 2,000 characters] PASSED [ 91%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[stands there as the customer's claim, and not as a fact.] PASSED [ 92%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[Never a password, a card number or a security code] PASSED [ 93%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[After the last two, nobody has been told. So the agent must not say that a person will reply.] PASSED [ 94%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[This includes every error.] PASSED [ 95%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[never shows how our system is built or anything about another customer.] PASSED [ 96%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[If it answers with an error, nothing was saved.] PASSED [ 97%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[the app never repeats a call by itself.] PASSED [ 98%]
tests/test_tools_doc.py::test_the_promises_to_customers_are_still_there[words25] PASSED [100%]

============================= 92 passed in 3.92s ==============================
```
