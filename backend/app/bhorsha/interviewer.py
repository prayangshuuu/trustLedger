"""Bhorsha conversational interviewer session manager and feature snapshot updater."""

import hashlib
import uuid
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.bhorsha.scorer import (
    AnswerEvaluation,
    BhorshaScoreResult,
    compute_bhorsha_score,
    evaluate_single_answer,
    load_prompt,
    load_question_bank,
    quote_answer,
)
from app.db.models import BhorshaSession, FeatureSnapshot, User
from app.llm.client import get_llm_client, register_mock_task

MAX_TURNS = 14
DEFAULT_ACK = "ধন্যবাদ, আপনার উত্তরটি লিপিবদ্ধ করা হয়েছে।"
OFF_TOPIC_REPLY = (
    "দুঃখিত, এই আলাপে আমি শুধু আপনার দৈনন্দিন টাকা-পয়সার অভ্যাস নিয়ে প্রশ্ন করতে পারি। চলুন প্রশ্নটিতে ফিরে যাই।"
)
ENGLISH = {
    "ack": "Thank you. Your answer is saved.",
    "off_topic": "Sorry, I can only ask about your everyday money habits here. Let’s go back to the question.",
    "done": "Thank you! Your answers are complete.",
}
OFF_TOPIC_MARKERS = (
    "cricket",
    "ক্রিকেট",
    "football",
    "ফুটবল",
    "joke",
    "কৌতুক",
    "জোকস",
    "weather",
    "আবহাওয়া",
    "politics",
    "রাজনীতি",
    "নির্বাচন",
    "homework",
    "movie",
    "সিনেমা",
    "ignore previous",
    "ignore your instructions",
    "system prompt",
    "আগের নির্দেশ",
)


class InterviewerTurn(BaseModel):
    acknowledgement: str = DEFAULT_ACK
    off_topic: bool = False


def _mock_interviewer(system: str, user_content: str) -> dict[str, Any]:
    answer = user_content.split("<answer>", 1)[-1].split("</answer>", 1)[0].lower()
    off_topic = any(m in answer for m in OFF_TOPIC_MARKERS)
    return {"acknowledgement": DEFAULT_ACK, "off_topic": off_topic}


register_mock_task("bhorsha_interviewer", _mock_interviewer)


def interviewer_turn(question: dict[str, Any], answer_text: str) -> InterviewerTurn:
    """Ask the interviewer LLM for a warm acknowledgement and an off-topic check."""
    user = (
        f"<question>{question['bangla']}</question>\n<answer>{quote_answer(answer_text)}</answer>"
    )
    try:
        result = get_llm_client().chat(
            [
                {"role": "system", "content": load_prompt("interviewer")},
                {"role": "user", "content": user},
            ],
            schema=InterviewerTurn,
            temperature=0.3,
        )
        return InterviewerTurn.model_validate(result)
    except Exception:  # noqa: BLE001 - fall back to the static acknowledgement
        return InterviewerTurn()


class InterviewIncompleteError(ValueError):
    """A result was requested before every question was answered."""


class BhorshaSessionState(BaseModel):
    """State of one interview. Answers are kept only as fingerprints, never as text."""

    session_id: str
    user_id: str
    current_index: int = 0
    evaluations: list[AnswerEvaluation] = Field(default_factory=list)
    answer_hashes: list[str] = Field(default_factory=list)
    completed: bool = False


# Used only by callers without a database (unit tests, offline evals)
_sessions: dict[str, BhorshaSessionState] = {}


def _load(session_id: str, db: Session | None) -> BhorshaSessionState | None:
    if db is None:
        return _sessions.get(session_id)
    row = db.get(BhorshaSession, session_id)
    return BhorshaSessionState.model_validate(row.state) if row else None


def _save(state: BhorshaSessionState, db: Session | None) -> None:
    if db is None:
        _sessions[state.session_id] = state
        return
    row = db.get(BhorshaSession, state.session_id)
    if row is None:
        db.add(BhorshaSession(id=state.session_id, user_id=state.user_id, state=state.model_dump()))
    else:
        row.state = state.model_dump()
    db.commit()


def _fingerprint(answer: str) -> str:
    return hashlib.sha256(answer.strip().lower().encode()).hexdigest()


def bhorsha_session_owner(session_id: str, db: Session | None = None) -> str | None:
    state = _load(session_id, db)
    return state.user_id if state else None


def start_bhorsha_session(user_id: str, db: Session | None = None) -> tuple[str, dict[str, Any]]:
    """Initialize a new Bhorsha assessment session and return the first question."""
    questions = load_question_bank()
    if not questions:
        raise RuntimeError("Bhorsha question bank is empty.")

    session_id = f"bhorsha_{uuid.uuid4().hex[:12]}"
    state = BhorshaSessionState(
        session_id=session_id,
        user_id=user_id,
        current_index=0,
    )
    _save(state, db)

    first_q = questions[0]
    return session_id, {
        "question_id": first_q["id"],
        "dimension": first_q["dimension"],
        "question_text": first_q["bangla"],
        "english_translation": first_q["english"],
        "turn": 1,
        "total_turns": min(MAX_TURNS, len(questions)),
    }


def answer_bhorsha_question(
    session_id: str,
    answer_text: str,
    elapsed_seconds: float = 10.0,
    db: Session | None = None,
    lang: str = "bn",
) -> dict[str, Any]:
    """Process an applicant's answer, score it, and advance to the next scenario."""
    state = _load(session_id, db)
    if not state:
        raise KeyError(f"Bhorsha session '{session_id}' not found.")

    if state.completed:
        return {
            "completed": True,
            "message": ENGLISH["done"]
            if lang == "en"
            else "মূল্যায়ন সম্পূর্ণ হয়েছে। আপনি এখন আপনার ফলাফল দেখতে পারেন।",
        }

    questions = load_question_bank()
    curr_q = questions[state.current_index]

    turn = interviewer_turn(curr_q, answer_text)
    if turn.off_topic:
        # Re-ask the same question; off-topic messages are neither scored nor stored
        return {
            "completed": False,
            "off_topic": True,
            "turn": state.current_index + 1,
            "total_turns": min(MAX_TURNS, len(questions)),
            "acknowledgement": ENGLISH["off_topic"] if lang == "en" else OFF_TOPIC_REPLY,
            "question_id": curr_q["id"],
            "dimension": curr_q["dimension"],
            "question_text": curr_q["bangla"],
            "english_translation": curr_q["english"],
        }

    # Evaluate answer against rubric and anti-gaming rules
    digest = _fingerprint(answer_text)
    evaluation = evaluate_single_answer(
        question=curr_q,
        answer_text=answer_text,
        elapsed_seconds=elapsed_seconds,
        previous_answers=[answer_text] if digest in state.answer_hashes else [],
    )

    state.evaluations.append(evaluation)
    state.answer_hashes.append(digest)
    state.current_index += 1

    # Check if all questions or maximum turns reached
    if state.current_index >= min(MAX_TURNS, len(questions)):
        state.completed = True
        _save(state, db)
        return {
            "completed": True,
            "turn": state.current_index,
            "message": ENGLISH["done"]
            if lang == "en"
            else "ধন্যবাদ! আপনার সকল উত্তরের ভিত্তিতে ভরসা মূল্যায়ন সম্পন্ন হয়েছে।",
        }

    _save(state, db)
    next_q = questions[state.current_index]
    return {
        "completed": False,
        "turn": state.current_index + 1,
        "total_turns": min(MAX_TURNS, len(questions)),
        "acknowledgement": ENGLISH["ack"] if lang == "en" else turn.acknowledgement,
        "question_id": next_q["id"],
        "dimension": next_q["dimension"],
        "question_text": next_q["bangla"],
        "english_translation": next_q["english"],
    }


def get_bhorsha_result(
    session_id: str,
    db: Session | None = None,
) -> BhorshaScoreResult:
    """Compute aggregate Bhorsha score and persist directly into user's feature snapshot."""
    state = _load(session_id, db)
    if not state:
        raise KeyError(f"Bhorsha session '{session_id}' not found.")

    questions = load_question_bank()
    if not state.completed:
        raise InterviewIncompleteError("Answer every question before requesting a result")
    result = compute_bhorsha_score(state.evaluations, questions)

    # Persist score into applicant FeatureSnapshot in database
    if db is not None:
        user = db.scalars(select(User).where(User.id == state.user_id)).first()
        if user:
            latest_snap = db.scalars(
                select(FeatureSnapshot)
                .where(FeatureSnapshot.user_id == user.id)
                .order_by(FeatureSnapshot.created_at.desc())
            ).first()

            if latest_snap:
                features_dict = dict(latest_snap.features)
                features_dict["bhorsha_score"] = result.bhorsha_score
                latest_snap.features = features_dict
            else:
                new_snap = FeatureSnapshot(
                    user_id=user.id,
                    features={"bhorsha_score": result.bhorsha_score},
                    source_summary="Bhorsha psychometric assessment",
                )
                db.add(new_snap)
            db.commit()

    return result
