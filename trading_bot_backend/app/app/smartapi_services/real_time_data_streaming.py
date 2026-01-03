import threading
from typing import Optional, List, Dict, Any

from SmartApi.smartWebSocketV2 import SmartWebSocketV2

import smartapi_services.config as config
from smartapi_services.smartapi_baseclass import SmartapiBaseClass


class StockStreaming(SmartapiBaseClass):
    def __init__(
        self,
        symbol_list: Optional[List[Dict[str, Any]]] = None,
        feed_mode: Optional[int] = config.SubscriptionModeForLiveStreaming.LTP.value,
    ) -> None:
        super().__init__()
        self.ticks = []
        self.access_token = self.access_token_info["data"]["jwtToken"]
        self.feed_token = self.trading_obj.getfeedToken()
        self.sws = SmartWebSocketV2(
            self.access_token,
            config.API_KEY,
            config.USERNAME,
            self.feed_token,
            max_retry_attempt=5,
        )
        self.symbol_list = symbol_list or []
        self.correlation_id = config.CORRELATION_ID
        self.feed_mode = feed_mode
        self.token_list = self.get_token_list(self.symbol_list)
        self.order_processed = False

    def get_token_list(self, symbol_list):
        instrument_list = self.get_all_available_tickers()
        token_list = []

        for symbol_details in symbol_list:
            exchange_type = (
                config.Exchange.NFO.value
                if symbol_details["exchangeType"]
                == config.ExchangeTypeForLiveStreaming.NSE_FO.value
                else config.Exchange.NSE.value
            )
            print("((((((((((symbol_details))))))))))")
            print(symbol_details)
            token_list.append(
                {
                    "exchangeType": symbol_details["exchangeType"],
                    "tokens": [
                        self.token_lookup(instrument_list, ticker, exchange_type)
                        for ticker in symbol_details["symbols"]
                    ],
                }
            )

        return token_list

    def subscribe_symbol(self, symbol_list):
        token_list = self.get_token_list(symbol_list)
        print(token_list)
        self.sws.subscribe(self.correlation_id, self.feed_mode, token_list)

    def unsubscribe_symbol(self, symbol_list):
        token_list = self.get_token_list(symbol_list)
        print(token_list)
        self.sws.unsubscribe(self.correlation_id, self.feed_mode, token_list)

    def connect_feed(self):
        def on_open(wsapp):
            self.token_list["tokens"] = list(set(self.token_list["tokens"]))
            print(f"Subscribing: {self.token_list}")
            self.sws.subscribe(self.correlation_id, self.feed_mode, self.token_list)

        def on_data(wsapp, message):
            print("Ticks: {}".format(message))
            self.ticks.append(message)

        # if not self.order_processed:
        #     from .order_apis import OrderAPI
        #     from .utils import get_all_available_tickers
        #     instrument_list = get_all_available_tickers()
        #     order_obj = OrderAPI(instrument_list)
        #     order_id = order_obj.place_order("12646", "BUY", 234, 1)
        #     print(order_id)
        #     self.order_processed = True

        def on_error(wsapp, error):
            print(error)

        def on_close(wsapp):
            pass

        # self.sws.on_open = on_open
        # self.sws.on_data = on_data
        self.sws.on_error = on_error
        self.sws.on_close = on_close

        self.sws.connect()
