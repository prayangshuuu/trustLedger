"""Generative help around a decision: borrower Q&A, reviewer briefs and portfolio insights.

These features explain stored results. They never write to a score, status or threshold.
"""

import re
import unicodedata
from typing import Any, Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.prompts import load_prompt
from app.config import get_settings
from app.core.validation import APPROVAL_PROMISE_RE
from app.db.models import Application, AuditLog, DecisionRecord
from app.llm.client import AIUnavailableError, get_llm_client, register_mock_task
from app.privacy.redaction import redact_pii
from app.rag.retrieve import retrieve

NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
FREE_INTEGERS = 10  # "2 of 3 factors" is wording, not a statistic


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1000)


class Source(BaseModel):
    title: str
    url: str


class AssistantReply(BaseModel):
    answer: str
    off_topic: bool = False
    sources: list[Source] = Field(default_factory=list)


class _Answer(BaseModel):
    answer: str = Field(min_length=1)
    off_topic: bool = False
    used_sources: list[int] = Field(default_factory=list)


class CaseBrief(BaseModel):
    summary: str = Field(min_length=1)
    strengths: list[str]
    concerns: list[str]
    questions: list[str]


class PortfolioInsights(BaseModel):
    headline: str = Field(min_length=1)
    findings: list[str]
    actions: list[str]


register_mock_task("borrower_assistant", lambda _s, _u: {"answer": "Mock answer"})
register_mock_task(
    "case_brief",
    lambda _s, _u: {"summary": "Mock brief", "strengths": [], "concerns": [], "questions": []},
)
register_mock_task(
    "portfolio_insights", lambda _s, _u: {"headline": "Mock insight", "findings": [], "actions": []}
)

SAFE_ANSWER = {
    "bn": "আমি অনুমোদনের বিষয়ে কোনো নিশ্চয়তা দিতে পারি না। আপনার স্কোরের কারণ বা উন্নতির উপায় নিয়ে প্রশ্ন করতে পারেন।",
    "en": "I can't promise an outcome. You can ask me what shaped your score or how to improve it.",
}

# Fairness questions get this reviewed answer: small models tend to deny that groups matter at all
FAIRNESS_ANSWER = {
    "bn": "আপনার লিঙ্গ বা এলাকা স্কোর বদলায় না। তবে অনুমোদনের ন্যূনতম স্কোর গ্রাম ও শহরের নারী ও পুরুষের জন্য আলাদাভাবে ঠিক করা হয়, যাতে প্রতিটি দল ন্যায্য সুযোগ পায়। তাই এগুলো অনুমোদনের সিদ্ধান্তে প্রভাব ফেলতে পারে। আপনার ক্ষেত্রে ফল বদলেছে কি না, তা আমি বলতে পারি না।",
    "en": "Your gender and area do not change your score. The minimum score for approval is set separately for women and men in rural and urban areas, so that each group gets a fair chance. That means they can affect the approval decision. I can't tell whether they changed your result.",
}
SINGLE_CUTOFF_ANSWER = {
    "bn": "আপনার লিঙ্গ বা এলাকা স্কোর বদলায় না, আর অনুমোদনের ন্যূনতম স্কোর সবার জন্য একই।",
    "en": "Your gender and area do not change your score, and the minimum score for approval is the same for everyone.",
}


def fairness_answer(lang: str) -> str:
    return (SINGLE_CUTOFF_ANSWER if get_settings().SINGLE_CUTOFF else FAIRNESS_ANSWER)[lang]


_GROUP_RE = re.compile(
    r"\b(gender|sex|wom[ae]n|female|male|m[ae]n|girl|rural|urban|village|city|area)\b"
    r"|নারী|মহিলা|পুরুষ|মেয়ে(?!র)|লিঙ্গ|গ্রাম(?!ীণ ?(ব্যাংক|ফোন))|শহর|এলাকা",
    re.IGNORECASE,
)
_EFFECT_RE = re.compile(
    r"\b(affect\w*|effect\w*|because|lower\w*|reject\w*|den(y|ied)|unfair\w*|fair\w*|bias\w*"
    r"|discriminat\w*|approv\w*|matter\w*|differen\w*|cut-?offs?|treat\w*)\b"
    r"|প্রভাব|কারণে|বলে|বৈষম্য|অনুমোদন|প্রত্যাখ্যা|বাতিল|ন্যায্য|আলাদা|পার্থক্য",
    re.IGNORECASE,
)


def is_fairness_question(text: str) -> bool:
    """True when a text is about how gender or area bears on the decision."""
    text = unicodedata.normalize("NFC", text)
    return bool(_GROUP_RE.search(text) and _EFFECT_RE.search(text))


def _escape(text: str) -> str:
    return text.replace("<", "‹").replace(">", "›")


def _numbers(text: str) -> set[float]:
    return {float(n.replace(",", "")) for n in NUMBER_RE.findall(text)}


def unsupported_numbers(text: str, facts: str) -> set[float]:
    """Numbers a model wrote that do not appear in the facts it was given."""
    known = _numbers(facts)
    return {n for n in _numbers(text) - known if not (n.is_integer() and 0 <= n <= FREE_INTEGERS)}


def _grounded[T: BaseModel](task: str, tag: str, facts: str, schema: type[T]) -> T:
    """Generate a report whose every number exists in the facts; one correction, then refuse."""
    messages = [
        {"role": "system", "content": load_prompt(task)},
        {"role": "user", "content": f"<{tag}>\n{facts}\n</{tag}>"},
    ]
    for _ in range(2):
        try:
            result = schema.model_validate(
                get_llm_client().chat(messages, schema=schema, temperature=0.1)
            )
        except AIUnavailableError:
            raise
        except Exception as e:
            raise AIUnavailableError(f"{task} failed: {type(e).__name__}") from e
        text = result.model_dump_json()
        invented = unsupported_numbers(text, facts)
        if not invented:
            return result
        messages = [
            *messages[:2],
            {"role": "assistant", "content": text},
            {
                "role": "user",
                "content": f"These numbers are not in the facts: {sorted(invented)}. "
                "Rewrite using only numbers copied from the facts.",
            },
        ]
    raise AIUnavailableError(f"{task} could not produce a grounded answer")


# ---- facts given to the model (no group, gender, region, division or threshold) -------------


def _pct(value: Any) -> str:
    return "unknown" if value is None else f"{float(value) * 100:.0f}%"


def _feature_lines(features: dict[str, Any]) -> list[str]:
    def num(key: str, unit: str = "") -> str:
        value = features.get(key)
        return "unknown" if value is None else f"{float(value):.0f}{unit}"

    home = features.get("sends_money_home")
    ratio = features.get("loan_to_income")
    return [
        f"Average monthly inflow: {num('monthly_inflow_bdt', ' BDT')}",
        f"Income volatility: {_pct(features.get('income_volatility'))}",
        f"Wallet history: {num('months_on_wallet', ' months')}",
        f"Transactions per month: {num('txn_per_month')}",
        f"Bills paid on time: {_pct(features.get('bills_on_time'))}",
        f"Recharge regularity: {_pct(features.get('recharge_regularity'))}",
        f"Savings ratio: {_pct(features.get('savings_ratio'))}",
        f"Sends money to family: {'unknown' if home is None else 'yes' if home else 'no'}",
        f"Bhorsha interview score: {num('bhorsha_score', ' of 100')}",
        "Loan to monthly income: " + ("unknown" if ratio is None else f"{float(ratio):.2f} times"),
    ]


def _decision_facts(
    db: Session, decision: DecisionRecord, english: bool
) -> tuple[list[str], dict[str, Any]]:
    app = db.get(Application, decision.application_id) if decision.application_id else None
    audit = db.scalars(
        select(AuditLog).where(
            AuditLog.entity_type == "decision", AuditLog.entity_id == decision.id
        )
    ).first()
    details = audit.details if audit else {}
    key = "label" if english else "text"
    factors = {
        kind: ", ".join(r[key] for r in decision.reasons if r["kind"] == kind) or "none"
        for kind in ("good", "bad")
    }
    lines = [
        f"Score: {decision.score} on a scale of 300 to 900 (band: {decision.band})",
        f"Status: {(app.status if app else 'scored').replace('_', ' ')}",
        f"Requested amount: {f'{app.amount_bdt:.0f} BDT' if app else 'unknown'}",
        f"Factors that raised the score: {factors['good']}",
        f"Factors that lowered the score: {factors['bad']}",
        *_feature_lines(details.get("features") or {}),
    ]
    return lines, details


# ---- features ------------------------------------------------------------------------------


def answer_borrower(
    db: Session, user_id: str, question: str, history: list[ChatTurn], lang: Literal["bn", "en"]
) -> AssistantReply:
    """Answer a borrower's question from their latest assessment and the knowledge base."""
    if is_fairness_question(question):
        return AssistantReply(answer=fairness_answer(lang))
    decision = db.scalars(
        select(DecisionRecord)
        .where(DecisionRecord.user_id == user_id)
        .order_by(DecisionRecord.created_at.desc())
    ).first()
    if decision:
        lines, _ = _decision_facts(db, decision, english=lang == "en")
        facts = "\n".join([*lines, "Improvement tips: " + "; ".join(decision.tips or ["none"])])
    else:
        facts = "The borrower has no assessment yet."
    hits = retrieve(db, question, k=3)
    knowledge = (
        "\n".join(f"[{i}] {h.title}: {h.content[:700]}" for i, h in enumerate(hits, 1)) or "none"
    )
    db.rollback()  # end the read transaction before a slow model call

    prompt = load_prompt("borrower_assistant")
    if get_settings().SINGLE_CUTOFF:
        prompt = re.sub(
            r"(?m)^- If asked about gender or area:.*$",
            f"- If asked about gender or area: {SINGLE_CUTOFF_ANSWER['en']}",
            prompt,
        )
    messages = [{"role": "system", "content": prompt}]
    messages += [{"role": t.role, "content": redact_pii(_escape(t.content))} for t in history[-4:]]
    messages.append(
        {
            "role": "user",
            "content": f"<assessment>\n{facts}\n</assessment>\n<knowledge>\n{knowledge}\n</knowledge>\n"
            f"<language>{'Bangla' if lang == 'bn' else 'English'}</language>\n"
            f"<question>{redact_pii(_escape(question))}</question>",
        }
    )
    try:
        reply = _Answer.model_validate(
            get_llm_client().chat(messages, schema=_Answer, temperature=0.2)
        )
    except AIUnavailableError:
        raise
    except Exception as e:
        raise AIUnavailableError(f"assistant failed: {type(e).__name__}") from e
    if APPROVAL_PROMISE_RE.search(reply.answer):
        return AssistantReply(answer=SAFE_ANSWER[lang])
    if is_fairness_question(reply.answer):
        return AssistantReply(answer=fairness_answer(lang))
    used = [hits[i - 1] for i in reply.used_sources if 1 <= i <= len(hits)]
    sources = {h.title: Source(title=h.title, url=h.source_url) for h in used}
    return AssistantReply(
        answer=re.sub(r"\s*\[[\d,\s]*\]|\s+(?=[.,।])", "", reply.answer).strip(),
        off_topic=reply.off_topic,
        sources=[] if reply.off_topic else list(sources.values())[:2],
    )


def case_brief(db: Session, decision: DecisionRecord) -> CaseBrief:
    lines, details = _decision_facts(db, decision, english=True)
    quality = details.get("data_quality") or {}
    lines += [
        f"Data confidence: {_pct(quality.get('confidence'))}",
        f"Data-quality flags: {', '.join(quality.get('flags') or []).replace('_', ' ') or 'none'}",
    ]
    db.rollback()
    return _grounded("case_brief", "case", "\n".join(lines), CaseBrief)


def portfolio_insights(overview: dict[str, Any], groups: dict[str, Any]) -> PortfolioInsights:
    lift = overview["inclusion"]
    names = {"F": "women", "M": "men"}
    lines = [
        f"Decisions: {overview['decisions']}",
        f"Applications: {overview['applications']}, waiting for human review: {overview['needs_review']}",
        f"Approval rate: {overview['approval_rate'] * 100:.1f}%",
        f"Average score: {overview['avg_score']}",
        "Decisions by band: " + ", ".join(f"{b} {c}" for b, c in overview["by_band"].items()),
        f"Repayments recorded: {overview['repayments']}, on time: {overview['repayment_rate'] * 100:.1f}%",
        f"Approval rate under the bank rule: {lift['bank_rule_approval_rate'] * 100:.1f}%",
        f"Applicants approved here that the bank rule rejects: {lift['newly_included_count']}",
        f"Approval gap between groups: {overview['approval_rate_gap'] * 100:.1f} percentage points",
        f"Approval gap limit: 5.0 percentage points; {'within' if overview['fairness_ok'] else 'over'} the limit",
    ]
    for key, m in groups.items():
        sex, _, area = key.partition("_")
        lines.append(
            f"Group {area} {names.get(sex, sex)}: {m.count} decisions, "
            f"{m.approval_rate * 100:.1f}% approved"
        )
    return _grounded("portfolio_insights", "portfolio", "\n".join(lines), PortfolioInsights)
