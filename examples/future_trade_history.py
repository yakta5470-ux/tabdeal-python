import calendar
import csv
import json
import os
import time
from datetime import datetime, timezone

from tabdeal.future import Future


API_KEY = "PASTE_YOUR_API_KEY_HERE"
API_SECRET = "PASTE_YOUR_API_SECRET_HERE"

MONTHS = 8
ALL_ACTIVE_SYMBOLS = True
SYMBOL = "BTCUSDT"
OUTPUT_FILE = "tabdeal_futures_trades.csv"

DEFAULT_LIMIT = 1000
DAY_MS = 24 * 60 * 60 * 1000
EMPTY_CSV_FIELDS = (
    "id",
    "orderId",
    "symbol",
    "side",
    "price",
    "qty",
    "quoteQty",
    "realizedPnl",
    "commission",
    "commissionAsset",
    "time",
    "positionSide",
    "buyer",
    "maker",
)


def subtract_months(value, months):
    month_index = value.year * 12 + value.month - 1 - months
    year, month_index = divmod(month_index, 12)
    month = month_index + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def fetch_trade_history(client, symbol, start_ms, end_ms, limit=DEFAULT_LIMIT):
    """Fetch trades in an inclusive range using one-day windows and splitting full pages."""
    trades = []
    pending_ranges = []
    range_start = start_ms
    while range_start <= end_ms:
        range_end = min(range_start + DAY_MS - 1, end_ms)
        pending_ranges.append((range_start, range_end))
        range_start = range_end + 1

    while pending_ranges:
        range_start, range_end = pending_ranges.pop()
        page = client.user_trades(
            symbol=symbol,
            start_time=range_start,
            end_time=range_end,
            limit=limit,
        )
        if not isinstance(page, list):
            raise TypeError("Expected user_trades to return a list")

        if len(page) >= limit:
            if range_start >= range_end:
                raise RuntimeError(
                    "More trades share the same millisecond than the API limit; "
                    "the complete history cannot be retrieved with this endpoint."
                )
            midpoint = (range_start + range_end) // 2
            pending_ranges.append((midpoint + 1, range_end))
            pending_ranges.append((range_start, midpoint))
        else:
            trades.extend(page)

        time.sleep(0.05)

    unique_trades = {}
    for trade in trades:
        trade_id = trade.get("id")
        if trade_id is None:
            trade_id = json.dumps(trade, sort_keys=True)
        unique_trades[trade_id] = trade

    return sorted(
        unique_trades.values(),
        key=lambda trade: (int(trade.get("time", 0)), str(trade.get("id", ""))),
    )


def get_active_symbols(client):
    exchange_info = client.exchange_info()
    if not isinstance(exchange_info, dict) or not isinstance(
        exchange_info.get("symbols"), list
    ):
        raise ValueError("Unexpected response from the futures exchange-info endpoint")

    symbols = sorted(
        {
            item["symbol"]
            for item in exchange_info["symbols"]
            if item.get("status") == "TRADING" and item.get("symbol")
        }
    )
    if not symbols:
        raise ValueError("No active futures symbols were returned by Tabdeal")
    return symbols


def write_csv(trades, output_path):
    fieldnames = set(EMPTY_CSV_FIELDS)
    for trade in trades:
        fieldnames.update(trade)
    ordered_fields = list(EMPTY_CSV_FIELDS) + sorted(
        field for field in fieldnames if field not in EMPTY_CSV_FIELDS
    )

    with open(output_path, "w", newline="", encoding="utf-8-sig") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=ordered_fields)
        writer.writeheader()
        writer.writerows(trades)


def main():
    if not API_KEY or API_KEY == "PASTE_YOUR_API_KEY_HERE":
        raise ValueError("Enter your Tabdeal API key in the API_KEY setting")
    if not API_SECRET or API_SECRET == "PASTE_YOUR_API_SECRET_HERE":
        raise ValueError("Enter your Tabdeal API secret in the API_SECRET setting")
    if MONTHS < 1:
        raise ValueError("MONTHS must be a positive integer")

    end = datetime.now(timezone.utc)
    start = subtract_months(end, MONTHS)
    start_ms = int(start.timestamp() * 1000)
    end_ms = int(end.timestamp() * 1000)

    client = Future(api_key=API_KEY, api_secret=API_SECRET)
    symbols = (
        get_active_symbols(client)
        if ALL_ACTIVE_SYMBOLS
        else [SYMBOL.upper()]
    )
    trades = []
    for index, symbol in enumerate(symbols, start=1):
        print("Fetching {} ({}/{})".format(symbol, index, len(symbols)))
        trades.extend(fetch_trade_history(client, symbol, start_ms, end_ms))

    output_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), OUTPUT_FILE
    )
    write_csv(trades, output_path)
    print(
        "Exported {} trades for {} symbol(s) from {} to {} into {}".format(
            len(trades),
            len(symbols),
            start.isoformat(),
            end.isoformat(),
            output_path,
        )
    )


if __name__ == "__main__":
    main()
