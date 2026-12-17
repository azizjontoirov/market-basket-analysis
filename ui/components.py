"""Reusable executive UI components: headers, KPI cards, insight strips, and Plotly config."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from html import escape

import plotly.graph_objects as go
import streamlit as st

from config.settings import APRIORI_DEFAULTS, PALETTE
from services.data_service import ActiveDataset, clear_uploaded_dataset
from ui.icons import build_inline_sparkline_svg, get_icon_svg

PLOTLY_CONFIG: dict[str, object] = {
    "displayModeBar": "hover",
    "displaylogo": False,
    "modeBarButtonsToRemove": [
        "lasso2d",
        "select2d",
        "autoScale2d",
        "zoomIn2d",
        "zoomOut2d",
    ],
}


@dataclass(frozen=True)
class KpiCardData:
    """Display payload for a single executive KPI card."""

    label: str
    value: str
    icon: str = "chart"
    accent: str = "primary"
    delta_text: str | None = None
    delta_direction: str = "neutral"
    footnote: str | None = None
    sparkline: Sequence[float] | None = None


@dataclass(frozen=True)
class AprioriFilterParams:
    """User-selected Apriori threshold configuration."""

    min_support: float
    min_confidence: float
    min_lift: float
    max_len: int


def format_uzs(amount: float) -> str:
    """Format currency values in Uzbek som with space thousands separators."""
    rounded = int(round(amount))
    return f"{rounded:,}".replace(",", " ") + " so'm"


def format_int(value: int) -> str:
    """Format integer counts with space thousands separators."""
    return f"{int(value):,}".replace(",", " ")


def render_page_header(
    title: str,
    subtitle: str,
    eyebrow: str = "Market Basket Analysis",
    icon: str = "chart",
) -> None:
    """Render a consistent corporate page title block with vector emblem."""
    icon_svg = get_icon_svg(icon, size=20, color=PALETTE.primary)
    st.html(
        f"""
        <div class="mba-page-header">
            <div class="mba-page-header-left">
                <div class="mba-page-icon-box">{icon_svg}</div>
                <div>
                    <p class="mba-page-eyebrow">{escape(eyebrow)}</p>
                    <h1 class="mba-page-title">{escape(title)}</h1>
                    <p class="mba-page-subtitle">{escape(subtitle)}</p>
                </div>
            </div>
        </div>
        """
    )


def render_section_heading(title: str, subtitle: str | None = None, icon: str = "chart") -> None:
    """Render a crisp card section heading paired with a restrained vector icon."""
    icon_svg = get_icon_svg(icon, size=15, color=PALETTE.primary)
    sub_html = f'<p class="mba-card-head-sub">{escape(subtitle)}</p>' if subtitle else ""
    st.html(
        f"""
        <div class="mba-card-head">
            <span class="mba-card-head-icon">{icon_svg}</span>
            <h3 class="mba-card-head-title">{escape(title)}</h3>
        </div>
        {sub_html}
        """
    )


def render_insight_strip(
    html_safe_message: str,
    *,
    tone: str = "accent",
    icon: str = "insight",
) -> None:
    """Render a concise auto-computed analytical takeaway under charts or tables."""
    strip_class = "mba-insight-strip mba-insight-strip--primary" if tone == "primary" else "mba-insight-strip"
    icon_color = PALETTE.primary if tone == "primary" else PALETTE.accent
    icon_svg = get_icon_svg(icon, size=15, color=icon_color)
    st.html(
        f"""
        <div class="{strip_class}">
            <span class="mba-insight-icon">{icon_svg}</span>
            <p class="mba-insight-text">{html_safe_message}</p>
        </div>
        """
    )


def render_active_dataset_banner(dataset: ActiveDataset) -> None:
    """Show which dataset (SQLite or uploaded CSV) is currently driving analytics."""
    receipt_count = int(dataset.line_items["receipt_no"].nunique()) if not dataset.line_items.empty else 0
    product_count = int(dataset.line_items["product_name"].nunique()) if not dataset.line_items.empty else 0
    dot_class = "mba-dataset-dot mba-dataset-dot--csv" if dataset.is_uploaded_csv else "mba-dataset-dot"
    source_icon = get_icon_svg(
        "spreadsheet" if dataset.is_uploaded_csv else "database",
        size=14,
        color=PALETTE.primary if dataset.is_uploaded_csv else PALETTE.accent,
    )

    col_info, col_action = st.columns([5, 1], vertical_alignment="center")
    with col_info:
        st.html(
            f"""
            <div class="mba-dataset-pill">
                <span class="{dot_class}"></span>
                {source_icon}
                <span><strong>Faol manba:</strong> {escape(dataset.source_name)}
                &nbsp;|&nbsp; {format_int(receipt_count)} ta chek
                &nbsp;|&nbsp; {format_int(product_count)} xil mahsulot</span>
            </div>
            """
        )
    if dataset.is_uploaded_csv:
        with col_action:
            if st.button("Bazaga qaytish", key=f"reset_csv_{dataset.signature[:8]}", width="stretch"):
                clear_uploaded_dataset()
                st.rerun()


def render_kpi_row(cards: Sequence[KpiCardData]) -> None:
    """Render equal-height executive KPI cards with vector icons, deltas, and sparklines."""
    if not cards:
        return

    cards_html_parts: list[str] = []
    for card in cards:
        is_accent = card.accent == "accent"
        card_cls = "mba-kpi-card mba-kpi-card--accent" if is_accent else "mba-kpi-card"
        icon_cls = "mba-kpi-icon mba-kpi-icon--accent" if is_accent else "mba-kpi-icon"
        icon_color = PALETTE.accent if is_accent else PALETTE.primary
        icon_svg = get_icon_svg(card.icon, size=16, color=icon_color)

        left_footer = ""
        if card.delta_text:
            delta_cls = {
                "up": "mba-kpi-delta mba-kpi-delta--up",
                "down": "mba-kpi-delta mba-kpi-delta--down",
            }.get(card.delta_direction, "mba-kpi-delta mba-kpi-delta--neutral")
            left_footer = f'<span class="{delta_cls}">{escape(card.delta_text)}</span>'
        elif card.footnote:
            left_footer = f'<span class="mba-kpi-footnote">{escape(card.footnote)}</span>'

        spark_svg = ""
        if card.sparkline and len(card.sparkline) >= 2:
            spark_svg = build_inline_sparkline_svg(
                [float(v) for v in card.sparkline],
                stroke_color=icon_color,
            )

        cards_html_parts.append(
            f"""
            <div class="{card_cls}">
                <div class="mba-kpi-top">
                    <p class="mba-kpi-label">{escape(card.label)}</p>
                    <span class="{icon_cls}">{icon_svg}</span>
                </div>
                <p class="mba-kpi-value">{escape(card.value)}</p>
                <div class="mba-kpi-bottom">
                    <div>{left_footer}</div>
                    <div>{spark_svg}</div>
                </div>
            </div>
            """
        )

    col_count = len(cards)
    grid_html = (
        f'<div class="mba-kpi-grid" style="grid-template-columns: repeat({col_count}, minmax(0, 1fr));">'
        + "".join(cards_html_parts)
        + "</div>"
    )
    st.html(grid_html)


def render_apriori_controls(key_prefix: str = "apriori", show_max_len: bool = True) -> AprioriFilterParams:
    """Render standardized Apriori threshold sliders in a bordered control panel."""
    with st.container(border=True):
        render_section_heading(
            "Apriori algoritmi parametrlari",
            "Support, Confidence va Lift chegaralarini o'zgartirish orqali qoidalar qat'iyligini boshqaring.",
            icon="target",
        )
        col_count = 4 if show_max_len else 3
        cols = st.columns(col_count, gap="medium")

        with cols[0]:
            min_support = st.slider(
                "Minimal Support",
                min_value=APRIORI_DEFAULTS.support_min,
                max_value=APRIORI_DEFAULTS.support_max,
                value=APRIORI_DEFAULTS.min_support,
                step=APRIORI_DEFAULTS.support_step,
                format="%.3f",
                key=f"{key_prefix}_min_support",
                help="Mahsulotlar to'plamining jami cheklarda uchrash ulushi (masalan, 0.03 = 3%).",
            )

        with cols[1]:
            min_confidence = st.slider(
                "Minimal Confidence",
                min_value=APRIORI_DEFAULTS.confidence_min,
                max_value=APRIORI_DEFAULTS.confidence_max,
                value=APRIORI_DEFAULTS.min_confidence,
                step=APRIORI_DEFAULTS.confidence_step,
                format="%.2f",
                key=f"{key_prefix}_min_confidence",
                help="Asos mahsulot olinganda natija mahsulotining ham olinish shartli ehtimolligi.",
            )

        with cols[2]:
            min_lift = st.slider(
                "Minimal Lift",
                min_value=APRIORI_DEFAULTS.lift_min,
                max_value=APRIORI_DEFAULTS.lift_max,
                value=APRIORI_DEFAULTS.min_lift,
                step=APRIORI_DEFAULTS.lift_step,
                format="%.2f",
                key=f"{key_prefix}_min_lift",
                help="Lift > 1.0 mahsulotlar orasida tasodifiylikdan yuqori ijobiy bog'liqlik borligini bildiradi.",
            )

        if show_max_len:
            with cols[3]:
                max_len = st.slider(
                    "Maksimal to'plam uzunligi",
                    min_value=2,
                    max_value=5,
                    value=APRIORI_DEFAULTS.max_len,
                    step=1,
                    key=f"{key_prefix}_max_len",
                    help="Bitta qoidada qatnashadigan mahsulotlarning eng ko'p soni.",
                )
        else:
            max_len = APRIORI_DEFAULTS.max_len

    return AprioriFilterParams(
        min_support=float(min_support),
        min_confidence=float(min_confidence),
        min_lift=float(min_lift),
        max_len=int(max_len),
    )


def render_empty_state(title: str, description: str) -> None:
    """Render a clean empty-state panel when no records or rules match filters."""
    st.html(
        f"""
        <div class="mba-empty-box">
            <p class="mba-empty-title">{escape(title)}</p>
            <p class="mba-empty-text">{escape(description)}</p>
        </div>
        """
    )


def apply_corporate_plotly_layout(
    fig: go.Figure,
    *,
    height: int = 380,
    x_title: str | None = None,
    y_title: str | None = None,
    show_legend: bool = False,
) -> go.Figure:
    """Apply uniform corporate light visual styling to any Plotly figure."""
    fig.update_layout(
        height=height,
        paper_bgcolor=PALETTE.background,
        plot_bgcolor=PALETTE.background,
        font={
            "family": "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
            "color": PALETTE.text_primary,
            "size": 12,
        },
        margin={"l": 14, "r": 16, "t": 18, "b": 14},
        showlegend=show_legend,
        hoverlabel={
            "bgcolor": PALETTE.text_primary,
            "bordercolor": PALETTE.text_primary,
            "font": {"color": "#FFFFFF", "size": 12},
        },
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1.0,
            "font": {"size": 11, "color": PALETTE.text_secondary},
        },
    )
    fig.update_xaxes(
        title_text=x_title,
        showgrid=False,
        linecolor=PALETTE.border,
        linewidth=1,
        tickfont={"color": PALETTE.text_secondary, "size": 11},
        title_font={"color": PALETTE.text_secondary, "size": 12},
    )
    fig.update_yaxes(
        title_text=y_title,
        gridcolor="#F1F5F9",
        gridwidth=1,
        zerolinecolor=PALETTE.border,
        tickfont={"color": PALETTE.text_secondary, "size": 11},
        title_font={"color": PALETTE.text_secondary, "size": 12},
    )
    return fig
