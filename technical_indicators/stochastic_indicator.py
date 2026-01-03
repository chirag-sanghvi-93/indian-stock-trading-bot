from typing import Dict, Optional

import numpy as np
import pandas as pd

from .base_class import TechnicalIndiactorBaseClass


class StocasticIndiactor(TechnicalIndiactorBaseClass):
    def __init__(self, hist_data_dict: Dict[str, pd.DataFrame],
                 loopback_period: Optional[int] = 14,
                 smooth_k: Optional[int] = 1,
                 smooth_d: Optional[int] = 3
        ) -> None:
        self.hist_data_dict = hist_data_dict
        self.loopback_period = loopback_period
        self.smooth_k = smooth_k
        self.smooth_d = smooth_d

    def calculate_stocastic(self):
        for _, df in self.hist_data_dict.items():
            df["HH"] = df["high"].rolling(self.loopback_period).max()
            df["LL"] = df["low"].rolling(self.loopback_period).min()
            df["%K"] = (100 * (df["close"] - df["LL"])/(df["HH"]-df["LL"])).rolling(self.smooth_k).mean()
            df["%D"] = df["%K"].rolling(self.smooth_d).mean()
            df.drop(["HH", "LL"], axis=1, inplace=True)
