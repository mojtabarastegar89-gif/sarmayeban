# سرمایه‌بان API — مرحله اول

این پوشه زیرساخت اولیه سمت سرور را فراهم می‌کند.

## مسیرها
- `GET /` معرفی سرویس
- `GET /health` بررسی سلامت سرور
- `GET /api/v1/status` وضعیت اتصال داده بازار

## اجرای محلی
```bash
cd backend
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

سپس:
- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/docs

## وضعیت فعلی
این نسخه به TSETMC، کدال یا هیچ منبع داده‌ای وصل نیست. عمداً هیچ قیمت، نماد، امتیاز یا سیگنال ساختگی برنمی‌گرداند.

## نکته امنیتی پیش از انتشار
CORS فعلاً برای تست باز است و باید بعد از مشخص‌شدن دامنه نهایی فرانت‌اند محدود شود. کلیدها و رمزها باید فقط در Environment Variables میزبان قرار بگیرند، نه داخل GitHub.
