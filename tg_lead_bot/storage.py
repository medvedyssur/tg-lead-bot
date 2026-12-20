from __future__ import annotations

import csv
import io
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


@dataclass(frozen=True)
class Lead:
    service: str
    budget: str
    timeline: str
    details: str
    contact: str
    user_id: int | None = None
    username: str = ""
    id: int | None = None
    created_at: str = ""
    status: str = "new"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect(db_path: str | Path) -> Iterator[sqlite3.Connection]:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as conn, conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        yield conn


def init_db(db_path: str | Path) -> None:
    with connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT NOT NULL DEFAULT '',
                service TEXT NOT NULL,
                budget TEXT NOT NULL,
                timeline TEXT NOT NULL,
                details TEXT NOT NULL,
                contact TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'new'
            )
            """
        )


def save_lead(db_path: str | Path, lead: Lead) -> Lead:
    init_db(db_path)
    created = lead.created_at or _utc_now()
    with connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO leads (user_id, username, service, budget, timeline, details, contact, created_at, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lead.user_id,
                lead.username.strip()[:120],
                lead.service.strip()[:120],
                lead.budget.strip()[:120],
                lead.timeline.strip()[:120],
                lead.details.strip()[:2000],
                lead.contact.strip()[:250],
                created,
                lead.status,
            ),
        )
        lead_id = int(cur.lastrowid)
    return Lead(
        id=lead_id,
        user_id=lead.user_id,
        username=lead.username.strip()[:120],
        service=lead.service.strip()[:120],
        budget=lead.budget.strip()[:120],
        timeline=lead.timeline.strip()[:120],
        details=lead.details.strip()[:2000],
        contact=lead.contact.strip()[:250],
        created_at=created,
        status=lead.status,
    )


def list_leads(db_path: str | Path, limit: int = 100) -> list[Lead]:
    init_db(db_path)
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM leads ORDER BY id DESC LIMIT ?",
            (max(1, min(limit, 1000)),),
        ).fetchall()
    return [
        Lead(
            id=int(r["id"]),
            user_id=r["user_id"],
            username=r["username"],
            service=r["service"],
            budget=r["budget"],
            timeline=r["timeline"],
            details=r["details"],
            contact=r["contact"],
            created_at=r["created_at"],
            status=r["status"],
        )
        for r in rows
    ]


def export_leads_csv(db_path: str | Path) -> str:
    leads = list_leads(db_path, limit=1000)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Дата (UTC)", "Услуга", "Бюджет", "Срок", "Задача", "Контакт", "Username", "Статус"])
    for item in leads:
        writer.writerow(
            [
                item.id,
                item.created_at,
                item.service,
                item.budget,
                item.timeline,
                item.details,
                item.contact,
                item.username,
                item.status,
            ]
        )
    return buf.getvalue()
