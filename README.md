# Savat Analitikasi — Market Basket Analysis

Supermarket mijozlarining xarid savatlarini **Apriori** assotsiatsiya qoidalari algoritmi asosida tahlil qilish va real vaqtda Cross-sell / Up-sell mahsulotlarini bashorat qilish uchun mo'ljallangan Streamlit veb-ilovasi.

## Asosiy imkoniyatlar

- **Umumiy tahlil (Dashboard):** jami cheklar, o'rtacha savat hajmi, TOP-10 mahsulotlar, kunlik/haftalik va soatlik xarid dinamikasi, turkumlar va to'lov usullari tahlili.
- **Assotsiatsiya qoidalari (Apriori):** `min_support`, `min_confidence`, `min_lift` va `max_len` slayderlari; Support–Confidence–Lift scatter grafigi, interaktiv bog'liqlik tarmog'i (Network Graph), TOP-15 qoidalar, Lift matritsasi va CSV eksport.
- **Savat bashorati (Basket Predictor):** tanlangan mahsulotlar asosida keyingi ehtimoliy mahsulotlarni Confidence va Lift ko'rsatkichlari, joriy kassa cheki hamda Cross-sell daromad salohiyati bilan real vaqtda hisoblash.
- **Ma'lumotlar bazasi va CSV boshqaruvi:** SQLite bazasidagi cheklarni qidirish, filtrlash, qo'shish/o'chirish hamda foydalanuvchining shaxsiy CSV faylini (Wide yoki Long formatda) yuklab tahlil qilish.

## Loyiha strukturasi

```text
market_basket_analysis/
├── app.py
├── requirements.txt
├── .streamlit/config.toml
├── assets/
├── config/settings.py
├── database/
│   ├── db_manager.py
│   └── seed_data.py
├── core/
│   ├── preprocessor.py
│   └── apriori_engine.py
├── services/
│   ├── data_service.py
│   └── recommendation_service.py
└── ui/
    ├── icons.py
    ├── styles.py
    ├── components.py
    └── pages/
        ├── dashboard.py
        ├── data_management.py
        ├── association_rules.py
        └── basket_predictor.py
```

## Lokal ishga tushirish

```bash
pip install -r requirements.txt
streamlit run app.py
```
