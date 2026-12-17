"""Cached dataset access and shared mining helpers for Streamlit pages."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import pandas as pd
import streamlit as st

from core.apriori_engine import AprioriResult, run_apriori_analysis
from core.preprocessor import (
    PreprocessedData,
    encode_transactions,
    extract_baskets_from_line_items,
)
from database.db_manager import DatabaseManager
from database.seed_data import ensure_database_seeded


@dataclass(frozen=True)
class ActiveDataset:
    """Currently active transaction dataset across all analytics pages."""

    line_items: pd.DataFrame
    source_name: str
    is_uploaded_csv: bool
    signature: str


@st.cache_resource
def get_db_manager() -> DatabaseManager:
    """Return a shared DatabaseManager instance and guarantee initial seeding."""
    db = DatabaseManager()
    ensure_database_seeded(db)
    return db


@st.cache_data(ttl=300, max_entries=8)
def load_database_line_items(cache_buster: int) -> pd.DataFrame:
    """Load all transaction line items from SQLite with explicit cache invalidation."""
    _ = cache_buster
    db = get_db_manager()
    return db.fetch_all_line_items()


def get_cache_version() -> int:
    """Return the current database revision counter stored in session state."""
    if "db_cache_version" not in st.session_state:
        st.session_state["db_cache_version"] = 0
    return int(st.session_state["db_cache_version"])


def invalidate_database_cache() -> None:
    """Bump cache version so subsequent reads reflect SQLite writes immediately."""
    st.session_state["db_cache_version"] = get_cache_version() + 1
    load_database_line_items.clear()
    compute_apriori_cached.clear()


def _build_signature(df: pd.DataFrame, source_label: str) -> str:
    if df.empty:
        return f"{source_label}:empty"
    receipt_count = int(df["receipt_no"].nunique())
    row_count = len(df)
    head_sample = "|".join(df["receipt_no"].astype(str).head(5).tolist())
    tail_sample = "|".join(df["receipt_no"].astype(str).tail(5).tolist())
    raw = f"{source_label}:{receipt_count}:{row_count}:{head_sample}:{tail_sample}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def get_active_dataset() -> ActiveDataset:
    """Return uploaded CSV dataset when active, otherwise the SQLite database."""
    uploaded_df = st.session_state.get("uploaded_line_items")
    uploaded_name = st.session_state.get("uploaded_dataset_name")

    if isinstance(uploaded_df, pd.DataFrame) and not uploaded_df.empty and uploaded_name:
        return ActiveDataset(
            line_items=uploaded_df,
            source_name=f"CSV fayl: {uploaded_name}",
            is_uploaded_csv=True,
            signature=_build_signature(uploaded_df, f"csv:{uploaded_name}"),
        )

    db_df = load_database_line_items(get_cache_version())
    return ActiveDataset(
        line_items=db_df,
        source_name="SQLite ma'lumotlar bazasi",
        is_uploaded_csv=False,
        signature=_build_signature(db_df, f"sqlite:{get_cache_version()}"),
    )


def set_uploaded_dataset(line_items_df: pd.DataFrame, filename: str) -> None:
    """Activate an uploaded CSV dataset across the current user session."""
    st.session_state["uploaded_line_items"] = line_items_df
    st.session_state["uploaded_dataset_name"] = filename
    compute_apriori_cached.clear()


def clear_uploaded_dataset() -> None:
    """Return active analytics to the primary SQLite database."""
    st.session_state.pop("uploaded_line_items", None)
    st.session_state.pop("uploaded_dataset_name", None)
    compute_apriori_cached.clear()


@st.cache_data(ttl=300, max_entries=16)
def compute_apriori_cached(
    dataset_signature: str,
    min_support: float,
    min_confidence: float,
    min_lift: float,
    max_len: int | None,
    _line_items_df: pd.DataFrame,
) -> tuple[PreprocessedData, AprioriResult]:
    """Preprocess transactions and execute Apriori with parameter-aware caching."""
    _ = dataset_signature
    baskets = extract_baskets_from_line_items(_line_items_df)
    preprocessed = encode_transactions(baskets)
    result = run_apriori_analysis(
        preprocessed.encoded_df,
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift,
        max_len=max_len,
    )
    return preprocessed, result


def extract_product_categories(line_items_df: pd.DataFrame) -> dict[str, str]:
    """Map each product name in the active dataset to its most frequent category."""
    if line_items_df.empty or "product_name" not in line_items_df.columns:
        return {}
    if "category" not in line_items_df.columns:
        return {str(name): "Boshqa" for name in line_items_df["product_name"].unique()}
    grouped = (
        line_items_df.groupby("product_name")["category"]
        .agg(lambda s: s.mode().iat[0] if not s.mode().empty else "Boshqa")
        .to_dict()
    )
    return {str(k): str(v) for k, v in grouped.items()}


def extract_product_prices(line_items_df: pd.DataFrame) -> dict[str, float]:
    """Map each product name in the active dataset to its median unit price."""
    if line_items_df.empty or "product_name" not in line_items_df.columns:
        return {}
    if "unit_price" not in line_items_df.columns:
        return {str(name): 0.0 for name in line_items_df["product_name"].unique()}
    grouped = line_items_df.groupby("product_name")["unit_price"].median().to_dict()
    return {str(k): round(float(v), 0) for k, v in grouped.items()}
