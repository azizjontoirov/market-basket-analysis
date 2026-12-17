"""Apriori frequent itemset mining and association rule generation."""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules

from config.settings import APRIORI_DEFAULTS


@dataclass(frozen=True)
class AprioriSummary:
    """High-level execution and quality summary of an Apriori mining run."""

    frequent_itemset_count: int
    rule_count: int
    max_lift: float
    avg_confidence: float
    avg_lift: float
    execution_time_ms: float


@dataclass(frozen=True)
class AprioriResult:
    """Container holding discovered frequent itemsets, rules, and metrics."""

    frequent_itemsets: pd.DataFrame
    rules: pd.DataFrame
    summary: AprioriSummary


@dataclass(frozen=True)
class NetworkNode:
    """Positioned product node for an association network graph."""

    name: str
    x: float
    y: float
    support: float
    degree: int
    avg_lift: float


@dataclass(frozen=True)
class NetworkEdge:
    """Association link between two products in a network graph."""

    source: str
    target: str
    x0: float
    y0: float
    x1: float
    y1: float
    lift: float
    confidence: float
    support: float


@dataclass(frozen=True)
class NetworkGraphData:
    """Complete 2D layout payload for interactive association network rendering."""

    nodes: list[NetworkNode]
    edges: list[NetworkEdge]


EMPTY_RULES_COLUMNS: tuple[str, ...] = (
    "antecedents",
    "consequents",
    "antecedents_str",
    "consequents_str",
    "rule_label",
    "antecedent_len",
    "consequent_len",
    "antecedent support",
    "consequent support",
    "support",
    "confidence",
    "lift",
    "leverage",
    "conviction",
)


def format_itemset(items: frozenset[str] | set[str]) -> str:
    """Format a frozenset of product names deterministically."""
    return " + ".join(sorted(str(item) for item in items))


def _empty_rules_df() -> pd.DataFrame:
    return pd.DataFrame(columns=list(EMPTY_RULES_COLUMNS))


def run_apriori_analysis(
    encoded_df: pd.DataFrame,
    min_support: float = APRIORI_DEFAULTS.min_support,
    min_confidence: float = APRIORI_DEFAULTS.min_confidence,
    min_lift: float = APRIORI_DEFAULTS.min_lift,
    max_len: int | None = APRIORI_DEFAULTS.max_len,
) -> AprioriResult:
    """Run Apriori and compute Support, Confidence, Lift, Leverage, and Conviction."""
    started = time.perf_counter()

    if encoded_df is None or encoded_df.empty:
        elapsed = (time.perf_counter() - started) * 1000.0
        return AprioriResult(
            frequent_itemsets=pd.DataFrame(columns=["support", "itemsets", "length", "itemsets_str"]),
            rules=_empty_rules_df(),
            summary=AprioriSummary(0, 0, 0.0, 0.0, 0.0, round(elapsed, 2)),
        )

    safe_support = min(max(float(min_support), 0.001), 1.0)
    safe_confidence = min(max(float(min_confidence), 0.0), 1.0)
    safe_lift = max(float(min_lift), 0.0)
    effective_max_len = int(max_len) if max_len and max_len >= 2 else None

    frequent_itemsets = apriori(
        encoded_df.astype(bool),
        min_support=safe_support,
        use_colnames=True,
        max_len=effective_max_len,
    )

    if frequent_itemsets.empty:
        elapsed = (time.perf_counter() - started) * 1000.0
        return AprioriResult(
            frequent_itemsets=pd.DataFrame(columns=["support", "itemsets", "length", "itemsets_str"]),
            rules=_empty_rules_df(),
            summary=AprioriSummary(0, 0, 0.0, 0.0, 0.0, round(elapsed, 2)),
        )

    frequent_itemsets = frequent_itemsets.copy()
    frequent_itemsets["length"] = frequent_itemsets["itemsets"].map(len)
    frequent_itemsets["itemsets_str"] = frequent_itemsets["itemsets"].map(format_itemset)
    frequent_itemsets = frequent_itemsets.sort_values(
        by=["support", "length"], ascending=[False, True]
    ).reset_index(drop=True)

    # Association rules require at least one itemset of length >= 2
    if int(frequent_itemsets["length"].max()) < 2:
        elapsed = (time.perf_counter() - started) * 1000.0
        return AprioriResult(
            frequent_itemsets=frequent_itemsets,
            rules=_empty_rules_df(),
            summary=AprioriSummary(len(frequent_itemsets), 0, 0.0, 0.0, 0.0, round(elapsed, 2)),
        )

    raw_rules = association_rules(
        frequent_itemsets[["support", "itemsets"]],
        num_itemsets=len(encoded_df),
        metric="confidence",
        min_threshold=safe_confidence,
        return_metrics=[
            "antecedent support",
            "consequent support",
            "support",
            "confidence",
            "lift",
            "leverage",
            "conviction",
        ],
    )

    if raw_rules.empty:
        elapsed = (time.perf_counter() - started) * 1000.0
        return AprioriResult(
            frequent_itemsets=frequent_itemsets,
            rules=_empty_rules_df(),
            summary=AprioriSummary(len(frequent_itemsets), 0, 0.0, 0.0, 0.0, round(elapsed, 2)),
        )

    rules = raw_rules.loc[raw_rules["lift"] >= safe_lift].copy()

    if rules.empty:
        elapsed = (time.perf_counter() - started) * 1000.0
        return AprioriResult(
            frequent_itemsets=frequent_itemsets,
            rules=_empty_rules_df(),
            summary=AprioriSummary(len(frequent_itemsets), 0, 0.0, 0.0, 0.0, round(elapsed, 2)),
        )

    rules["antecedents_str"] = rules["antecedents"].map(format_itemset)
    rules["consequents_str"] = rules["consequents"].map(format_itemset)
    rules["rule_label"] = rules["antecedents_str"] + " -> " + rules["consequents_str"]
    rules["antecedent_len"] = rules["antecedents"].map(len)
    rules["consequent_len"] = rules["consequents"].map(len)

    # Replace non-finite conviction values with NaN only in clean numeric form when needed
    rules["conviction"] = pd.to_numeric(rules["conviction"], errors="coerce")

    rules = rules.sort_values(
        by=["lift", "confidence", "support"],
        ascending=[False, False, False],
    ).reset_index(drop=True)

    ordered_cols = list(EMPTY_RULES_COLUMNS)
    rules = rules[ordered_cols]

    elapsed = (time.perf_counter() - started) * 1000.0
    summary = AprioriSummary(
        frequent_itemset_count=len(frequent_itemsets),
        rule_count=len(rules),
        max_lift=round(float(rules["lift"].max()), 3),
        avg_confidence=round(float(rules["confidence"].mean()), 4),
        avg_lift=round(float(rules["lift"].mean()), 3),
        execution_time_ms=round(elapsed, 2),
    )

    return AprioriResult(
        frequent_itemsets=frequent_itemsets,
        rules=rules,
        summary=summary,
    )


def prepare_rules_for_export(rules_df: pd.DataFrame) -> pd.DataFrame:
    """Create a clean, flat DataFrame suitable for UI display and CSV export."""
    if rules_df is None or rules_df.empty:
        return pd.DataFrame(
            columns=[
                "Asos (Antecedent)",
                "Natija (Consequent)",
                "Support",
                "Confidence",
                "Lift",
                "Leverage",
                "Conviction",
            ]
        )

    export_df = pd.DataFrame(
        {
            "Asos (Antecedent)": rules_df["antecedents_str"],
            "Natija (Consequent)": rules_df["consequents_str"],
            "Support": rules_df["support"].round(4),
            "Confidence": rules_df["confidence"].round(4),
            "Lift": rules_df["lift"].round(3),
            "Leverage": rules_df["leverage"].round(4),
            "Conviction": rules_df["conviction"].map(
                lambda val: round(float(val), 3) if pd.notna(val) and np.isfinite(val) else np.nan
            ),
        }
    )
    return export_df


def build_pairwise_lift_matrix(rules_df: pd.DataFrame, max_products: int = 12) -> pd.DataFrame:
    """Construct a product-to-product Lift matrix from single-item association rules."""
    if rules_df is None or rules_df.empty:
        return pd.DataFrame()

    pairwise = rules_df[
        (rules_df["antecedent_len"] == 1) & (rules_df["consequent_len"] == 1)
    ].copy()
    if pairwise.empty:
        return pd.DataFrame()

    product_scores = (
        pd.concat([pairwise["antecedents_str"], pairwise["consequents_str"]])
        .value_counts()
        .head(max_products)
        .index.tolist()
    )
    filtered = pairwise[
        pairwise["antecedents_str"].isin(product_scores)
        & pairwise["consequents_str"].isin(product_scores)
    ]
    if filtered.empty:
        return pd.DataFrame()

    matrix = filtered.pivot_table(
        index="antecedents_str",
        columns="consequents_str",
        values="lift",
        aggfunc="max",
    )
    ordered = [item for item in product_scores if item in matrix.index and item in matrix.columns]
    return matrix.reindex(index=ordered, columns=ordered)


def build_association_network_data(
    rules_df: pd.DataFrame,
    max_edges: int = 28,
) -> NetworkGraphData:
    """Compute a clean 2D layout of strongest 1-to-1 product associations."""
    if rules_df is None or rules_df.empty:
        return NetworkGraphData(nodes=[], edges=[])

    pairwise = rules_df[
        (rules_df["antecedent_len"] == 1) & (rules_df["consequent_len"] == 1)
    ].copy()
    if pairwise.empty:
        return NetworkGraphData(nodes=[], edges=[])

    pairwise = pairwise.sort_values(by=["lift", "confidence"], ascending=[False, False])

    # Keep the stronger directional rule for each unordered pair so edges stay crisp
    seen_pairs: set[tuple[str, str]] = set()
    selected_rows: list[pd.Series] = []
    for _, row in pairwise.iterrows():
        src = str(row["antecedents_str"])
        dst = str(row["consequents_str"])
        pair_key = (min(src, dst), max(src, dst))
        if pair_key in seen_pairs:
            continue
        seen_pairs.add(pair_key)
        selected_rows.append(row)
        if len(selected_rows) >= max_edges:
            break

    if not selected_rows:
        return NetworkGraphData(nodes=[], edges=[])

    node_supports: dict[str, float] = {}
    node_lifts: dict[str, list[float]] = {}
    for row in selected_rows:
        src = str(row["antecedents_str"])
        dst = str(row["consequents_str"])
        lift_val = float(row["lift"])
        node_supports[src] = max(node_supports.get(src, 0.0), float(row["antecedent support"]))
        node_supports[dst] = max(node_supports.get(dst, 0.0), float(row["consequent support"]))
        node_lifts.setdefault(src, []).append(lift_val)
        node_lifts.setdefault(dst, []).append(lift_val)

    # Order nodes around a circle by degree & neighborhood so crossing edges are minimized
    ordered_names = sorted(
        node_supports.keys(),
        key=lambda n: (-len(node_lifts.get(n, [])), n),
    )
    node_count = len(ordered_names)
    angles = np.linspace(0.0, 2.0 * np.pi, node_count, endpoint=False)
    positions: dict[str, np.ndarray] = {
        name: np.array([np.cos(angle), np.sin(angle)], dtype=float)
        for name, angle in zip(ordered_names, angles, strict=False)
    }

    # Light spring refinement pulls strongly coupled pairs closer while keeping a readable perimeter
    if node_count >= 4:
        for _ in range(35):
            forces = {name: np.zeros(2, dtype=float) for name in ordered_names}
            for i in range(node_count):
                ni = ordered_names[i]
                for j in range(i + 1, node_count):
                    nj = ordered_names[j]
                    delta = positions[ni] - positions[nj]
                    dist = float(np.linalg.norm(delta)) + 1e-4
                    repel = (0.14 / (dist * dist)) * (delta / dist)
                    forces[ni] += repel
                    forces[nj] -= repel

            for row in selected_rows:
                src = str(row["antecedents_str"])
                dst = str(row["consequents_str"])
                delta = positions[dst] - positions[src]
                dist = float(np.linalg.norm(delta)) + 1e-4
                weight = min(float(row["lift"]), 6.0) / 6.0
                attract = 0.09 * (0.5 + weight) * (dist - 0.65) * (delta / dist)
                forces[src] += attract
                forces[dst] -= attract

            for name in ordered_names:
                positions[name] += np.clip(forces[name], -0.06, 0.06)

        # Normalize coordinates cleanly to [-1, 1]
        all_coords = np.vstack([positions[name] for name in ordered_names])
        center = all_coords.mean(axis=0)
        shifted = all_coords - center
        scale = float(np.max(np.abs(shifted))) or 1.0
        for idx, name in enumerate(ordered_names):
            positions[name] = shifted[idx] / scale

    nodes = [
        NetworkNode(
            name=name,
            x=round(float(positions[name][0]), 4),
            y=round(float(positions[name][1]), 4),
            support=round(float(node_supports[name]), 4),
            degree=len(node_lifts.get(name, [])),
            avg_lift=round(float(np.mean(node_lifts.get(name, [1.0]))), 2),
        )
        for name in ordered_names
    ]

    edges = [
        NetworkEdge(
            source=str(row["antecedents_str"]),
            target=str(row["consequents_str"]),
            x0=round(float(positions[str(row["antecedents_str"])][0]), 4),
            y0=round(float(positions[str(row["antecedents_str"])][1]), 4),
            x1=round(float(positions[str(row["consequents_str"])][0]), 4),
            y1=round(float(positions[str(row["consequents_str"])][1]), 4),
            lift=round(float(row["lift"]), 2),
            confidence=round(float(row["confidence"]), 4),
            support=round(float(row["support"]), 4),
        )
        for row in selected_rows
    ]

    return NetworkGraphData(nodes=nodes, edges=edges)
