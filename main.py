"""
Sarmayeban API - مرحله اول زیرساخت
این سرویس فعلاً فقط سلامت سرویس و وضعیت اتصال داده را گزارش می‌کند.
هیچ داده بازار یا سیگنال ساختگی تولید نمی‌کند.
"""
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware\nfrom fastapi import HTTPException\nimport httpx\n\nfrom market_data import fetch_market_watch

app = FastAPI(
    title="Sarmayeban API",
    description="زیرساخت آزمایشی API سرمایه‌بان؛ هنوز به داده زنده بورس متصل نیست.",
    version="0.2.0",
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


@app.get("/api/v1/market/watch")
async def market_watch():
    """دریافت فهرست بازار از منبع عمومی TSETMC؛ بدون تولید داده یا سیگنال ساختگی."""
    try:
        result = await fetch_market_watch()
    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=502,
            detail=f"منبع TSETMC پاسخ HTTP {error.response.status_code} داد؛ داده زنده تأیید نشد."
        ) from error
    except (httpx.RequestError, ValueError) as error:
        raise HTTPException(
            status_code=502,
            detail="دریافت یا خواندن پاسخ TSETMC ناموفق بود؛ داده زنده تأیید نشد."
        ) from error

    if result["status"] == "no_data":
        raise HTTPException(status_code=503, detail=result)

    return result
