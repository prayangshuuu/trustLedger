"""Provision or rotate an administrator from the deployment shell."""

import argparse
from getpass import getpass

from sqlalchemy import delete, select

from app.api.routers.portal import StaffCreate
from app.db.models import PortalAccount, PortalSession
from app.db.session import get_session_factory
from app.portal_auth import password_hash


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    args = parser.parse_args()
    password = getpass("Administrator password: ")
    if password != getpass("Confirm password: "):
        parser.error("Passwords do not match")
    payload = StaffCreate(username=args.username, password=password, role="admin")
    with get_session_factory()() as db:
        account = db.scalar(select(PortalAccount).where(PortalAccount.username == payload.username))
        if account and account.role != "admin":
            parser.error("Username belongs to an existing non-administrator account")
        digest = password_hash(payload.password)
        if account:
            account.password_hash = digest
            account.active = True
            db.execute(delete(PortalSession).where(PortalSession.account_id == account.id))
        else:
            db.add(PortalAccount(username=payload.username, password_hash=digest, role="admin"))
        db.commit()
    print("Administrator access is ready.")


if __name__ == "__main__":
    main()
