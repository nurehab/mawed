# موعد – نظام حجز مواعيد العيادات

Flask + SQLite + Bootstrap 5 (RTL). كل المكتبات محلية داخل `static/vendor`.

## التشغيل
```bash
python3 -m venv venv
source venv/bin/activate        # ويندوز: venv\Scripts\activate
pip install -r requirements.txt
python3 app.py
```
افتح: http://127.0.0.1:5000

## الحسابات
- الإدارة: `admin@gmail.com` / `123456`
- مريض تجريبي: `sara@mail.com` / `Sara@123`

لإيقاف البيانات التجريبية: `SEED_DEMO_DATA = False` في `app.py` ثم احذف `database.db`.

## الملفات
- `app.py` — الباك إند كله.
- `templates/` — الصفحات.
- `static/css/style.css` و `static/js/main.js` — التصميم والسلوك.
- `static/uploads/` — صور الدكاترة اللي بيرفعها الأدمن.
