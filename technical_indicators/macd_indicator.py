from typing import Dict, Optional

import numpy as np
import pandas as pd

from .base_class import TechnicalIndiactorBaseClass


class MACDIndiactor(TechnicalIndiactorBaseClass):
    def __init__(self, hist_data_dict: Dict[str, pd.DataFrame],
                 slow_moving_avg_window: Optional[int] = 26,
                 fast_moving_avg_window: Optional[int] = 12,
                 signal_window: Optional[int] = 9
        ) -> None:
        self.hist_data_dict = hist_data_dict
        self.slow_moving_avg_window = slow_moving_avg_window
        self.fast_moving_avg_window = fast_moving_avg_window
        self.signal_window = signal_window
    
    def calculate_macd_moving_avg_custom_ema(self):
        for _, df in self.hist_data_dict.items():
            df["ma_fast"] = self.calculate_exponential_moving_avg(df["close"], self.fast_moving_avg_window)
            df["ma_slow"] = self.calculate_exponential_moving_avg(df["close"], self.slow_moving_avg_window)
            df["macd"] = df["ma_fast"] - df["ma_slow"]
            df["signal"] = self.calculate_exponential_moving_avg(df["macd"], self.signal_window)
            df["histogram"] = df["macd"] - df["signal"]
            df.drop(["ma_fast", "ma_slow"], axis=1, inplace=True)

    def calculate_macd_moving_avg(self):
        for _, df in self.hist_data_dict.items():
            df["ma_fast"] = df["close"].ewm(span=self.fast_moving_avg_window, min_periods=self.fast_moving_avg_window).mean()
            df["ma_slow"] = df["close"].ewm(span=self.slow_moving_avg_window, min_periods=self.slow_moving_avg_window).mean()
            df["macd"] = df["ma_fast"] - df["ma_slow"]
            df["signal"] = df["macd"].ewm(span=self.signal_window, min_periods=self.signal_window).mean()
            df["histogram"] = df["macd"] - df["signal"]
            df.drop(["ma_fast", "ma_slow"], axis=1, inplace=True)
