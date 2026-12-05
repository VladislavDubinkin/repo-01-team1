# Krona Bank data pack - SME written support (synthetic)

All data is synthetic: a reconstruction of the logs of the client-support unit of Krona Bank's SME division. "Now" in the case is 2026-09-01; the pack covers 24 full months, 2024-09-01 to 2026-08-31. "Month -18" of the case exhibits is 2025-03, "month -12" is 2025-09, the last full month is 2026-08. Times are bank local time. Money is in $.

Dates the case refers to: migration letter sent 2025-07-14; tariff bundles in force from 2025-08-01 (a revision of some bundle fees took effect on 2026-01-01); FAQ page in the app 2025-07; mobile app redesign released 2026-03-02; vendor chatbot pilot in the chat 2026-04-06 to 2026-05-17; headcount frozen from 2026-07-01.

## How the sample was taken
The full log holds about 780,000 written requests for the period; `requests.csv.gz` holds about 16,860 of them with full text. It is a **sample of clients, not of tickets**:

| `sample_stratum` | Definition | Tickets | `sample_weight` |
|---|---|---|---|
| `client_sample` | every written request of 8,700 clients drawn at random from all 452,000 companies that were clients at any time in the period (clients who never wrote are in `clients.csv` too) | 14,963 | 52.0 = clients in the base / clients drawn |
| `complaint_stratum` | added on top: every written request of further clients who have at least one ticket closed with the resolution code CMP-01, taken from a fifth of the client base that was searched for such tickets | 1,642 | 0 |
| `bot_stratum` | added on top, from the same fifth of the base: every ticket that the vendor chatbot answered without an operator during the pilot and that is not already in the file through the other strata (153 tickets, with the bot's own reply), plus everything the same clients wrote in the following 14 days | 255 | 0 |

Use `client_sample` rows (with the weight) for any share, rate or volume; the two added strata are there to be read and traced, they are not part of the probability sample. **`sample_stratum` and `sample_weight` describe how a row got into the file, and the added strata were selected by what happened to the ticket (a complaint was filed, the bot answered). They must not be used as model features, and a model evaluated on a mix of strata will look better or worse than it is; evaluate on `client_sample`.** Full-flow counts do not have to be estimated from the sample: see `monthly_topic_totals.csv`, `sla_monthly.csv`, `workload_daily.csv`. Sample figures differ from full-flow figures by sampling error.

## Files
**`requests.csv.gz`** - one row per written request (ticket).
- `ticket_id`; `created_at` (when the client's message arrived); `channel` (`chat` = in-app chat, `email`); `client_id` (pseudonymous key, joins `clients.csv`); `client_segment`; `client_bundle` - the tariff bundle on the client's CRM card on the day of the ticket (empty before 2025-08-01, when bundles did not exist).
- `request_text` - the client's message as received (emails start with the subject line; names, phones and company names were removed by the bank). `reply_text` - the first reply sent to the client. References to knowledge-base articles appear inside the reply as the operator typed them (an article id such as KB-1234, or the article title).
- `operator_id` - joins `operators.csv`; `BOT` = answered by the vendor chatbot during the pilot without an operator (for these tickets `resolution_code` and `category` were set afterwards by the quality manager according to what the client asked; the code BOT-01 that the vendor used was not kept). `macro_id` - the macro the reply was built from, as logged by the ticketing system (empty = written by hand); joins `macros.csv`.
- `resolution_code` - the code the operator chose when closing the ticket (see `categories.csv`); `category` - the topic of that code, one of the seven topics of the case exhibits. Both are the operator's choice at closing, not a verified label.
- `escalated` - 1 if the ticket was passed to the second line (product managers). `first_response_min` - clock minutes from `created_at` to the first reply, around the clock, weekends included; the service target is 60. `handling_min` - minutes the operator spent on the ticket. `rating` - post-ticket rating 1-5 given by the client; empty if the client did not rate.
- `sample_stratum`, `sample_weight` - see above.

**`clients.csv`** - the clients of both strata, including sampled clients who never wrote: `client_id`, `segment`, `legal_form`, `client_since` (month), `closed` (month the account was closed, if it was), `bundle_assigned` (the first bundle the client had: assigned by the bank's rule at the migration, or chosen by the client when the account was opened after 2025-08-01), `assigned_how`, `bundle_now`, product flags `acquiring`, `payroll_project`, `credit` (as of now or of the closing date), `sample_stratum`. Bundle fields are empty for clients who left before the migration. Usage and transaction data are not available.

**`operators.csv`** - `operator_id`, `hired` (month), `left` (month, empty if still employed), `shift` (`day` 08:00-22:00 staggered, `night` 22:00-08:00; two-days-on, two-days-off rota).

**`knowledge_base.csv`** - a slice of the internal knowledge base (411 of about 1,900 articles): the tariff section, the how-to section and the procedure notes of the same sections - this covers every article referenced in the sample. Not included: product brochures, HR and internal IT articles. Columns: `article_id`, `title`, `body`, `topic`, `article_type` (`tariff description`, `how-to`, `procedure note`), `last_updated`, `owner_editor` (one of the four editors). The file shows each article as it is today; earlier versions of an article are not kept.

**`macros.csv`** - the macro list: `macro_id`, `title`, `body` (`[bundle fee]` is filled in by the system), `created`, `retired` (empty = in the list today), `kb_article_id` - the article a macro links to (empty when the operator adds the reference by hand).

**`tariffs.csv`** - the product team's official tariff table, the document that answers about money may refer to: `tariff` (the individual fee menus valid until 2025-07-31, the four bundles Start, Business, Trade and Pro, credit products), `fee_item`, `description`, `value`, `unit`, `valid_from`, `valid_to` (empty = in force today). A fee that changed has one row per period of validity. Whether an article or an answer states a fee correctly can be judged only against this table.

**`categories.csv`** - the category directory as it stands today: `resolution_code`, `name`, `topic`, `introduced`. The directory was last reviewed when the bundles were introduced.

**`monthly_topic_totals.csv`** - full flow: `month`, `category`, `tickets` (all written requests of the month by the operator's category).

**`monthly_code_totals.csv`** - full flow: `month`, `resolution_code`, `tickets` (every code of the directory in every month; the category totals above are sums of these).

**`sla_monthly.csv`** - full flow by month: `active_clients`, `tickets`, `chat_share`, `avg_first_response_min`, `share_breaching_60min`, `avg_handling_min`, `escalated_share`, `operators_headcount` (end of month), `operators_hired`, `operators_left`, `unit_cost_usd` (full cost of the unit), `cost_per_contact_usd` = unit cost / tickets.

**`workload_daily.csv`** - full flow by day: `date`, `tickets`, `avg_first_response_min`, `share_breaching_60min`, `operators_on_duty_day_shift` (including people called in for overtime).

## Terms used in the case
- *Fee-charging days*: monthly subscription fees (and, before the bundles, the monthly maintenance fee) are debited on the first working day of the month; the unit calls the first three working days of a month "fee days". Working days are Monday to Friday.
- *Breach*: a ticket whose `first_response_min` is above 60.
- *Writing again on the same topic*: the unit counts a client's next ticket within 7 days with the same `category`.
- *Second line*: product managers of the respective product; an escalated ticket gets its final answer from them within a day or two. Only the first reply is in the pack.
- *Answers about money*: tariffs and fees, payment status, acquiring and credit; such answers must name a knowledge-base article or a tariff document.
- *Complaint "wrong answer about money"*: a client's message saying that the bank's earlier answer about a fee or an amount was incorrect; operators are asked to close these with CMP-01, and the compliance office reviews a sample of answers every month. The compliance reports are not in the pack.

## Not included
Phone-channel data; client transactions and turnover; the compliance office's review reports; later messages of a dialogue after the first reply; the text of second-line answers; names and contact details (removed by the bank).
