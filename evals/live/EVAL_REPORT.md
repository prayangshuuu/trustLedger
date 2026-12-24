# Live AI pipeline evaluation

Run 2026-12-24 15:50 UTC · chat `gemma3:12b` · vision `gemma3:12b` via Ollama · 20 synthetic applicants

| Metric | Result | Target |
|---|---|---|
| SMS transactions F1 (date, amount, direction and type all right) | 100.0% | ≥ 90% |
| Bill photo fields read correctly | 95.6% | ≥ 90% |
| Same approve/decline decision as the true data | 100.0% | ≥ 95% |
| Explanations shown that break the guard | 0 | 0 |
| Mean / largest score error (300-900) | 0.0 / 0 | - |
| Explanations written by AI (the rest use the template) | 20 of 20 | - |
| AI drafts the guard rejected | 3 | - |
| Tokens per applicant (measured) | 4,633 | < 50,000 |
| Time per applicant on this machine | 51.4 s | - |

Bill fields: document_type 100%, provider 100%, amount_bdt 89%, due_date 100%, paid 89%.

## What this does and does not show

- Messages come in five service styles and three export formats, mixed with adverts, bill
  reminders and OTPs. Two or so per applicant use wording only the language model can read.
- Bill photos are rendered, tilted and slightly blurred, in Bangla and English. They are
  **not real phone photos**; accuracy on real bills is still unmeasured.
- The SMS rules and bill reader were improved on this cohort, so these scores are
  optimistic for message and bill styles that are not in it.
- Agreement compares AI-read data with true data under the same credit model. It does not
  test the credit model.

| Applicant | Style | SMS right / true / read | Score (true) | Decision |
|---|---|---|---|---|
| live_user_01 | bkash | 34 / 34 / 34 | 757 (757) | same |
| live_user_02 | nagad | 62 / 62 / 62 | 689 (689) | same |
| live_user_03 | bank | 26 / 26 / 26 | 721 (721) | same |
| live_user_04 | rocket | 52 / 52 / 52 | 728 (728) | same |
| live_user_05 | bangla | 30 / 30 / 30 | 645 (645) | same |
| live_user_06 | bkash | 47 / 47 / 47 | 556 (556) | same |
| live_user_07 | nagad | 22 / 22 / 22 | 725 (725) | same |
| live_user_08 | bank | 32 / 32 / 32 | 569 (569) | same |
| live_user_09 | rocket | 46 / 46 / 46 | 701 (701) | same |
| live_user_10 | bangla | 37 / 37 / 37 | 750 (750) | same |
| live_user_11 | bkash | 6 / 6 / 6 | 649 (649) | same |
| live_user_12 | nagad | 6 / 6 / 6 | 637 (637) | same |
| live_user_13 | bank | 18 / 18 / 18 | 699 (699) | same |
| live_user_14 | rocket | 22 / 22 / 22 | 764 (764) | same |
| live_user_15 | bangla | 22 / 22 / 22 | 706 (706) | same |
| live_user_16 | bkash | 20 / 20 / 20 | 485 (485) | same |
| live_user_17 | nagad | 17 / 17 / 17 | 481 (481) | same |
| live_user_18 | bank | 30 / 30 / 30 | 578 (578) | same |
| live_user_19 | rocket | 34 / 34 / 34 | 536 (536) | same |
| live_user_20 | bangla | 32 / 32 / 32 | 559 (559) | same |
