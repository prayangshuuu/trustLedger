"""Bring in bank history through open banking."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, SecretStr

from app.api.deps import DbSession, authorize_user_access
from app.connectors.open_bank import (
    ID_RE,
    OpenBankAuthError,
    OpenBankError,
    fetch_transactions,
)
from app.db.models import User
from app.parsers.sms import Transaction
from app.portal_auth import AuthHeader, KeyHeader
from app.privacy.consent import ConsentMissingError, has_consent

router = APIRouter(prefix="/connect", tags=["Open Banking"])


class OpenBankRequest(BaseModel):
    user_id: str
    bank_id: Annotated[str, Field(pattern=ID_RE)]
    account_id: Annotated[str, Field(pattern=ID_RE)]
    access_token: Annotated[
        SecretStr, Field(description="The borrower's own bank login token. Used once, not stored")
    ]


class OpenBankResponse(BaseModel):
    transactions: list[Transaction]


@router.post(
    "/open-bank", response_model=OpenBankResponse, summary="Read transactions from a bank account"
)
def open_bank(
    payload: OpenBankRequest,
    db: DbSession,
    authorization: AuthHeader = None,
    x_api_key: KeyHeader = None,
) -> OpenBankResponse:
    """Returns transactions to review; send them to POST /upload/confirm to use them."""
    authorize_user_access(payload.user_id, authorization, x_api_key)
    if db.get(User, payload.user_id) is None:
        raise HTTPException(404, "Borrower not found")
    if not has_consent(db, payload.user_id, "bank"):
        raise ConsentMissingError("Bank consent is required")
    db.rollback()  # end the read transaction before a slow request
    token = payload.access_token.get_secret_value()
    if not token.isprintable() or not token.isascii() or not token.strip():
        raise HTTPException(422, "The bank token is not valid")
    try:
        found = fetch_transactions(payload.bank_id, payload.account_id, token)
    except OpenBankAuthError as e:
        raise HTTPException(403, str(e)) from e
    except OpenBankError as e:
        raise HTTPException(503, str(e)) from e
    return OpenBankResponse(transactions=found)
