"""Postgres access layer for authentication + per-user thread mapping.

This module owns the application's *auth* schema (`users`, `sessions`). It is
deliberately separate from LangGraph's `PostgresSaver` checkpointer, which owns
its own `checkpoints*` tables keyed by `thread_id`. The link between the two is
`users.thread_id`: each user has exactly one persistent LangGraph thread.

Only raw, parameterized SQL lives here. Password hashing and session-token
generation live in `auth.py` — callers pass already-hashed values in.
"""

import os

from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

load_dotenv(override=True)

DATABASE_URL = os.getenv("DATABASE_URL")

_pool: ConnectionPool | None = None


def _get_pool() -> ConnectionPool:
    """Lazily create a shared connection pool (autocommit for simple CRUD/DDL)."""
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=DATABASE_URL,
            min_size=1,
            max_size=10,
            kwargs={"autocommit": True, "row_factory": dict_row},
            open=True,
        )
    return _pool


def init_db() -> None:
    """Create the auth schema if it does not exist. Idempotent, non-destructive."""
    with _get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            BIGSERIAL PRIMARY KEY,
                username      TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                thread_id     TEXT NOT NULL UNIQUE,
                created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            """
        )
        # Case-insensitive uniqueness of usernames.
        cur.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS users_username_lower_idx
                ON users (lower(username));
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id         BIGSERIAL PRIMARY KEY,
                user_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash TEXT NOT NULL UNIQUE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                expires_at TIMESTAMPTZ NOT NULL
            );
            """
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS sessions_user_id_idx ON sessions (user_id);"
        )


# ── Users ──────────────────────────────────────────────────────────────────────

def create_user(username: str, password_hash: str, thread_id: str) -> dict | None:
    """Insert a new user. Returns the row, or None if the username already exists."""
    from psycopg.errors import UniqueViolation

    try:
        with _get_pool().connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (username, password_hash, thread_id)
                VALUES (%s, %s, %s)
                RETURNING id, username, thread_id, created_at;
                """,
                (username, password_hash, thread_id),
            )
            return cur.fetchone()
    except UniqueViolation:
        return None


def get_user_by_username(username: str) -> dict | None:
    """Fetch a user (including password_hash) by case-insensitive username."""
    with _get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, username, password_hash, thread_id, created_at
            FROM users
            WHERE lower(username) = lower(%s);
            """,
            (username,),
        )
        return cur.fetchone()


# ── Sessions ───────────────────────────────────────────────────────────────────

def create_session(user_id: int, token_hash: str, expires_at) -> None:
    """Persist a session: the sha256 of the opaque cookie token + its expiry."""
    with _get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO sessions (user_id, token_hash, expires_at)
            VALUES (%s, %s, %s);
            """,
            (user_id, token_hash, expires_at),
        )


def get_user_by_token(token_hash: str) -> dict | None:
    """Resolve a non-expired session token to its user. Returns None if invalid."""
    with _get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT u.id, u.username, u.thread_id, u.created_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = %s AND s.expires_at > now();
            """,
            (token_hash,),
        )
        return cur.fetchone()


def delete_session(token_hash: str) -> None:
    """Revoke a single session (logout)."""
    with _get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM sessions WHERE token_hash = %s;", (token_hash,))


def delete_user_sessions(user_id: int) -> None:
    """Revoke ALL sessions for a user (robust logout / log out everywhere)."""
    with _get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM sessions WHERE user_id = %s;", (user_id,))


def delete_expired_sessions() -> None:
    """Housekeeping: drop expired sessions."""
    with _get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM sessions WHERE expires_at <= now();")
