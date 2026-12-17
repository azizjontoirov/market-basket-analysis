"""Application entry point, corporate branding, and multipage navigation router."""

from __future__ import annotations

from html import escape

import streamlit as st

from config.settings import APP_META, BASE_DIR, PALETTE
from services.data_service import get_active_dataset, get_db_manager
from ui.components import format_int
from ui.icons import get_icon_svg
from ui.styles import inject_corporate_styles


def _render_sidebar_chrome() -> None:
    """Render sidebar dataset status card and analytical metadata."""
    dataset = get_active_dataset()
    receipt_count = int(dataset.line_items["receipt_no"].nunique()) if not dataset.line_items.empty else 0
    product_count = int(dataset.line_items["product_name"].nunique()) if not dataset.line_items.empty else 0

    latest_date_str = "—"
    if not dataset.line_items.empty and "timestamp" in dataset.line_items.columns:
        valid_ts = dataset.line_items["timestamp"].dropna()
        if not valid_ts.empty:
            latest_date_str = valid_ts.max().strftime("%Y-%m-%d")

    source_icon = get_icon_svg(
        "spreadsheet" if dataset.is_uploaded_csv else "database",
        size=14,
        color=PALETTE.primary if dataset.is_uploaded_csv else PALETTE.accent,
    )

    with st.sidebar:
        st.html(
            f"""
            <div class="mba-sidebar-status">
                <div class="mba-sidebar-status-top">
                    {source_icon}
                    <p class="mba-sidebar-status-label">Faol ma'lumotlar manbasi</p>
                </div>
                <p class="mba-sidebar-status-value">{escape(dataset.source_name)}</p>
                <p class="mba-sidebar-status-meta">
                    {format_int(receipt_count)} ta chek &middot; {format_int(product_count)} xil mahsulot
                </p>
                <div class="mba-sidebar-divider"></div>
                <p class="mba-sidebar-footnote">
                    Oxirgi qayd etilgan sana: <strong>{escape(latest_date_str)}</strong><br/>
                    Algoritm: Apriori (mlxtend)
                </p>
            </div>
            """
        )


def main() -> None:
    """Configure Streamlit app, bootstrap SQLite storage, and route pages."""
    st.set_page_config(
        page_title=f"{APP_META.app_title} | Market Basket Analysis",
        page_icon=str(BASE_DIR / "assets" / "logo_icon.svg"),
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.logo(
        str(BASE_DIR / "assets" / "logo_full.svg"),
        icon_image=str(BASE_DIR / "assets" / "logo_icon.svg"),
    )

    inject_corporate_styles()
    get_db_manager()

    pages = {
        "Analitika": [
            st.Page(
                "ui/pages/dashboard.py",
                title="Umumiy tahlil",
                icon=":material/dashboard:",
                url_path="dashboard",
                default=True,
            ),
        ],
        "Data Mining": [
            st.Page(
                "ui/pages/association_rules.py",
                title="Assotsiatsiya qoidalari",
                icon=":material/hub:",
                url_path="association-rules",
            ),
            st.Page(
                "ui/pages/basket_predictor.py",
                title="Savat bashorati",
                icon=":material/shopping_basket:",
                url_path="basket-predictor",
            ),
        ],
        "Boshqaruv": [
            st.Page(
                "ui/pages/data_management.py",
                title="Ma'lumotlar bazasi",
                icon=":material/database:",
                url_path="data-management",
            ),
        ],
    }

    navigation = st.navigation(pages, position="sidebar")
    _render_sidebar_chrome()
    navigation.run()


if __name__ == "__main__":
    main()
