from typing import Dict, Optional

import numpy as np
import pandas as pd

from .base_class import TechnicalIndiactorBaseClass


class RSIIndiactor(TechnicalIndiactorBaseClass):
    def __init__(self, hist_data_dict: Dict[str, pd.DataFrame],
            avg_window: Optional[int] = 14
        ) -> None:
        self.hist_data_dict = hist_data_dict
        self.avg_window = avg_window
    
    def calculate_exponential_moving_avg(self, series: pd.Series, avg_window: int):
        multiplier = 1/avg_window    
        sma = series.rolling(avg_window).mean()
        ema = np.full(len(series), np.nan)
        ema[len(sma) - len(sma.dropna())] = sma.dropna()[0]
        for i in range(len(series)):
            if not np.isnan(ema[i-1]):
                ema[i] = ((series.iloc[i] - ema[i-1])*multiplier) + ema[i-1]
        ema[len(sma) - len(sma.dropna())] = np.nan
        return ema


    def calculate_rsi(self):
        for _, df in self.hist_data_dict.items():
            df["change"] = df["close"] - df["close"].shift(1)
            df["gain"] = np.where(df["change"]>=0, df["change"], 0)
            df["loss"] = np.where(df["change"]<0, -1*df["change"], 0)
            df["avgGain"] = self.calculate_exponential_moving_avg(df["gain"], avg_window=self.avg_window)
            df["avgLoss"] = self.calculate_exponential_moving_avg(df["loss"], avg_window=self.avg_window)
            df["rs"] = df["avgGain"]/df["avgLoss"]
            df["rsi"] = 100 - (100/ (1 + df["rs"]))
            df.drop(["change","gain","loss","avgGain","avgLoss","rs"], axis=1, inplace=True)