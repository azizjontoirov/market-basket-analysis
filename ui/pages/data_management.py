"""Data management page: browse SQLite receipts, add new entries, and upload CSV files."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from config.settings import PALETTE
from core.preprocessor import encode_transactions, extract_baskets_from_line_items, parse_uploaded_csv
from database.db_manager import LineItemInput, TransactionRecord
from database.seed_data import PAYMENT_METHODS, PRODUCT_LOOKUP, ensure_database_seeded
from services.data_service import (
    clear_uploaded_dataset,
    get_active_dataset,
    get_db_manager,
    invalidate_database_cache,
    set_uploaded_dataset,
)
from ui.components import (
    KpiCardData,
    format_int,
    format_uzs,
    render_active_dataset_banner,
    render_empty_state,
    render_kpi_row,
    render_page_header,
    render_section_heading,
)
from ui.icons import get_icon_svg


def _build_sample_csv_bytes() -> bytes:
    sample = pd.DataFrame(
        [
            {"receipt_no": "NAM-001", "timestamp": "2026-12-01 09:15:00", "items": "Non, Sariyog', Sut, Tuxum", "payment_method": "Karta"},
            {"receipt_no": "NAM-002", "timestamp": "2026-12-01 12:40:00", "items": "Qora choy, Shakar, Pechenye, Shokolad", "payment_method": "Naqd"},
            {"receipt_no": "NAM-003", "timestamp": "2026-12-01 18:10:00", "items": "Makaron, Tomat sousi, Pishloq, Tovuq go'shti", "payment_method": "Karta"},
            {"receipt_no": "NAM-004", "timestamp": "2026-12-02 17:30:00", "items": "Guruch, O'simlik yog'i, Sabzi, Piyoz, Non", "payment_method": "Mobil to'lov"},
            {"receipt_no": "NAM-005", "timestamp": "2026-12-02 19:05:00", "items": "Gazlangan ichimlik, Chips, Shokolad", "payment_method": "Karta"},
        ]
    )
    return sample.to_csv(index=False).encode("utf-8-sig")


def _convert_line_items_to_records(df: pd.DataFrame) -> list[TransactionRecord]:
    records: list[TransactionRecord] = []
    for receipt_no, group in df.groupby("receipt_no", sort=False):
        first_row = group.iloc[0]
        ts = pd.Timestamp(first_row["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
        payment = str(first_row.get("payment_method", "Karta"))
        items = tuple(
            LineItemInput(
                product_name=str(row["product_name"]),
                category=str(row.get("category", "Yuklangan")),
                unit_price=float(row.get("unit_price", 0.0)),
                quantity=int(row.get("quantity", 1)),
            )
            for _, row in group.iterrows()
        )
        records.append(
            TransactionRecord(
                receipt_no=f"IMP-{receipt_no}",
                timestamp=ts,
                payment_method=payment,
                source="CSV yuklanma",
                items=items,
            )
        )
    return records


render_page_header(
    title="Ma'lumotlar bazasi va CSV boshqaruvi",
    subtitle=(
        "SQLite bazasidagi cheklarni qidirish, tahlil qilish, yangi xarid cheki kiritish "
        "hamda shaxsiy CSV fayllarni yuklab Apriori tahliliga uzatish bo'limi."
    ),
    eyebrow="Ma'lumotlarni boshqarish",
    icon="database",
)

db = get_db_manager()
dataset = get_active_dataset()
render_active_dataset_banner(dataset)

section = st.segmented_control(
    "Bo'limni tanlang",
    options=["Cheklar reyestri", "Yangi chek qo'shish", "CSV yuklash va tahlil"],
    default="Cheklar reyestri",
    label_visibility="collapsed",
    key="data_mgmt_section",
)
active_section = section or "Cheklar reyestri"

st.space("small")

if active_section == "Cheklar reyestri":
    catalog = db.fetch_product_catalog()
    product_options = ["Barchasi"] + sorted(catalog.keys())
    payment_options = ["Barchasi", *PAYMENT_METHODS]

    with st.container(border=True):
        render_section_heading(
            "Cheklarni qidirish va filtrlash",
            "Chek raqami, mahsulot nomi yoki to'lov turi bo'yicha tezkor qidiruv.",
            icon="database",
        )
        c1, c2, c3 = st.columns([2.2, 1.4, 1.2], vertical_alignment="bottom")
        with c1:
            search_text = st.text_input(
                "Qidiruv (chek raqami yoki mahsulot nomi)",
                placeholder="Masalan: CHK-2026-00010 yoki Makaron",
                key="db_search_query",
            )
        with c2:
            product_filter = st.selectbox(
                "Mahsulot bo'yicha filtr",
                options=product_options,
                key="db_product_filter",
            )
        with c3:
            payment_filter = st.selectbox(
                "To'lov turi",
                options=payment_options,
                key="db_payment_filter",
            )

    summary_df = db.fetch_transactions_summary(
        search_query=search_text,
        product_filter=product_filter,
        payment_method=payment_filter,
    )

    total_found = len(summary_df)
    avg_items = float(summary_df["item_count"].mean()) if not summary_df.empty else 0.0
    total_sum = float(summary_df["total_amount"].sum()) if not summary_df.empty else 0.0

    render_kpi_row(
        [
            KpiCardData(
                label="Topilgan cheklar",
                value=format_int(total_found),
                icon="receipt",
                accent="primary",
                footnote="Filtr natijasiga mos yozuvlar",
            ),
            KpiCardData(
                label="O'rtacha mahsulot soni",
                value=f"{avg_items:.2f} xil",
                icon="basket",
                accent="accent",
                footnote="Bir chekdagi o'rtacha pozitsiya",
            ),
            KpiCardData(
                label="Filtrlangan jami summa",
                value=format_uzs(total_sum),
                icon="currency",
                accent="primary",
                footnote="Tanlangan cheklar umumiy qiymati",
            ),
        ]
    )

    st.space("small")

    if summary_df.empty:
        render_empty_state(
            "Mos keluvchi cheklar topilmadi",
            "Qidiruv so'rovini o'zgartiring yoki filtrlarni tozalang.",
        )
    else:
        display_df = summary_df[
            ["receipt_no", "timestamp", "item_count", "items", "total_amount", "payment_method", "source"]
        ].copy()

        st.dataframe(
            display_df,
            width="stretch",
            hide_index=True,
            height=420,
            alt="SQLite bazasidagi supermarket cheklari jadvali",
            column_config={
                "receipt_no": st.column_config.TextColumn("Chek raqami", width="small"),
                "timestamp": st.column_config.DatetimeColumn("Sana va vaqt", format="YYYY-MM-DD HH:mm"),
                "item_count": st.column_config.NumberColumn("Soni", format="%d xil", width="small"),
                "items": st.column_config.TextColumn("Savatdagi mahsulotlar", width="large"),
                "total_amount": st.column_config.NumberColumn("Summa (so'm)", format="%,.0f"),
                "payment_method": st.column_config.TextColumn("To'lov turi", width="small"),
                "source": st.column_config.TextColumn("Manba", width="small"),
            },
        )

        act_col1, act_col2 = st.columns([2, 1], vertical_alignment="bottom")
        with act_col1:
            csv_export = display_df.rename(
                columns={
                    "receipt_no": "Chek raqami",
                    "timestamp": "Sana va vaqt",
                    "item_count": "Mahsulotlar soni",
                    "items": "Mahsulotlar",
                    "total_amount": "Summa",
                    "payment_method": "Tolov turi",
                    "source": "Manba",
                }
            ).to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="Filtrlangan cheklarni CSV qilib yuklab olish",
                data=csv_export,
                file_name="supermarket_cheklar.csv",
                mime="text/csv",
                icon=":material/download:",
                width="content",
            )

        with act_col2:
            with st.expander("Chekni bazadan o'chirish", icon=":material/delete:"):
                receipt_to_delete = st.selectbox(
                    "O'chiriladigan chek raqami",
                    options=display_df["receipt_no"].head(100).tolist(),
                    key="delete_receipt_selector",
                )
                if st.button("Tanlangan chekni o'chirish", type="secondary", width="stretch"):
                    if db.delete_transaction(receipt_to_delete):
                        invalidate_database_cache()
                        st.toast(f"{receipt_to_delete} raqamli chek o'chirildi.")
                        st.rerun()

    st.space("small")
    with st.expander("Xizmat amallari: standart bazani qayta tiklash", icon=":material/restart_alt:"):
        st.caption(
            "Ushbu amal SQLite bazasidagi barcha joriy yozuvlarni tozalaydi va 1 800 ta realistik "
            "boshlang'ich chekni qaytadan yaratadi."
        )
        confirm_reset = st.checkbox("Qayta tiklashni tasdiqlayman", key="confirm_reseed_checkbox")
        if st.button(
            "Standart bazani qayta yaratish",
            disabled=not confirm_reset,
            key="reseed_db_button",
        ):
            seeded_count = ensure_database_seeded(db, force_reseed=True)
            clear_uploaded_dataset()
            invalidate_database_cache()
            st.success(f"Baza muvaffaqiyatli qayta tiklandi: {format_int(seeded_count)} ta chek yuklandi.")
            st.rerun()

elif active_section == "Yangi chek qo'shish":
    catalog = db.fetch_product_catalog()
    known_products = sorted(set(catalog.keys()) | set(PRODUCT_LOOKUP.keys()))

    with st.container(border=True):
        render_section_heading(
            "Yangi xarid chekini ro'yxatdan o'tkazish",
            "Savatga kiritilgan yangi chek darhol SQLite bazasiga yoziladi va barcha tahlillarda aks etadi.",
            icon="receipt",
        )

        with st.form("add_receipt_form", clear_on_submit=True):
            selected_products = st.multiselect(
                "Katalogdan mahsulotlarni tanlang",
                options=known_products,
                placeholder="Bir yoki bir nechta mahsulot tanlang...",
            )
            custom_items_raw = st.text_input(
                "Qo'shimcha yangi mahsulotlar (ixtiyoriy, vergul bilan ajrating)",
                placeholder="Masalan: Asal, Yong'oq, Yashil choy",
            )

            col_d, col_t, col_p = st.columns(3)
            with col_d:
                receipt_date = st.date_input("Sana", value=datetime.now().date())
            with col_t:
                receipt_time = st.time_input("Vaqt", value=datetime.now().time().replace(second=0, microsecond=0))
            with col_p:
                payment_choice = st.selectbox("To'lov turi", options=list(PAYMENT_METHODS))

            submitted = st.form_submit_button(
                "Chekni bazaga saqlash",
                type="primary",
                icon=":material/add_circle:",
                width="content",
            )

        if submitted:
            custom_items = [item.strip() for item in custom_items_raw.split(",") if item.strip()]
            combined_names = list(dict.fromkeys([*selected_products, *custom_items]))

            if not combined_names:
                st.warning("Chekni saqlash uchun kamida bitta mahsulot tanlang yoki kiriting.")
            else:
                line_inputs: list[LineItemInput] = []
                for name in combined_names:
                    if name in catalog:
                        cat, price = catalog[name]
                    elif name in PRODUCT_LOOKUP:
                        spec = PRODUCT_LOOKUP[name]
                        cat, price = spec.category, spec.price_uzs
                    else:
                        cat, price = "Boshqa", 15000.0
                    line_inputs.append(LineItemInput(product_name=name, category=cat, unit_price=price, quantity=1))

                timestamp_str = datetime.combine(receipt_date, receipt_time).strftime("%Y-%m-%d %H:%M:%S")
                new_receipt_no = db.insert_transaction(
                    items=line_inputs,
                    timestamp=timestamp_str,
                    payment_method=payment_choice,
                    source="Qo'lda kiritilgan",
                )
                invalidate_database_cache()
                st.success(
                    f"Yangi chek ({new_receipt_no}) muvaffaqiyatli saqlandi: {len(line_inputs)} xil mahsulot.",
                    title="Chek qo'shildi",
                )

else:
    with st.container(border=True):
        head_col, dl_col = st.columns([3, 1.4], vertical_alignment="center")
        with head_col:
            render_section_heading(
                "Shaxsiy CSV fayl yuklash va tahlil qilish",
                "Tizim quyidagi ikki xil standart tranzaksiya jadvalini avtomatik taniydi va normallashtiradi.",
                icon="spreadsheet",
            )
        with dl_col:
            st.download_button(
                label="Namuna CSV yuklab olish",
                data=_build_sample_csv_bytes(),
                file_name="namuna_cheklar.csv",
                mime="text/csv",
                icon=":material/download:",
                width="stretch",
            )

        wide_icon = get_icon_svg("spreadsheet", size=15, color=PALETTE.primary)
        long_icon = get_icon_svg("layers", size=15, color=PALETTE.accent)
        fmt_col1, fmt_col2 = st.columns(2, gap="medium")
        with fmt_col1:
            st.html(
                f"""
                <div class="mba-format-card">
                    <p class="mba-format-head">{wide_icon} 1. Ro'yxat shakli (Wide format)</p>
                    <p class="mba-format-desc">Har bir chek bitta qatorda; mahsulotlar vergul yoki nuqtali vergul bilan ajratiladi.</p>
                    <div class="mba-format-code">receipt_no,items
NAM-001,"Non, Sariyog', Sut"
NAM-002,"Qora choy, Shakar, Pechenye"</div>
                </div>
                """
            )
        with fmt_col2:
            st.html(
                f"""
                <div class="mba-format-card">
                    <p class="mba-format-head">{long_icon} 2. Qator shakli (Long format)</p>
                    <p class="mba-format-desc">Har bir sotilgan mahsulot alohida qatorda, umumiy tranzaksiya identifikatori bilan.</p>
                    <div class="mba-format-code">transaction_id,product_name
T-1001,Makaron
T-1001,Tomat sousi</div>
                </div>
                """
            )

    st.space("small")

    uploaded_file = st.file_uploader(
        "CSV faylni tanlang",
        type=["csv"],
        help="UTF-8 yoki Windows-1251 kodirovkadagi supermarket tranzaksiya fayli.",
        key="csv_uploader_widget",
    )

    if uploaded_file is not None:
        try:
            try:
                raw_csv_df = pd.read_csv(uploaded_file)
            except UnicodeDecodeError:
                uploaded_file.seek(0)
                raw_csv_df = pd.read_csv(uploaded_file, encoding="cp1251")

            parsed_df = parse_uploaded_csv(raw_csv_df)
            baskets = extract_baskets_from_line_items(parsed_df)
            prep = encode_transactions(baskets)

            render_kpi_row(
                [
                    KpiCardData(label="Yaroqli cheklar", value=format_int(prep.summary.valid_receipts), icon="receipt"),
                    KpiCardData(
                        label="Noyob mahsulotlar",
                        value=f"{format_int(prep.summary.unique_products)} tur",
                        icon="cube",
                        accent="accent",
                    ),
                    KpiCardData(
                        label="O'rtacha savat hajmi",
                        value=f"{prep.summary.avg_basket_size:.2f} xil",
                        icon="basket",
                    ),
                    KpiCardData(
                        label="Matritsa zichligi",
                        value=f"{prep.summary.matrix_density * 100:.1f}%",
                        icon="layers",
                        accent="accent",
                    ),
                ]
            )

            st.space("small")
            with st.container(border=True):
                render_section_heading(
                    "Yuklangan ma'lumotlarning dastlabki ko'rinishi",
                    "Dastlabki 50 ta normallashtirilgan qator tekshiruv uchun ko'rsatilmoqda.",
                    icon="spreadsheet",
                )
                st.dataframe(
                    parsed_df[["receipt_no", "timestamp", "product_name", "category", "unit_price", "quantity"]].head(50),
                    width="stretch",
                    hide_index=True,
                    alt="Yuklangan CSV fayldan o'qilgan dastlabki tranzaksiyalar",
                    column_config={
                        "receipt_no": st.column_config.TextColumn("Chek raqami"),
                        "timestamp": st.column_config.DatetimeColumn("Sana va vaqt", format="YYYY-MM-DD HH:mm"),
                        "product_name": st.column_config.TextColumn("Mahsulot"),
                        "category": st.column_config.TextColumn("Turkum"),
                        "unit_price": st.column_config.NumberColumn("Narx", format="%,.0f"),
                        "quantity": st.column_config.NumberColumn("Miqdor"),
                    },
                )

            btn_col1, btn_col2 = st.columns(2, gap="medium")
            with btn_col1:
                if st.button(
                    "Sessiyada faol manba sifatida tahlil qilish",
                    type="primary",
                    icon=":material/analytics:",
                    width="stretch",
                    key="activate_uploaded_csv_btn",
                ):
                    set_uploaded_dataset(parsed_df, uploaded_file.name)
                    st.success(
                        f"'{uploaded_file.name}' faol tahlil manbasi etib belgilandi. "
                        "Endi barcha tahlil va bashorat sahifalari ushbu fayl asosida ishlaydi."
                    )
                    st.rerun()

            with btn_col2:
                if st.button(
                    "SQLite ma'lumotlar bazasiga doimiy qo'shish",
                    type="secondary",
                    icon=":material/upload_file:",
                    width="stretch",
                    key="import_csv_to_db_btn",
                ):
                    records = _convert_line_items_to_records(parsed_df)
                    inserted = db.bulk_insert_transactions(records)
                    invalidate_database_cache()
                    clear_uploaded_dataset()
                    st.success(
                        f"SQLite bazasiga {format_int(inserted)} ta yangi chek muvaffaqiyatli qo'shildi."
                    )
                    st.rerun()

        except ValueError as err:
            st.error(str(err), title="CSV formatida xatolik")
        except Exception as err:
            st.error(f"Faylni o'qishda kutilmagan xatolik yuz berdi: {err}", title="O'qish xatoligi")
