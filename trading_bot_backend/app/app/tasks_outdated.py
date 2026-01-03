import json
import traceback
import threading
from enum import Enum
from datetime import datetime

import redis
from smartapi_services import (
    get_all_available_tickers,
    PriceTrackerStrategy,
    OrderAPI,
)

import smartapi_services.config as config


def get_redis_conn() -> redis.Redis:
    return redis.Redis(host="localhost", port=6379, db=1)


class RedisKeys(Enum):
    STOCK_WATCHLIST = "stock_watchlist"
    SUBSCRIBED_STOCKS = "subscribed_stocks"
    TRADE = "trade"


instrument_list = get_all_available_tickers()
redis_conn = get_redis_conn()

from celery import Celery

app = Celery("tasks", broker="pyamqp://guest@localhost//")


@app.task
def add(x, y):
    return x + y


order_obj = OrderAPI(instrument_list)

count = 0


def manage_ltps(token, ltp):
    ltp_history_encoded = redis_conn.get(f"{token}_ltp_history")

    if not ltp_history_encoded:
        ltp_history = []
    else:
        ltp_history = json.loads(ltp_history_encoded.decode())

    if ltp_history and len(ltp_history) > 300:
        ltp_history.pop(0)

    ltp_history.append(ltp)
    redis_conn.set(f"{token}_ltp_history", json.dumps(ltp_history))
    print(f"LTPs -> {token} -> {ltp_history}")
    return ltp_history


@app.task
def validate_and_place_order(message):
    try:
        print(message)
        global count
        count += 1
        token = message["token"]
        ltp_history = manage_ltps(token, message["last_traded_price"] / 100)
        trading_status = redis_conn.get(f"TRADINING_INITIATED")
        print("(((((((((((((((((((((trading_status)))))))))))))))))))))")
        print(trading_status)
        print("(((((((((((((((((((((trading_status)))))))))))))))))))))")

        symbol = order_obj.ticker_lookup(instrument_list, token)
        if symbol:
            symbol = symbol.replace("-EQ", "")
        subscribed_stock_details_encoded = redis_conn.hget(
            RedisKeys.STOCK_WATCHLIST.value, symbol
        )
        subscribed_stock_details = (
            json.loads(subscribed_stock_details_encoded.decode())
            if subscribed_stock_details_encoded
            else {}
        )
        print(f"((((((((((((((((((((((((Subscribed Stock Details))))))))))))))))))))))))")
        print(f"Subscribed Stock Details -> {subscribed_stock_details}")
        if subscribed_stock_details and not subscribed_stock_details.get("is_active") and "market_price_enabled" in subscribed_stock_details:
            del subscribed_stock_details["market_price_enabled"]
            redis_conn.hset(RedisKeys.STOCK_WATCHLIST.value, symbol, json.dumps(subscribed_stock_details))
            # redis_conn.hdel(RedisKeys.TRADE.value, symbol)
            count -= 1
            return
        elif subscribed_stock_details and not subscribed_stock_details.get("is_active"):
            # redis_conn.hdel(RedisKeys.TRADE.value, symbol)
            count -= 1
            return

        # import pdb
        # pdb.set_trace()
        nfo_subscribed_stocks_encoded = redis_conn.hget(RedisKeys.SUBSCRIBED_STOCKS.value, config.Exchange.NFO.value)
        nfo_subscribed_stocks = (
            json.loads(nfo_subscribed_stocks_encoded.decode())
            if nfo_subscribed_stocks_encoded
            else []
        )
        symbol = order_obj.ticker_lookup(instrument_list, token)
        if symbol not in nfo_subscribed_stocks:
            print(f"Symbol {symbol} not in subscribed stocks for NFO")
            count -= 1
            return

        if trading_status and trading_status.decode() == "False":
            count -= 1
            return
        inprogress_status = redis_conn.get(f"{token}_PROCESSING_INPROGRESS")
        print(inprogress_status)
        if inprogress_status and inprogress_status.decode() == "True":
            count -= 1
            return

        print(f"Parallel count -> {count}")
        redis_conn.set(f"{token}_PROCESSING_INPROGRESS", "True")

        token_exchange_type = config.ExchangeTypeForLiveStreaming(
            message["exchange_type"]
        ).name
        exchange_type = config.Exchange.NSE.value
        if token_exchange_type == config.ExchangeTypeForLiveStreaming.NSE_FO.name:
            exchange_type = config.Exchange.NFO.value
        elif token_exchange_type == config.ExchangeTypeForLiveStreaming.BSE_CM.name:
            exchange_type = config.Exchange.BSE.value

        # symbol = order_obj.ticker_lookup(instrument_list, token)
        # if symbol:
        #     symbol = symbol.replace("-EQ", "")

        # subscribed_stock_details_encoded = redis_conn.hget(
        #     RedisKeys.STOCK_WATCHLIST.value, symbol
        # )
        # subscribed_stock_details = (
        #     json.loads(subscribed_stock_details_encoded.decode())
        #     if subscribed_stock_details_encoded
        #     else {}
        # )
        if not subscribed_stock_details:
            redis_conn.set(f"{token}_PROCESSING_INPROGRESS", "False")
            count -= 1
            return

        # Check if subscribed stock is required to trade on market price
        if subscribed_stock_details.get("trade_on_market_price", True) and not subscribed_stock_details.get(
            "market_price_enabled", False
        ):
            subscribed_stock_details["price"] = message["last_traded_price"] / 100
            subscribed_stock_details["market_price_enabled"] = True
            redis_conn.hset(RedisKeys.STOCK_WATCHLIST.value, symbol, json.dumps(subscribed_stock_details))
            

        trade_details_encoded = redis_conn.hget(RedisKeys.TRADE.value, symbol)
        trade_details = (
            json.loads(trade_details_encoded.decode()) if trade_details_encoded else {}
        )
        current_date = datetime.now().strftime("%Y%m%d")
        if current_date not in trade_details:
            trade_details[current_date] = {
                config.TradeType.NORMAL_TRADE.value: [],
                config.TradeType.SHORTSELL_TRADE.value: [],
                "last_trade": None,
            }

        strategy = PriceTrackerStrategy(
            stock_details=subscribed_stock_details,
            past_trades=trade_details,
            ltp_history=ltp_history,
        )
        orders_to_place = strategy.get_buy_or_sell_indicator(
            message["last_traded_price"] / 100, order_obj=order_obj
        )
        if count == 1:
            for order_details in orders_to_place:
                if "nullify_transaction" in order_details:
                    trade_details[current_date]["last_trade"] = None
                    redis_conn.hset(RedisKeys.TRADE.value, symbol, json.dumps(trade_details))
                    redis_conn.set(f"{token}_PROCESSING_INPROGRESS", "False")
                    count -= 1
                    return

                order_id = order_obj.place_order(
                    message["token"],
                    order_details["transaction"],
                    order_details["qty"],
                    order_type=config.OrderType.MARKET.value,
                    exchange=exchange_type,
                    price=subscribed_stock_details['price'],
                    order_details=order_details,
                )
                if order_id is None:
                    redis_conn.set(f"{token}_PROCESSING_INPROGRESS", "False")
                    count -= 1
                    return
                try:
                    order_desc = order_obj.get_order_details(order_id)
                    order_price = order_desc["averageprice"]
                except:
                    with open("celery_error.log", "a") as f:
                        content = f"ERROR: {datetime.now()} - {message} - {traceback.format_exc()}\n"
                        f.write(content)
                        f.write("\n")

                    order_price = ltp_history[-1]

                    # if order_details["is_new"]:
                print(f"ORDER DETAILS -> {order_details}")
                trade_details[current_date][order_details["current_trade"]].append(
                    {
                        order_details["transaction"]: message["last_traded_price"]
                        / 100,
                        f"""{order_details["transaction"]}_order_id""": order_id,
                        "order_price": order_price,
                        "qty": order_details["qty"],
                        "new_qty": order_details["new_qty"],
                        "exchange": exchange_type,
                    }
                )
                trade_details[current_date]["last_trade"] = order_details[
                    "current_trade"
                ]

                # elif not order_details["is_new"]:
                #     trade_details[current_date][order_details["last_trade"]][-1][
                #         order_details["transaction"]
                #     ] = (message["last_traded_price"] / 100)
                #     trade_details[current_date][order_details["last_trade"]][-1][
                #         f"""{order_details["transaction"]}_order_id"""
                #     ] = order_id

        redis_conn.hset(RedisKeys.TRADE.value, symbol, json.dumps(trade_details))
        redis_conn.set(f"{token}_PROCESSING_INPROGRESS", "False")
        count -= 1
    except:
        with open("celery_error.log", "a") as f:
            content = (
                f"ERROR: {datetime.now()} - {message} - {traceback.format_exc()}\n"
            )
            f.write(content)
            f.write("\n")

        redis_conn.set(f"{token}_PROCESSING_INPROGRESS", "False")
        count -= 1


# message = {'subscription_mode': 1, 'exchange_type': 2, 'token': '86288', 'sequence_number': 12526532, 'exchange_timestamp': 1763528342000, 'last_traded_price': 405, 'subscription_mode_val': 'LTP'}
# message = {"subscription_mode": 1, "exchange_type": 2, "token": "86288", "sequence_number": 43699523, "exchange_timestamp": 1763971179000, "last_traded_price": 960, "subscription_mode_val": "LTP"}
# message = {'subscription_mode': 1, 'exchange_type': 2, 'token': '86288', 'sequence_number': 58933429, 'exchange_timestamp': 1763976630000, 'last_traded_price': 810, 'subscription_mode_val': 'LTP'}
# message = {'subscription_mode': 1, 'exchange_type': 2, 'token': '46803', 'sequence_number': 16476804, 'exchange_timestamp': 1764134865000, 'last_traded_price': 12060, 'subscription_mode_val': 'LTP'}
# message = {'subscription_mode': 1, 'exchange_type': 2, 'token': '41903', 'sequence_number': 24068130, 'exchange_timestamp': 1765260887000, 'last_traded_price': 405, 'subscription_mode_val': 'LTP'}
# validate_and_place_order(message)
