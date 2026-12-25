# TrustLedger

**Fair, private, and explainable alternative credit scoring for Bangladesh's unbanked.**

**Live: [trustledger.dipanwitamaitra.com](https://trustledger.dipanwitamaitra.com/)** ([borrower app](https://trustledger.dipanwitamaitra.com/app/), [Android download](https://trustledger.dipanwitamaitra.com/download/trustledger.apk))

TrustLedger transforms everyday digital phone habits (mobile wallet transactions, utility bill payments, and recharge regularity) into a transparent **300–900 credit score**. Every decision is explained with actionable reasons in **Bangla**, and every approval is audited to eliminate **gender and regional bias**.

[![CI](https://github.com/prayangshuuu/trustLedger/actions/workflows/ci.yml/badge.svg)](https://github.com/prayangshuuu/trustLedger/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![XGBoost](https://img.shields.io/badge/XGBoost-SHAP-189FDD)
![Flutter](https://img.shields.io/badge/Flutter-3.24+-02569B?logo=flutter&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Test AUC](https://img.shields.io/badge/Test%20AUC-0.764-14B8A6)
![Inclusion](https://img.shields.io/badge/Inclusion-11.7%25%20%E2%86%92%2059.0%25-14B8A6)
![Approval Gap](https://img.shields.io/badge/Approval%20Gap-0.100%20%E2%86%92%200.013-14B8A6)
![Quality Gates](https://img.shields.io/badge/Quality%20Gates-9%2F9%20Pass-22C55E)
![Coverage](https://img.shields.io/badge/Coverage-93%25-22C55E)

*International AI Builders Congress 2026 · Problem: **CreditForAll** (FinSphere AI Track) · Daffodil International University*

---

## Results at a Glance

| Metric | Traditional Bank Rule | TrustLedger | Impact |
|:---|:---:|:---:|:---|
| **Overall Approval Rate** | 11.7% | **59.0%** | **+47.3%** inclusion lift |
| **Rural Women Approval Rate** | ~5.0% | **58.2%** | Eliminates acute financial exclusion |
| **Approval Gap (Gender × Region)** | 0.100 | **0.013** | **87% gap reduction** across demographic groups |
| **Equalized Odds Difference** | 0.097 | **0.034** | Strict demographic parity and fair opportunity |
| **Repayment Rate (Newly Included)** | 80.6% *(bank-approved)* | **83.6%** | Higher repayment reliability than traditional criteria |
| **Model Discrimination** | — | **0.764 AUC** | KS: 0.390 · Brier: 0.168 · ECE: 0.006 |
| **Privacy-Preserving Federated AUC** | — | **0.759 AUC** | 8 administrative divisions via Flower DP-FedAvg, ε = 1 per borrower |
| **CI Quality Gates** | — | **14 / 14 Pass** | Automated regression, fairness, and quality suites |

These results come from **synthetic borrowers** (100,000 simulated, 20,000 held out), not real loans. The same method scores AUC 0.737 on 422,373 real LendingClub loans. It has not yet been tested on real borrowers in Bangladesh.

---

## The Problem & Moon's Story

In Bangladesh, only **43% of adults** hold a formal financial account (**33% of women** vs. 54% of men, *Global Findex 2025*). Yet over **70%** borrow money regularly—often forced to rely on informal, high-interest moneylenders because commercial banks require formal pay slips, tax returns, and credit bureau (CIB) records.

> **Meet Moon:** A 24-year-old garment worker in Ashulia. She earns a consistent income and pays all utility bills on time through mobile financial services (bKash/Nagad), but lacks a formal salary slip or traditional bank account.
>
> 1. **Granular Consent:** In the TrustLedger app, Moon grants selective consent for wallet transaction history and uploads a DESCO utility bill photo.
> 2. **Privacy-Preserving Analysis:** SMS messages are read once in server memory and never stored, and the bill photo is read by a vision model. With the default local model, neither goes to an outside AI service.
> 3. **Fair Evaluation:** The multi-agent pipeline scores her **691 (Good)** and qualifies her for a **15,000 BDT** micro-loan.
> 4. **Bangla Explanations & Actionable Advice:** She receives transparent explanations in native Bangla (*"বিল সময়মতো পরিশোধ"*, *"নিয়মিত মোবাইল রিচার্জ"*) along with a personalized financial tip: *"প্রতি মাসে আয়ের অন্তত ৫% সঞ্চয় করুন।"*
> 5. **Thin-File Support:** Applicants without mobile wallet history converse with **Bhorsha**, an interactive conversational agent that assesses financial habits fairly.

---

## Product Previews

### Borrower Mobile App & Responsive Web App (Bangla-First)

The Android app is built with Flutter in `apps/mobile`. The React borrower portal in `apps/borrower` is served at [`http://localhost:8000/app/`](http://localhost:8000/app/).

| 1. Granular Consent | 2. Transparent Score | 3. Bangla Explanations |
|:---:|:---:|:---:|
| <img src="docs/media/app_consent.png" width="240" alt="Consent Screen" /> | <img src="docs/media/app_score.png" width="240" alt="Score Reveal Screen" /> | <img src="docs/media/app_reasons.png" width="240" alt="Bangla Reasons and Tips" /> |
| Explicit consent per data source.<br>Raw SMS is never stored. | Transparent 300–900 gauge,<br>rating band, and loan limit. | SHAP-derived positive/negative factors<br>with source-cited financial tips. |

### Lender & Risk Dashboard (React + Vite + D3)

| Portfolio & Inclusion Overview | Live Demographic Parity & Fairness Auditing |
|:---:|:---:|
| <img src="docs/media/dashboard_overview.png" alt="Portfolio Overview" /> | <img src="docs/media/dashboard_fairness.png" alt="Fairness Guardrail" /> |
| Real-time approval rates, volume metrics, and inclusion lift against standard bank criteria. | Live approval parity tracking across gender and region against the 0.05 CI fairness gate. |

<details>
<summary><b>View Additional Dashboard Views (Division Map, Score Distribution, Grafana API Monitoring)</b></summary>

<br>

| Geographic Distribution (D3) | Score Distribution |
|:---:|:---:|
| <img src="docs/media/dashboard_map.png" alt="Division Map" /> | <img src="docs/media/dashboard_distribution.png" alt="Score Distribution" /> |
| Division-level approval monitoring (55.7%–64.1%). Division is never a model input. | Stored decisions per 25-point bin with approved vs. declined counts. |

| Modern Dark Theme | Prometheus & Grafana Observability |
|:---:|:---:|
| <img src="docs/media/dashboard_overview_dark.png" alt="Dashboard Dark Mode" /> | <img src="docs/media/grafana_api.png" alt="Grafana API Monitoring" /> |
| Comprehensive dark mode support across all screens. | Latency percentiles (p50/p95), endpoint throughput, token usage. |

**Live Decision Audit Feed:**

<img src="docs/media/dashboard_feed.png" alt="Live Decision Feed" width="100%" />

*Real-time stream of evaluated decisions with localized Bangla SHAP factors for each applicant.*

</details>

---

## How It Works

### Multi-Agent Scoring Pipeline

```mermaid
flowchart LR
    A["📱 Borrower App<br/>Granular consent"] --> B["Data Agent<br/>SMS parser · bill vision model<br/>→ 10 Features"]
    B --> C{"Wallet history<br/>≥ 3 months?"}
    C -- No --> D["Bhorsha Agent<br/>Bangla Interview<br/>→ bhorsha_score"]
    C -- Yes --> E
    D --> E["Scoring Agent<br/>XGBoost P(repay)<br/>→ 300–900 Score"]
    E --> F["Explainer Agent<br/>SHAP → Bangla Reasons<br/>RAG → Source-Cited Tips"]
    F --> G["Fairness Agent<br/>Demographic Parity Audit<br/>Per-Group Thresholds"]
    G --> H["✅ Decision & Limit<br/>Temporal Lifecycle"]
```

The scoring workflow is orchestrated via **LangGraph** behind `POST /apply`. Sensitive demographic attributes (gender, division, and region) are **strictly excluded from model features**; they are utilized exclusively by the post-scoring Fairness Agent to enforce equal opportunity thresholds and audit against bias.

### System Architecture

```mermaid
flowchart TB
    subgraph Clients["Frontend Clients"]
        M["Flutter Mobile App<br/>(Bangla-first, Web/Android)"]
        D["React Dashboard<br/>(Recharts, Chart.js, D3)"]
        MCP_C["MCP Clients / External Systems"]
    end

    subgraph Backend["FastAPI Backend (backend/app)"]
        API["REST Endpoints<br/>(Consent, Score, Explain, Loans, Stats)"]
        AG["LangGraph Multi-Agent Orchestrator"]
        CORE["Scoring Engine<br/>(XGBoost + SHAP + Calibrator)"]
        RAG_MOD["RAG Engine<br/>(BM25 + pgvector + Reranker)"]
        PRIV_MOD["Privacy Engine<br/>(Presidio Redaction + Fernet Storage)"]
    end

    subgraph Data["Storage & Infrastructure"]
        DB[("PostgreSQL + pgvector")]
        OBJ[("Encrypted Document Store")]
        TEMP["Temporal<br/>Loan Lifecycle Workflow"]
        FL_SRV["Flower DP-FedAvg<br/>8 Divisions"]
        OBS["Prometheus & Grafana"]
    end

    M --> API
    D --> API
    MCP_C --> MCP["MCP Server"] --> API
    API --> AG --> CORE
    AG --> RAG_MOD
    API --> PRIV_MOD --> OBJ
    API --> DB
    API --> TEMP
    API --> OBS
    FL_SRV -. "Federated Weights" .-> CORE
```

---

## Quick Start

### Prerequisites
- **Python 3.12+** and [**uv**](https://docs.astral.sh/uv/)
- **Node.js 20+** and **npm**
- **Flutter 3.24+** *(optional, for mobile/web client)*
- **Docker** *(optional, for full compose stack)*

### Run it for real (local AI, no API key)

Install [Ollama](https://ollama.com), then:

```bash
uv sync
make start
uv run python -m app.provision_staff operator   # first run, in a second terminal
```

`make start` writes a `.env` with fresh secrets (it never overwrites yours), downloads the `gemma3:12b` model on first use (about 8 GB; 16 GB of memory recommended), migrates the database, loads the knowledge base, builds both web apps and starts the API. If port 8000 is taken, it stops and suggests a free one (`make start PORT=9000`).

- [Borrower portal](http://localhost:8000/app/): accounts, applications, scoring and the AI assistant.
- [Staff portal](http://localhost:8000/admin): cases, AI briefs, staff accounts, audit history and portfolio reports. Review notes do not change the model's decision.
- To use DeepSeek instead, set `DEEPSEEK_API_KEY` in `.env`. Text then goes to DeepSeek after identifiers are redacted. Photos are still read on your own server by the bundled Tesseract; `OCR_BACKEND=deepseek-vision` sends the photos themselves instead. This route is unit-tested but has not been run against the live DeepSeek API.
- `LLM_MODE=local` runs scoring and SMS rules with no generative AI.
- The rice-farming check sends the field's coordinates (rounded to about 100 m, no identity) to a NASA data service at ORNL. Set `NDVI_BASE_URL=` to turn it off.
- Borrowers can add a bank account on the web app through an Open Bank Project server: they enter their own token, pick an account and review the transactions. The token is never stored. Set `OBP_BASE_URL` to turn it on. It is tested against a stand-in bank server, not a live account. Demo borrowers (`DEMO_LOGINS`) also get a sample bank account and a sample till.
- M-Pesa messages from Kenya are understood and converted to taka at the fixed rates in `backend/app/data/fx.yaml`. The wording was checked against samples in open-source M-Pesa parsers; Safaricom publishes no official format.
- Shop owners can bring in the last 48 hours of sales from their M-Pesa till or paybill through Safaricom's Pull Transactions API, with their own till number and access token. The token is never stored. Set `MPESA_BASE_URL` to turn it on. Safaricom must have the till registered for this API, and we have tested it against a stand-in server only. Its figures appear as digital sales in the loan officer's evidence.
- Loans to rice farmers fall due after the forecast harvest when one is within about 7 months.
- `SINGLE_CUTOFF=true` approves everyone at one cut-off. Group is then never used, but the approval gap is about 10 points instead of 1.3.
- The dashboard map page compares approvals with the 70 million adults who have no account (WorldPop population, national Findex rate).
- The khata digit reader is trained on [CMATERdb](https://github.com/prabhuomkar/CMATERdb), which is free for non-commercial use only. Retrain it before a commercial launch.
- The app does not transfer funds or confirm payments on a borrower's behalf.

#### What the AI does

| Where | What it does | Guardrail |
|---|---|---|
| SMS import | Reads message formats the rules do not know | The amount must appear in the message; dates and IDs are copied by rule |
| Bill and receipt photos | Identifies the document and its paid stamp; Tesseract reads the numbers | Unrelated photos are refused; a total or due date that is not confirmed by the printed text is flagged for the borrower, who can correct it |
| Khata pages | A digit reader pre-fills ruled pages with printed headings; the vision model tries the rest | About 1 in 4 handwritten amounts is misread, so a page counts only after the borrower checks and saves every line; customer names are not kept in the shop summary |
| Bhorsha interview | Acknowledges and rates each answer | Attempts to steer the rating score zero; if the AI is down the interview pauses |
| Score explanation | Writes the Bangla summary | May mention only verified SHAP factors, otherwise a template is used |
| Borrower assistant | Answers questions about the borrower's own result | Never sees gender, region or division, and says plainly that approval cut-offs differ by group; approval promises are blocked |
| Reviewer brief, portfolio insights | Summarises a case or the portfolio | Every figure is checked against the source data |

The credit score itself comes from the audited XGBoost model. In a Bhorsha application, the interview rating is one of its inputs.

#### Synthetic demo

The home page and sign-in pages offer two one-click demo roles, with no password:

| Role | What you can do |
|---|---|
| **Borrower** (Moon) | Give consent, add records, see the score and its reasons, take the sample loan |
| **Loan officer** | Open applications, check khata evidence and the second model, get an AI brief, record a review |

Both roles share the same data, so an application sent as the borrower shows up for the loan officer. There are two ways to turn them on:

- `DEMO_LOGINS=true` adds them to a normal server. The loan officer then sees only sample borrowers, never real ones, and has no portfolio reports. Sample records still count in staff reports, so leave this off in real deployments.
- `DEMO_MODE=true` is the fully scripted demo, where every record is synthetic. The loan officer also sees the portfolio dashboard.

Use a separate database, set `DEMO_MODE=true LLM_MODE=mock API_KEYS=dev-key`, then run `make seed`, `make ingest` and `make api`. Demo AI replies are canned.

### Common Commands

| Task | Command | Description |
|---|---|---|
| **Run Tests** | `make test` | Executes backend test suite with 93% code coverage |
| **Lint & Format** | `make lint` | Validates Ruff styling and Mypy strict typing |
| **Quality Gates** | `uv run python evals/run_all.py` | Runs all 14 automated model and CI quality gates |
| **Lender Dashboard** | `cd apps/dashboard && npm install && npm run dev` | Runs the React dashboard on `http://localhost:5173` |
| **Borrower App (Mobile)** | `cd apps/mobile && flutter run` | Runs Flutter on Android, iOS, or desktop |
| **Borrower Web App** | `make web` or `make web-serve` | Builds the React portal at `http://localhost:8000/app/` |
| **MCP Server** | `make mcp` *(stdio)* · `make mcp-http` *(HTTP)* | Starts Model Context Protocol server for LLM tools |
| **Federated Simulation** | `uv run python -m federated.simulate` | Simulates DP-FedAvg training across 8 divisions |
| **Full Compose Stack** | `make compose-up` | Starts Postgres, pgvector, Redis, MinIO, and Temporal |

---

## The AI Scoring Model

### Alternative Data Features (10)
Sensitive protected attributes (gender, religion, geographic division) are **never model inputs**. The scoring model relies exclusively on 10 behavioral and cash-flow indicators:

| Feature | Description | Impact When Favorable (Bangla) | Impact When Unfavorable (Bangla) |
|---|---|---|---|
| `monthly_inflow_bdt` | Average monthly wallet deposits | মাসিক আয় ভালো | মাসিক আয় কম |
| `income_volatility` | Month-to-month cash flow variation | আয় স্থিতিশীল | আয় অনিয়মিত |
| `months_on_wallet` | Account history tenure (months) | দীর্ঘ ওয়ালেট ইতিহাস | ওয়ালেট ইতিহাস কম |
| `txn_per_month` | Monthly transaction frequency | নিয়মিত লেনদেন | লেনদেন কম |
| `bills_on_time` | Ratio of utility bills paid by due date | বিল সময়মতো পরিশোধ | বিল পরিশোধে দেরি |
| `recharge_regularity` | Mobile top-up consistency | নিয়মিত মোবাইল রিচার্জ | রিচার্জ অনিয়মিত |
| `savings_ratio` | Wallet balance accumulation rate | নিয়মিত সঞ্চয় | সঞ্চয় কম |
| `sends_money_home` | Regular remittance to rural family | নিয়মিত পরিবারে টাকা পাঠান | রেমিট্যান্স অনিয়মিত |
| `bhorsha_score` | Thin-file conversational interview (0–100) | ভরসা মূল্যায়নে ভালো ফল | ভরসা মূল্যায়নে উন্নতি দরকার |
| `loan_to_income` | Requested loan relative to monthly income | ঋণের পরিমাণ আয়ের সাথে মানানসই | ঋণের পরিমাণ আয়ের তুলনায় বেশি |

### Scoring & Calibration
- **Algorithm:** XGBoost (`hist` tree method, Youden's J decision threshold $P(\text{repay}) \ge 0.705$).
- **Score Scale:** Mapped to 300–900 using log-odds scaling:
  $$\text{Score} = 600 + \frac{50}{\ln 2} \cdot \ln \left( \frac{p / (1 - p)}{4} \right)$$
  *(600 points corresponds to 4:1 odds of on-time repayment; every 50-point increase doubles the odds).*
- **Score Tiers:** **Excellent** (≥ 750), **Good** (≥ 650), **Fair** (≥ 550), **Building** (< 550).
- **Federated Training:** Evaluated across 8 division clients using Flower. Each division clips and noises every borrower's gradient before sharing weights, giving ε = 1, δ = 1e-5 per borrower (AUC 0.759). See [federated/README.md](federated/README.md).
- **Second Opinion:** The federated model also scores each application that goes through `/apply`. It never changes the score; a clear disagreement with the main model sends the case to a reviewer (0.3% of the test set).
- **Khata and Farm Income:** Khata collections and forecast rice income count at half value, never add to wallet income, and always need human review.

<details>
<summary><b>View Research & Model Training Figures (11 Evaluation Plots)</b></summary>

<br>

| Figure 1: Bangladesh Financial Context | Figure 2: Inclusion Lift |
|:---:|:---:|
| <img src="training_files/findex_bangladesh.png" alt="Findex Bangladesh" width="400" /><br>Account ownership and borrowing in Bangladesh (Global Findex 2025). | <img src="training_files/trustledger_inclusion_lift.png" alt="Inclusion Lift" width="400" /><br>Approval rate by group: Bank rule vs. TrustLedger. |

| Figure 3: Fairness Calibration | Figure 4: ROC & Calibration |
|:---:|:---:|
| <img src="training_files/trustledger_fairness.png" alt="Fairness Calibration" width="400" /><br>Approval rate before and after per-group thresholds (0.100 → 0.013). | <img src="training_files/trustledger_roc_calibration.png" alt="ROC and Calibration" width="400" /><br>ROC curve (AUC 0.764) and test calibration curve (ECE 0.0057). |

| Figure 5: Score Distribution | Figure 6: Global SHAP Factors |
|:---:|:---:|
| <img src="training_files/trustledger_score_distribution.png" alt="Score Distribution" width="400" /><br>Distribution of 300–900 credit scores across 20,000 test borrowers. | <img src="training_files/trustledger_shap.png" alt="SHAP Factors" width="400" /><br>Global SHAP feature importance driving credit decisions. |

| Figure 7a: Notebook FedAvg | Figure 7b: Flower DP-FedAvg |
|:---:|:---:|
| <img src="training_files/trustledger_federated.png" alt="Notebook Federated" width="400" /><br>Centralized vs. Federated simulation over 40 rounds (AUC 0.757). | <img src="training_files/flower_federated.png" alt="Flower Federated" width="400" /><br>Flower DP-FedAvg convergence across 8 divisions (AUC 0.756). |

| Figure 8: Home Credit Benchmark | Figure 9: Home Credit Calibration |
|:---:|:---:|
| <img src="training_files/homecredit_feature_sets.png" alt="Home Credit AUC" width="400" /><br>Alternative data (0.693) outperforms bureau data (0.667) for thin files. | <img src="training_files/homecredit_roc_calibration.png" alt="Home Credit Calibration" width="400" /><br>Calibration curve on 307,507 real applicants. |

| Figure 10: LendingClub Benchmark |
|:---:|
| <img src="training_files/lendingclub_roc_calibration.png" alt="LendingClub Benchmark" width="450" /><br>Validation across 422,373 resolved loans (AUC 0.737). |

</details>

---

## Automated Quality Gates & CI

Every build and pull request is audited against 14 quality gates via `uv run python evals/run_all.py`:

| # | Quality Gate | Target / Threshold | Observed Result | Status |
|:---:|---|:---:|:---:|:---:|
| 1 | **Model Discrimination** | Held-out Test AUC ≥ 0.7644 | **0.7644** | ✅ PASS |
| 2 | **Demographic Parity Gap** | Approval rate gap ≤ 0.05 | **0.0131** | ✅ PASS |
| 3 | **Equalized Odds Gap** | TPR/FPR gap ≤ 0.05 | **0.0340** | ✅ PASS |
| 4 | **Independent Fairlearn Audit** | Demographic Parity Diff ≤ 0.05 | **0.0132** | ✅ PASS |
| 5 | **SMS Parsing Accuracy** | Classification F1 ≥ 0.95 | **1.000** | ✅ PASS |
| 6 | **Document Pipeline (mock AI)** | Field extraction F1 ≥ 0.90 | **1.000** | ✅ PASS |
| 7 | **RAG Retrieval Quality** | Knowledge hit rate ≥ 0.90 | **1.000** (Precision 0.95) | ✅ PASS |
| 8 | **Faithful SHAP Explanations** | Explanations match verified factors | **300 / 300** (100%) | ✅ PASS |
| 9 | **Bhorsha Conversation Consistency** | Responsible score > Careless score | **100.0 vs. 21.0** | ✅ PASS |
| 10 | **Division Approval Gap** | Gap across 8 divisions ≤ 0.05 | **0.017** | ✅ PASS |
| 11 | **Federated Privacy Budget** | ε ≤ 1 per borrower | **1.0** | ✅ PASS |
| 12 | **Khata Columns** | Credit and payment columns told apart ≥ 0.95 | **1.000** | ✅ PASS |
| 13 | **Khata Amounts, Printed** | ≥ 0.95 | **1.000** | ✅ PASS |
| 14 | **Khata Amounts, Handwritten** | ≥ 0.70 | **0.746** | ✅ PASS |

These gates run offline on canned AI replies, so they catch regressions but do not measure the AI. The accuracy of the real models is in [evals/live/EVAL_REPORT.md](evals/live/EVAL_REPORT.md).

---

## Privacy, Security & Responsible AI

- **Granular Consent:** Borrowers select which data sources to share (SMS, utility bills, recharges, rice farming). Consent is revocable at any time.
- **In-Memory SMS Processing:** Messages the borrower chooses to upload are parsed in server memory and discarded; raw text is never stored. Only messages the rules cannot read go to the language model, after redaction. Parsing on the phone itself is not built yet.
- **Encrypted Document Storage & Automated Purge:** Bill photos and proof documents are Fernet-encrypted and automatically purged after 30 days. Full compliance with `DELETE /me` erases all user profile records, files, and credit decisions.
- **PII Redaction:** Microsoft Presidio automatically redacts personal identifiable information (names, mobile numbers, NID numbers) before any prompt reaches an LLM.
- **Three-step sign-in:** Password, a code by email, then a fingerprint or face check. Fingerprints and faces never leave the device.
- **Rules in Bangladesh:** Not ready for a real launch. [docs/compliance.md](docs/compliance.md) lists what is built and what is missing, rule by rule.
- **Protected Attributes Never Scored:** Gender, religion, and location are never inputs to the model. They are used post-scoring to guarantee equal approval opportunities across demographic groups.

---

## Repository Layout

```
trustledger/
├── apps/
│   ├── mobile/             # Flutter borrower app (Bangla-first, Web & Android)
│   └── dashboard/          # React + Vite lender dashboard (Recharts, Chart.js, D3)
├── backend/
│   ├── app/                # FastAPI backend: agents, core ML, API routers, RAG, privacy
│   ├── alembic/            # Database schema migrations (pgvector)
│   └── tests/              # Backend test suite (300+ unit and integration tests)
├── mcp_server/             # Model Context Protocol (MCP) server (stdio and HTTP)
├── evals/                  # Evaluation scripts, golden test fixtures, and CI quality gates
├── federated/              # Flower DP-FedAvg multi-division simulation
├── workflows/              # Temporal loan lifecycle workflows and Airflow DAGs
├── models/                 # Serialized XGBoost models and threshold metadata
├── training_files/         # Research figures, evaluation metrics, and benchmark logs
├── docs/                   # System architecture, API specs, privacy model, deploy guides
└── infra/                  # Docker Compose, Prometheus, Grafana, and smoke tests
```

---

## Documentation & Resources

- [System Architecture Specification](docs/architecture.md)
- [API Reference & OpenAPI Schema](docs/api.md)
- [Privacy, Data Governance & Security Architecture](docs/privacy.md)
- [Comprehensive Model Evaluation Report](evals/EVAL_REPORT.md)
- [Deployment Guide (Heroku, Docker, Cloud)](docs/deploy.md)
- [Hackathon Demo Presentation Script](docs/DEMO_SCRIPT.md)
- [Judge Technical Q&A Cheat Sheet](docs/JUDGE_QA.md)
