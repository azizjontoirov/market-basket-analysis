"""Association rules page: Apriori mining, scatter plot, network graph, lift heatmap, and CSV export."""

from __future__ import annotations

from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.settings import PALETTE
from core.apriori_engine import (
    NetworkGraphData,
    build_association_network_data,
    build_pairwise_lift_matrix,
    prepare_rules_for_export,
)
from services.data_service import compute_apriori_cached, get_active_dataset
from ui.components import (
    PLOTLY_CONFIG,
    KpiCardData,
    apply_corporate_plotly_layout,
    format_int,
    render_active_dataset_banner,
    render_apriori_controls,
    render_empty_state,
    render_insight_strip,
    render_kpi_row,
    render_page_header,
    render_section_heading,
)


def _build_scatter_chart(rules_df: pd.DataFrame) -> go.Figure:
    plot_df = rules_df.copy()
    plot_df["support_pct"] = plot_df["support"] * 100.0
    plot_df["confidence_pct"] = plot_df["confidence"] * 100.0
    plot_df["conviction_label"] = plot_df["conviction"].map(
        lambda v: f"{v:.2f}" if pd.notna(v) and np.isfinite(v) else "Cheksiz"
    )
    lift_clipped = plot_df["lift"].clip(lower=1.0, upper=10.0)
    marker_sizes = 9.0 + (lift_clipped - 1.0) * 2.1

    fig = go.Figure(
        go.Scatter(
            x=plot_df["support_pct"],
            y=plot_df["confidence_pct"],
            mode="markers",
            marker={
                "size": marker_sizes,
                "color": plot_df["lift"],
                "colorscale": [
                    [0.0, "#BFDBFE"],
                    [0.45, "#2563EB"],
                    [0.75, "#1E3A8A"],
                    [1.0, "#0F766E"],
                ],
                "showscale": True,
                "colorbar": {
                    "title": {"text": "Lift", "font": {"size": 11, "color": PALETTE.text_secondary}},
                    "thickness": 13,
                    "tickfont": {"size": 11, "color": PALETTE.text_secondary},
                },
                "line": {"width": 0.9, "color": "#FFFFFF"},
                "opacity": 0.88,
            },
            customdata=np.column_stack(
                [
                    plot_df["rule_label"],
                    plot_df["lift"],
                    plot_df["leverage"],
                    plot_df["conviction_label"],
                ]
            ),
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "Support: %{x:.2f}%<br>"
                "Confidence: %{y:.1f}%<br>"
                "Lift: %{customdata[1]:.2f}x<br>"
                "Leverage: %{customdata[2]:.4f}<br>"
                "Conviction: %{customdata[3]}<extra></extra>"
            ),
        )
    )
    apply_corporate_plotly_layout(
        fig,
        height=435,
        x_title="Support (%)",
        y_title="Confidence (%)",
    )
    fig.update_xaxes(showgrid=True, gridcolor="#F1F5F9")
    return fig


def _build_network_graph(graph_data: NetworkGraphData) -> go.Figure:
    fig = go.Figure()

    # Three crisp visual tiers for edge strength
    tiers = (
        ("Lift < 2.5x", lambda e: e.lift < 2.5, "#CBD5E1", 1.3),
        ("Lift 2.5x – 5.0x", lambda e: 2.5 <= e.lift < 5.0, "#3B82F6", 2.1),
        ("Lift >= 5.0x (Kuchli)", lambda e: e.lift >= 5.0, PALETTE.accent, 3.0),
    )

    for label, predicate, color, width in tiers:
        xs: list[float | None] = []
        ys: list[float | None] = []
        for edge in graph_data.edges:
            if predicate(edge):
                xs.extend([edge.x0, edge.x1, None])
                ys.extend([edge.y0, edge.y1, None])
        if xs:
            fig.add_trace(
                go.Scatter(
                    x=xs,
                    y=ys,
                    mode="lines",
                    name=label,
                    line={"width": width, "color": color},
                    hoverinfo="skip",
                )
            )

    # Interactive midpoint anchors so users can inspect exact rule metrics on any edge
    mid_x = [(e.x0 + e.x1) / 2.0 for e in graph_data.edges]
    mid_y = [(e.y0 + e.y1) / 2.0 for e in graph_data.edges]
    edge_hovers = [
        f"<b>{e.source} -> {e.target}</b><br>"
        f"Lift: {e.lift:.2f}x<br>"
        f"Confidence: {e.confidence * 100:.1f}%<br>"
        f"Support: {e.support * 100:.2f}%"
        for e in graph_data.edges
    ]
    fig.add_trace(
        go.Scatter(
            x=mid_x,
            y=mid_y,
            mode="markers",
            showlegend=False,
            marker={"size": 10, "color": "rgba(15, 118, 110, 0.0)"},
            hovertext=edge_hovers,
            hovertemplate="%{hovertext}<extra></extra>",
        )
    )

    supports = [n.support for n in graph_data.nodes]
    max_sup = max(supports) if supports else 1.0
    node_sizes = [16.0 + (n.support / max(max_sup, 0.01)) * 20.0 for n in graph_data.nodes]
    node_colors = [PALETTE.accent if n.avg_lift >= 4.0 else PALETTE.primary for n in graph_data.nodes]
    node_hovers = [
        f"<b>{n.name}</b><br>"
        f"Cheklardagi ulushi (Support): {n.support * 100:.1f}%<br>"
        f"Bog'langan mahsulotlar: {n.degree} ta<br>"
        f"O'rtacha Lift: {n.avg_lift:.2f}x"
        for n in graph_data.nodes
    ]

    fig.add_trace(
        go.Scatter(
            x=[n.x for n in graph_data.nodes],
            y=[n.y for n in graph_data.nodes],
            mode="markers+text",
            name="Mahsulotlar",
            showlegend=False,
            text=[n.name for n in graph_data.nodes],
            textposition="top center",
            textfont={"size": 11, "color": PALETTE.text_primary},
            marker={
                "size": node_sizes,
                "color": node_colors,
                "line": {"width": 2.2, "color": "#FFFFFF"},
            },
            hovertext=node_hovers,
            hovertemplate="%{hovertext}<extra></extra>",
        )
    )

    apply_corporate_plotly_layout(fig, height=480, show_legend=True)
    fig.update_xaxes(visible=False, range=[-1.28, 1.28])
    fig.update_yaxes(visible=False, range=[-1.24, 1.28])
    fig.update_layout(margin={"l": 10, "r": 10, "t": 34, "b": 10})
    return fig


def _build_top_rules_bar_chart(rules_df: pd.DataFrame) -> go.Figure:
    top_df = rules_df.head(15).copy().iloc[::-1]
    colors = [PALETTE.accent if lift >= 5.0 else PALETTE.primary for lift in top_df["lift"]]
    fig = go.Figure(
        go.Bar(
            x=top_df["lift"],
            y=top_df["rule_label"],
            orientation="h",
            marker={"color": colors},
            text=[
                f"{lift:.2f}x ({conf * 100:.0f}%)"
                for lift, conf in zip(top_df["lift"], top_df["confidence"], strict=False)
            ],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE.text_secondary},
            cliponaxis=False,
            customdata=np.column_stack([top_df["confidence"] * 100.0, top_df["support"] * 100.0]),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Lift: %{x:.2f}x<br>"
                "Confidence: %{customdata[0]:.1f}%<br>"
                "Support: %{customdata[1]:.2f}%<extra></extra>"
            ),
        )
    )
    max_lift = float(top_df["lift"].max()) if not top_df.empty else 2.0
    apply_corporate_plotly_layout(fig, height=460, x_title="Lift koeffitsiyenti", y_title=None)
    fig.update_xaxes(range=[0, max_lift * 1.28], showgrid=True, gridcolor="#F1F5F9")
    fig.update_yaxes(showgrid=False)
    return fig


def _build_lift_heatmap(matrix: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Heatmap(
            z=matrix.values,
            x=matrix.columns.tolist(),
            y=matrix.index.tolist(),
            colorscale=[
                [0.0, "#F8FAFC"],
                [0.35, "#BFDBFE"],
                [0.7, "#1E3A8A"],
                [1.0, "#0F766E"],
            ],
            colorbar={"title": {"text": "Lift", "font": {"size": 11}}, "thickness": 13},
            hovertemplate="<b>%{y} -> %{x}</b><br>Lift: %{z:.2f}x<extra></extra>",
        )
    )
    apply_corporate_plotly_layout(fig, height=455, x_title="Natija (Consequent)", y_title="Asos (Antecedent)")
    fig.update_xaxes(tickangle=-30, showgrid=False)
    fig.update_yaxes(showgrid=False, autorange="reversed")
    return fig


render_page_header(
    title="Assotsiatsiya qoidalari tahlili (Apriori)",
    subtitle=(
        "Tranzaksiyalar matritsasi ustida Apriori algoritmini bajarish, Support, Confidence, Lift, "
        "Leverage hamda Conviction ko'rsatkichlari asosida mahsulotlararo yashirin bog'liqliklarni aniqlash."
    ),
    eyebrow="Data Mining — Apriori dvigateli",
    icon="network",
)

dataset = get_active_dataset()
render_active_dataset_banner(dataset)

if dataset.line_items.empty:
    render_empty_state(
        "Tahlil uchun ma'lumotlar mavjud emas",
        "Ma'lumotlar bazasi bo'limidan yangi cheklar qo'shing yoki CSV fayl yuklang.",
    )
    st.stop()

params = render_apriori_controls(key_prefix="rules_page", show_max_len=True)

preprocessed, result = compute_apriori_cached(
    dataset_signature=dataset.signature,
    min_support=params.min_support,
    min_confidence=params.min_confidence,
    min_lift=params.min_lift,
    max_len=params.max_len,
    _line_items_df=dataset.line_items,
)

st.caption(
    f"One-Hot matritsa: {format_int(preprocessed.summary.valid_receipts)} ta chek x "
    f"{format_int(preprocessed.summary.unique_products)} xil mahsulot "
    f"(zichlik: {preprocessed.summary.matrix_density * 100:.1f}%) | "
    f"Hisoblash vaqti: {result.summary.execution_time_ms:.1f} ms"
)

render_kpi_row(
    [
        KpiCardData(
            label="Tez-tez uchraydigan to'plamlar",
            value=format_int(result.summary.frequent_itemset_count),
            icon="layers",
            accent="primary",
            footnote=f"Support >= {params.min_support * 100:.1f}%",
        ),
        KpiCardData(
            label="Topilgan qoidalar",
            value=format_int(result.summary.rule_count),
            icon="network",
            accent="accent",
            footnote=f"O'rtacha Lift: {result.summary.avg_lift:.2f}x",
        ),
        KpiCardData(
            label="Eng yuqori Lift",
            value=f"{result.summary.max_lift:.2f}x" if result.summary.rule_count else "0.00x",
            icon="trending",
            accent="accent",
            footnote="Maksimal bog'liqlik kuchi",
        ),
        KpiCardData(
            label="O'rtacha Confidence",
            value=f"{result.summary.avg_confidence * 100:.1f}%" if result.summary.rule_count else "0.0%",
            icon="target",
            accent="primary",
            footnote=f"Chegara: >= {params.min_confidence * 100:.0f}%",
        ),
    ]
)

st.space("small")

if result.rules.empty:
    render_empty_state(
        "Berilgan chegaralar bo'yicha assotsiatsiya qoidalari topilmadi",
        "Minimal Support, Confidence yoki Lift slayderlarini biroz pasaytirib qayta tekshiring.",
    )
    st.stop()

all_products = sorted(preprocessed.encoded_df.columns.tolist())

with st.container(border=True):
    f1, f2, f3 = st.columns([2, 1.5, 1.5], vertical_alignment="bottom")
    with f1:
        product_focus = st.selectbox(
            "Aniq mahsulot bo'yicha qoidalarni ajratish",
            options=["Barchasi", *all_products],
            key="rules_product_focus",
        )
    with f2:
        role_filter = st.selectbox(
            "Mahsulot o'rni",
            options=["Istalgan tomonda", "Faqat Asos (Antecedent)", "Faqat Natija (Consequent)"],
            disabled=(product_focus == "Barchasi"),
            key="rules_role_filter",
        )
    with f3:
        sort_by_label = st.selectbox(
            "Saralash mezoni",
            options=["Lift (kamayish)", "Confidence (kamayish)", "Support (kamayish)", "Conviction (kamayish)"],
            key="rules_sort_by",
        )

filtered_rules = result.rules.copy()
if product_focus != "Barchasi":
    if role_filter == "Faqat Asos (Antecedent)":
        filtered_rules = filtered_rules[filtered_rules["antecedents"].map(lambda s: product_focus in s)]
    elif role_filter == "Faqat Natija (Consequent)":
        filtered_rules = filtered_rules[filtered_rules["consequents"].map(lambda s: product_focus in s)]
    else:
        filtered_rules = filtered_rules[
            filtered_rules["antecedents"].map(lambda s: product_focus in s)
            | filtered_rules["consequents"].map(lambda s: product_focus in s)
        ]

sort_column_map = {
    "Lift (kamayish)": "lift",
    "Confidence (kamayish)": "confidence",
    "Support (kamayish)": "support",
    "Conviction (kamayish)": "conviction",
}
sort_col = sort_column_map[sort_by_label]
filtered_rules = filtered_rules.sort_values(
    by=[sort_col, "confidence", "support"],
    ascending=[False, False, False],
    na_position="last",
).reset_index(drop=True)

if filtered_rules.empty:
    render_empty_state(
        "Tanlangan mahsulot uchun qoida topilmadi",
        "Mahsulot filtrini 'Barchasi' holatiga qaytaring yoki Support chegarasini pasaytiring.",
    )
    st.stop()

strongest_lift_rule = filtered_rules.loc[filtered_rules["lift"].idxmax()]
strongest_conf_rule = filtered_rules.loc[filtered_rules["confidence"].idxmax()]
render_insight_strip(
    f"<strong>Eng kuchli bog'liqlik:</strong> {escape(str(strongest_lift_rule['rule_label']))} "
    f"(Lift: <strong>{float(strongest_lift_rule['lift']):.2f}x</strong>, "
    f"Confidence: {float(strongest_lift_rule['confidence']) * 100:.1f}%). "
    f"&nbsp;|&nbsp; <strong>Eng yuqori ishonchlilik:</strong> {escape(str(strongest_conf_rule['rule_label']))} "
    f"(<strong>{float(strongest_conf_rule['confidence']) * 100:.1f}%</strong>).",
    tone="accent",
    icon="network",
)

st.space("small")

with st.container(border=True):
    chart_header_col, chart_switch_col = st.columns([1.6, 2.8], vertical_alignment="center")
    with chart_header_col:
        render_section_heading("Vizual tahlil", icon="chart")
    with chart_switch_col:
        chart_mode = st.segmented_control(
            "Grafik turi",
            options=["Support-Confidence-Lift", "Bog'liqlik tarmog'i", "TOP-15 qoidalar", "Lift matritsasi"],
            default="Support-Confidence-Lift",
            label_visibility="collapsed",
            key="rules_chart_mode",
        )

    active_chart = chart_mode or "Support-Confidence-Lift"
    if active_chart == "Support-Confidence-Lift":
        st.caption(
            "Har bir nuqta bitta assotsiatsiya qoidasini ifodalaydi: o'ng-yuqori burchakda eng ommabop va "
            "ishonchli qoidalar, zumrad rangda esa eng yuqori Lift qiymatlari joylashgan."
        )
        scatter_fig = _build_scatter_chart(filtered_rules)
        st.plotly_chart(
            scatter_fig,
            width="stretch",
            config=PLOTLY_CONFIG,
            alt="Assotsiatsiya qoidalarining Support, Confidence va Lift bo'yicha tarqalish grafigi",
        )
    elif active_chart == "Bog'liqlik tarmog'i":
        network_data = build_association_network_data(filtered_rules, max_edges=26)
        if not network_data.edges:
            render_empty_state(
                "Tarmoq grafigi uchun 1-ga-1 qoidalar topilmadi",
                "Filtrlarni kengaytiring yoki mahsulot filtrini 'Barchasi' holatiga o'tkazing.",
            )
        else:
            st.caption(
                "Tugun hajmi mahsulot ommabopligini (Support), chiziq qalinligi va rangi esa juftliklar "
                "orasidagi Lift bog'liqlik kuchini ifodalaydi. Chiziq o'rtasiga kursorni olib boring."
            )
            net_fig = _build_network_graph(network_data)
            st.plotly_chart(
                net_fig,
                width="stretch",
                config=PLOTLY_CONFIG,
                alt="Mahsulotlar o'rtasidagi assotsiatsiya bog'liqlik tarmog'i grafigi",
            )
    elif active_chart == "TOP-15 qoidalar":
        st.caption("Lift ko'rsatkichi bo'yicha eng kuchli 15 ta assotsiatsiya qoidasi va ularning ishonchlilik foizi.")
        top_bar_fig = _build_top_rules_bar_chart(filtered_rules)
        st.plotly_chart(
            top_bar_fig,
            width="stretch",
            config=PLOTLY_CONFIG,
            alt="Lift ko'rsatkichi bo'yicha eng kuchli 15 ta assotsiatsiya qoidasi",
        )
    else:
        lift_matrix = build_pairwise_lift_matrix(filtered_rules, max_products=12)
        if lift_matrix.empty:
            render_empty_state(
                "Juftlik matritsasi uchun ma'lumot yetarli emas",
                "1-ga-1 qoidalar mavjud emas; parametr chegaralarini kengaytiring.",
            )
        else:
            st.caption("Alohida mahsulot juftliklari orasidagi Lift bog'liqlik kuchi matritsasi.")
            heatmap_fig = _build_lift_heatmap(lift_matrix)
            st.plotly_chart(
                heatmap_fig,
                width="stretch",
                config=PLOTLY_CONFIG,
                alt="Mahsulot juftliklari orasidagi Lift koeffitsiyenti issiqlik xaritasi",
            )

st.space("small")

with st.container(border=True):
    tbl_col1, tbl_col2 = st.columns([3, 1.3], vertical_alignment="center")
    with tbl_col1:
        render_section_heading(
            f"Topilgan assotsiatsiya qoidalari ({format_int(len(filtered_rules))} ta)",
            "Saralash va eksport qilish uchun tayyorlangan to'liq metrikalar jadvali.",
            icon="spreadsheet",
        )
    with tbl_col2:
        export_df = prepare_rules_for_export(filtered_rules)
        csv_bytes = export_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="Natijalarni CSV yuklab olish",
            data=csv_bytes,
            file_name="assotsiatsiya_qoidalari.csv",
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
        )

    st.dataframe(
        export_df,
        width="stretch",
        hide_index=True,
        height=430,
        alt="Topilgan assotsiatsiya qoidalari va metrikalari jadvali",
        column_config={
            "Asos (Antecedent)": st.column_config.TextColumn("Asos (Antecedent)", width="medium"),
            "Natija (Consequent)": st.column_config.TextColumn("Natija (Consequent)", width="medium"),
            "Support": st.column_config.ProgressColumn("Support", min_value=0.0, max_value=1.0, format="%.3f"),
            "Confidence": st.column_config.ProgressColumn("Confidence", min_value=0.0, max_value=1.0, format="%.1%"),
            "Lift": st.column_config.NumberColumn("Lift", format="%.2fx"),
            "Leverage": st.column_config.NumberColumn("Leverage", format="%.4f"),
            "Conviction": st.column_config.NumberColumn("Conviction", format="%.2f"),
        },
    )

with st.expander("Metrikalar metodologiyasi haqida qisqacha ma'lumot", icon=":material/insights:"):
    st.markdown(
        "- **Support (Qo'llab-quvvatlash):** $P(A \\cup B)$ — A va B mahsulotlarining bitta chekda birga uchrash chastotasi.\n"
        "- **Confidence (Ishonchlilik):** $P(B \\mid A)$ — mijoz A mahsulotini olganida B mahsulotini ham olish ehtimolligi.\n"
        "- **Lift (Ko'tarilish):** $\\frac{P(B \\mid A)}{P(B)}$ — bog'liqlik kuchi; `Lift > 1` ijobiy bog'liqlikni, `Lift = 1` mustaqillikni anglatadi.\n"
        "- **Leverage (Ta'sir):** $P(A \\cup B) - P(A)P(B)$ — birga uchrash chastotasining tasodifiy kutilmadan farqi.\n"
        "- **Conviction (Qat'iylik):** $\\frac{1 - P(B)}{1 - \\text{Confidence}(A \\to B)}$ — qoidaning buzilish ehtimoliga nisbatan bog'liqlik yo'nalishi kuchi."
    )
