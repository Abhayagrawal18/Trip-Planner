"""Authentication logic: password hashing + opaque session tokens.

Deliberately free of any Streamlit imports so it can be unit-tested and reused.
The cookie *widget* lives in the frontend; this module only mints/validates the
opaque session token that the cookie carries.

Security model:
- Passwords hashed with bcrypt (per-user salt); never stored or logged in plaintext.
- Session cookie holds an opaque random token; only its sha256 is stored server-side
  (`sessions.token_hash`), so a DB leak does not reveal usable tokens.
- Sessions expire (`SESSION_TTL_DAYS`) and are revocable on logout.
"""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt

import db

SESSION_TTL_DAYS = 7
COOKIE_NAME = "trip_planner_session"
MIN_USERNAME_LEN = 3
MIN_PASSWORD_LEN = 8


# ── Password hashing ────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


# ── Signup / login ──────────────────────────────────────────────────────────────

def signup(username: str, password: str) -> tuple[bool, str]:
    """Validate + create a user (with a fresh persistent thread_id). (ok, message)."""
    username = (username or "").strip()
    if len(username) < MIN_USERNAME_LEN:
        return False, f"Username must be at least {MIN_USERNAME_LEN} characters."
    if len(password or "") < MIN_PASSWORD_LEN:
        return False, f"Password must be at least {MIN_PASSWORD_LEN} characters."

    thread_id = str(uuid.uuid4())
    user = db.create_user(username, hash_password(password), thread_id)
    if user is None:
        return False, "That username is already taken."
    return True, "Account created — you can now log in."


def login(username: str, password: str) -> dict | None:
    """Return a safe user dict on success (no password_hash), else None."""
    user = db.get_user_by_username((username or "").strip())
    if not user or not verify_password(password or "", user["password_hash"]):
        return None
    return {"id": user["id"], "username": user["username"], "thread_id": user["thread_id"]}


# ── Sessions ────────────────────────────────────────────────────────────────────

def start_session(user_id: int) -> str:
    """Create a session row and return the raw opaque token to store in the cookie."""
    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(days=SESSION_TTL_DAYS)
    db.create_session(user_id, _hash_token(raw_token), expires_at)
    return raw_token


def resolve_session(raw_token: str) -> dict | None:
    """Resolve a raw cookie token to its user, or None if missing/expired/invalid."""
    if not raw_token:
        return None
    return db.get_user_by_token(_hash_token(raw_token))


def end_session(raw_token: str) -> None:
    """Revoke the session behind a raw cookie token (logout)."""
    if raw_token:
        db.delete_session(_hash_token(raw_token))
