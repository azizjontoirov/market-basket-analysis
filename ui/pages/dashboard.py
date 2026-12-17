"""Dashboard page: executive KPIs, top products, temporal trends, and live business insights."""

from __future__ import annotations

from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.settings import PALETTE
from services.data_service import get_active_dataset
from ui.components import (
    PLOTLY_CONFIG,
    KpiCardData,
    apply_corporate_plotly_layout,
    format_int,
    format_uzs,
    render_active_dataset_banner,
    render_empty_state,
    render_insight_strip,
    render_kpi_row,
    render_page_header,
    render_section_heading,
)
from ui.icons import get_payment_icon_svg


def _compute_period_delta(
    receipts_df: pd.DataFrame,
    metric: str,
) -> tuple[str | None, str]:
    """Compare second half vs first half of the selected period for period-over-period context."""
    ts_df = receipts_df.dropna(subset=["timestamp"]).sort_values("timestamp")
    if len(ts_df) < 20:
        return None, "neutral"

    min_ts = ts_df["timestamp"].min()
    max_ts = ts_df["timestamp"].max()
    span_days = (max_ts - min_ts).days
    if span_days < 6:
        return None, "neutral"

    midpoint = min_ts + (max_ts - min_ts) / 2
    first_half = ts_df[ts_df["timestamp"] < midpoint]
    second_half = ts_df[ts_df["timestamp"] >= midpoint]
    if first_half.empty or second_half.empty:
        return None, "neutral"

    if metric == "count":
        prev_val = float(len(first_half))
        curr_val = float(len(second_half))
    elif metric == "basket":
        prev_val = float(first_half["item_count"].mean())
        curr_val = float(second_half["item_count"].mean())
    else:
        prev_val = float(first_half["total_amount"].mean())
        curr_val = float(second_half["total_amount"].mean())

    if prev_val <= 0:
        return None, "neutral"

    pct_change = ((curr_val - prev_val) / prev_val) * 100.0
    sign = "+" if pct_change > 0 else ""
    half_days = max(1, span_days // 2)
    label = f"{sign}{pct_change:.1f}% (oxirgi {half_days} kun)"
    direction = "up" if pct_change > 0.4 else ("down" if pct_change < -0.4 else "neutral")
    return label, direction


def _build_top_products_chart(df: pd.DataFrame, total_receipts: int) -> tuple[go.Figure, pd.DataFrame]:
    product_counts = (
        df.groupby("product_name")["receipt_no"]
        .nunique()
        .sort_values(ascending=False)
        .head(10)
        .reset_index(name="receipt_count")
    )
    product_counts["share_pct"] = (product_counts["receipt_count"] / max(total_receipts, 1)) * 100.0
    plot_df = product_counts.sort_values("receipt_count", ascending=True)

    bar_colors = [
        PALETTE.accent if idx >= len(plot_df) - 3 else PALETTE.primary
        for idx in range(len(plot_df))
    ]

    fig = go.Figure(
        go.Bar(
            x=plot_df["receipt_count"],
            y=plot_df["product_name"],
            orientation="h",
            marker={"color": bar_colors, "line": {"width": 0}},
            text=[
                f"{int(cnt)} ({share:.1f}%)"
                for cnt, share in zip(plot_df["receipt_count"], plot_df["share_pct"], strict=False)
            ],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE.text_secondary},
            cliponaxis=False,
            customdata=plot_df["share_pct"],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Uchrash soni: %{x} ta chek<br>"
                "Cheklardagi ulushi: %{customdata:.1f}%<extra></extra>"
            ),
        )
    )
    max_val = int(plot_df["receipt_count"].max()) if not plot_df.empty else 10
    apply_corporate_plotly_layout(fig, height=365, x_title="Cheklar soni", y_title=None)
    fig.update_xaxes(range=[0, max_val * 1.26], showgrid=True, gridcolor="#F1F5F9")
    fig.update_yaxes(showgrid=False)
    return fig, product_counts


def _build_time_dynamics_chart(receipts_df: pd.DataFrame, granularity: str) -> tuple[go.Figure, pd.DataFrame]:
    ts_df = receipts_df.dropna(subset=["timestamp"]).copy()
    if granularity == "Haftalik":
        grouped = (
            ts_df.set_index("timestamp")
            .resample("W")["receipt_no"]
            .count()
            .reset_index(name="receipt_count")
        )
        period_label = "Hafta"
    else:
        ts_df["period"] = ts_df["timestamp"].dt.floor("D")
        grouped = (
            ts_df.groupby("period")["receipt_no"]
            .count()
            .reset_index(name="receipt_count")
            .rename(columns={"period": "timestamp"})
        )
        period_label = "Sana"

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=grouped["timestamp"],
            y=grouped["receipt_count"],
            mode="lines+markers",
            name="Cheklar soni",
            line={"color": PALETTE.primary, "width": 2.1},
            marker={"size": 4.5, "color": PALETTE.primary},
            fill="tozeroy",
            fillcolor="rgba(30, 58, 138, 0.07)",
            hovertemplate="<b>%{x|%Y-%m-%d}</b><br>Cheklar: %{y} ta<extra></extra>",
        )
    )

    if granularity == "Kunlik" and len(grouped) >= 7:
        grouped["ma7"] = grouped["receipt_count"].rolling(window=7, min_periods=1).mean()
        fig.add_trace(
            go.Scatter(
                x=grouped["timestamp"],
                y=grouped["ma7"],
                mode="lines",
                name="7 kunlik harakatlanuvchi o'rtacha",
                line={"color": PALETTE.accent, "width": 2.0, "dash": "dot"},
                hovertemplate="<b>%{x|%Y-%m-%d}</b><br>7 kunlik o'rtacha: %{y:.1f} ta<extra></extra>",
            )
        )

    apply_corporate_plotly_layout(
        fig,
        height=330,
        x_title=period_label,
        y_title="Cheklar soni",
        show_legend=(granularity == "Kunlik" and len(grouped) >= 7),
    )
    return fig, grouped


def _build_hourly_activity_chart(receipts_df: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    ts_df = receipts_df.dropna(subset=["timestamp"]).copy()
    ts_df["hour"] = ts_df["timestamp"].dt.hour
    hourly = (
        ts_df.groupby("hour")["receipt_no"]
        .count()
        .reindex(range(8, 22), fill_value=0)
        .reset_index(name="receipt_count")
    )
    hourly["hour_label"] = hourly["hour"].map(lambda h: f"{h:02d}:00")

    peak_threshold = float(hourly["receipt_count"].quantile(0.75)) if not hourly.empty else 0.0
    colors = [
        PALETTE.accent if val >= peak_threshold and val > 0 else "#CBD5E1"
        for val in hourly["receipt_count"]
    ]

    fig = go.Figure(
        go.Bar(
            x=hourly["hour_label"],
            y=hourly["receipt_count"],
            marker={"color": colors},
            hovertemplate="<b>Soat %{x}</b><br>Cheklar soni: %{y} ta<extra></extra>",
        )
    )
    apply_corporate_plotly_layout(fig, height=365, x_title="Kun soatlari", y_title="Cheklar soni")
    return fig, hourly


def _build_basket_size_chart(receipts_df: pd.DataFrame) -> go.Figure:
    size_dist = receipts_df["item_count"].value_counts().sort_index().reset_index()
    size_dist.columns = ["item_count", "receipt_count"]

    fig = go.Figure(
        go.Bar(
            x=size_dist["item_count"].astype(str),
            y=size_dist["receipt_count"],
            marker={"color": PALETTE.primary},
            hovertemplate="<b>%{x} xil mahsulot</b><br>Cheklar: %{y} ta<extra></extra>",
        )
    )
    apply_corporate_plotly_layout(fig, height=310, x_title="Bitta chekdagi mahsulotlar soni", y_title="Cheklar soni")
    return fig


def _build_category_share_chart(df: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    cat_df = (
        df.groupby("category")
        .agg(item_occurrences=("product_name", "count"), revenue=("line_total", "sum"))
        .sort_values("item_occurrences", ascending=True)
        .reset_index()
    )

    fig = go.Figure(
        go.Bar(
            x=cat_df["item_occurrences"],
            y=cat_df["category"],
            orientation="h",
            marker={"color": PALETTE.accent},
            customdata=cat_df["revenue"],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Sotilgan qatorlar: %{x} ta<br>"
                "Jami aylanma: %{customdata:,.0f} so'm<extra></extra>"
            ),
        )
    )
    apply_corporate_plotly_layout(fig, height=310, x_title="Sotilgan pozitsiyalar soni", y_title=None)
    fig.update_xaxes(showgrid=True, gridcolor="#F1F5F9")
    fig.update_yaxes(showgrid=False)
    return fig, cat_df


def _render_payment_breakdown(receipts_df: pd.DataFrame) -> None:
    if receipts_df.empty or "payment_method" not in receipts_df.columns:
        return
    counts = receipts_df["payment_method"].value_counts()
    total = max(int(counts.sum()), 1)

    cards_html: list[str] = []
    for method, cnt in counts.head(3).items():
        pct = (int(cnt) / total) * 100.0
        icon_svg = get_payment_icon_svg(str(method), size=17, color=PALETTE.primary)
        cards_html.append(
            f"""
            <div class="mba-payment-item">
                <div class="mba-payment-left">
                    <span class="mba-card-head-icon">{icon_svg}</span>
                    <div>
                        <p class="mba-payment-name">{escape(str(method))}</p>
                        <p class="mba-payment-count">{format_int(int(cnt))} ta chek</p>
                    </div>
                </div>
                <span class="mba-payment-pct">{pct:.1f}%</span>
            </div>
            """
        )

    st.html('<div class="mba-payment-grid">' + "".join(cards_html) + "</div>")


def _build_executive_summary_csv(
    receipts_df: pd.DataFrame,
    top_products_df: pd.DataFrame,
) -> bytes:
    summary_rows = [
        {"Korsatkich": "Jami cheklar soni", "Qiymat": len(receipts_df)},
        {"Korsatkich": "O'rtacha savat hajmi (xil)", "Qiymat": round(float(receipts_df["item_count"].mean()), 2)},
        {"Korsatkich": "O'rtacha chek qiymati (so'm)", "Qiymat": round(float(receipts_df["total_amount"].mean()), 0)},
        {"Korsatkich": "Jami savdo aylanmasi (so'm)", "Qiymat": round(float(receipts_df["total_amount"].sum()), 0)},
    ]
    for _, row in top_products_df.head(5).iterrows():
        summary_rows.append(
            {
                "Korsatkich": f"TOP mahsulot — {row['product_name']}",
                "Qiymat": f"{int(row['receipt_count'])} chek ({float(row['share_pct']):.1f}%)",
            }
        )
    return pd.DataFrame(summary_rows).to_csv(index=False).encode("utf-8-sig")


render_page_header(
    title="Umumiy tahlil va sotuv ko'rsatkichlari",
    subtitle=(
        "Supermarket tranzaksiyalari, o'rtacha savat hajmi, eng talabgir mahsulotlar "
        "hamda kunlik va soatlik xarid dinamikasi bo'yicha asosiy analitik ko'rsatkichlar."
    ),
    eyebrow="Analitik boshqaruv paneli",
    icon="chart",
)

dataset = get_active_dataset()
render_active_dataset_banner(dataset)

line_items = dataset.line_items.copy()

if line_items.empty:
    render_empty_state(
        "Ma'lumotlar mavjud emas",
        "Bazada cheklar topilmadi. Ma'lumotlar bazasi bo'limidan yangi chek qo'shing yoki CSV fayl yuklang.",
    )
    st.stop()

valid_dates = line_items["timestamp"].dropna()
min_date = valid_dates.min().date() if not valid_dates.empty else None
max_date = valid_dates.max().date() if not valid_dates.empty else None
categories_available = sorted(line_items["category"].dropna().astype(str).unique().tolist())

with st.container(border=True):
    f_col1, f_col2 = st.columns([2, 3], vertical_alignment="bottom")
    with f_col1:
        if min_date and max_date:
            selected_dates = st.date_input(
                "Tahlil davri",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                key="dash_date_range",
            )
        else:
            selected_dates = None
    with f_col2:
        selected_categories = st.multiselect(
            "Mahsulot turkumlari bo'yicha filtr",
            options=categories_available,
            default=[],
            placeholder="Barcha turkumlar ko'rsatilmoqda",
            key="dash_categories",
        )

filtered_df = line_items
if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
    start_dt, end_dt = selected_dates
    filtered_df = filtered_df[
        (filtered_df["timestamp"].dt.date >= start_dt)
        & (filtered_df["timestamp"].dt.date <= end_dt)
    ]

if selected_categories:
    filtered_df = filtered_df[filtered_df["category"].isin(selected_categories)]

if filtered_df.empty:
    render_empty_state(
        "Tanlangan filtrlar bo'yicha natija topilmadi",
        "Davr oralig'ini kengaytiring yoki mahsulot turkumi filtrini tozalang.",
    )
    st.stop()

receipts_summary = (
    filtered_df.groupby("receipt_no", as_index=False)
    .agg(
        timestamp=("timestamp", "first"),
        item_count=("product_name", "nunique"),
        total_amount=("line_total", "sum"),
        payment_method=("payment_method", "first"),
    )
)

total_receipts = len(receipts_summary)
avg_basket_size = float(receipts_summary["item_count"].mean())
unique_products = int(filtered_df["product_name"].nunique())
total_revenue = float(receipts_summary["total_amount"].sum())
avg_receipt_value = float(receipts_summary["total_amount"].mean())

receipt_delta, receipt_dir = _compute_period_delta(receipts_summary, "count")
basket_delta, basket_dir = _compute_period_delta(receipts_summary, "basket")
value_delta, value_dir = _compute_period_delta(receipts_summary, "value")

daily_series = (
    receipts_summary.dropna(subset=["timestamp"])
    .assign(day=lambda d: d["timestamp"].dt.floor("D"))
    .groupby("day")
    .agg(cnt=("receipt_no", "count"), avg_size=("item_count", "mean"))
    .tail(21)
)

render_kpi_row(
    [
        KpiCardData(
            label="Jami cheklar soni",
            value=format_int(total_receipts),
            icon="receipt",
            accent="primary",
            delta_text=receipt_delta,
            delta_direction=receipt_dir,
            footnote=None if receipt_delta else "Tanlangan davrdagi cheklar",
            sparkline=daily_series["cnt"].tolist() if len(daily_series) >= 3 else None,
        ),
        KpiCardData(
            label="O'rtacha savat hajmi",
            value=f"{avg_basket_size:.2f} xil",
            icon="basket",
            accent="accent",
            delta_text=basket_delta,
            delta_direction=basket_dir,
            footnote=None if basket_delta else "Bir chekdagi o'rtacha turlar",
            sparkline=daily_series["avg_size"].tolist() if len(daily_series) >= 3 else None,
        ),
        KpiCardData(
            label="Noyob mahsulotlar",
            value=f"{format_int(unique_products)} tur",
            icon="cube",
            accent="primary",
            footnote=f"Jami {format_int(len(filtered_df))} ta sotuv qatori",
        ),
        KpiCardData(
            label="O'rtacha chek qiymati",
            value=format_uzs(avg_receipt_value),
            icon="currency",
            accent="accent",
            delta_text=value_delta,
            delta_direction=value_dir,
            footnote=f"Jami: {format_uzs(total_revenue)}" if not value_delta else None,
        ),
    ]
)

st.space("small")

row1_left, row1_right = st.columns([1.15, 1.0], gap="medium")

with row1_left:
    with st.container(border=True):
        render_section_heading(
            "Eng ko'p sotilgan TOP-10 mahsulotlar",
            "Har bir mahsulot uchragan cheklar soni va umumiy ulushi (TOP-3 zumrad rangda).",
            icon="chart",
        )
        top_fig, top_products_df = _build_top_products_chart(filtered_df, total_receipts)
        st.plotly_chart(
            top_fig,
            width="stretch",
            config=PLOTLY_CONFIG,
            alt="Eng ko'p sotilgan TOP-10 mahsulotlar reytingi",
        )
        if not top_products_df.empty:
            leader = top_products_df.iloc[0]
            top3_names = ", ".join(top_products_df["product_name"].head(3).tolist())
            render_insight_strip(
                f"<strong>Yetakchi mahsulot:</strong> {escape(str(leader['product_name']))} "
                f"({format_int(int(leader['receipt_count']))} ta chekda, {float(leader['share_pct']):.1f}% ulush). "
                f"Eng barqaror uchlik: <strong>{escape(top3_names)}</strong>.",
                tone="accent",
                icon="trending",
            )

with row1_right:
    with st.container(border=True):
        render_section_heading(
            "Soatlik xarid faolligi",
            "Kunduzgi va kechki eng tig'iz xarid soatlari alohida ajratib ko'rsatilgan.",
            icon="insight",
        )
        hourly_fig, hourly_df = _build_hourly_activity_chart(receipts_summary)
        st.plotly_chart(
            hourly_fig,
            width="stretch",
            config=PLOTLY_CONFIG,
            alt="Soatlar kesimida xarid cheklari taqsimoti",
        )
        if not hourly_df.empty and int(hourly_df["receipt_count"].sum()) > 0:
            peak_row = hourly_df.loc[hourly_df["receipt_count"].idxmax()]
            peak_hr = int(peak_row["hour"])
            peak_cnt = int(peak_row["receipt_count"])
            peak_share = (peak_cnt / max(int(hourly_df["receipt_count"].sum()), 1)) * 100.0
            render_insight_strip(
                f"<strong>Eng tig'iz xarid vaqti:</strong> {peak_hr:02d}:00–{peak_hr + 1:02d}:00 oralig'i "
                f"({format_int(peak_cnt)} ta chek — kunlik oqimning <strong>{peak_share:.1f}%</strong> qismi).",
                tone="primary",
                icon="insight",
            )

st.space("small")

with st.container(border=True):
    header_col, toggle_col = st.columns([3, 1], vertical_alignment="center")
    with header_col:
        render_section_heading(
            "Xaridlar dinamikasi",
            "Tanlangan davr bo'yicha cheklar sonining o'zgarish trendi va 7 kunlik o'rtacha.",
            icon="trending",
        )
    with toggle_col:
        granularity = st.segmented_control(
            "Davriylik",
            options=["Kunlik", "Haftalik"],
            default="Kunlik",
            label_visibility="collapsed",
            key="dash_time_granularity",
        )
    active_granularity = granularity or "Kunlik"
    time_fig, time_df = _build_time_dynamics_chart(receipts_summary, active_granularity)
    st.plotly_chart(
        time_fig,
        width="stretch",
        config=PLOTLY_CONFIG,
        alt=f"{active_granularity} xarid cheklari dinamikasi",
    )
    if not time_df.empty:
        peak_period = time_df.loc[time_df["receipt_count"].idxmax()]
        avg_period = float(time_df["receipt_count"].mean())
        period_str = pd.Timestamp(peak_period["timestamp"]).strftime("%Y-%m-%d")
        unit_text = "haftalik" if active_granularity == "Haftalik" else "kunlik"
        render_insight_strip(
            f"O'rtacha {unit_text} faollik: <strong>{avg_period:.1f} ta chek</strong>. "
            f"Eng yuqori ko'rsatkich <strong>{period_str}</strong> sanasida qayd etilgan "
            f"({format_int(int(peak_period['receipt_count']))} ta chek).",
            tone="primary",
            icon="trending",
        )

st.space("small")

row3_left, row3_right = st.columns(2, gap="medium")

with row3_left:
    with st.container(border=True):
        render_section_heading(
            "Savat hajmi taqsimoti",
            "Mijozlar bir tashrifda asosan necha xil mahsulot xarid qilishi.",
            icon="basket",
        )
        basket_fig = _build_basket_size_chart(receipts_summary)
        st.plotly_chart(
            basket_fig,
            width="stretch",
            config=PLOTLY_CONFIG,
            alt="Chekdagi mahsulotlar soni bo'yicha taqsimot",
        )
        multi_share = float((receipts_summary["item_count"] >= 3).mean() * 100.0)
        render_insight_strip(
            f"Cheklarning <strong>{multi_share:.1f}%</strong> qismida 3 va undan ortiq xil mahsulot "
            "birga olingan — assotsiatsiya qoidalarini qurish uchun yuqori sifatli baza.",
            tone="accent",
            icon="basket",
        )

with row3_right:
    with st.container(border=True):
        render_section_heading(
            "Turkumlar bo'yicha sotuv hajmi",
            "Mahsulot turkumlari kesimida jami sotilgan pozitsiyalar soni.",
            icon="layers",
        )
        cat_fig, cat_df = _build_category_share_chart(filtered_df)
        st.plotly_chart(
            cat_fig,
            width="stretch",
            config=PLOTLY_CONFIG,
            alt="Mahsulot turkumlari bo'yicha sotuvlar",
        )
        if not cat_df.empty:
            top_cat = cat_df.iloc[-1]
            top_cat_share = (float(top_cat["item_occurrences"]) / max(len(filtered_df), 1)) * 100.0
            render_insight_strip(
                f"<strong>Yetakchi turkum:</strong> {escape(str(top_cat['category']))} "
                f"({top_cat_share:.1f}% ulush, aylanma: {format_uzs(float(top_cat['revenue']))}).",
                tone="accent",
                icon="layers",
            )

st.space("small")

with st.container(border=True):
    pay_head_col, exp_btn_col = st.columns([3.2, 1.3], vertical_alignment="center")
    with pay_head_col:
        render_section_heading(
            "To'lov usullari tuzilmasi",
            "Kassadagi cheklarning to'lov turlari bo'yicha taqsimoti.",
            icon="card",
        )
    with exp_btn_col:
        st.download_button(
            label="Qisqa hisobotni yuklab olish (CSV)",
            data=_build_executive_summary_csv(receipts_summary, top_products_df),
            file_name="umumiy_tahlil_hisoboti.csv",
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
        )
    _render_payment_breakdown(receipts_summary)
