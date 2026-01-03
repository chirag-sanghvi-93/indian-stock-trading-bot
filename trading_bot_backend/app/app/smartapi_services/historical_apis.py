"""
Historical API
Exchange Constants: 
    NSE - NSE Equity
    NFO - Only available for NSE Futures
    BSE - BSE Stocks and Indices
    BFO	- BSE Future and Options
    CDS	- Currency Derivatives
    MCX	- Commodities Exchange

Interval Constants:
    ONE_MINUTE - 1 Minute
    THREE_MINUTE - 3 Minute
    FIVE_MINUTE - 5 Minute
    TEN_MINUTE - 10 Minute
    FIFTEEN_MINUTE - 15 Minute
    THIRTY_MINUTE - 30 Minute
    ONE_HOUR - 1 Hour
    ONE_DAY - 1 Day

Max Days in one requests
"""
from typing import Dict, Optional, List, Any
from datetime import datetime, timedelta

import pandas as pd
from SmartApi import SmartConnect

from smartapi_services.smartapi_baseclass import SmartapiBaseClass
import smartapi_services.config as config


class SmartAPIHistoricalData(SmartapiBaseClass):
    """Class is responsible to manage historical data"""

    def __init__(self, instrument_list: Dict[str, Any]) -> None:
        super().__init__()
        self.historical_data = None
        self.instrument_list = instrument_list

    def get_historical_data_using_trading_session(
        self,
        ticker: str,
        from_date: str,
        to_date: str,
        interval: Optional[str] = config.IntervalConstants.ONE_HOUR.value,
        exchange: Optional[str] = config.Exchange.NSE.value,
    ):
        params = {
            "exchange": exchange,
            "symboltoken": self.token_lookup(self.instrument_list, ticker, exchange),
            "interval": interval,
            "fromdate": from_date,
            "todate": to_date,
        }
        hist_data = self.trading_obj.getCandleData(params)
        hist_data_df = None
        if hist_data.get("data"):
            hist_data_df = pd.DataFrame(
                hist_data["data"],
                columns=["timestamp", "open", "high", "low", "close", "volume"],
            )
            hist_data_df.set_index("timestamp", inplace=True)
            hist_data_df.index = pd.to_datetime(hist_data_df.index)
            hist_data_df.index = hist_data_df.index.tz_localize(None)

        return hist_data_df

    def get_historical_data(
        self,
        tickers: List[str],
        interval: Optional[str] = config.IntervalConstants.ONE_HOUR.value,
        exchange: Optional[str] = config.Exchange.NSE.value,
        duration: Optional[int] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ):
        if duration is not None:
            if from_date is not None:
                from_date_str = from_date.strftime("%Y-%m-%d %H:%M")
                to_date_str = (from_date + timedelta(duration)).strftime(
                    "%Y-%m-%d %H:%M"
                )

            elif to_date is not None:
                from_date_str = (to_date - timedelta(duration)).strftime(
                    "%Y-%m-%d %H:%M"
                )
                to_date_str = to_date.strftime("%Y-%m-%d %H:%M")

            else:
                from_date_str = (datetime.now() - timedelta(duration)).strftime(
                    "%Y-%m-%d %H:%M"
                )
                to_date_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        else:
            if to_date is None:
                to_date = datetime.now()

            from_date_str = from_date.strftime("%Y-%m-%d %H:%M")
            to_date_str = to_date.strftime("%Y-%m-%d %H:%M")

        hist_data_dict = {}
        for ticker in tickers:
            df = self.get_historical_data_using_trading_session(
                ticker, from_date_str, to_date_str, interval, exchange
            )
            if df is not None:
                hist_data_dict[ticker] = df

        return hist_data_dict
