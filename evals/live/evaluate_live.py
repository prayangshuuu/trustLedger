"""End-to-end accuracy of the live AI pipeline on 20 synthetic applicants.

Everything runs for real: exports go through the upload parser (rules, then the language model for
unfamiliar wording), bill photos through the vision model, and explanations are written by the
language model. The run refuses to start on mock AI, because a mock score proves nothing.

    uv run python evals/live/evaluate_live.py            # all 20, about 10 minutes on a laptop
    uv run python evals/live/evaluate_live.py --users 3  # quick check, writes no report

Outputs evals/live/live_report.json and evals/live/EVAL_REPORT.md. Limits: the people, messages and
bills are synthetic. Agreement compares scores from AI-read data with scores from the true data; it
says nothing about whether the credit model itself is right.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))
os.environ["REDIS_URL"] = ""  # cached replies would hide real calls
os.environ["DOCUMENT_STORAGE_DIR"] = tempfile.mkdtemp(prefix="tl-eval-")

from app.agents import explainer
from app.core.decision import score_applicant
from app.core.features import FEATURE_NAMES
from app.core.validation import validate_explanation, validate_features_before_scoring
from app.llm import client as llm
from app.parsers.features import bill_due_date, extract_features
from app.parsers.ocr import get_active_ocr_backend, process_document
from app.parsers.sms import Transaction, parse_upload

from evals.live.synthetic_generator import generate_synthetic_cohort

HERE = Path(__file__).resolve().parent
BILL_FIELDS = ("document_type", "provider", "amount_bdt", "due_date", "paid")
TARGETS = {"sms_f1": 0.90, "ocr_field_f1": 0.90, "decision_agreement": 0.95}


def tx_key(t: Transaction) -> tuple[str, float, str, str]:
    return (t.date.date().isoformat(), round(t.amount_bdt, 2), t.direction, t.type)


def bill_matches(truth: dict[str, Any], read: dict[str, Any]) -> dict[str, bool]:
    """Field-by-field comparison with the photo's true contents."""
    provider = re.sub(r"[^a-z]", "", str(read.get("provider") or "").lower())
    due = bill_due_date(read)
    return {
        "document_type": read.get("document_type") == truth["document_type"],
        "provider": truth["provider"].lower() in provider,
        "amount_bdt": abs(float(read.get("amount_bdt") or 0) - truth["amount_bdt"]) < 0.01,
        "due_date": bool(due) and due.date().isoformat() == truth["due_date"],  # type: ignore[union-attr]
        # an unstamped bill may be read as False or as "not shown"
        "paid": bool(read.get("paid")) == truth["paid"],
    }


def evaluate_user(user: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "user_id": user["user_id"],
        "group": user["group"],
        "sms_style": user["style"],
    }
    usage: Counter[str] = Counter()

    def hook(kind: str, prompt: int, completion: int, ok: bool) -> None:
        usage.update(
            {"calls": 1, "prompt": prompt, "completion": completion, "failed": int(not ok)}
        )

    rejected: list[str] = []

    def counting_guard(text: str, score: int, feats: set[str]) -> tuple[bool, str | None]:
        ok, err = validate_explanation(text, score, feats)
        if not ok:
            rejected.append(str(err))
        return ok, err

    llm.usage_hook = hook
    explainer.validate_explanation = counting_guard  # type: ignore[attr-defined]
    start = time.perf_counter()

    parsed = parse_upload(user["export"], user["export_name"])
    want, got = Counter(map(tx_key, user["true_transactions"])), Counter(map(tx_key, parsed))
    out["sms"] = {"true": want.total(), "read": got.total(), "correct": (want & got).total()}
    out["sms_errors"] = {
        "missed": [list(k) for k in (want - got)],
        "wrong": [list(k) for k in (got - want)],
    }

    bills: list[dict[str, Any]] = []
    if user["bill"]:
        photo = Path(user["bill_image"]).read_bytes()
        try:
            bills = [process_document(photo, user["user_id"]).extracted_fields]
            out["bill"] = bill_matches(user["bill"], bills[0])
        except (ValueError, llm.AIUnavailableError) as e:
            out["bill"] = dict.fromkeys(BILL_FIELDS, False)
            out["bill_error"] = type(e).__name__
        out["bill_read"] = {k: bills[0].get(k) for k in BILL_FIELDS} if bills else None

    features = dict(extract_features(parsed, 15000.0, ocr_bills=bills or None).features)
    if user["true_features"]["bhorsha_score"] is not None:
        features["bhorsha_score"] = user["true_features"]["bhorsha_score"]
    checked = validate_features_before_scoring(
        features,
        raw_sources={"transactions": [t.model_dump() for t in parsed], "documents": bills},
        enforce_sufficiency=False,
    )
    decision = score_applicant(checked.cleaned_features, group=user["group"])
    out["score"], out["true_score"] = decision.score, user["true_score"]
    out["approved"], out["true_approved"] = decision.approved, user["true_approved"]
    out["feature_error"] = {
        f: round(abs(float(a) - float(b)), 4) if a is not None and b is not None else None
        for f in FEATURE_NAMES
        for a, b in [(checked.cleaned_features.get(f), user["true_features"].get(f))]
        if not (a is None and b is None)
    }

    text = explainer.explain_decision(None, decision)
    shown_ok, _ = validate_explanation(
        text.summary_bn, decision.score, {r.feature for r in decision.reasons}
    )
    out["explanation"] = {
        "source": text.summary_source,
        "drafts_rejected": rejected,
        "shown_violates_guard": not shown_ok,
        "text": text.summary_bn,
    }
    out["usage"] = dict(usage)
    out["seconds"] = round(time.perf_counter() - start, 1)
    return out


def summarise(users: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(users)
    read, true, correct = (sum(u["sms"][k] for u in users) for k in ("read", "true", "correct"))
    fields = [ok for u in users if "bill" in u for ok in u["bill"].values()]
    prompt, completion = (
        sum(u["usage"].get(k, 0) for u in users) for k in ("prompt", "completion")
    )
    per_field = {
        f: round(sum(u["bill"][f] for u in users if "bill" in u) / max(1, len(fields) // 5), 4)
        for f in BILL_FIELDS
    }
    errors = {
        f: [u["feature_error"][f] for u in users if u["feature_error"].get(f) is not None]
        for f in FEATURE_NAMES
    }
    return {
        "sms_precision": round(correct / max(1, read), 4),
        "sms_recall": round(correct / max(1, true), 4),
        "sms_f1": round(2 * correct / max(1, read + true), 4),
        "ocr_field_f1": round(sum(fields) / max(1, len(fields)), 4),
        "ocr_by_field": per_field,
        "decision_agreement": round(sum(u["approved"] == u["true_approved"] for u in users) / n, 4),
        "mean_score_error": round(sum(abs(u["score"] - u["true_score"]) for u in users) / n, 1),
        "max_score_error": max(abs(u["score"] - u["true_score"]) for u in users),
        "explanations_by_ai": sum(u["explanation"]["source"] == "llm" for u in users),
        "explanation_drafts_rejected": sum(len(u["explanation"]["drafts_rejected"]) for u in users),
        "explanation_guard_violations": sum(
            u["explanation"]["shown_violates_guard"] for u in users
        ),
        "ai_calls": sum(u["usage"].get("calls", 0) for u in users),
        "ai_calls_failed": sum(u["usage"].get("failed", 0) for u in users),
        "tokens_per_user": round((prompt + completion) / n),
        "deepseek_price_estimate_usd_per_user": round(
            llm.estimate_cost_usd("deepseek-flash", prompt, 0, completion) / n, 6
        ),
        "seconds_per_user": round(sum(u["seconds"] for u in users) / n, 1),
        "feature_mean_abs_error": {
            f: round(sum(v) / len(v), 4) if v else None for f, v in errors.items()
        },
    }


def targets_met(m: dict[str, Any]) -> dict[str, bool]:
    met = {f"{k} >= {v}": m[k] >= v for k, v in TARGETS.items()}
    met["explanation_guard_violations == 0"] = m["explanation_guard_violations"] == 0
    return met


def markdown(report: dict[str, Any]) -> str:
    m = report["metrics"]
    fields = ", ".join(f"{k} {v:.0%}" for k, v in m["ocr_by_field"].items())
    lines = [
        "# Live AI pipeline evaluation",
        "",
        (
            f"Run {report['run_at']} · chat `{report['chat_model']}` · vision `{report['ocr_model']}` "
            f"via {report['provider']} · {report['cohort_size']} synthetic applicants"
        ),
        "",
        "| Metric | Result | Target |",
        "|---|---|---|",
        f"| SMS transactions F1 (date, amount, direction and type all right) | {m['sms_f1']:.1%} | ≥ 90% |",
        f"| Bill photo fields read correctly | {m['ocr_field_f1']:.1%} | ≥ 90% |",
        f"| Same approve/decline decision as the true data | {m['decision_agreement']:.1%} | ≥ 95% |",
        f"| Explanations shown that break the guard | {m['explanation_guard_violations']} | 0 |",
        f"| Mean / largest score error (300-900) | {m['mean_score_error']} / {m['max_score_error']} | - |",
        f"| Explanations written by AI (the rest use the template) | {m['explanations_by_ai']} of {report['cohort_size']} | - |",
        f"| AI drafts the guard rejected | {m['explanation_drafts_rejected']} | - |",
        f"| Tokens per applicant (measured) | {m['tokens_per_user']:,} | < 50,000 |",
        f"| Time per applicant on this machine | {m['seconds_per_user']} s | - |",
        "",
        f"Bill fields: {fields}.",
        "",
        "## What this does and does not show",
        "",
        "- Messages come in five service styles and three export formats, mixed with adverts, bill",
        "  reminders and OTPs. Two or so per applicant use wording only the language model can read.",
        "- Bill photos are rendered, tilted and slightly blurred, in Bangla and English. They are",
        "  **not real phone photos**; accuracy on real bills is still unmeasured.",
        "- The SMS rules and bill reader were improved on this cohort, so these scores are",
        "  optimistic for message and bill styles that are not in it.",
        "- Agreement compares AI-read data with true data under the same credit model. It does not",
        "  test the credit model.",
        "",
        "| Applicant | Style | SMS right / true / read | Score (true) | Decision |",
        "|---|---|---|---|---|",
    ]
    for u in report["users"]:
        s = u["sms"]
        same = "same" if u["approved"] == u["true_approved"] else "**different**"
        lines.append(
            f"| {u['user_id']} | {u['sms_style']} | {s['correct']} / {s['true']} / {s['read']} "
            f"| {u['score']} ({u['true_score']}) | {same} |"
        )
    return "\n".join(lines) + "\n"


def evaluate_cohort(users: int | None = None, write: bool = True) -> dict[str, Any]:
    if not llm.is_live() or not llm.ai_available():
        raise RuntimeError("Live AI is not available. Run `make ai` or set DEEPSEEK_API_KEY.")
    results = []
    for user in generate_synthetic_cohort()[:users]:
        r = evaluate_user(user)
        results.append(r)
        bill = f"{sum(r['bill'].values())}/5" if "bill" in r else "-"
        print(
            f"{r['user_id']} {r['sms_style']:7} sms {r['sms']} bill {bill} "
            f"score {r['score']} (true {r['true_score']}) {r['explanation']['source']} {r['seconds']}s",
            flush=True,
        )
    ai: Any = llm.get_llm_client()
    metrics = summarise(results)
    report = {
        "evaluation_name": "live_pipeline_20_users",
        "run_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "provider": ai.provider,
        "chat_model": ai.chat_model,
        "ocr_model": ai.ocr_model,
        "ocr_backend": get_active_ocr_backend(),
        "cohort_size": len(results),
        "metrics": metrics,
        "targets_met": targets_met(metrics),
        "users": results,
    }
    if write:
        (HERE / "live_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (HERE / "EVAL_REPORT.md").write_text(markdown(report), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--users", type=int, default=None, help="only the first N, no report file")
    args = parser.parse_args()
    rep = evaluate_cohort(args.users, write=args.users is None)
    print(json.dumps({**rep["metrics"], "targets_met": rep["targets_met"]}, indent=2))
    sys.exit(0 if all(rep["targets_met"].values()) else 1)
