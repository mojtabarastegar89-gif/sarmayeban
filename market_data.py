"""
Free TSETMC market-data adapter for Sarmayeban.
This module normalizes a small subset of public market-watch fields.
The upstream TSETMC endpoint is unofficial and may change or restrict access.
"""
from datetime import datetime, timezone
from typing import Any

import httpx

TSETMC_MARKET_WATCH_URL = "https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch"


def _pick(row: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return None


def _to_number(value: Any) -> int | float | None:
    if value in (None, ""):
        return None
    try:
        number = float(str(value).replace(",", ""))
        return int(number) if number.is_integer() else number
    except (TypeError, ValueError):
        return None


def _extract_rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if isinstance(payload, dict):
        for key in ("marketwatch", "marketWatch", "marketWatchData"):
            value = payload.get(key)
            if isinstance(value, list):
                return [row for row in value if isinstance(row, dict)]
            if isinstance(value, dict):
                for nested in value.values():
                    if isinstance(nested, list):
                        return [row for row in nested if isinstance(row, dict)]
    return []


def _normalize(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "symbol": _pick(row, "lva", "lVal18AFC", "lVal18", "symbol", "Symbol"),
        "company": _pick(row, "lvc", "lVal30", "company", "Company"),
        "instrument_code": _pick(row, "insCode", "InsCode"),
        "last_price": _to_number(_pick(row, "pDrCotVal", "pl", "lastPrice", "last")),
        "closing_price": _to_number(_pick(row, "pClosing", "pc", "closingPrice", "close")),
        "yesterday_price": _to_number(_pick(row, "priceYesterday", "py", "yesterdayPrice")),
        "first_price": _to_number(_pick(row, "pf", "firstPrice", "open")),
        "low_price": _to_number(_pick(row, "pmn", "priceMin", "pmin", "low")),
        "high_price": _to_number(_pick(row, "pmx", "priceMax", "pmax", "high")),
        "volume": _to_number(_pick(row, "qTotTran5J", "tvol", "volume")),
        "trade_value": _to_number(_pick(row, "qTotCap", "tval", "value")),
        "trade_count": _to_number(_pick(row, "zTotTran", "tno", "tradeCount")),
        "raw_flow": _pick(row, "flow", "Flow"),
    }


async def fetch_market_watch() -> dict[str, Any]:
    params: list[tuple[str, str]] = [
        ("market", "0"),
        ("industrialGroup", ""),
        ("showTraded", "false"),
        ("withBestLimits", "false"),
        ("hEven", "0"),
        ("RefID", "0"),
    ]
    params.extend(("paperTypes[]", str(paper_type)) for paper_type in range(1, 9))

    headers = {
        "Accept": "application/json, text/plain, */*",
        "User-Agent": "Mozilla/5.0 Sarmayeban/0.2 (+https://github.com/mojtabarastegar89-gif/sarmayeban)",
        "Referer": "https://www.tsetmc.com/",
    }

    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0), follow_redirects=True) as client:
        response = await client.get(TSETMC_MARKET_WATCH_URL, params=params, headers=headers)
        response.raise_for_status()
        payload = response.json()

    rows = _extract_rows(payload)
    items = [_normalize(row) for row in rows]
    items = [item for item in items if item["symbol"] or item["instrument_code"]]

    if not items:
        return {
            "status": "no_data",
            "source": "TSETMC public market-watch endpoint",
            "count": 0,
            "as_of": datetime.now(timezone.utc).isoformat(),
            "items": [],
            "message": "منبع پاسخ معتبرِ دارای نماد برنگرداند؛ داده زنده تأیید نشد.",
        }

    return {
        "status": "live_unverified",
        "source": "TSETMC public market-watch endpoint",
        "count": len(items),
        "as_of": datetime.now(timezone.utc).isoformat(),
        "items": items,
        "message": "داده از منبع عمومی دریافت شد؛ زمان‌بندی و صحت فیلدها باید در بازار باز نیز اعتبارسنجی شود.",
    }
