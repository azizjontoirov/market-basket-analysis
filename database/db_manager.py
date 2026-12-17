"""SQLite database management and CRUD operations for supermarket receipts."""

from __future__ import annotations

import sqlite3
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd

from config.settings import DB_PATH


@dataclass(frozen=True)
class LineItemInput:
    """Single product line inside a supermarket receipt."""

    product_name: str
    category: str = "Boshqa"
    unit_price: float = 0.0
    quantity: int = 1


@dataclass(frozen=True)
class TransactionRecord:
    """Complete receipt payload ready for persistence."""

    receipt_no: str
    timestamp: str
    payment_method: str
    source: str
    items: tuple[LineItemInput, ...]


class DatabaseManager:
    """Manages SQLite schema lifecycle and CRUD operations for transactions."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path: Path = self._resolve_writable_path(Path(db_path))
        self.initialize_schema()

    @staticmethod
    def _resolve_writable_path(preferred: Path) -> Path:
        """Ensure the database directory is writable, falling back to temp storage on read-only hosts."""
        try:
            preferred.parent.mkdir(parents=True, exist_ok=True)
            probe = preferred.parent / ".write_probe"
            probe.touch(exist_ok=True)
            probe.unlink(missing_ok=True)
            return preferred
        except OSError:
            fallback = Path(tempfile.gettempdir()) / "market_basket_analysis" / preferred.name
            fallback.parent.mkdir(parents=True, exist_ok=True)
            return fallback

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a transactional SQLite connection with foreign keys enabled."""
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize_schema(self) -> None:
        """Create normalized tables and indexes if they do not exist."""
        with self.connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    receipt_no TEXT UNIQUE NOT NULL,
                    timestamp TEXT NOT NULL,
                    total_amount REAL NOT NULL DEFAULT 0,
                    payment_method TEXT NOT NULL DEFAULT 'Karta',
                    source TEXT NOT NULL DEFAULT 'Baza'
                );

                CREATE TABLE IF NOT EXISTS transaction_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_id INTEGER NOT NULL,
                    product_name TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'Boshqa',
                    unit_price REAL NOT NULL DEFAULT 0,
                    quantity INTEGER NOT NULL DEFAULT 1,
                    FOREIGN KEY (transaction_id)
                        REFERENCES transactions(id)
                        ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_transactions_timestamp
                    ON transactions(timestamp);
                CREATE INDEX IF NOT EXISTS idx_items_transaction_id
                    ON transaction_items(transaction_id);
                CREATE INDEX IF NOT EXISTS idx_items_product_name
                    ON transaction_items(product_name);
                """
            )

    def count_transactions(self) -> int:
        """Return total number of receipts stored in the database."""
        with self.connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM transactions").fetchone()
            return int(row["cnt"]) if row else 0

    def generate_next_receipt_no(self, prefix: str = "CHK") -> str:
        """Generate a unique sequential receipt number."""
        year = datetime.now().year
        with self.connection() as conn:
            row = conn.execute("SELECT COALESCE(MAX(id), 0) AS max_id FROM transactions").fetchone()
            next_seq = int(row["max_id"]) + 1 if row else 1
            candidate = f"{prefix}-{year}-{next_seq:05d}"
            while conn.execute(
                "SELECT 1 FROM transactions WHERE receipt_no = ?", (candidate,)
            ).fetchone():
                next_seq += 1
                candidate = f"{prefix}-{year}-{next_seq:05d}"
            return candidate

    def insert_transaction(
        self,
        items: Sequence[LineItemInput],
        timestamp: str,
        payment_method: str = "Karta",
        source: str = "Qo'lda kiritilgan",
        receipt_no: str | None = None,
    ) -> str:
        """Insert a single receipt and its items, returning the assigned receipt number."""
        cleaned_items = [
            LineItemInput(
                product_name=item.product_name.strip(),
                category=item.category.strip() or "Boshqa",
                unit_price=max(0.0, float(item.unit_price)),
                quantity=max(1, int(item.quantity)),
            )
            for item in items
            if item.product_name and item.product_name.strip()
        ]
        if not cleaned_items:
            raise ValueError("Chekda kamida bitta mahsulot bo'lishi kerak.")

        assigned_no = receipt_no.strip() if receipt_no and receipt_no.strip() else self.generate_next_receipt_no()
        total_amount = sum(item.unit_price * item.quantity for item in cleaned_items)

        with self.connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO transactions (receipt_no, timestamp, total_amount, payment_method, source)
                VALUES (?, ?, ?, ?, ?)
                """,
                (assigned_no, timestamp, round(total_amount, 2), payment_method, source),
            )
            transaction_id = int(cursor.lastrowid)
            conn.executemany(
                """
                INSERT INTO transaction_items (transaction_id, product_name, category, unit_price, quantity)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        transaction_id,
                        item.product_name,
                        item.category,
                        item.unit_price,
                        item.quantity,
                    )
                    for item in cleaned_items
                ],
            )
        return assigned_no

    def bulk_insert_transactions(self, records: Sequence[TransactionRecord]) -> int:
        """Insert multiple receipts in a single atomic transaction."""
        if not records:
            return 0

        inserted_count = 0
        with self.connection() as conn:
            for record in records:
                valid_items = [item for item in record.items if item.product_name.strip()]
                if not valid_items:
                    continue
                total_amount = sum(item.unit_price * item.quantity for item in valid_items)
                cursor = conn.execute(
                    """
                    INSERT OR IGNORE INTO transactions
                        (receipt_no, timestamp, total_amount, payment_method, source)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        record.receipt_no,
                        record.timestamp,
                        round(total_amount, 2),
                        record.payment_method,
                        record.source,
                    ),
                )
                if cursor.rowcount == 0:
                    continue
                transaction_id = int(cursor.lastrowid)
                conn.executemany(
                    """
                    INSERT INTO transaction_items
                        (transaction_id, product_name, category, unit_price, quantity)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            transaction_id,
                            item.product_name.strip(),
                            item.category.strip() or "Boshqa",
                            float(item.unit_price),
                            int(item.quantity),
                        )
                        for item in valid_items
                    ],
                )
                inserted_count += 1
        return inserted_count

    def delete_transaction(self, receipt_no: str) -> bool:
        """Delete a receipt by receipt number; cascades to its line items."""
        with self.connection() as conn:
            cursor = conn.execute(
                "DELETE FROM transactions WHERE receipt_no = ?",
                (receipt_no.strip(),),
            )
            return cursor.rowcount > 0

    def clear_all_transactions(self) -> None:
        """Remove all stored receipts and line items."""
        with self.connection() as conn:
            conn.execute("DELETE FROM transaction_items;")
            conn.execute("DELETE FROM transactions;")
            conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('transactions', 'transaction_items');")

    def fetch_all_line_items(self) -> pd.DataFrame:
        """Return all receipt line items joined with transaction metadata."""
        query = """
            SELECT
                t.id AS transaction_id,
                t.receipt_no,
                t.timestamp,
                t.payment_method,
                t.source,
                ti.product_name,
                ti.category,
                ti.unit_price,
                ti.quantity,
                (ti.unit_price * ti.quantity) AS line_total
            FROM transactions t
            INNER JOIN transaction_items ti ON ti.transaction_id = t.id
            ORDER BY t.timestamp DESC, t.id DESC
        """
        with self.connection() as conn:
            df = pd.read_sql_query(query, conn)

        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        return df

    def fetch_transactions_summary(
        self,
        search_query: str | None = None,
        product_filter: str | None = None,
        payment_method: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> pd.DataFrame:
        """Return receipt-level summary table supporting flexible filtering."""
        conditions: list[str] = []
        params: list[object] = []

        if search_query and search_query.strip():
            like_pattern = f"%{search_query.strip()}%"
            conditions.append(
                """
                (
                    t.receipt_no LIKE ?
                    OR EXISTS (
                        SELECT 1 FROM transaction_items ti_s
                        WHERE ti_s.transaction_id = t.id
                          AND ti_s.product_name LIKE ?
                    )
                )
                """
            )
            params.extend([like_pattern, like_pattern])

        if product_filter and product_filter != "Barchasi":
            conditions.append(
                """
                EXISTS (
                    SELECT 1 FROM transaction_items ti_p
                    WHERE ti_p.transaction_id = t.id
                      AND ti_p.product_name = ?
                )
                """
            )
            params.append(product_filter)

        if payment_method and payment_method != "Barchasi":
            conditions.append("t.payment_method = ?")
            params.append(payment_method)

        if date_from:
            conditions.append("substr(t.timestamp, 1, 10) >= ?")
            params.append(date_from)

        if date_to:
            conditions.append("substr(t.timestamp, 1, 10) <= ?")
            params.append(date_to)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        query = f"""
            SELECT
                t.id,
                t.receipt_no,
                t.timestamp,
                COUNT(ti.id) AS item_count,
                GROUP_CONCAT(ti.product_name, ', ') AS items,
                t.total_amount,
                t.payment_method,
                t.source
            FROM transactions t
            LEFT JOIN transaction_items ti ON ti.transaction_id = t.id
            {where_clause}
            GROUP BY t.id
            ORDER BY t.timestamp DESC, t.id DESC
        """
        with self.connection() as conn:
            df = pd.read_sql_query(query, conn, params=params)

        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        return df

    def fetch_product_catalog(self) -> dict[str, tuple[str, float]]:
        """Return known product names mapped to (category, median unit price)."""
        query = """
            SELECT product_name, category, AVG(unit_price) AS avg_price
            FROM transaction_items
            GROUP BY product_name
            ORDER BY product_name ASC
        """
        with self.connection() as conn:
            rows = conn.execute(query).fetchall()
        return {
            str(row["product_name"]): (str(row["category"]), round(float(row["avg_price"]), 0))
            for row in rows
        }
