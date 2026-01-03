from typing import Dict, Optional, List, Any
from datetime import datetime, timedelta

import pandas as pd

from smartapi_services.smartapi_baseclass import SmartapiBaseClass
import smartapi_services.config as config


class OrderAPI(SmartapiBaseClass):
    """Class is responsible to manage historical data"""

    def __init__(self, instrument_list: Dict[str, Any]) -> None:
        super().__init__()
        self.historical_data = None
        self.instrument_list = instrument_list

    def last_traded_price(self, symbol):
        params = {
            "tradingsymbol": "{}-EQ".format(symbol),
            "symboltoken": self.token_lookup(self.instrument_list, symbol),
        }
        response = self.trading_obj.ltpData(
            "NSE", params["tradingsymbol"], params["symboltoken"]
        )
        return response["data"]["ltp"]

    def get_strategy(self, symbol, target_price):
        ltp = self.last_traded_price(symbol)
        print(ltp)
        if ltp > target_price:
            return "BUY"
        elif ltp < target_price:
            return "SELL"
        else:
            return "skip"

    def place_order(
        self,
        token: str,
        buy_sell: str,
        quantity: int,
        price: Optional[float] = None,
        variety: Optional[str] = config.OrderVariety.NORMAL.value,
        exchange: Optional[str] = config.Exchange.NSE.value,
        order_type: Optional[str] = config.OrderType.LIMIT.value,
        product_type: Optional[str] = config.OrderProductType.INTRADAY.value,
        order_details: Optional[Dict[str, Any]] = None,
    ):
        if order_details and order_details.get("square_off_trade") and order_details.get("open_orders") is not None:
            orders = order_details.get("open_orders")
            for order in orders:
                self.cancel_orders(order["orderid"], order["variety"])

        params = {
            "variety": variety,
            "tradingsymbol": "{}".format(
                self.ticker_lookup(self.instrument_list, token, exchange)
            ),
            "symboltoken": token,
            "transactiontype": buy_sell,
            "exchange": exchange,
            "ordertype": order_type,
            "producttype": product_type,
            "duration": "DAY",
            "quantity": quantity,
        }
        if order_type != config.OrderType.MARKET.value:
            params["price"] = price

        order_id = self.trading_obj.placeOrder(params)
        order_price = None
        order_desc = None
        if order_id:
            order_desc = self.get_order_details(order_id)
            order_price = order_desc["averageprice"]


        if order_details and not order_details.get("square_off_trade"):
            params = {
                "variety": config.OrderVariety.STOPLOSS.value,
                "tradingsymbol": "{}".format(
                    self.ticker_lookup(self.instrument_list, token, exchange)
                ),
                "symboltoken": token,
                "transactiontype": config.OrderTransactionType.SELL.value if buy_sell == config.OrderTransactionType.BUY.value else config.OrderTransactionType.BUY.value,
                "exchange": exchange,
                "ordertype": config.OrderType.STOPLOSS_LIMIT.value,
                "producttype": product_type,
                "duration": "DAY",
                "quantity": quantity,
                "price": price,
                "triggerprice": price,
            }
            response = self.trading_obj.placeOrder(params)
        return order_id, order_desc

    def candel_order(
        self, order_id: int, variety: Optional[str] = config.OrderVariety.NORMAL.value
    ):
        response = self.trading_obj.cancelOrder(order_id, variety)
        return response

    # def get_open_orders(self):
    #     response = self.trading_obj.orderBook()
    #     orders = response.get("data", []) or []
    #     # return [o for o in orders if o.get("orderstatus") == "open"]
    #     from datetime import datetime

    #     today_str = datetime.now().strftime("%d-%b-%Y")

    #     orders_today = [
    #         o for o in orders
    #         if o['orderstatus'] in ['trigger pending', 'open']
    #         and o['updatetime'].startswith(today_str)
    #     ]
    #     return orders_today

    def cancel_orders(self, order_id, variety: Optional[str] = config.OrderVariety.NORMAL.value):
        response = self.trading_obj.cancelOrder(order_id, variety)
        return response

    def modify_limit_order(
        self,
        ticker: str,
        order_id: str,
        quantity: int,
        price: Optional[float] = None,
        variety: Optional[str] = config.OrderVariety.NORMAL.value,
        exchange: Optional[str] = config.Exchange.NSE.value,
        order_type: Optional[str] = config.OrderType.LIMIT.value,
        product_type: Optional[str] = config.OrderProductType.INTRADAY.value,
    ):
        params = {
            "variety": variety,
            "orderid": order_id,
            "ordertype": order_type,
            "producttype": product_type,
            "duration": "DAY",
            "quantity": quantity,
            "tradingsymbol": "{}-EQ".format(ticker),
            "symboltoken": self.token_lookup(self.instrument_list, ticker, exchange),
            "exchange": exchange,
        }
        if order_type != config.OrderType.MARKET.value:
            params["price"] = price

        response = self.trading_obj.modifyOrder(params)
        return response

    def get_order_details(self, order_id: str):
        response = self.trading_obj.orderBook()
        df = pd.DataFrame(response["data"])
        print(df)
        order_details = df[df["orderid"] == order_id].to_dict("records")
        if order_details:
            return order_details[0]

    def get_open_orders(self):
        try:
            response = self.trading_obj.orderBook()
            df = pd.DataFrame(response["data"])
            return  df[df["orderstatus"].isin(["open", "trigger pending"])]

        except Exception as e:
            print("Error in fetching open orders:", e)
            return pd.DataFrame()
