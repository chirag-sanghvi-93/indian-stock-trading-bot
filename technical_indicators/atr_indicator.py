from typing import Dict, Optional

import numpy as np
import pandas as pd

from .base_class import TechnicalIndiactorBaseClass

class ATRIndiactor(TechnicalIndiactorBaseClass):
    def __init__(self, hist_data_dict: Dict[str, pd.DataFrame],
                 avg_window: Optional[int] = 14
        ) -> None:
        self.hist_data_dict = hist_data_dict
        self.avg_window = avg_window
    
    def calculate_atr(self):
        for _, df in self.hist_data_dict.items():
            df["H-L"] = df["high"] - df["low"]
            df["H-PC"] = abs(df["high"] - df["close"].shift(1))
            df["L-PC"] = abs(df["low"] - df["close"].shift(1))
            df["TR"] = df[["H-L","H-PC","L-PC"]].max(axis=1, skipna=False)
            df["ATR"] = self.calculate_exponential_moving_avg(df["TR"], self.avg_window)
            df.drop(["H-L","H-PC","L-PC","TR"], axis=1, inplace=True)
