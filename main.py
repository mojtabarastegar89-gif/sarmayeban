"""
Sarmayeban API
زیرساخت و دریافت آزمایشی داده بازار از دیده‌بان TSETMC.
هیچ داده ساختگی یا سیگنال خریدوفروش تولید نمی‌شود.
"""
from datetime import datetime, timezone
import time
import os

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Sarmayeban API",
    description="API سرمایه‌بان برای وضعیت سرویس و دریافت داده بازار.",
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

TSETMC_MARKET_WATCH_URL = (
    "https://old.tsetmc.com/tsev2/data/MarketWatchInit.aspx?h=0&r=0"
)


def _as_int(value):
    try:
        return int(value) if value not in ("", None) else None
    except (TypeError, ValueError):
        return None


def _parse_market_watch(payload: str):
    parts = payload.strip().split("@")
    if len(parts) != 5:
        raise ValueError("ساختار پاسخ دیده‌بان بازار معتبر نیست.")

    _, market_state, price_rows, _best_limits, ref_id = parts
    instruments = []

    for row in price_rows.split(";"):
        if not row.strip():
            continue
        fields = row.split(",")
        if len(fields) < 23:
            continue

        symbol = fields[2].strip()
        if not symbol:
            continue

        last_price = _as_int(fields[7])
        closing_price = _as_int(fields[6])
        previous_close = _as_int(fields[13])
        change = (
            closing_price - previous_close
            if closing_price is not None and previous_close is not None
            else None
        )
        change_percent = (
            round((change / previous_close) * 100, 2)
            if change is not None and previous_close not in (None, 0)
            else None
        )

        instruments.append({
            "ins_code": fields[0].strip(),
            "isin": fields[1].strip(),
            "symbol": symbol,
            "name": fields[3].strip(),
            "last_trade_time": fields[4].strip(),
            "first_price": _as_int(fields[5]),
            "closing_price": closing_price,
            "last_price": last_price,
            "trade_count": _as_int(fields[8]),
            "volume": _as_int(fields[9]),
            "trade_value": _as_int(fields[10]),
            "low_price": _as_int(fields[11]),
            "high_price": _as_int(fields[12]),
            "previous_close": previous_close,
            "price_change": change,
            "price_change_percent": change_percent,
        })

    if not instruments:
        raise ValueError("منبع پاسخ داد، اما هیچ نماد معتبری در دیده‌بان پیدا نشد.")

    return instruments, market_state.strip(), ref_id.strip()


@app.get("/")
def root():
    return {
        "service": "sarmayeban-api",
        "status": "running",
        "message": "زیرساخت API سرمایه‌بان فعال است."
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
        "market_data": "provider_test_pending",
        "market_data_message": "برای بررسی دریافت داده، مسیر market/watch را فراخوانی کنید.",
        "signals": "disabled",
        "as_of": datetime.now(timezone.utc).isoformat()
    }


@app.get("/api/v1/market/watch")
async def market_watch(limit: int = Query(default=100, ge=1, le=500)):
    """دریافت آخرین snapshot دیده‌بان بازار؛ بدون تولید داده جایگزین."""
    try:
        timeout = httpx.Timeout(15.0, connect=8.0)
        async with httpx.AsyncClient(
            timeout=timeout,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
                ),
                "Referer": "https://www.tsetmc.com/",
                "Accept": "*/*",
            },
            follow_redirects=True,
        ) as client:
            response = await client.get(TSETMC_MARKET_WATCH_URL)
            response.raise_for_status()
            response.encoding = "utf-8"
            payload = response.text

        instruments, market_state, ref_id = _parse_market_watch(payload)
        return {
            "status": "connected",
            "source": "TSETMC MarketWatch",
            "source_url": TSETMC_MARKET_WATCH_URL,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "count_returned": min(len(instruments), limit),
            "count_available": len(instruments),
            "market_state_raw": market_state,
            "ref_id": ref_id,
            "note": (
                "زمان دریافت ثبت شده است؛ هنگام بسته بودن بازار، "
                "این پاسخ آخرین snapshot موجود است و الزاماً معامله جاری نیست."
            ),
            "instruments": instruments[:limit],
        }
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="منبع TSETMC در مهلت تعیین‌شده پاسخ نداد؛ داده‌ای نمایش داده نشد."
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"منبع TSETMC پاسخ ناموفق داد: HTTP {exc.response.status_code}"
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="اتصال به منبع TSETMC برقرار نشد؛ داده‌ای نمایش داده نشد."
        )
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


# آزمون موقت منبع جایگزین؛ مسیر اصلی market/watch را تغییر نمی‌دهد.
@app.get("/api/v1/market/provider-test")
async def market_provider_test():
    url = "https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch"
    params = {
        "market": "0",
        "industrialGroup": "",
        "showTraded": "false",
        "withBestLimits": "false",
        "hEven": "0",
        "RefID": "0",
        **{f"paperTypes[{i}]": str(i + 1) for i in range(9)},
    }
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/140.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://www.tsetmc.com",
        "Referer": "https://www.tsetmc.com/",
    }
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(20.0, connect=8.0),
            follow_redirects=True,
            headers=headers,
        ) as client:
            response = await client.get(url, params=params)
            content_type = response.headers.get("content-type", "")
            response.raise_for_status()
            try:
                payload = response.json()
            except ValueError:
                raise HTTPException(
                    status_code=502,
                    detail={
                        "message": "CDN پاسخ JSON معتبر نداد.",
                        "content_type": content_type,
                        "body_start": response.text[:200],
                    },
                )
        rows = payload.get("marketwatch") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            raise HTTPException(
                status_code=502,
                detail={
                    "message": "ساختار پاسخ CDN مطابق انتظار نیست.",
                    "root_type": type(payload).__name__,
                    "root_keys": list(payload.keys())[:20] if isinstance(payload, dict) else [],
                },
            )
        sample = rows[0] if rows and isinstance(rows[0], dict) else {}
        sample_fields = (
            "insCode", "insID", "lva", "lvc", "pdv", "pcl",
            "py", "qtj", "qtc", "ztt", "hEven", "dEven",
        )
        return {
            "status": "responded" if rows else "empty",
            "source": "TSETMC Public CDN",
            "http_status": response.status_code,
            "content_type": content_type,
            "count_available": len(rows),
            "sample": {key: sample.get(key) for key in sample_fields if key in sample},
            "sample_keys": list(sample.keys())[:60],
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "note": "این مسیر صرفاً برای آزمون منبع است و هنوز داده‌ای به سایت متصل نمی‌کند.",
        }
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="منبع CDN در مهلت تعیین‌شده پاسخ نداد.")
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"منبع CDN پاسخ ناموفق داد: HTTP {exc.response.status_code}",
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="اتصال به منبع CDN برقرار نشد.")


# آزمون کنترل‌شده BrsApi؛ کلید فقط از متغیر محرمانه Render خوانده می‌شود.
@app.get("/api/v1/market/brsapi-test")
async def brsapi_market_test(limit: int = Query(default=5, ge=1, le=20)):
    # حذف فاصله‌های ناخواسته ابتدا/انتها؛ خود کلید و علائم داخلی آن دست‌نخورده می‌مانند.
    api_key = (os.getenv("TSETMC_API_KEY") or "").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="متغیر محرمانه TSETMC_API_KEY در سرور تنظیم نشده است."
        )

    url = "https://api.brsapi.ir/Tsetmc/AllSymbols.php"
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(20.0, connect=8.0),
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 6.1; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 OPR/106.0.0.0", "Accept": "application/json, text/plain, */*"},
        ) as client:
            response = await client.get(url, params={"key": api_key, "type": 1})
            response.raise_for_status()
            payload = response.json()

        if not isinstance(payload, list):
            raise HTTPException(
                status_code=502,
                detail={
                    "message": "ساختار پاسخ BrsApi آرایه نیست.",
                    "response_type": type(payload).__name__,
                    "response_keys": list(payload.keys())[:20] if isinstance(payload, dict) else [],
                },
            )

        sample_fields = (
            "l18", "l30", "c", "cs", "tno", "tvol", "tval",
            "pmin", "pmax", "pl", "pc", "pf", "py", "eps", "pe",
            "time", "flow",
        )
        samples = [
            {key: row.get(key) for key in sample_fields if key in row}
            for row in payload[:limit]
            if isinstance(row, dict)
        ]
        return {
            "status": "connected" if payload else "empty",
            "source": "BrsApi TSETMC AllSymbols",
            "http_status": response.status_code,
            "count_available": len(payload),
            "count_sampled": len(samples),
            "sample": samples,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "note": "این فقط آزمون دریافت است؛ هنوز داده به رابط سایت متصل نشده است.",
        }
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="BrsApi در مهلت تعیین‌شده پاسخ نداد.")
    except httpx.HTTPStatusError as exc:
        # گزارش عیب‌یابی بدون افشای کلید؛ بعضی پاسخ‌های ارائه‌دهنده خود کلید را بازتاب می‌دهند.
        upstream_body = exc.response.text[:1200]
        if api_key:
            upstream_body = upstream_body.replace(api_key, "[REDACTED]")
        return {
            "status": "provider_error",
            "provider_http_status": exc.response.status_code,
            "provider_message": upstream_body,
            "diagnostic": {
                "key_configured": True,
                "key_length": len(api_key),
                "contains_ampersand": "&" in api_key,
                "contains_equals": "=" in api_key,
                "leading_or_trailing_whitespace_removed": True,
                "request_parameter_names": ["key", "type"],
                "type": 1,
            },
            "note": "کلید واقعی در این پاسخ نمایش داده نمی‌شود.",
        }
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "ارتباط با BrsApi برقرار نشد.",
                "error_type": type(exc).__name__,
            },
        )
    except ValueError:
        raise HTTPException(status_code=502, detail="پاسخ BrsApi قالب JSON معتبر ندارد.")


# مسیر تشخیصی موقت برای بررسی دسترسی خروجی Render به میزبان‌های TSETMC.
# پس از پایان عیب‌یابی این مسیر باید حذف یا محدود شود.
@app.get("/api/v1/market/connection-diagnostic")
async def market_connection_diagnostic():
    targets = [
        ("control_example", "https://example.com/"),
        ("control_cloudflare", "https://www.cloudflare.com/"),
        ("tsetmc_main", "https://www.tsetmc.com/"),
        ("tsetmc_legacy", TSETMC_MARKET_WATCH_URL),
        ("tsetmc_cdn", "https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch"),
        ("tse_gateway_home", "https://webgw.tse.ir/"),
        ("tse_gateway_marketwatch", "https://webgw.tse.ir/InstrumentProvider/api/v1/MarketWatch/MarketWatchCash/fa"),
        ("brsapi_home", "https://brsapi.ir/"),
        ("brsapi_api_host", "https://api.brsapi.ir/"),
    ]
    results = []
    timeout = httpx.Timeout(7.0, connect=5.0)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.tsetmc.com/",
    }
    async with httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=True,
        headers=headers,
    ) as client:
        for name, url in targets:
            started = time.monotonic()
            item = {"target": name, "url": url}
            try:
                response = await client.get(url)
                item.update({
                    "ok": response.is_success,
                    "http_status": response.status_code,
                    "content_type": response.headers.get("content-type", ""),
                    "elapsed_ms": round((time.monotonic() - started) * 1000),
                    "body_preview": response.text[:160],
                })
            except httpx.TimeoutException as exc:
                item.update({
                    "ok": False,
                    "error_type": type(exc).__name__,
                    "elapsed_ms": round((time.monotonic() - started) * 1000),
                })
            except httpx.HTTPError as exc:
                item.update({
                    "ok": False,
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:200],
                    "elapsed_ms": round((time.monotonic() - started) * 1000),
                })
            results.append(item)
    return {
        "status": "diagnostic_complete",
        "tested_at": datetime.now(timezone.utc).isoformat(),
        "results": results,
        "warning": "این مسیر فقط برای عیب‌یابی موقت است و داده بازار یا سیگنال تولید نمی‌کند.",
    }
