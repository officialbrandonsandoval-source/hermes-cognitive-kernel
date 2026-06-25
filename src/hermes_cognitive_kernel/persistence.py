"""SQLite persistence for the Hermes Cognitive Kernel."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .models import EnvironmentObservation, Feedback, Goal, SymbolicFact, to_jsonable, utc_now_iso


class SQLitePersistence:
    """Small durable runtime store backed by SQLite.

    The store is local-first and dependency-free. It records observations, facts,
    goals, feedback, improvement proposals, approval requests, and structured
    events. It does not perform external side effects.
    """

    SCHEMA_VERSION = 1
    MIGRATIONS = {1: "initial durable runtime schema"}

    def __init__(self, path: str | Path = ".runtime/kernel.sqlite") -> None:
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    selected_goal TEXT,
                    status TEXT NOT NULL,
                    result_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS observations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT,
                    source TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    signals_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT,
                    subject TEXT NOT NULL,
                    predicate TEXT NOT NULL,
                    object TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    source TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL,
                    expected_value REAL NOT NULL,
                    risk REAL NOT NULL,
                    novelty REAL NOT NULL,
                    urgency REAL NOT NULL,
                    priority REAL NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT,
                    goal_name TEXT NOT NULL,
                    success INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    metrics_json TEXT NOT NULL,
                    notes_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS improvement_proposals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT,
                    name TEXT NOT NULL,
                    requires_human_approval INTEGER NOT NULL,
                    confidence REAL NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS approval_requests (
                    request_id TEXT PRIMARY KEY,
                    action_type TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    status TEXT NOT NULL,
                    risk TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    decided_at TEXT,
                    decided_by TEXT,
                    decision_notes TEXT
                );

                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    level TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    applied_at TEXT NOT NULL
                );
                """
            )
            self._record_current_schema_version(conn)

    def _record_current_schema_version(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            """
            INSERT OR IGNORE INTO schema_migrations (version, name, applied_at)
            VALUES (?, ?, ?)
            """,
            (
                self.SCHEMA_VERSION,
                self.MIGRATIONS[self.SCHEMA_VERSION],
                utc_now_iso(),
            ),
        )

    def schema_version(self) -> int:
        versions = self.migration_versions()
        return max(versions) if versions else 0

    def migration_versions(self) -> list[int]:
        with self._connect() as conn:
            rows = conn.execute("SELECT version FROM schema_migrations ORDER BY version ASC").fetchall()
        return [int(row["version"]) for row in rows]

    def record_run(
        self,
        *,
        run_id: str,
        agent_id: str,
        selected_goal: str | None,
        status: str,
        result: dict[str, Any],
        started_at: str | None = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO runs
                (run_id, agent_id, started_at, selected_goal, status, result_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    agent_id,
                    started_at or utc_now_iso(),
                    selected_goal,
                    status,
                    self._json(result),
                ),
            )

    def record_observation(self, run_id: str, observation: EnvironmentObservation) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO observations (run_id, source, timestamp, signals_json)
                VALUES (?, ?, ?, ?)
                """,
                (run_id, observation.source, observation.timestamp, self._json(observation.signals)),
            )

    def record_facts(self, run_id: str, facts: list[SymbolicFact]) -> None:
        if not facts:
            return
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO facts
                (run_id, subject, predicate, object, confidence, source, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        run_id,
                        fact.subject,
                        fact.predicate,
                        fact.object,
                        fact.confidence,
                        fact.source,
                        fact.timestamp,
                    )
                    for fact in facts
                ],
            )

    def record_goals(self, run_id: str, goals: list[Goal]) -> None:
        if not goals:
            return
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO goals
                (run_id, name, description, expected_value, risk, novelty, urgency, priority, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        run_id,
                        goal.name,
                        goal.description,
                        goal.expected_value,
                        goal.risk,
                        goal.novelty,
                        goal.urgency,
                        goal.priority,
                        self._json(goal),
                    )
                    for goal in goals
                ],
            )

    def record_feedback(self, run_id: str, feedback: Feedback) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO feedback
                (run_id, goal_name, success, timestamp, metrics_json, notes_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    feedback.goal_name,
                    int(feedback.success),
                    feedback.timestamp,
                    self._json(feedback.metrics),
                    self._json(feedback.notes),
                ),
            )

    def record_improvement_proposals(
        self, run_id: str, proposals: list[dict[str, object]]
    ) -> None:
        if not proposals:
            return
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO improvement_proposals
                (run_id, name, requires_human_approval, confidence, payload_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        run_id,
                        str(proposal.get("proposal", "unnamed")),
                        int(bool(proposal.get("requires_human_approval", True))),
                        float(proposal.get("confidence", 0.0)),
                        self._json(proposal),
                    )
                    for proposal in proposals
                ],
            )

    def create_approval_request(
        self,
        *,
        request_id: str,
        action_type: str,
        summary: str,
        risk: str,
        payload: dict[str, Any],
        created_at: str | None = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO approval_requests
                (request_id, action_type, summary, status, risk, payload_json, created_at)
                VALUES (?, ?, ?, 'pending', ?, ?, ?)
                """,
                (request_id, action_type, summary, risk, self._json(payload), created_at or utc_now_iso()),
            )

    def decide_approval_request(
        self,
        *,
        request_id: str,
        status: str,
        decided_by: str,
        decision_notes: str = "",
        decided_at: str | None = None,
    ) -> None:
        if status not in {"approved", "rejected"}:
            raise ValueError("status must be 'approved' or 'rejected'")
        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE approval_requests
                SET status = ?, decided_at = ?, decided_by = ?, decision_notes = ?
                WHERE request_id = ?
                """,
                (status, decided_at or utc_now_iso(), decided_by, decision_notes, request_id),
            )
            if cursor.rowcount != 1:
                raise KeyError(f"approval request not found: {request_id}")

    def approval_request(self, request_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM approval_requests WHERE request_id = ?", (request_id,)
            ).fetchone()
        if row is None:
            raise KeyError(f"approval request not found: {request_id}")
        return self._row_to_request(row)

    def approval_requests(self, status: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if status is None:
                rows = conn.execute(
                    "SELECT * FROM approval_requests ORDER BY created_at ASC"
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM approval_requests WHERE status = ? ORDER BY created_at ASC",
                    (status,),
                ).fetchall()
        return [self._row_to_request(row) for row in rows]

    def record_event(
        self,
        *,
        event_id: str,
        event_type: str,
        level: str,
        timestamp: str,
        payload: dict[str, Any],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO events (event_id, event_type, level, timestamp, payload_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (event_id, event_type, level, timestamp, self._json(payload)),
            )

    def recent_events(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM events ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "event_id": row["event_id"],
                "event_type": row["event_type"],
                "level": row["level"],
                "timestamp": row["timestamp"],
                "payload": json.loads(row["payload_json"]),
            }
            for row in rows
        ]

    def counts(self) -> dict[str, int]:
        tables = [
            "schema_migrations",
            "runs",
            "observations",
            "facts",
            "goals",
            "feedback",
            "improvement_proposals",
            "approval_requests",
            "events",
        ]
        with self._connect() as conn:
            return {
                table: int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
                for table in tables
            }

    def _row_to_request(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "request_id": row["request_id"],
            "action_type": row["action_type"],
            "summary": row["summary"],
            "status": row["status"],
            "risk": row["risk"],
            "payload": json.loads(row["payload_json"]),
            "created_at": row["created_at"],
            "decided_at": row["decided_at"],
            "decided_by": row["decided_by"],
            "decision_notes": row["decision_notes"],
        }

    def _json(self, value: Any) -> str:
        return json.dumps(to_jsonable(value), sort_keys=True, separators=(",", ":"))
