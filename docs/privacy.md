# Privacy at TrustLedger

TrustLedger scores people without a credit history from habits on their phone. That data is personal, so
the system is built to collect as little as possible, keep it for as short as possible, and let the borrower
switch it off or erase it at any time.

## What we collect and why

| Data | Source | Why | Stored on the server? | Retention |
|---|---|---|---|---|
| Phone number | App sign-up | Identify the account | **No.** Only a SHA-256 hash (`users.phone_hash`) | Until deletion |
| Gender, region (urban/rural), division | App sign-up | **Fairness only**: group thresholds and audits. Never a model input | Yes (`users`) | Until deletion |
| Transaction SMS (wallet, bank, utility) | Phone or upload (.txt, .csv, .xml, paste) with `sms` consent | Derive 10 habit features | **No.** Parsed on-device or processed in-memory for user uploads; raw SMS text is **never stored** in PostgreSQL or persistent logs | Derived features until deletion |
| Bill / receipt / khata photos | Upload (JPEG, PNG, WebP, HEIC, PDF) with `ocr` or `bills` consent | Read due dates, amounts and paid stamps | Encrypted image (Fernet) in R2/MinIO, **never in Postgres**; extracted fields in `documents` | Image **30 days** (deleted by the API within a day of expiry); fields until deletion |
| Rice field location, size and crops | App, with `farm` consent | Check on satellite images that a crop grew; estimate seasonal income | Coordinates are **not** stored. Rounded to 3 decimals (about 100 m), they are sent without identity to the NASA MODIS service at ORNL (USA) | Size, crops and forecast until deletion |
| Bank transactions | `POST /connect/open-bank`, with `bank` consent | Same 10 habit features as SMS | The access token is used to list accounts and read the chosen one, and is **not** stored; names and descriptions are dropped after classification | Derived features until deletion |
| M-Pesa till sales | `POST /connect/mpesa-till`, with `bank` consent | Shop sales and habit features | The access token is used for one import and **not** stored; customer names and phone numbers are dropped | Derived features until deletion |
| Bhorsha chat answers | App, with `bhorsha` consent | 0–100 `bhorsha_score` for people with no history | **No** transcript is stored, only the score and dimension scores | Score until deletion |
| Derived features | Computed | Model input | `feature_snapshots` (numbers only) | Until deletion |
| Decisions | Computed | Explain and audit every decision | `decisions` + `audit_log` (score, SHAP reasons, group, threshold, fairness checks, model and prompt versions) | Until deletion |
| Repayments | Lender / wallet webhook | Servicing and limit ladder | `repayments` | Until deletion |

No column stores raw SMS text (`backend/tests/test_no_raw_sms.py`). All repository data, fixtures and demo
personas are synthetic.

## Real-Mode Uploads & User Data Lifecycle

When a real user connects their data (`POST /upload/sms`, `POST /documents`, `POST /upload/confirm`):
1. **In-Memory Processing**: SMS exports (.txt, .csv, Android backup .xml) or pasted text are parsed strictly in memory. Raw messages are discarded immediately after transaction extraction and are never written to database tables or persistent server logs.
2. **Presidio PII Scrubbing**: Before any text is evaluated by LLM fallbacks, Microsoft Presidio sanitizes names, phone numbers, NIDs, and account numbers.
3. **User Review Gate**: Extracted transactions and OCR fields are presented on an interactive review screen where the user can inspect, correct, delete, or confirm before credit scoring features are engineered.
4. **Validation Guardrails**: Validated feature values are clipped to empirical training bounds (`models/feature_ranges.json`), checked for out-of-distribution drift, gated for >= 3 months history sufficiency, and cross-checked (e.g. OCR bill amounts vs SMS bill payments).
5. **Document Encryption & TTL**: Uploaded bill/receipt photos are encrypted with Fernet before writing to object storage and automatically expire after 30 days.

## Signing in

Borrowers sign in with a password, a 6-digit code sent by email, and a fingerprint or face check. The check happens on their
own device, which then signs a one-time challenge. We store only the public key, never a fingerprint or a face. Codes last
10 minutes, allow five tries and are stored as keyed hashes. An unfinished sign-up is deleted within a day.
Code: `backend/app/api/routers/sign_in.py`.

## Copy of your data

`GET /me/export` returns everything held about the borrower as JSON: "Download my data" on the web, "Copy my data" in the
app. The privacy notice (`/app/privacy`) says where data is processed; `HOSTED_ABROAD=true` adds the line about a server
outside Bangladesh.

## Consent

- One consent record per source: `sms`, `bills`, `recharge`, `ocr`, `bhorsha`, `farm`, `bank` (`consents` table).
- Every data path checks consent first. `/score`, `/apply`, `/documents` and `/bhorsha` return **403 CONSENT_MISSING** without it.
- Revoking (`DELETE /consent/{source}`, or the switch in app Settings) takes effect immediately, and the source is no longer used.
- Consent calls need the borrower's own signed session token, or a lender API key acting for that borrower.

## Deletion ("delete my data")

`DELETE /me` (Settings → "আমার সব তথ্য মুছুন") removes the user row and, by cascade, every consent, snapshot,
application, decision, repayment, document record and audit row linked to them. It also deletes their encrypted images
from object storage (`backend/app/privacy/deletion.py`, tests `test_deletion.py`, `test_storage.py`).

## External AI services

- Every LLM call goes through `LLMClient` (`backend/app/llm/client.py`) with timeouts, retries and schema validation.
- By default the language and vision model runs on our own server (Ollama), so nothing goes to an outside AI service.
- With a DeepSeek key, text goes to DeepSeek but photos do not: Tesseract reads them on our server. `OCR_BACKEND=deepseek-vision` changes that and sends photos, which cannot be redacted, so borrowers must be told first.
- Before any text is sent to DeepSeek, Microsoft Presidio redacts Bangladeshi phone numbers, NIDs, emails, card and IBAN numbers (`backend/app/privacy/redaction.py`). Bhorsha answers and SMS fallbacks are redacted the same way.
- With `LLM_MODE=mock` (tests, CI, offline demo) nothing leaves the server.

## Security controls

| Control | Where |
|---|---|
| API keys for lenders/partners (constant-time compare), signed 12 h borrower tokens (HMAC-SHA256) | `api/deps.py`, `security.py` |
| Rate limit per key/token/IP (default 300/min), 1 MB JSON and 8 MB upload limits | `observability.py` |
| Uploads accepted only if the bytes are JPEG/PNG/WebP (magic-byte check) | `api/routers/documents.py` |
| CORS limited to configured dashboard origins, no cookies | `main.py`, `CORS_ORIGINS` |
| Logs scrubbed of phone numbers, IDs, emails and bearer tokens at record creation | `observability.py`, `test_security.py::test_logs_never_contain_pii` |
| Secrets only from environment variables; `.env` git-ignored; `.env.example` lists every variable (test) | `config.py`, `test_env_example.py` |
| Document images encrypted at rest (Fernet), 30-day expiry | `storage.py` |

## Rule-by-rule check (PLAN_CONTEXT §6)

| Rule | Evidence |
|---|---|
| gender/region/division/age never model inputs | `FeatureVector(extra="forbid")`, `test_sensitive_attributes_cannot_be_model_inputs`, Fairness Agent `no_sensitive_inputs` check |
| Every decision logged with model version, features, SHAP reasons, group, threshold, fairness result | `services/decisions.py::persist_decision`, `test_seed_population_and_full_audit` |
| Approval and equalized-odds gaps ≤ 0.05, CI fails otherwise | `evals/run_all.py`, `test_evals_gate.py`, CI job |
| Raw SMS never leaves the device in production; demo only with `DEMO_MODE`, never persisted | `/parse/sms` and `/apply` 403 without DEMO_MODE (`test_sms_rejected_outside_demo_mode`), `test_no_raw_sms.py`, PII-free logs test |
| PII redacted before external LLM calls | `test_presidio_pii_redaction`, `test_rubric_scoring_goes_through_llm_client` |
| Consent per source; `DELETE /me` removes all data | `test_api_consent.py`, `test_deletion.py`, `test_storage.py` |
| No real personal data in repo | Written check: fixtures in `backend/tests/fixtures`, `evals/` and personas are generated; phone numbers in fixtures are fake |
| Every score has Bangla reasons and tips | Fairness Agent blocks a decision without reasons (`reasons_present`) |
| Explainer mentions only SHAP features | Rule check in `agents/explainer.py`; eval: 300/300 |
| LLM calls: timeout, retries, schema, mock | `llm/client.py`, `test_sms_parser.py` (retry/backoff tests) |
| No bank, bKash or Nagad logos | Written check: apps use Material icons and a generic wallet icon only |

## What is still the team's responsibility before going live

- Set `STORAGE_ENCRYPTION_KEY`, `SESSION_SECRET` and `API_KEYS` in production (dev fallbacks exist only for local use).
- Add an R2 lifecycle rule that deletes objects after 30 days (`infra/r2-lifecycle.json`).
- `POST /auth/session` is for lender systems and needs their API key. Borrowers never use it.
- See [compliance.md](compliance.md) for each rule in Bangladesh and [breach-plan.md](breach-plan.md) for a leak.
- Run a data protection impact assessment against Bangladesh's data protection rules before handling real users.
