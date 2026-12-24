"""Bring in bank history through open banking, and shop sales from an M-Pesa till."""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import AfterValidator, BaseModel, Field, SecretStr

from app.api.deps import DbSession, authorize_user_access
from app.connectors.mpesa_till import fetch_till_payments, sample_payments
from app.connectors.open_bank import (
    ID_RE,
    BankAccount,
    OpenBankAuthError,
    OpenBankError,
    fetch_accounts,
    fetch_transactions,
    sample_transactions,
)
from app.db.models import User
from app.parsers.sms import Transaction
from app.portal_auth import AuthHeader, KeyHeader, demo_staff_enabled
from app.privacy.consent import ConsentMissingError, has_consent

router = APIRouter(prefix="/connect", tags=["Open Banking"])


def _clean(token: SecretStr) -> SecretStr:
    value = token.get_secret_value().strip()
    if not value or not value.isprintable() or not value.isascii():
        raise ValueError("The bank token is not valid")
    return SecretStr(value)


class BankUser(BaseModel):
    user_id: str


class BankLogin(BankUser):
    access_token: Annotated[
        SecretStr,
        AfterValidator(_clean),
        Field(description="The borrower's own bank login token. Used for this call, not stored"),
    ]


class OpenBankRequest(BankLogin):
    bank_id: Annotated[str, Field(pattern=ID_RE)]
    account_id: Annotated[str, Field(pattern=ID_RE)]


class TillRequest(BankLogin):
    short_code: Annotated[str, Field(pattern=r"^[0-9]{5,7}$", description="Till or paybill number")]


class OpenBankResponse(BaseModel):
    transactions: list[Transaction]


class BankAccounts(BaseModel):
    accounts: list[BankAccount]


def _borrower(db: DbSession, user_id: str, auth: str | None, key: str | None) -> User:
    authorize_user_access(user_id, auth, key)
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "Borrower not found")
    if not has_consent(db, user_id, "bank"):
        raise ConsentMissingError("Bank consent is required")
    return user


def _demo_only(user: User) -> None:
    from app.demo_seed import demo_login_fingerprints

    if not demo_staff_enabled() or user.phone_hash not in demo_login_fingerprints():
        raise HTTPException(404, "The sample account is for demo borrowers only")


def _ask_bank[T](db: DbSession, call: Callable[[], T]) -> T:
    db.rollback()  # end the read transaction before a slow request
    try:
        return call()
    except OpenBankAuthError as e:
        raise HTTPException(403, str(e)) from e
    except OpenBankError as e:
        raise HTTPException(503, str(e)) from e


@router.post(
    "/open-bank/accounts", response_model=BankAccounts, summary="List the borrower's bank accounts"
)
def open_bank_accounts(
    payload: BankLogin, db: DbSession, authorization: AuthHeader = None, x_api_key: KeyHeader = None
) -> BankAccounts:
    _borrower(db, payload.user_id, authorization, x_api_key)
    token = payload.access_token.get_secret_value()
    return BankAccounts(accounts=_ask_bank(db, lambda: fetch_accounts(token)))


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
    _borrower(db, payload.user_id, authorization, x_api_key)
    token = payload.access_token.get_secret_value()
    return OpenBankResponse(
        transactions=_ask_bank(
            db, lambda: fetch_transactions(payload.bank_id, payload.account_id, token)
        )
    )


@router.post(
    "/open-bank/sample", response_model=OpenBankResponse, summary="Sample bank account for demos"
)
def open_bank_sample(
    payload: BankUser, db: DbSession, authorization: AuthHeader = None, x_api_key: KeyHeader = None
) -> OpenBankResponse:
    """Made-up transactions, only for the one-click demo borrowers."""
    _demo_only(_borrower(db, payload.user_id, authorization, x_api_key))
    return OpenBankResponse(transactions=sample_transactions())


@router.post(
    "/mpesa-till", response_model=OpenBankResponse, summary="Read sales from an M-Pesa till"
)
def mpesa_till(
    payload: TillRequest,
    db: DbSession,
    authorization: AuthHeader = None,
    x_api_key: KeyHeader = None,
) -> OpenBankResponse:
    """Customer payments of the last 48 hours; send them to POST /upload/confirm to use them."""
    _borrower(db, payload.user_id, authorization, x_api_key)
    token = payload.access_token.get_secret_value()
    return OpenBankResponse(
        transactions=_ask_bank(db, lambda: fetch_till_payments(payload.short_code, token))
    )


@router.post(
    "/mpesa-till/sample", response_model=OpenBankResponse, summary="Sample M-Pesa till for demos"
)
def mpesa_till_sample(
    payload: BankUser, db: DbSession, authorization: AuthHeader = None, x_api_key: KeyHeader = None
) -> OpenBankResponse:
    """Made-up sales, only for the one-click demo borrowers."""
    _demo_only(_borrower(db, payload.user_id, authorization, x_api_key))
    return OpenBankResponse(transactions=sample_payments())
