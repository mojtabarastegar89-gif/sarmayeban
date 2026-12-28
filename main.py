"""
Sarmayeban API - مرحله اول زیرساخت
این سرویس فعلاً فقط سلامت سرویس و وضعیت اتصال داده را گزارش می‌کند.
هیچ داده بازار یا سیگنال ساختگی تولید نمی‌کند.
"""
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Sarmayeban API",
    description="زیرساخت آزمایشی API سرمایه‌بان؛ هنوز به داده زنده بورس متصل نیست.",
    version="0.1.0",
)

# بعداً دامنه GitHub Pages سرمایه‌بان را اینجا محدود می‌کنیم.
# فعلاً برای تست اولیه باز است؛ قبل از عرضه عمومی باید محدود و امن شود.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "service": "sarmayeban-api",
        "status": "running",
        "message": "زیرساخت API سرمایه‌بان فعال است؛ داده زنده هنوز متصل نشده است."
    }

@app.get("/health")
def health():
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.get("/api/v1/status")
def api_status():
    return {
        "project": "سرمایه‌بان",
        "api_version": "v1",
        "market_data": "not_connected",
        "market_data_message": "منبع داده معتبر هنوز پیکربندی نشده است.",
        "signals": "disabled",
        "as_of": datetime.now(timezone.utc).isoformat()
    }
