"""Cross-sell and Up-sell basket prediction service powered by association rules."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from core.apriori_engine import format_itemset


@dataclass(frozen=True)
class RecommendationItem:
    """Ranked next-product recommendation with supporting rule metrics."""

    product: str
    category: str
    confidence: float
    lift: float
    support: float
    leverage: float
    conviction: float | None
    trigger_items: tuple[str, ...]
    matching_rules_count: int
    strategy_type: str
    strength_label: str
    explanation: str


@dataclass(frozen=True)
class PredictionResult:
    """Complete prediction output for a given shopping basket."""

    basket: tuple[str, ...]
    recommendations: list[RecommendationItem]
    matched_rules_df: pd.DataFrame


def _classify_strength(confidence: float, lift: float) -> str:
    if lift >= 2.2 and confidence >= 0.55:
        return "Juda yuqori"
    if lift >= 1.5 or confidence >= 0.45:
        return "Yuqori"
    return "O'rtacha"


def _classify_strategy(
    recommended_product: str,
    trigger_items: Sequence[str],
    product_categories: Mapping[str, str],
) -> str:
    target_category = product_categories.get(recommended_product, "")
    trigger_categories = {product_categories.get(item, "") for item in trigger_items if item}

    if len(trigger_items) >= 2:
        return "To'plamli Cross-sell"
    if target_category and target_category in trigger_categories:
        return "Up-sell (Turkum ichida)"
    return "Cross-sell"


class RecommendationService:
    """Evaluates discovered association rules against an active customer basket."""

    def predict_next_items(
        self,
        selected_items: Sequence[str],
        rules_df: pd.DataFrame,
        top_k: int = 10,
        product_categories: Mapping[str, str] | None = None,
    ) -> PredictionResult:
        """Predict highest-probability next items for the current shopping basket."""
        basket_clean = tuple(sorted({item.strip() for item in selected_items if item and item.strip()}))
        basket_set = set(basket_clean)
        categories = product_categories or {}

        if not basket_set or rules_df is None or rules_df.empty:
            return PredictionResult(
                basket=basket_clean,
                recommendations=[],
                matched_rules_df=pd.DataFrame(),
            )

        mask = rules_df.apply(
            lambda row: (
                len(row["antecedents"]) > 0
                and row["antecedents"].issubset(basket_set)
                and len(row["consequents"] - basket_set) > 0
            ),
            axis=1,
        )
        matched_rules = rules_df.loc[mask].copy()

        if matched_rules.empty:
            return PredictionResult(
                basket=basket_clean,
                recommendations=[],
                matched_rules_df=matched_rules,
            )

        candidates: dict[str, list[dict[str, object]]] = {}
        for _, row in matched_rules.iterrows():
            new_products = sorted(row["consequents"] - basket_set)
            conviction_raw = row["conviction"]
            conviction_val = (
                round(float(conviction_raw), 3)
                if pd.notna(conviction_raw) and np.isfinite(conviction_raw)
                else None
            )
            for product in new_products:
                candidates.setdefault(product, []).append(
                    {
                        "confidence": float(row["confidence"]),
                        "lift": float(row["lift"]),
                        "support": float(row["support"]),
                        "leverage": float(row["leverage"]),
                        "conviction": conviction_val,
                        "antecedents": tuple(sorted(str(x) for x in row["antecedents"])),
                        "antecedent_len": int(row["antecedent_len"]),
                    }
                )

        recommendations: list[RecommendationItem] = []
        for product, evidence_list in candidates.items():
            # Select strongest rule: highest confidence, then lift, then richer context
            best = max(
                evidence_list,
                key=lambda e: (
                    float(e["confidence"]),
                    float(e["lift"]),
                    int(e["antecedent_len"]),
                ),
            )
            trigger_items = tuple(best["antecedents"])
            confidence = float(best["confidence"])
            lift = float(best["lift"])
            support = float(best["support"])
            leverage = float(best["leverage"])
            conviction = best["conviction"]

            strategy = _classify_strategy(product, trigger_items, categories)
            strength = _classify_strength(confidence, lift)
            trigger_label = format_itemset(set(trigger_items))
            explanation = (
                f"'{trigger_label}' xarid qilgan mijozlarning {confidence * 100:.1f}% qismi "
                f"'{product}' mahsulotini ham olgan (Lift: {lift:.2f}x)."
            )

            recommendations.append(
                RecommendationItem(
                    product=product,
                    category=categories.get(product, "Boshqa"),
                    confidence=round(confidence, 4),
                    lift=round(lift, 3),
                    support=round(support, 4),
                    leverage=round(leverage, 4),
                    conviction=conviction if isinstance(conviction, float) else None,
                    trigger_items=trigger_items,
                    matching_rules_count=len(evidence_list),
                    strategy_type=strategy,
                    strength_label=strength,
                    explanation=explanation,
                )
            )

        recommendations.sort(
            key=lambda item: (
                item.confidence * min(item.lift, 4.0),
                item.confidence,
                item.lift,
            ),
            reverse=True,
        )

        matched_rules = matched_rules.sort_values(
            by=["confidence", "lift", "support"],
            ascending=[False, False, False],
        ).reset_index(drop=True)

        return PredictionResult(
            basket=basket_clean,
            recommendations=recommendations[:top_k],
            matched_rules_df=matched_rules,
        )

    @staticmethod
    def recommendations_to_dataframe(recommendations: Sequence[RecommendationItem]) -> pd.DataFrame:
        """Convert ranked recommendation objects into a display-ready DataFrame."""
        if not recommendations:
            return pd.DataFrame(
                columns=[
                    "Tavsiya etilayotgan mahsulot",
                    "Turkum",
                    "Ehtimollik (Confidence)",
                    "Bog'liqlik (Lift)",
                    "Support",
                    "Leverage",
                    "Conviction",
                    "Strategiya",
                    "Asosiy qoida",
                    "Mos qoidalar",
                ]
            )

        return pd.DataFrame(
            [
                {
                    "Tavsiya etilayotgan mahsulot": rec.product,
                    "Turkum": rec.category,
                    "Ehtimollik (Confidence)": rec.confidence,
                    "Bog'liqlik (Lift)": rec.lift,
                    "Support": rec.support,
                    "Leverage": rec.leverage,
                    "Conviction": rec.conviction,
                    "Strategiya": rec.strategy_type,
                    "Asosiy qoida": " + ".join(rec.trigger_items),
                    "Mos qoidalar": rec.matching_rules_count,
                }
                for rec in recommendations
            ]
        )
