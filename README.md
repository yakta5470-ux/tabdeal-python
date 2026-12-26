# Tabdeal API Python SDK
[![PyPI version](https://img.shields.io/pypi/v/tabdeal-python)](https://pypi.python.org/pypi/tabdeal-python)
[![Python version](https://img.shields.io/pypi/pyversions/tabdeal-python)](https://www.python.org/downloads/)



Official python package to use [Tabdeal Exchange](https://www.tabdeal.org/) API


## Installation

```bash
pip install tabdeal-python
```

## Documentation

[https://docs.tabdeal.org](https://docs.tabdeal.org/)

[Postman Collection](https://github.com/Tabdeal-Exchange/tabdeal-api-postman)

## RESTful APIs

Usage examples:
```python
from tabdeal.enums import OrderSides, OrderTypes
from tabdeal.spot import Spot

api_key = '<api_key>'
api_secret = '<api_secret>'


client = Spot(api_key, api_secret)

order = client.new_order(symbol='BTC_IRT',
                         side=OrderSides.BUY,
                         type=OrderTypes.MARKET,
                         quantity="0.002")

print(order)
```

## Future APIs

Usage example:
```python
from tabdeal.enums import OrderSides, OrderTypes
from tabdeal.future import Future

api_key = "<api_key>"
api_secret = "<api_secret>"

client = Future(api_key, api_secret)

client.ping()
client.exchange_info()

order = client.new_order(
    symbol="BTCUSDT",
    side=OrderSides.BUY,
    type=OrderTypes.MARKET,
    quantity="0.001",
)

print(order)
```

To export the last eight months of futures trades to CSV, set your API
credentials in environment variables and run the example:

```bash
export TABDEAL_API_KEY="your_api_key"
export TABDEAL_API_SECRET="your_api_secret"
python examples/future_trade_history.py
```

By default, it fetches every currently trading futures symbol and saves
`tabdeal_futures_trades.csv` beside the script. To limit the export to one or
more symbols, optionally set a comma-separated `TABDEAL_SYMBOLS` value, for
example `export TABDEAL_SYMBOLS="BTCUSDT,ETHUSDT"`.

The active symbol list is fetched from Tabdeal when `TABDEAL_SYMBOLS` is not
set. The API key must have futures read/trade-history permission.

Special Margin websocket helpers:
```python
from tabdeal.websocket_client import (
    FutureWebsocketClient,
    FutureBroadcastWebsocketClient,
)

stream_ws = FutureWebsocketClient()
broadcast_ws = FutureBroadcastWebsocketClient()
```

### Exception

There are 2 types of exceptions returned from the library:
- `tabdeal.exceptions.ClientException`
    - This is thrown when server returns `4XX`, it's an issue from client side.
    - It has 4 properties:
        - `status` - HTTP status code
        - `code` - Server's error code
        - `message` - Server's error message
        - `detail` - Detail of exception
- `tabdeal.exceptions.ServerException`
    - This is thrown when server returns `5XX`, it's an issue from server side.
