"""
Instrument Selection: NIFTY 
    - PUT OR CALL
"""

import json
from typing import Optional, Dict, List, Any
from datetime import datetime

import redis
import pandas as pd
from finta import TA
from niftystocks import ns

from smartapi_services import (
    get_all_available_tickers,
    SmartAPIHistoricalData,
)
import smartapi_services.config as config


class OptionTradingManager:
    def __init__(self, instrument: Optional[str] = "NIFTY") -> None:
        self.instrument = instrument
        self.tickers = self.get_nifty_50_stocks()
        self.ticker_details = get_all_available_tickers()
        self.redis_conn = self.get_redis_conn()

    def get_redis_conn(self) -> redis.Redis:
        return redis.Redis(host="localhost", port=6379, db=1)

    def get_nifty_50_stocks(self):
        tickers = ns.get_nifty50()
        return tickers

    def get_historical_data_to_determine_call_or_put(
        self, exchange: Optional[str] = config.Exchange.NSE.value
    ) -> Dict[str, pd.DataFrame]:
        hist_data_obj: SmartAPIHistoricalData = SmartAPIHistoricalData(
            instrument_list=self.ticker_details,
            csv_file="option_trading_6th_mar_2024.csv",
        )
        hist_data_dict: Dict[str, pd.DataFrame] = hist_data_obj.get_historical_data(
            self.tickers,
            duration=180,
            interval=config.IntervalConstants.ONE_DAY.value,
            exchange=exchange,
        )
        return hist_data_dict

    def get_ma_trend(self, data):
        if data is not None and len(data):
            df = pd.DataFrame(data)
            diff = df[0] - df[0].shift(1)
            increasing = (diff <= 0).sum() <= 0.2 * len(df)
            if increasing:
                return 1
            decreasing = (diff >= 0).sum() <= 0.2 * len(df)
            if decreasing:
                return 0
        return None

    def determine_call_or_put(self):
        historical_data = self.get_historical_data_to_determine_call_or_put()

        rising_stocks = 0  # CALL
        falling_stocks = 0  # PUT
        sideways_stocks = 0  # Not to enter in market

        for stock_name, stock_details_df in historical_data.items():
            # Calculate MA - 22 and 33
            twenty_two_ma_df = TA.SMA(stock_details_df, period=22)
            thirty_three_ma_df = TA.SMA(stock_details_df, period=33)

            tt_ma_trend = self.get_ma_trend(twenty_two_ma_df[-7:].tolist())
            t3_ma_trend = self.get_ma_trend(thirty_three_ma_df[-7:].tolist())

            if tt_ma_trend == 1 and t3_ma_trend == 1:
                print(f"Rising -> {stock_name}")
                rising_stocks += 1

            elif tt_ma_trend == 0 and t3_ma_trend == 0:
                print(f"Decreasing -> {stock_name}")
                falling_stocks += 1

            else:
                sideways_stocks += 1

        print(
            f"Rising Stocks: {rising_stocks} || Falling Stocks: {falling_stocks} || sideways_stocks: {sideways_stocks} || CALL/PUT : {'CALL' if rising_stocks > falling_stocks else 'PUT'}"
        )

    def get_historical_data_of_instrument(self, ticker="NIFTY07MAR2422500CE"):
        hist_data_obj: SmartAPIHistoricalData = SmartAPIHistoricalData(
            instrument_list=self.ticker_details,
            csv_file=f"option_trading_{ticker}_6th_mar_2024.csv",
        )
        hist_data_dict: Dict[str, pd.DataFrame] = hist_data_obj.get_historical_data(
            [ticker],
            duration=180,
            interval=config.IntervalConstants.THREE_MINUTE.value,
            exchange=config.Exchange.NFO.value,
        )
        for _, stock_details_df in hist_data_dict.items():
            return stock_details_df
            # Calculate MA - 22 and 33
            # twenty_two_ma_df = TA.SMA(stock_details_df, period=22)
            # thirty_three_ma_df = TA.SMA(stock_details_df, period=33)
            # merged_df = stock_details_df.join(twenty_two_ma_df)
            # merged_df = merged_df.join(thirty_three_ma_df)
            # merged_df.rename(
            #     columns={"22 period SMA": "22_sma", "33 period SMA": "33_sma"},
            #     inplace=True,
            # )
            # merged_df.to_csv(f"options_{stock_name}_{datetime.now()}.csv")
            # return merged_df

    def get_high_low_open_close(self, message):
        token = message["token"]
        data_encoded = self.redis_conn.get(f"{token}_three_min_candle")
        if data_encoded:
            data = json.loads(data_encoded.decode())
            data.append(message["last_traded_price"] / 100)
            candle_details = None
            if len(data) == 180:
                data.pop(0)
                candle_details = {
                    "high": max(data),
                    "low": min(data),
                    "open": data[0],
                    "close": data[-1],
                }
                data.append(candle_details)
            # self.redis_conn.set(f"{token}_three_min_candle", json.dumps(data))
            return candle_details

    def manage_three_min_candle(self, message):
        token = message["token"]
        # get high, low, open, close
        latest_rec = self.get_high_low_open_close(message)
        if latest_rec:
            data_encoded = self.redis_conn.get(f"{token}_historical_data")
            if data_encoded is None:
                df = self.get_historical_data_of_instrument()

            else:
                data = json.loads(data_encoded.decode())
                df = pd.DataFrame(data + [latest_rec])

            updated_three_min_candle_data = df.to_dict("records")

            self.redis_conn.set(
                f"{token}_three_min_candle", json.dumps(updated_three_min_candle_data)
            )

            return df


mgr = OptionTradingManager()
print(mgr.determine_call_or_put())
print(mgr.get_historical_data_of_instrument())
