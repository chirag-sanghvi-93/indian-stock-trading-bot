from abc import ABC
from typing import Dict, Any, List, Optional

import time
import pyotp
import requests
from SmartApi import SmartConnect

import smartapi_services.config as config


class SmartapiBaseClass(ABC):
    def __init__(self) -> None:
        self.trading_obj = SmartConnect(api_key=config.API_KEY)
        self.access_token_info = self.generate_trading_session()

    def generate_trading_session(self) -> Dict[str, Any]:
        time.sleep(5)
        return self.trading_obj.generateSession(
            config.USERNAME, config.PIN, pyotp.TOTP(config.TOKEN).now()
        )

    def get_all_available_tickers(self) -> Dict[str, Any]:
        res = requests.get(config.INSTRUMENT_URL)
        return res.json()

    def token_lookup(
        self,
        instrument_list: List[Dict[str, Any]],
        ticker: str,
        exchange: Optional[str] = config.Exchange.NSE.value,
    ) -> str:
        for instrument in instrument_list:
            if (
                instrument["name"] == ticker
                and instrument["exch_seg"] == exchange
                and instrument["symbol"].endswith("EQ")
            ):
                return instrument["token"]
            elif (
                instrument["symbol"] == ticker
                and instrument["exch_seg"] == config.Exchange.NFO.value
            ):
                return instrument["token"]

    def ticker_lookup(
        self,
        instrument_list: List[Dict[str, Any]],
        token: str,
        exchange: Optional[str] = config.Exchange.NSE.value,
    ):
        for instrument in instrument_list:
            if (
                instrument["token"] == token
                and instrument["exch_seg"] == exchange
                and instrument["symbol"].endswith("EQ")
            ):
                return f"{instrument['name']}-EQ"

            elif (
                instrument["token"] == token
                and instrument["exch_seg"] == config.Exchange.NFO.value
            ):
                return instrument["symbol"]
