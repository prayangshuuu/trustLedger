"""Real user multi-source upload and review endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select

from app.api.deps import DbSession, authorize_user_access
from app.config import get_settings
from app.core.validation import (
    DataQualityBlock,
    compute_feature_hash,
    validate_features_before_scoring,
)
from app.db.models import FeatureSnapshot, User
from app.llm.client import ai_available
from app.parsers.features import extract_features
from app.parsers.sms import (
    Transaction,
    extract_records,
    parse_sms_batch,
)
from app.parsers.wallet_statement import StatementError, StatementPasswordError, parse_statement
from app.privacy.consent import ConsentMissingError, has_consent
from app.schemas.upload import (
    ConfirmUploadRequest,
    ConfirmUploadResponse,
    UploadSmsResponse,
)

logger = logging.getLogger("trustledger.upload")

from app.portal_auth import AuthHeader, KeyHeader

router = APIRouter(prefix="/upload", tags=["Real User Upload"])

MAX_SMS_FILE_BYTES = 10_000_000  # 10 MB limit


def _parsed(transactions: list[Transaction], messages: int) -> UploadSmsResponse:
    months_covered = 0.0
    if len(transactions) >= 2:
        date_min = min(t.date for t in transactions)
        date_max = max(t.date for t in transactions)
        months_covered = round(max(0.1, (date_max - date_min).days / 30.4375), 1)

    low_confidence_count = sum(1 for t in transactions if t.confidence < 0.70)

    return UploadSmsResponse(
        transactions=transactions,
        total_messages_parsed=messages,
        low_confidence_count=low_confidence_count,
        months_covered=months_covered,
    )


@router.post(
    "/sms",
    response_model=UploadSmsResponse,
    summary="Upload and Parse SMS Export or Pasted Text (In-Memory Only)",
)
async def upload_sms(
    request: Request,
    db: DbSession,
) -> UploadSmsResponse:
    """Ingest SMS export or pasted text, redact PII, and extract transactions in memory for review.

    Strict compliance: Raw SMS text is NEVER stored in database or persistent logs.
    """
    content_type = request.headers.get("content-type", "")
    user_id = ""
    raw_text: str | None = None
    file_bytes: bytes | None = None
    filename: str | None = None

    if "application/json" in content_type:
        body = await request.json()
        user_id = str(body.get("user_id") or "")
        raw_text = body.get("raw_text")
    else:
        form = await request.form()
        user_id = str(form.get("user_id") or "")
        raw_text_val = form.get("raw_text")
        if isinstance(raw_text_val, str):
            raw_text = raw_text_val
        upload_item = form.get("file")
        if upload_item is not None and hasattr(upload_item, "read"):
            filename = getattr(upload_item, "filename", None)
            file_bytes = await upload_item.read(MAX_SMS_FILE_BYTES + 1)

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing required field 'user_id'.",
        )

    authorize_user_access(
        user_id, request.headers.get("authorization"), request.headers.get("x-api-key")
    )
    user = db.scalars(select(User).where(User.id == user_id)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Applicant user '{user_id}' not found.",
        )

    # Granular consent check
    if not has_consent(db, user_id, "sms"):
        raise ConsentMissingError(
            f"Applicant '{user_id}' lacks active consent for SMS processing (sms)."
        )

    content: str | bytes = ""
    if file_bytes is not None and len(file_bytes) > 0:
        if len(file_bytes) > MAX_SMS_FILE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="SMS export file exceeds 10 MB limit.",
            )
        content = file_bytes
    elif raw_text and raw_text.strip():
        content = raw_text.strip()
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide an SMS export file (.txt, .csv, .xml) or paste SMS text.",
        )

    records = extract_records(content, filename=filename)
    if not records:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid SMS messages found in the uploaded content.",
        )

    # In-memory parsing only - raw messages are never persisted
    # Model calls take seconds, so they run off the event loop
    use_ai = get_settings().DEMO_MODE or await run_in_threadpool(ai_available)
    transactions = await run_in_threadpool(
        parse_sms_batch,
        [r.body for r in records],
        use_llm_fallback=use_ai,
        received_at=[r.received_at for r in records],
    )
    if not transactions:
        raise HTTPException(422, "No supported transactions were found in this export")

    return _parsed(transactions, len(records))


@router.post(
    "/bkash-statement", response_model=UploadSmsResponse, include_in_schema=False
)  # app 1.2
@router.post(
    "/statement",
    response_model=UploadSmsResponse,
    summary="Read a bKash or Nagad Statement PDF (In-Memory Only)",
)
def upload_statement(
    db: DbSession,
    user_id: Annotated[str, Form()],
    file: Annotated[UploadFile, File(description="The statement PDF from the wallet app")],
    password: Annotated[str, Form(max_length=64)] = "",
    authorization: AuthHeader = None,
    x_api_key: KeyHeader = None,
) -> UploadSmsResponse:
    """Transactions to review. The file, its password, names and phone numbers are not stored."""
    authorize_user_access(user_id, authorization, x_api_key)
    if db.get(User, user_id) is None:
        raise HTTPException(404, "Borrower not found")
    if not has_consent(db, user_id, "sms"):
        raise ConsentMissingError("Consent for wallet transactions is required")
    data = file.file.read(MAX_SMS_FILE_BYTES + 1)
    if len(data) > MAX_SMS_FILE_BYTES:
        raise HTTPException(413, "The statement is larger than 10 MB")
    try:
        transactions = parse_statement(data, password.strip())
    except StatementPasswordError as e:
        raise HTTPException(423, str(e)) from e
    except StatementError as e:
        raise HTTPException(422, str(e)) from e
    return _parsed(transactions, len(transactions))


@router.post(
    "/confirm",
    response_model=ConfirmUploadResponse,
    summary="Confirm Reviewed Data, Validate AI Outputs, and Persist Snapshot",
)
def confirm_upload(
    payload: ConfirmUploadRequest,
    db: DbSession,
    authorization: AuthHeader = None,
    x_api_key: KeyHeader = None,
) -> ConfirmUploadResponse:
    """Validate user-reviewed transactions and documents, extract credit features, and store snapshot."""
    authorize_user_access(payload.user_id, authorization, x_api_key)
    user = db.scalars(select(User).where(User.id == payload.user_id)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Applicant user '{payload.user_id}' not found.",
        )

    if (
        payload.transactions
        and not has_consent(db, user.id, "sms")
        and not has_consent(db, user.id, "bank")
    ):
        raise ConsentMissingError("Transaction consent is required")
    if payload.bill_records and not (
        has_consent(db, user.id, "bills") or has_consent(db, user.id, "ocr")
    ):
        raise ConsentMissingError("Bill consent is required")
    if not payload.transactions and not payload.bill_records:
        raise HTTPException(422, "Add a transaction or bill before confirming")

    previous = db.scalars(
        select(FeatureSnapshot)
        .where(FeatureSnapshot.user_id == user.id)
        .order_by(FeatureSnapshot.created_at.desc())
    ).first()

    # Extract features from confirmed data
    txs = payload.transactions
    bills = payload.bill_records or None

    extraction = extract_features(
        transactions=txs,
        requested_amount_bdt=payload.requested_amount_bdt,
        default_due_day=payload.default_due_day,
        ocr_bills=bills,
        farm=((previous.insights if previous else None) or {}).get("farm")
        if has_consent(db, user.id, "farm")
        else None,
    )
    if previous:  # new records do not undo a finished interview
        extraction.features["bhorsha_score"] = previous.features.get("bhorsha_score")
    if all(value is None for value in extraction.features.values()):
        # e.g. only a shop receipt, or an unpaid bill that is not due yet: nothing to score
        return ConfirmUploadResponse(
            features=extraction.features,
            data_quality=DataQualityBlock(
                sources_used=["documents"],
                flags=["no_usable_features"],
                confidence=0.5,
                notes_bn=["এই তথ্য থেকে স্কোর হিসাব করা যায়নি, ভরসা মূল্যায়ন প্রয়োজন।"],
                notes_en=["This data is not enough for a score, so the Bhorsha chat is needed."],
            ),
            feature_hash=compute_feature_hash(extraction.features),
            needs_bhorsha=True,
            months_on_wallet=extraction.months_on_wallet,
            can_apply=False,
            validation_flags=["no_usable_features"],
        )

    # Run AI output validator (range check, OOD check, sufficiency, cross-checks)
    tx_dicts = [t.model_dump() for t in txs]
    val_result = validate_features_before_scoring(
        extraction.features,
        raw_sources={"transactions": tx_dicts, "documents": bills or []},
        enforce_sufficiency=False,
    )

    feature_hash = compute_feature_hash(val_result.cleaned_features)

    # Persist validated features snapshot (non-raw features only)
    sources = []
    if txs:
        sources.append(f"sms:{len(txs)}_txs")
    if bills:
        sources.append(f"ocr:{len(bills)}_bills")
    source_summary = ", ".join(sources) if sources else "user_confirmed"

    snapshot = FeatureSnapshot(
        user_id=user.id,
        features=val_result.cleaned_features,
        insights=extraction.insights,
        source_summary=source_summary[:255],
    )
    db.add(snapshot)
    db.commit()

    needs_bhorsha = bool(extraction.needs_bhorsha or val_result.data_quality.months_covered < 3.0)
    can_apply = bool(val_result.valid and not needs_bhorsha)

    return ConfirmUploadResponse(
        features=val_result.cleaned_features,
        data_quality=val_result.data_quality,
        feature_hash=feature_hash,
        needs_bhorsha=needs_bhorsha,
        months_on_wallet=extraction.months_on_wallet,
        can_apply=can_apply,
        validation_flags=val_result.flags,
        business=extraction.insights["business"],
    )
