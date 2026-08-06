"""Create a demo account for live-demo purposes, with some pre-existing progress
so a fresh demo doesn't start at zero.

Idempotent: if the user already exists (matched by email), prints a message
and exits without error.

Run from `backend/` with:
    python -m scripts.seed_demo_user
"""

from __future__ import annotations

from datetime import date

from app.core.security import hash_password
from app.db import SessionLocal
from app.models.user import User

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "Demo1234!"
DEMO_DISPLAY_NAME = "Demo Learner"


def main() -> None:
    session = SessionLocal()
    try:
        existing = session.query(User).filter(User.email == DEMO_EMAIL).one_or_none()
        if existing is not None:
            print(f"Demo user '{DEMO_EMAIL}' already exists (id={existing.id}) - nothing to do.")
            return

        user = User(
            email=DEMO_EMAIL,
            password_hash=hash_password(DEMO_PASSWORD),
            display_name=DEMO_DISPLAY_NAME,
            current_streak=3,
            longest_streak=5,
            total_xp=150,
            last_active_date=date.today(),
        )
        session.add(user)
        session.commit()

        print(f"Created demo user '{DEMO_EMAIL}' (id={user.id}) with display_name='{DEMO_DISPLAY_NAME}'.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
