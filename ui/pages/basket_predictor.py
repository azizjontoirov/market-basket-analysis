"""Basket predictor page: real-time Cross-sell simulator with POS receipt summary and revenue lift."""

from __future__ import annotations

from html import escape

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from config.settings import PALETTE
from services.data_service import (
    compute_apriori_cached,
    extract_product_categories,
    extract_product_prices,
    get_active_dataset,
)
from services.recommendation_service import RecommendationItem, RecommendationService
from ui.components import (
    PLOTLY_CONFIG,
    KpiCardData,
    apply_corporate_plotly_layout,
    format_int,
    format_uzs,
    render_active_dataset_banner,
    render_empty_state,
    render_kpi_row,
    render_page_header,
    render_section_heading,
)
from ui.icons import get_category_icon_svg, get_icon_svg

PRESET_BASKETS: tuple[tuple[str, list[str]], ...] = (
    ("Nonushta savati", ["Non", "Sariyog'"]),
    ("Choyxo'rlik", ["Qora choy", "Shakar"]),
    ("Kechki makaron", ["Makaron"]),
    ("Milliy taom", ["Guruch", "Sabzi"]),
    ("Maishiy tozalik", ["Idish yuvish geli"]),
)


def _apply_preset_basket(items: list[str], available_products: set[str]) -> None:
    st.session_state["predictor_basket"] = [item for item in items if item in available_products]


def _clear_basket() -> None:
    st.session_state["predictor_basket"] = []


def _add_item_to_basket(product_name: str) -> None:
    current = list(st.session_state.get("predictor_basket", []))
    if product_name not in current:
        current.append(product_name)
    st.session_state["predictor_basket"] = current


def _render_receipt_summary_panel(
    selected_basket: list[str],
    recommendations: list[RecommendationItem],
    product_categories: dict[str, str],
    product_prices: dict[str, float],
) -> None:
    """Render live POS-style basket summary with Cross-sell revenue lift calculations."""
    receipt_icon = get_icon_svg("receipt", size=15, color=PALETTE.primary)
    current_total = sum(product_prices.get(item, 0.0) for item in selected_basket)

    if not selected_basket:
        st.html(
            f"""
            <div class="mba-receipt-box">
                <div class="mba-receipt-title-row">
                    <p class="mba-receipt-title">{receipt_icon} Joriy kassa cheki</p>
                    <span class="mba-receipt-tag">0 pozitsiya</span>
                </div>
                <p class="mba-kpi-footnote">Savatga mahsulot tanlanganda chek summasi va Cross-sell o'sish salohiyati shu yerda hisoblanadi.</p>
            </div>
            """
        )
        return

    rows_html: list[str] = []
    for item in selected_basket:
        cat = product_categories.get(item, "Boshqa")
        price = product_prices.get(item, 0.0)
        cat_svg = get_category_icon_svg(cat, size=14, color=PALETTE.primary)
        rows_html.append(
            f"""
            <div class="mba-receipt-item">
                <span class="mba-receipt-item-left">{cat_svg} {escape(item)}</span>
                <span class="mba-receipt-item-price">{format_uzs(price)}</span>
            </div>
            """
        )

    upsell_html = ""
    if recommendations and current_total > 0:
        top1 = recommendations[0]
        top1_price = product_prices.get(top1.product, 0.0)
        top1_lift_pct = (top1_price / current_total) * 100.0 if current_total > 0 else 0.0

        top3_items = recommendations[:3]
        top3_add = sum(product_prices.get(r.product, 0.0) for r in top3_items)
        top3_lift_pct = (top3_add / current_total) * 100.0 if current_total > 0 else 0.0

        upsell_html = f"""
        <div class="mba-upsell-panel">
            <p class="mba-upsell-label">Cross-sell daromad salohiyati</p>
            <div class="mba-upsell-row">
                <span>Top-1 ({escape(top1.product)}):</span>
                <strong>+{format_uzs(top1_price)} (+{top1_lift_pct:.1f}%)</strong>
            </div>
            <div class="mba-upsell-row">
                <span>Top-{len(top3_items)} tavsiya qo'shilsa:</span>
                <strong>+{format_uzs(top3_add)} (+{top3_lift_pct:.1f}%)</strong>
            </div>
        </div>
        """

    st.html(
        f"""
        <div class="mba-receipt-box">
            <div class="mba-receipt-title-row">
                <p class="mba-receipt-title">{receipt_icon} Joriy kassa cheki</p>
                <span class="mba-receipt-tag">{len(selected_basket)} pozitsiya</span>
            </div>
            {"".join(rows_html)}
            <div class="mba-receipt-total-row">
                <span>Joriy chek qiymati</span>
                <span>{format_uzs(current_total)}</span>
            </div>
            {upsell_html}
        </div>
        """
    )


def _render_recommendation_card(rec: RecommendationItem, unit_price: float) -> None:
    strong_card = rec.lift >= 2.0 and rec.confidence >= 0.50
    card_class = "mba-rec-card mba-rec-card--strong" if strong_card else "mba-rec-card"
    badge_class = "mba-rec-badge mba-rec-badge--accent" if strong_card else "mba-rec-badge"
    bar_fill_class = "mba-prob-fill mba-prob-fill--accent" if strong_card else "mba-prob-fill"
    icon_color = PALETTE.accent if strong_card else PALETTE.primary
    cat_icon = get_category_icon_svg(rec.category, size=15, color=icon_color)

    conf_pct = min(max(rec.confidence * 100.0, 0.0), 100.0)
    conviction_str = f"{rec.conviction:.2f}" if rec.conviction is not None else "Cheksiz"
    price_badge = (
        f'<span class="mba-rec-price">+{format_uzs(unit_price)}</span>'
        if unit_price > 0
        else ""
    )

    st.html(
        f"""
        <div class="{card_class}">
            <div class="mba-rec-header">
                <div class="mba-rec-title-group">
                    <span class="mba-rec-cat-icon">{cat_icon}</span>
                    <div>
                        <div class="mba-rec-product">{escape(rec.product)}</div>
                        <p class="mba-rec-cat-sub">{escape(rec.category)}</p>
                    </div>
                </div>
                <div class="mba-rec-badges">
                    {price_badge}
                    <span class="{badge_class}">{escape(rec.strategy_type)} &middot; {escape(rec.strength_label)}</span>
                </div>
            </div>
            <div class="mba-prob-row">
                <div class="mba-prob-track">
                    <div class="{bar_fill_class}" style="width: {conf_pct:.1f}%;"></div>
                </div>
                <span class="mba-prob-label">{conf_pct:.1f}% ehtimol</span>
            </div>
            <div class="mba-rec-metrics">
                <span>Lift: <strong>{rec.lift:.2f}x</strong></span>
                <span>Support: <strong>{rec.support * 100:.2f}%</strong></span>
                <span>Leverage: <strong>{rec.leverage:.4f}</strong></span>
                <span>Conviction: <strong>{conviction_str}</strong></span>
            </div>
            <p class="mba-rec-reason">{escape(rec.explanation)}</p>
        </div>
        """
    )


def _build_recommendations_chart(recommendations: list[RecommendationItem]) -> go.Figure:
    ordered = list(reversed(recommendations))
    products = [item.product for item in ordered]
    confidences = [item.confidence * 100.0 for item in ordered]
    lifts = [item.lift for item in ordered]
    colors = [PALETTE.accent if item.lift >= 2.0 else PALETTE.primary for item in ordered]

    fig = go.Figure(
        go.Bar(
            x=confidences,
            y=products,
            orientation="h",
            marker={"color": colors},
            text=[f"{c:.1f}% (Lift {l:.2f}x)" for c, l in zip(confidences, lifts, strict=False)],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE.text_secondary},
            cliponaxis=False,
            customdata=np.column_stack([lifts, [item.support * 100.0 for item in ordered]]),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Ehtimollik (Confidence): %{x:.1f}%<br>"
                "Lift: %{customdata[0]:.2f}x<br>"
                "Support: %{customdata[1]:.2f}%<extra></extra>"
            ),
        )
    )
    apply_corporate_plotly_layout(
        fig,
        height=max(290, 48 * len(ordered) + 70),
        x_title="Ehtimollik — Confidence (%)",
        y_title=None,
    )
    fig.update_xaxes(range=[0, 122], showgrid=True, gridcolor="#F1F5F9")
    fig.update_yaxes(showgrid=False)
    return fig


render_page_header(
    title="Xarid savatini real vaqtda bashorat qilish",
    subtitle=(
        "Mijoz savatiga mahsulotlarni tanlang: tizim Apriori assotsiatsiya qoidalari asosida "
        "eng yuqori ehtimollikdagi Cross-sell va Up-sell mahsulotlarini hamda chek o'sish salohiyatini hisoblab beradi."
    ),
    eyebrow="Tavsiya va bashorat dvigateli",
    icon="basket",
)

dataset = get_active_dataset()
render_active_dataset_banner(dataset)

if dataset.line_items.empty:
    render_empty_state(
        "Bashorat uchun ma'lumotlar mavjud emas",
        "Avval Ma'lumotlar bazasi bo'limida cheklar mavjudligini tekshiring.",
    )
    st.stop()

available_products = sorted(dataset.line_items["product_name"].dropna().astype(str).unique().tolist())
available_set = set(available_products)
product_categories = extract_product_categories(dataset.line_items)
product_prices = extract_product_prices(dataset.line_items)

if "predictor_basket" not in st.session_state:
    default_seed = [item for item in ["Non", "Sariyog'"] if item in available_set]
    st.session_state["predictor_basket"] = default_seed or available_products[:1]
else:
    st.session_state["predictor_basket"] = [
        item for item in st.session_state["predictor_basket"] if item in available_set
    ]

pred_support = float(st.session_state.get("pred_min_support", 0.02))
pred_confidence = float(st.session_state.get("pred_min_confidence", 0.25))
pred_lift = float(st.session_state.get("pred_min_lift", 1.15))
top_k = int(st.session_state.get("pred_top_k", 8))

top_left, top_right = st.columns([1.65, 1.0], gap="medium")

with top_left:
    with st.container(border=True):
        render_section_heading(
            "Mijozning joriy xarid savati",
            "Tezkor namunaviy savatni tanlang yoki katalogdan mahsulotlarni qo'lda belgilang.",
            icon="basket",
        )

        preset_cols = st.columns(len(PRESET_BASKETS) + 1, gap="small")
        for idx, (label, preset_items) in enumerate(PRESET_BASKETS):
            usable = any(item in available_set for item in preset_items)
            with preset_cols[idx]:
                st.button(
                    label,
                    key=f"preset_btn_{idx}",
                    disabled=not usable,
                    on_click=_apply_preset_basket,
                    args=(preset_items, available_set),
                    width="stretch",
                )
        with preset_cols[-1]:
            st.button(
                "Tozalash",
                key="clear_basket_btn",
                on_click=_clear_basket,
                width="stretch",
            )

        selected_basket = st.multiselect(
            "Savatdagi mahsulotlar",
            options=available_products,
            key="predictor_basket",
            placeholder="Mahsulot tanlang (masalan: Non, Sut, Makaron)...",
        )

    with st.expander("Bashorat sezgirligi parametrlari", icon=":material/tune:"):
        p1, p2, p3, p4 = st.columns(4, gap="medium")
        with p1:
            pred_support = float(
                st.slider(
                    "Minimal Support",
                    min_value=0.005,
                    max_value=0.15,
                    value=0.02,
                    step=0.005,
                    format="%.3f",
                    key="pred_min_support",
                )
            )
        with p2:
            pred_confidence = float(
                st.slider(
                    "Minimal Confidence",
                    min_value=0.10,
                    max_value=0.90,
                    value=0.25,
                    step=0.05,
                    format="%.2f",
                    key="pred_min_confidence",
                )
            )
        with p3:
            pred_lift = float(
                st.slider(
                    "Minimal Lift",
                    min_value=1.00,
                    max_value=4.00,
                    value=1.15,
                    step=0.05,
                    format="%.2f",
                    key="pred_min_lift",
                )
            )
        with p4:
            top_k = int(
                st.slider(
                    "Tavsiyalar soni",
                    min_value=3,
                    max_value=15,
                    value=8,
                    step=1,
                    key="pred_top_k",
                )
            )

_, apriori_result = compute_apriori_cached(
    dataset_signature=dataset.signature,
    min_support=pred_support,
    min_confidence=pred_confidence,
    min_lift=pred_lift,
    max_len=4,
    _line_items_df=dataset.line_items,
)

service = RecommendationService()
prediction = service.predict_next_items(
    selected_items=selected_basket,
    rules_df=apriori_result.rules,
    top_k=top_k,
    product_categories=product_categories,
)

with top_right:
    _render_receipt_summary_panel(
        selected_basket=selected_basket,
        recommendations=prediction.recommendations,
        product_categories=product_categories,
        product_prices=product_prices,
    )

if not selected_basket:
    render_empty_state(
        "Savat bo'sh",
        "Bashorat olish uchun yuqoridagi ro'yxatdan kamida bitta mahsulot tanlang yoki tayyor namunadan foydalaning.",
    )
    st.stop()

top_confidence = prediction.recommendations[0].confidence * 100.0 if prediction.recommendations else 0.0
max_rec_lift = max((r.lift for r in prediction.recommendations), default=0.0)
current_basket_val = sum(product_prices.get(item, 0.0) for item in selected_basket)

st.space("small")

render_kpi_row(
    [
        KpiCardData(
            label="Savatdagi mahsulotlar",
            value=f"{format_int(len(selected_basket))} xil",
            icon="basket",
            accent="primary",
            footnote=f"Joriy qiymat: {format_uzs(current_basket_val)}",
        ),
        KpiCardData(
            label="Mos kelgan qoidalar",
            value=format_int(len(prediction.matched_rules_df)),
            icon="network",
            accent="primary",
            footnote="Apriori mosliklari",
        ),
        KpiCardData(
            label="Tavsiya etilgan mahsulotlar",
            value=f"{format_int(len(prediction.recommendations))} ta",
            icon="check",
            accent="accent",
            footnote=f"Eng yuqori Lift: {max_rec_lift:.2f}x",
        ),
        KpiCardData(
            label="Eng yuqori ehtimollik",
            value=f"{top_confidence:.1f}%" if prediction.recommendations else "0.0%",
            icon="target",
            accent="accent",
            footnote=prediction.recommendations[0].product if prediction.recommendations else "Moslik topilmadi",
        ),
    ]
)

st.space("small")

if not prediction.recommendations:
    render_empty_state(
        "Joriy savat uchun mos assotsiatsiya qoidasi topilmadi",
        "Tanlangan mahsulotlar kombinatsiyasi uchun joriy chegaralar yuqori bo'lishi mumkin. "
        "Yuqoridagi 'Bashorat sezgirligi parametrlari' bo'limidan Support yoki Confidence qiymatini pasaytiring.",
    )
    st.stop()

left_col, right_col = st.columns([1.28, 1.0], gap="medium")

with left_col:
    render_section_heading(
        "Tavsiya etilayotgan keyingi mahsulotlar",
        "Ehtimollik (Confidence) va bog'liqlik kuchi (Lift) bo'yicha tartiblangan Cross-sell takliflari.",
        icon="target",
    )
    for idx, rec in enumerate(prediction.recommendations):
        card_col, btn_col = st.columns([4.1, 1.35], vertical_alignment="center")
        with card_col:
            _render_recommendation_card(rec, product_prices.get(rec.product, 0.0))
        with btn_col:
            st.button(
                "Qo'shish",
                icon=":material/add_circle:",
                key=f"add_rec_{idx}_{rec.product}",
                on_click=_add_item_to_basket,
                args=(rec.product,),
                width="stretch",
            )

with right_col:
    with st.container(border=True):
        render_section_heading(
            "Tavsiyalar reytingi",
            "Zumrad rang Lift >= 2.0 bo'lgan kuchli bog'liqliklarni ko'rsatadi.",
            icon="chart",
        )
        rec_fig = _build_recommendations_chart(prediction.recommendations)
        st.plotly_chart(
            rec_fig,
            width="stretch",
            config=PLOTLY_CONFIG,
            alt="Tavsiya etilayotgan mahsulotlarning Confidence va Lift taqqoslama grafigi",
        )

st.space("small")

with st.container(border=True):
    render_section_heading(
        "Batafsil tavsiyalar jadvali",
        "Barcha nomzod mahsulotlarning statistik ko'rsatkichlari va tavsiya strategiyasi.",
        icon="spreadsheet",
    )
    rec_df = service.recommendations_to_dataframe(prediction.recommendations)
    st.dataframe(
        rec_df,
        width="stretch",
        hide_index=True,
        alt="Bashorat qilingan mahsulotlar va metrikalar jadvali",
        column_config={
            "Ehtimollik (Confidence)": st.column_config.ProgressColumn(
                "Confidence", min_value=0.0, max_value=1.0, format="%.1%"
            ),
            "Bog'liqlik (Lift)": st.column_config.NumberColumn("Lift", format="%.2fx"),
            "Support": st.column_config.NumberColumn("Support", format="%.4f"),
            "Leverage": st.column_config.NumberColumn("Leverage", format="%.4f"),
            "Conviction": st.column_config.NumberColumn("Conviction", format="%.2f"),
            "Mos qoidalar": st.column_config.NumberColumn("Qoidalar soni", format="%d"),
        },
    )

with st.expander(
    f"Savatga mos kelgan barcha Apriori qoidalari ({format_int(len(prediction.matched_rules_df))} ta)",
    icon=":material/hub:",
):
    matched_display = prediction.matched_rules_df[
        ["antecedents_str", "consequents_str", "support", "confidence", "lift", "leverage", "conviction"]
    ].rename(
        columns={
            "antecedents_str": "Asos (Savatdan)",
            "consequents_str": "Natija (Tavsiya)",
            "support": "Support",
            "confidence": "Confidence",
            "lift": "Lift",
            "leverage": "Leverage",
            "conviction": "Conviction",
        }
    )
    st.dataframe(
        matched_display,
        width="stretch",
        hide_index=True,
        alt="Joriy savatga mos kelgan barcha Apriori qoidalari",
        column_config={
            "Support": st.column_config.NumberColumn("Support", format="%.4f"),
            "Confidence": st.column_config.ProgressColumn("Confidence", min_value=0.0, max_value=1.0, format="%.1%"),
            "Lift": st.column_config.NumberColumn("Lift", format="%.2fx"),
            "Leverage": st.column_config.NumberColumn("Leverage", format="%.4f"),
            "Conviction": st.column_config.NumberColumn("Conviction", format="%.2f"),
        },
    )
