import pyotp
import requests
from SmartApi import SmartConnect
from SmartApi.smartWebSocketV2 import SmartWebSocketV2

import smartapi_services.config as config


def get_trading_session():
    obj = SmartConnect(api_key=config.API_KEY)
    obj.generateSession(config.USERNAME, config.PIN, pyotp.TOTP(config.TOKEN).now())
    return obj


def get_all_available_tickers():
    res = requests.get(config.INSTRUMENT_URL)
    return res.json()


def token_lookup(instrument_list, ticker, exchange=config.Exchange.NSE.value):
    for instrument in instrument_list:
        if (
            instrument["name"] == ticker
            and instrument["exch_seg"] == exchange
            and instrument["symbol"].endswith("EQ")
        ):
            return instrument["token"]


def token_lookup(instrument_list, token, exchange=config.Exchange.NSE.value):
    for instrument in instrument_list:
        if (
            instrument["token"] == token
            and instrument["exch_seg"] == exchange
            and instrument["symbol"].endswith("EQ")
        ):
            return instrument["name"]


# token = lookup_ticker(instrument_list, "RPGLIFE")
# print(token)
