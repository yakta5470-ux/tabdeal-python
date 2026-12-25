import argparse
import calendar
import csv
import json
import os
import time
from datetime import datetime, timezone

from tabdeal.future import Future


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
    parser = argparse.ArgumentParser(
        description="Export Tabdeal futures trades from the last N calendar months."
    )
    parser.add_argument("symbol", help="Futures symbol, for example BTCUSDT")
    parser.add_argument("--months", type=int, default=8)
    parser.add_argument("--output", default="tabdeal_futures_trades.csv")
    args = parser.parse_args()

    if args.months < 1:
        parser.error("--months must be a positive integer")

    api_key = os.environ.get("TABDEAL_API_KEY")
    api_secret = os.environ.get("TABDEAL_API_SECRET")
    if not api_key or not api_secret:
        parser.error("Set TABDEAL_API_KEY and TABDEAL_API_SECRET environment variables")

    end = datetime.now(timezone.utc)
    start = subtract_months(end, args.months)
    start_ms = int(start.timestamp() * 1000)
    end_ms = int(end.timestamp() * 1000)

    client = Future(api_key=api_key, api_secret=api_secret)
    trades = fetch_trade_history(client, args.symbol.upper(), start_ms, end_ms)
    write_csv(trades, args.output)
    print(
        "Exported {} trades for {} from {} to {} into {}".format(
            len(trades), args.symbol.upper(), start.isoformat(), end.isoformat(), args.output
        )
    )


if __name__ == "__main__":
    main()
