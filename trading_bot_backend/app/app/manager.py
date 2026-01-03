import pickle
from smartapi_services import (
    get_trading_session,
    SmartAPIHistoricalData,
    get_all_available_tickers,
    StockStreaming,
    OrderAPI,
)

import smartapi_services.config as config


instrument_list = get_all_available_tickers()

# trading_session = get_trading_session()
# hist_data_obj = SmartAPIHistoricalData(instrument_list=instrumental_list)
# hist_data_dict = hist_data_obj.get_historical_data(["HDFCBANK", "HCLTECH"], duration=5, interval=config.IntervalConstants.FIVE_MINUTE.value)
# print(hist_data_dict)

# macd_obj = MACDIndiactor(hist_data_dict)
# macd_obj.calculate_macd_moving_avg_custom_ema()

# bb_obj = RSIIndiactor(hist_data_dict)
# bb_obj.calculate_rsi()

# bb_obj = StocasticIndiactor(hist_data_dict)
# bb_obj.calculate_stocastic()

# atr_obj = ATRIndiactor(hist_data_dict)
# atr_obj.calculate_atr()

# tokens = [token_lookup(i,instrument_list) for i in symbols]
# token_list = [{"exchangeType": exchange_type, "tokens": tokens}]

obj = StockStreaming(
    symbol_list=[
        {
            "exchangeType": config.ExchangeTypeForLiveStreaming.NSE_CM.value,
            "symbols": ["HDFCBANK"],
        }
    ]
)
import threading

threading.Thread(target=obj.connect_feed, daemon=True).start()

# obj.connect_feed()
obj.subscribe_symbol(
    [
        {
            "exchangeType": config.ExchangeTypeForLiveStreaming.NSE_CM.value,
            "symbols": ["ONGC"],
        }
    ]
)

while True:
    import time

    time.sleep(10)
    print(obj.ticks)

# import time
# time.sleep(1000)
# obj.subscribe_symbol(symbol_list = [{
#     "exchangeType": config.ExchangeTypeForLiveStreaming.NSE_CM.value,
#     "symbols": ["HCLTECH"]}])
# time.sleep(20)

# order_obj = OrderAPI(instrument_list)
# order_id = order_obj.place_order("AXISBANK", "BUY", 1121, 1)
# print(order_id)
# res = order_obj.candel_order(order_id)
# print(res)

# print(hist_data_dict)
