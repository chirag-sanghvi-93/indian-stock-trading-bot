from abc import ABC

import numpy as np
import pandas as pd


class TechnicalIndiactorBaseClass(ABC):
    def calculate_exponential_moving_avg(self, series: pd.Series, avg_window: int):
        # Ref: Trading View implementation logic for exponential-moving-avg
        multiplier = 2 / (avg_window + 1)
        simple_moving_avg = series.rolling(avg_window).mean()
        ema = np.full(len(series), np.nan)
        ema[len(simple_moving_avg) - len(simple_moving_avg.dropna())] = simple_moving_avg.dropna()[0]
        for idx in range(len(ema)):
            if not np.isnan(ema[idx-1]):
                ema[idx] = ((series.iloc[idx] - ema[idx-1]) * multiplier) + ema[idx-1]

        ema[len(simple_moving_avg) - len(simple_moving_avg.dropna())] = np.nan
        return ema
