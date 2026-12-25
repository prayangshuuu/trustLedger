# Rules in Bangladesh: where TrustLedger stands

Checked on 26 December 2026. **TrustLedger is not ready for a real launch and does not claim to comply.** It runs on
sample data, is not a bank, and gives no real loans. This page is our own reading of news and law-firm summaries, not
legal advice, and we have not read the full official texts.

## Bangladesh Bank e-loan circular (11 May 2026)

As reported by [The Daily Star](https://www.thedailystar.net/business/economy/news/banks-cleared-launch-e-loan-tk-50000-4173471).

| Rule | Status | In TrustLedger |
|---|---|---|
| Offered by a scheduled bank | **Needs a partner** | We are not a bank |
| Six-month pilot before launch | **Needs a partner** | This is what we are asking a lender for |
| Customer and loan data stored inside Bangladesh | **Not met** | The demo server is in Singapore, and some redacted text goes to DeepSeek. The app says so before consent. An open model on our own server is already supported (`LLM_PROVIDER=ollama`) |
| Biometric identity check, with OTP or a second factor | **Not built** | Sign-in uses a username and password |
| Check existing loans and defaulters (CIB) | **Not built** | Only a lender can query CIB |
| Up to BDT 50,000, for up to 12 months | Fits in the demo | The sample loan is BDT 15,000 over three installments. The cap is not enforced: an application can ask for more |
| Rate, fees, tenure and repayment shown before consent | Built, with sample figures | The loan page shows them and needs an explicit "I agree", which is written to the audit log. A lender must supply the real figures |

## Personal Data Protection Act 2026 (Act No. 63 of 2026)

As summarised by [BD Advocacy](https://bdadvocacy.com/legal-updates/personal-data-protection-act-2026-in-force/). The
duties apply now. Fines and complaints start later, and the detailed rules have not been issued.

| Duty | Status | In TrustLedger |
|---|---|---|
| Consent | Built | One switch for each source, which can be withdrawn at any time |
| Notice | Partly | A privacy notice in Bangla and English, linked where people register and consent. It still needs a contact person |
| See your data | Built | "Download my data" on the web, "Copy my data" in the app (`GET /me/export`) |
| Correct your data | Built | Every extracted line can be corrected before scoring; the profile can be edited |
| Delete your data | Built | `DELETE /me` removes every record and photo |
| Limited retention | Built | Photos are deleted within a day of their 30-day expiry. Raw messages are never stored |
| Security | Partly | Encrypted photos, hashed passwords, redacted logs. No outside security test yet |
| Breach notification | Plan only | See [breach-plan.md](breach-plan.md). Never rehearsed |
| Sending data abroad | **Needs legal review** | People are told, but we have no legal opinion or vendor agreement |

## Questioning a decision

A declined borrower can press "Ask a person to check". The case goes to the loan officer's queue and is marked as the
borrower's request. The officer's review does not change the score.

## Before a real launch

1. Sign a scheduled bank as the lender.
2. Move the server and the language model into Bangladesh.
3. Add OTP and the bank's identity check.
4. Get a legal review, including whether scoring for lenders needs a credit bureau licence.
5. Name a contact person for data requests.
6. Run the six-month pilot and publish the results.
