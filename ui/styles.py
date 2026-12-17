"""Minimalist corporate CSS styling for executive BI presentation."""

from __future__ import annotations

import streamlit as st

from config.settings import PALETTE


def inject_corporate_styles() -> None:
    """Inject restrained corporate CSS for headers, KPI cards, insight strips, and receipt previews."""
    css = f"""
    <style>
        .mba-page-header {{
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 1.25rem;
            padding: 0 0 1.05rem 0;
            margin-bottom: 1.15rem;
            border-bottom: 1px solid {PALETTE.border};
        }}

        .mba-page-header-left {{
            display: flex;
            align-items: flex-start;
            gap: 0.85rem;
        }}

        .mba-page-icon-box {{
            flex-shrink: 0;
            width: 38px;
            height: 38px;
            border-radius: 8px;
            background-color: {PALETTE.primary_soft};
            border: 1px solid #DBEAFE;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-top: 2px;
        }}

        .mba-page-eyebrow {{
            font-size: 0.7rem;
            font-weight: 600;
            letter-spacing: 0.085em;
            text-transform: uppercase;
            color: {PALETTE.primary};
            margin: 0 0 0.2rem 0;
        }}

        .mba-page-title {{
            font-size: 1.55rem;
            font-weight: 700;
            color: {PALETTE.text_primary};
            line-height: 1.24;
            margin: 0 0 0.3rem 0;
            letter-spacing: -0.02em;
        }}

        .mba-page-subtitle {{
            font-size: 0.88rem;
            color: {PALETTE.text_secondary};
            line-height: 1.5;
            margin: 0;
            max-width: 76ch;
        }}

        /* Sidebar status & metadata */
        .mba-sidebar-status {{
            background-color: {PALETTE.background};
            border: 1px solid {PALETTE.border};
            border-radius: 8px;
            padding: 0.78rem 0.85rem;
            margin-top: 0.6rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }}

        .mba-sidebar-status-top {{
            display: flex;
            align-items: center;
            gap: 0.45rem;
            margin-bottom: 0.35rem;
        }}

        .mba-sidebar-status-label {{
            font-size: 0.68rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: {PALETTE.text_muted};
            margin: 0;
        }}

        .mba-sidebar-status-value {{
            font-size: 0.84rem;
            font-weight: 600;
            color: {PALETTE.text_primary};
            margin: 0;
            word-break: break-word;
        }}

        .mba-sidebar-status-meta {{
            font-size: 0.75rem;
            color: {PALETTE.text_secondary};
            margin: 0.3rem 0 0 0;
            font-variant-numeric: tabular-nums;
        }}

        .mba-sidebar-divider {{
            height: 1px;
            background-color: {PALETTE.border};
            margin: 0.55rem 0;
        }}

        .mba-sidebar-footnote {{
            font-size: 0.72rem;
            color: {PALETTE.text_muted};
            margin: 0;
            line-height: 1.4;
        }}

        /* Executive KPI Cards */
        .mba-kpi-grid {{
            display: grid;
            gap: 0.85rem;
            margin: 0.15rem 0 0.35rem 0;
        }}

        .mba-kpi-card {{
            background-color: {PALETTE.background};
            border: 1px solid {PALETTE.border};
            border-top: 2.5px solid {PALETTE.primary};
            border-radius: 8px;
            padding: 0.9rem 1.05rem 0.85rem 1.05rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 118px;
            overflow: hidden;
        }}

        .mba-kpi-card--accent {{
            border-top-color: {PALETTE.accent};
        }}

        .mba-kpi-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.5rem;
            margin-bottom: 0.55rem;
        }}

        .mba-kpi-label {{
            font-size: 0.74rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.055em;
            color: {PALETTE.text_muted};
            margin: 0;
            line-height: 1.3;
        }}

        .mba-kpi-icon {{
            flex-shrink: 0;
            width: 30px;
            height: 30px;
            border-radius: 6px;
            background-color: {PALETTE.primary_soft};
            display: flex;
            align-items: center;
            justify-content: center;
        }}

        .mba-kpi-icon--accent {{
            background-color: {PALETTE.accent_soft};
        }}

        .mba-kpi-value {{
            font-size: 1.55rem;
            font-weight: 700;
            color: {PALETTE.text_primary};
            letter-spacing: -0.02em;
            font-variant-numeric: tabular-nums;
            line-height: 1.2;
            margin: 0 0 0.5rem 0;
        }}

        .mba-kpi-bottom {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.4rem;
            min-height: 22px;
        }}

        .mba-kpi-delta {{
            display: inline-flex;
            align-items: center;
            gap: 0.25rem;
            font-size: 0.73rem;
            font-weight: 600;
            padding: 0.14rem 0.45rem;
            border-radius: 4px;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }}

        .mba-kpi-delta--up {{
            background-color: {PALETTE.accent_soft};
            color: {PALETTE.accent};
            border: 1px solid #CCFBF1;
        }}

        .mba-kpi-delta--down {{
            background-color: #FEF2F2;
            color: {PALETTE.danger};
            border: 1px solid #FECACA;
        }}

        .mba-kpi-delta--neutral {{
            background-color: {PALETTE.surface_alt};
            color: {PALETTE.text_secondary};
            border: 1px solid {PALETTE.border};
        }}

        .mba-kpi-footnote {{
            font-size: 0.75rem;
            color: {PALETTE.text_muted};
            margin: 0;
            line-height: 1.3;
        }}

        /* Section heading with vector emblem */
        .mba-card-head {{
            display: flex;
            align-items: center;
            gap: 0.55rem;
            margin-bottom: 0.15rem;
        }}

        .mba-card-head-icon {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 26px;
            height: 26px;
            border-radius: 6px;
            background-color: {PALETTE.surface_alt};
            border: 1px solid {PALETTE.border};
            flex-shrink: 0;
        }}

        .mba-card-head-title {{
            font-size: 1.02rem;
            font-weight: 600;
            color: {PALETTE.text_primary};
            margin: 0;
            letter-spacing: -0.01em;
        }}

        .mba-card-head-sub {{
            font-size: 0.8rem;
            color: {PALETTE.text_muted};
            margin: 0.15rem 0 0.55rem 0;
            line-height: 1.4;
        }}

        /* Automated insight callout strip */
        .mba-insight-strip {{
            display: flex;
            align-items: flex-start;
            gap: 0.55rem;
            background-color: {PALETTE.surface};
            border: 1px solid {PALETTE.border};
            border-left: 3px solid {PALETTE.accent};
            border-radius: 6px;
            padding: 0.6rem 0.8rem;
            margin-top: 0.55rem;
        }}

        .mba-insight-strip--primary {{
            border-left-color: {PALETTE.primary};
        }}

        .mba-insight-icon {{
            flex-shrink: 0;
            margin-top: 1px;
        }}

        .mba-insight-text {{
            font-size: 0.81rem;
            color: {PALETTE.text_secondary};
            line-height: 1.45;
            margin: 0;
        }}

        .mba-insight-text strong {{
            color: {PALETTE.text_primary};
            font-weight: 600;
        }}

        /* Dataset status banner */
        .mba-dataset-pill {{
            display: inline-flex;
            align-items: center;
            gap: 0.55rem;
            background-color: {PALETTE.surface};
            border: 1px solid {PALETTE.border};
            border-radius: 6px;
            padding: 0.42rem 0.8rem;
            font-size: 0.8rem;
            color: {PALETTE.text_secondary};
            margin-bottom: 0.85rem;
            font-variant-numeric: tabular-nums;
        }}

        .mba-dataset-dot {{
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background-color: {PALETTE.accent};
            display: inline-block;
            flex-shrink: 0;
        }}

        .mba-dataset-dot--csv {{
            background-color: {PALETTE.primary};
        }}

        /* Payment breakdown bar */
        .mba-payment-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.75rem;
            margin-top: 0.4rem;
        }}

        .mba-payment-item {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            background-color: {PALETTE.surface};
            border: 1px solid {PALETTE.border};
            border-radius: 6px;
            padding: 0.65rem 0.85rem;
        }}

        .mba-payment-left {{
            display: flex;
            align-items: center;
            gap: 0.55rem;
        }}

        .mba-payment-name {{
            font-size: 0.84rem;
            font-weight: 600;
            color: {PALETTE.text_primary};
            margin: 0;
        }}

        .mba-payment-count {{
            font-size: 0.74rem;
            color: {PALETTE.text_muted};
            margin: 0;
        }}

        .mba-payment-pct {{
            font-size: 0.95rem;
            font-weight: 700;
            color: {PALETTE.primary};
            font-variant-numeric: tabular-nums;
        }}

        /* Recommendation cards with visual probability gauge */
        .mba-rec-card {{
            background-color: {PALETTE.background};
            border: 1px solid {PALETTE.border};
            border-left: 3px solid {PALETTE.primary};
            border-radius: 8px;
            padding: 0.9rem 1.05rem;
            margin-bottom: 0.65rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        }}

        .mba-rec-card--strong {{
            border-left-color: {PALETTE.accent};
        }}

        .mba-rec-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
            margin-bottom: 0.45rem;
        }}

        .mba-rec-title-group {{
            display: flex;
            align-items: center;
            gap: 0.55rem;
        }}

        .mba-rec-cat-icon {{
            width: 28px;
            height: 28px;
            border-radius: 6px;
            background-color: {PALETTE.surface_alt};
            border: 1px solid {PALETTE.border};
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}

        .mba-rec-product {{
            font-size: 1.0rem;
            font-weight: 700;
            color: {PALETTE.text_primary};
            line-height: 1.2;
        }}

        .mba-rec-cat-sub {{
            font-size: 0.74rem;
            color: {PALETTE.text_muted};
            margin: 0.1rem 0 0 0;
        }}

        .mba-rec-badges {{
            display: flex;
            align-items: center;
            gap: 0.4rem;
            flex-wrap: wrap;
            justify-content: flex-end;
        }}

        .mba-rec-badge {{
            display: inline-block;
            font-size: 0.71rem;
            font-weight: 600;
            padding: 0.16rem 0.5rem;
            border-radius: 4px;
            background-color: {PALETTE.primary_soft};
            color: {PALETTE.primary};
            border: 1px solid #BFDBFE;
        }}

        .mba-rec-badge--accent {{
            background-color: {PALETTE.accent_soft};
            color: {PALETTE.accent};
            border-color: #99F6E4;
        }}

        .mba-rec-price {{
            font-size: 0.74rem;
            font-weight: 600;
            color: {PALETTE.text_secondary};
            background-color: {PALETTE.surface_alt};
            border: 1px solid {PALETTE.border};
            padding: 0.16rem 0.48rem;
            border-radius: 4px;
            font-variant-numeric: tabular-nums;
        }}

        .mba-prob-row {{
            display: flex;
            align-items: center;
            gap: 0.7rem;
            margin: 0.35rem 0 0.5rem 0;
        }}

        .mba-prob-track {{
            flex: 1;
            height: 6px;
            background-color: {PALETTE.surface_alt};
            border-radius: 999px;
            overflow: hidden;
        }}

        .mba-prob-fill {{
            height: 100%;
            border-radius: 999px;
            background-color: {PALETTE.primary};
        }}

        .mba-prob-fill--accent {{
            background-color: {PALETTE.accent};
        }}

        .mba-prob-label {{
            font-size: 0.78rem;
            font-weight: 700;
            color: {PALETTE.text_primary};
            font-variant-numeric: tabular-nums;
            min-width: 82px;
            text-align: right;
        }}

        .mba-rec-metrics {{
            display: flex;
            flex-wrap: wrap;
            gap: 1.05rem;
            font-size: 0.79rem;
            color: {PALETTE.text_secondary};
            margin: 0 0 0.4rem 0;
            font-variant-numeric: tabular-nums;
        }}

        .mba-rec-metrics strong {{
            color: {PALETTE.text_primary};
            font-weight: 600;
        }}

        .mba-rec-reason {{
            font-size: 0.8rem;
            color: {PALETTE.text_muted};
            margin: 0;
            line-height: 1.45;
        }}

        /* Receipt / POS summary panel for Basket Predictor */
        .mba-receipt-box {{
            background-color: {PALETTE.surface};
            border: 1px solid {PALETTE.border};
            border-radius: 8px;
            padding: 0.95rem 1.05rem;
        }}

        .mba-receipt-title-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding-bottom: 0.6rem;
            margin-bottom: 0.6rem;
            border-bottom: 1px dashed #CBD5E1;
        }}

        .mba-receipt-title {{
            display: flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.88rem;
            font-weight: 700;
            color: {PALETTE.text_primary};
            margin: 0;
        }}

        .mba-receipt-tag {{
            font-size: 0.72rem;
            font-weight: 600;
            color: {PALETTE.text_muted};
            font-variant-numeric: tabular-nums;
        }}

        .mba-receipt-item {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.34rem 0;
            font-size: 0.82rem;
            border-bottom: 1px solid #F1F5F9;
        }}

        .mba-receipt-item-left {{
            display: flex;
            align-items: center;
            gap: 0.45rem;
            color: {PALETTE.text_primary};
            font-weight: 500;
        }}

        .mba-receipt-item-price {{
            color: {PALETTE.text_secondary};
            font-variant-numeric: tabular-nums;
            font-weight: 500;
        }}

        .mba-receipt-total-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding-top: 0.65rem;
            margin-top: 0.45rem;
            border-top: 1px dashed #CBD5E1;
            font-size: 0.9rem;
            font-weight: 700;
            color: {PALETTE.text_primary};
            font-variant-numeric: tabular-nums;
        }}

        .mba-upsell-panel {{
            background-color: {PALETTE.accent_soft};
            border: 1px solid #99F6E4;
            border-radius: 6px;
            padding: 0.65rem 0.8rem;
            margin-top: 0.7rem;
        }}

        .mba-upsell-label {{
            font-size: 0.7rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: {PALETTE.accent};
            margin: 0 0 0.25rem 0;
        }}

        .mba-upsell-row {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            font-size: 0.81rem;
            color: {PALETTE.text_primary};
            margin-top: 0.2rem;
            font-variant-numeric: tabular-nums;
        }}

        /* CSV format guide cards */
        .mba-format-card {{
            background-color: {PALETTE.surface};
            border: 1px solid {PALETTE.border};
            border-radius: 8px;
            padding: 0.85rem 0.95rem;
            height: 100%;
        }}

        .mba-format-head {{
            display: flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.86rem;
            font-weight: 700;
            color: {PALETTE.text_primary};
            margin: 0 0 0.35rem 0;
        }}

        .mba-format-desc {{
            font-size: 0.79rem;
            color: {PALETTE.text_secondary};
            margin: 0 0 0.5rem 0;
            line-height: 1.4;
        }}

        .mba-format-code {{
            background-color: {PALETTE.background};
            border: 1px solid {PALETTE.border};
            border-radius: 5px;
            padding: 0.45rem 0.6rem;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 0.74rem;
            color: {PALETTE.text_primary};
            line-height: 1.45;
            white-space: pre;
            overflow-x: auto;
        }}

        .mba-empty-box {{
            background-color: {PALETTE.surface};
            border: 1px dashed #CBD5E1;
            border-radius: 8px;
            padding: 1.75rem 1.5rem;
            text-align: center;
            margin: 0.75rem 0;
        }}

        .mba-empty-title {{
            font-size: 0.96rem;
            font-weight: 600;
            color: {PALETTE.text_primary};
            margin: 0 0 0.3rem 0;
        }}

        .mba-empty-text {{
            font-size: 0.84rem;
            color: {PALETTE.text_secondary};
            margin: 0;
        }}
    </style>
    """
    st.html(css)
