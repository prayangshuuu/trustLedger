# Knowledge base sources

Documents in this folder are ingested by `uv run python -m app.rag.ingest` into `knowledge_chunks`
(pgvector). Each file declares its source with a `**Source URL:**` line; the retriever returns it with every chunk.

> **Verification status (2026-12-25).** The two `bb_*` files are **team-written summaries of newspaper reports**, not
> circular text. Earlier versions quoted superseded wallet limits and presented fairness, explainability and consent
> rules as Bangladesh Bank requirements without a source; those claims were removed or relabelled as our own practice.
> The wallet limits (except Send Money) were read in the TBS article; Send Money and all nano-loan figures come from search summaries of
> bdnews24, The Daily Star and UNB articles. bb.org.bd refuses automated downloads, so a person still needs to fetch the
> official PDFs. Put them in this folder and re-run ingestion; it is idempotent.

| File | Title | Author | Type | Source URL | Verified |
|---|---|---|---|---|---|
| `bb_digital_lending_guidelines.md` | Digital nano loans (summary) | Team Minus One, from news reports | News summary | https://images.thedailystar.net/node/3037901 | Press only - official circular not seen |
| `bb_mfs_regulations_2022.md` | Mobile wallet limits, March 2025 (summary) | Team Minus One, from news reports | News summary | https://www.tbsnews.net/economy/mfs-transaction-limit-refixed-daily-maximum-cash-tk50000-cash-out-tk30000-1103256 | Press only - official circular not seen |
| `financial_literacy_bangla_guide.md` | পারিবারিক বাজেট ও সঞ্চয় নির্দেশিকা | Team Minus One | Team note (Bangla) | repo file | Team-authored |
| `credit_repayment_discipline.md` | ঋণ পরিশোধের শৃঙ্খলা নির্দেশিকা | Team Minus One | Team note (Bangla) | repo file | Team-authored |
| `trustledger_score_guide_bn.md` | ট্রাস্টলেজার স্কোর নির্দেশিকা | Team Minus One | Product guide (Bangla) | repo file | Team-authored |
| `data_rights_and_safety_bn.md` | তথ্য অধিকার ও ডিজিটাল নিরাপত্তা | Team Minus One | Product guide (Bangla) | repo file | Team-authored |
