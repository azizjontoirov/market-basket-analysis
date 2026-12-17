"""Transaction cleaning, CSV normalization, and One-Hot Encoding."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

import pandas as pd
from mlxtend.preprocessing import TransactionEncoder

from database.seed_data import PRODUCT_LOOKUP


@dataclass(frozen=True)
class PreprocessingSummary:
    """Quality metrics describing a transaction preprocessing run."""

    total_receipts: int
    valid_receipts: int
    dropped_receipts: int
    unique_products: int
    avg_basket_size: float
    matrix_density: float


@dataclass(frozen=True)
class PreprocessedData:
    """One-Hot Encoded matrix paired with cleaned baskets and quality metadata."""

    encoded_df: pd.DataFrame
    baskets: list[list[str]]
    summary: PreprocessingSummary


_RECEIPT_COL_CANDIDATES = (
    "receipt_no",
    "transaction_id",
    "transaction",
    "chek_id",
    "chek_raqami",
    "chek",
    "order_id",
    "invoice_no",
    "invoice",
    "basket_id",
    "id",
)
_PRODUCT_COL_CANDIDATES = (
    "product_name",
    "product",
    "item",
    "item_name",
    "mahsulot",
    "mahsulot_nomi",
    "tovar",
    "description",
)
_ITEMS_LIST_COL_CANDIDATES = (
    "items",
    "products",
    "mahsulotlar",
    "basket",
    "savat",
    "items_list",
)
_TIMESTAMP_COL_CANDIDATES = ("timestamp", "datetime", "date", "sana", "vaqt", "created_at")
_CATEGORY_COL_CANDIDATES = ("category", "kategoriya", "bo'lim", "group")
_PRICE_COL_CANDIDATES = ("unit_price", "price", "narx", "summa")
_QTY_COL_CANDIDATES = ("quantity", "qty", "miqdor", "soni")
_PAYMENT_COL_CANDIDATES = ("payment_method", "payment", "tolov_turi", "to'lov turi")


def normalize_product_name(raw_name: object) -> str:
    """Clean whitespace and stray separators from a raw product label."""
    if raw_name is None or pd.isna(raw_name):
        return ""
    text = str(raw_name).strip()
    text = re.sub(r"\s+", " ", text)
    return text


def _find_matching_column(columns: Sequence[str], candidates: Sequence[str]) -> str | None:
    normalized_map = {col.strip().lower(): col for col in columns}
    for candidate in candidates:
        if candidate in normalized_map:
            return normalized_map[candidate]
    return None


def _split_delimited_items(cell_value: object) -> list[str]:
    if cell_value is None or pd.isna(cell_value):
        return []
    text = str(cell_value).strip()
    if not text:
        return []
    delimiter = ";" if ";" in text else ("|" if "|" in text else ",")
    parts = [normalize_product_name(part) for part in text.split(delimiter)]
    return [part for part in parts if part]


def parse_uploaded_csv(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Normalize an uploaded CSV into the standard line-item schema used by the app.

    Supports both:
    - Long format (one product per row with a transaction/receipt identifier)
    - Wide/delimited format (comma, semicolon, or pipe-separated products per receipt row)
    """
    if raw_df is None or raw_df.empty:
        raise ValueError("Yuklangan CSV fayl bo'sh.")

    df = raw_df.copy()
    df.columns = [str(col).strip() for col in df.columns]

    receipt_col = _find_matching_column(df.columns, _RECEIPT_COL_CANDIDATES)
    product_col = _find_matching_column(df.columns, _PRODUCT_COL_CANDIDATES)
    items_list_col = _find_matching_column(df.columns, _ITEMS_LIST_COL_CANDIDATES)
    timestamp_col = _find_matching_column(df.columns, _TIMESTAMP_COL_CANDIDATES)
    category_col = _find_matching_column(df.columns, _CATEGORY_COL_CANDIDATES)
    price_col = _find_matching_column(df.columns, _PRICE_COL_CANDIDATES)
    qty_col = _find_matching_column(df.columns, _QTY_COL_CANDIDATES)
    payment_col = _find_matching_column(df.columns, _PAYMENT_COL_CANDIDATES)

    default_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rows: list[dict[str, object]] = []

    if items_list_col is not None:
        for idx, row in df.iterrows():
            receipt_no = (
                str(row[receipt_col]).strip()
                if receipt_col is not None and pd.notna(row[receipt_col])
                else f"CSV-{idx + 1:05d}"
            )
            ts_val = (
                str(row[timestamp_col]).strip()
                if timestamp_col is not None and pd.notna(row[timestamp_col])
                else default_timestamp
            )
            payment_val = (
                str(row[payment_col]).strip()
                if payment_col is not None and pd.notna(row[payment_col])
                else "Karta"
            )
            items = _split_delimited_items(row[items_list_col])
            for product_name in items:
                spec = PRODUCT_LOOKUP.get(product_name)
                unit_price = spec.price_uzs if spec else 15000.0
                category = spec.category if spec else "Yuklangan"
                rows.append(
                    {
                        "receipt_no": receipt_no,
                        "timestamp": ts_val,
                        "payment_method": payment_val,
                        "source": "CSV yuklanma",
                        "product_name": product_name,
                        "category": category,
                        "unit_price": unit_price,
                        "quantity": 1,
                    }
                )
    elif product_col is not None and receipt_col is not None:
        for _, row in df.iterrows():
            product_name = normalize_product_name(row[product_col])
            if not product_name:
                continue
            receipt_no = str(row[receipt_col]).strip() if pd.notna(row[receipt_col]) else ""
            if not receipt_no:
                continue

            spec = PRODUCT_LOOKUP.get(product_name)
            ts_val = (
                str(row[timestamp_col]).strip()
                if timestamp_col is not None and pd.notna(row[timestamp_col])
                else default_timestamp
            )
            category_val = (
                str(row[category_col]).strip()
                if category_col is not None and pd.notna(row[category_col]) and str(row[category_col]).strip()
                else (spec.category if spec else "Yuklangan")
            )
            if price_col is not None and pd.notna(row[price_col]):
                try:
                    unit_price = max(0.0, float(row[price_col]))
                except (TypeError, ValueError):
                    unit_price = spec.price_uzs if spec else 15000.0
            else:
                unit_price = spec.price_uzs if spec else 15000.0

            if qty_col is not None and pd.notna(row[qty_col]):
                try:
                    quantity = max(1, int(float(row[qty_col])))
                except (TypeError, ValueError):
                    quantity = 1
            else:
                quantity = 1

            payment_val = (
                str(row[payment_col]).strip()
                if payment_col is not None and pd.notna(row[payment_col])
                else "Karta"
            )
            rows.append(
                {
                    "receipt_no": receipt_no,
                    "timestamp": ts_val,
                    "payment_method": payment_val,
                    "source": "CSV yuklanma",
                    "product_name": product_name,
                    "category": category_val,
                    "unit_price": unit_price,
                    "quantity": quantity,
                }
            )
    else:
        raise ValueError(
            "CSV ustunlari aniqlanmadi. Quyidagi formatlardan biri talab qilinadi: "
            "'receipt_no, product_name' (yoki 'transaction_id, product') yoxud "
            "'receipt_no, items' (vergul bilan ajratilgan mahsulotlar)."
        )

    if not rows:
        raise ValueError("CSV faylda yaroqli tranzaksiya yozuvlari topilmadi.")

    result_df = pd.DataFrame(rows)
    result_df["timestamp"] = pd.to_datetime(result_df["timestamp"], errors="coerce")
    result_df["timestamp"] = result_df["timestamp"].fillna(pd.Timestamp.now().floor("s"))
    result_df["line_total"] = result_df["unit_price"] * result_df["quantity"]

    unique_receipts = result_df["receipt_no"].drop_duplicates().reset_index(drop=True)
    id_map = {code: idx + 1 for idx, code in enumerate(unique_receipts)}
    result_df["transaction_id"] = result_df["receipt_no"].map(id_map)

    return result_df[
        [
            "transaction_id",
            "receipt_no",
            "timestamp",
            "payment_method",
            "source",
            "product_name",
            "category",
            "unit_price",
            "quantity",
            "line_total",
        ]
    ]


def extract_baskets_from_line_items(
    line_items_df: pd.DataFrame,
    receipt_col: str = "receipt_no",
    product_col: str = "product_name",
) -> list[list[str]]:
    """Group line items by receipt and return cleaned, deduplicated baskets."""
    if line_items_df is None or line_items_df.empty:
        return []
    if receipt_col not in line_items_df.columns or product_col not in line_items_df.columns:
        raise ValueError(f"Talab qilingan ustunlar topilmadi: {receipt_col}, {product_col}")

    working = line_items_df[[receipt_col, product_col]].copy()
    working[product_col] = working[product_col].map(normalize_product_name)
    working = working[(working[receipt_col].notna()) & (working[product_col] != "")]

    if working.empty:
        return []

    grouped = working.groupby(receipt_col, sort=False)[product_col].apply(
        lambda series: sorted(set(series.tolist()))
    )
    return [basket for basket in grouped.tolist() if basket]


def encode_transactions(baskets: Sequence[Sequence[str]]) -> PreprocessedData:
    """Clean baskets and transform them into a boolean One-Hot Encoded DataFrame."""
    total_receipts = len(baskets)
    cleaned_baskets: list[list[str]] = []

    for basket in baskets:
        cleaned = sorted({normalize_product_name(item) for item in basket if normalize_product_name(item)})
        if cleaned:
            cleaned_baskets.append(cleaned)

    valid_receipts = len(cleaned_baskets)
    dropped_receipts = total_receipts - valid_receipts

    if valid_receipts == 0:
        empty_summary = PreprocessingSummary(
            total_receipts=total_receipts,
            valid_receipts=0,
            dropped_receipts=dropped_receipts,
            unique_products=0,
            avg_basket_size=0.0,
            matrix_density=0.0,
        )
        return PreprocessedData(
            encoded_df=pd.DataFrame(),
            baskets=[],
            summary=empty_summary,
        )

    encoder = TransactionEncoder()
    encoded_array = encoder.fit(cleaned_baskets).transform(cleaned_baskets)
    encoded_df = pd.DataFrame(encoded_array, columns=list(encoder.columns_), dtype=bool)

    unique_products = int(encoded_df.shape[1])
    total_items = sum(len(basket) for basket in cleaned_baskets)
    avg_basket_size = total_items / valid_receipts
    total_cells = valid_receipts * unique_products
    matrix_density = float(encoded_df.to_numpy().sum() / total_cells) if total_cells > 0 else 0.0

    summary = PreprocessingSummary(
        total_receipts=total_receipts,
        valid_receipts=valid_receipts,
        dropped_receipts=dropped_receipts,
        unique_products=unique_products,
        avg_basket_size=round(avg_basket_size, 2),
        matrix_density=round(matrix_density, 4),
    )
    return PreprocessedData(
        encoded_df=encoded_df,
        baskets=cleaned_baskets,
        summary=summary,
    )
