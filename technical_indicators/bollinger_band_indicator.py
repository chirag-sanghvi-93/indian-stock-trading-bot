from typing import Dict, Optional

import numpy as np
import pandas as pd

from .base_class import TechnicalIndiactorBaseClass


class BollingerBandIndiactor(TechnicalIndiactorBaseClass):
    def __init__(self, hist_data_dict: Dict[str, pd.DataFrame],
                 avg_window: Optional[int] = 20,
                 standard_deviation: Optional[int] = 2
        ) -> None:
        self.hist_data_dict = hist_data_dict
        self.avg_window = avg_window
        self.standard_deviation = standard_deviation
    
    def calculate_bb(self):
        for _, df in self.hist_data_dict.items():
            df["middle_band"] = df["close"].rolling(self.avg_window).mean()
            df["upper_band"] = df["middle_band"] + 2 * df["close"].rolling(self.avg_window).std(ddof=0)
            df["lower_band"] = df["middle_band"] - 2 * df["close"].rolling(self.avg_window).std(ddof=0)
            df["bb_width"] = df["upper_band"] - df["lower_band"]
