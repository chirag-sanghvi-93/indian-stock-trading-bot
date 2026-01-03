from enum import Enum

API_KEY = ""
USERNAME = ""
PIN = ""
TOKEN = ""

INSTRUMENT_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"


class Exchange(Enum):
    NSE = "NSE"
    BSE = "BSE"
    NFO = "NFO"


class TradeType(Enum):
    NORMAL_TRADE = "normal_trade"
    SHORTSELL_TRADE = "shortsell_trade"


class IntervalConstants(Enum):
    ONE_MINUTE = "ONE_MINUTE"
    THREE_MINUTE = "THREE_MINUTE"
    FIVE_MINUTE = "FIVE_MINUTE"
    TEN_MINUTE = "TEN_MINUTE"
    FIFTEEN_MINUTE = "FIFTEEN_MINUTE"
    THIRTY_MINUTE = "THIRTY_MINUTE"
    ONE_HOUR = "ONE_HOUR"
    ONE_DAY = "ONE_DAY"


class ExchangeTypeForLiveStreaming(Enum):
    NSE_CM = 1
    NSE_FO = 2
    BSE_CM = 3
    BSE_FO = 4
    MCX_FO = 5
    NCX_FO = 7
    CDE_FO = 13


class SubscriptionModeForLiveStreaming(Enum):
    LTP = 1
    QUOTE = 2
    SNAP_QUOTE = 3


CORRELATION_ID = "STREAM_1"


class OrderVariety(Enum):
    NORMAL = "NORMAL"
    STOPLOSS = "STOPLOSS"
    AMO = "AMO"
    ROBO = "ROBO"


class OrderTransactionType(Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(Enum):
    MARKET = "MARKET"  # Market Order
    LIMIT = "LIMIT"  # Limit Order
    STOPLOSS_LIMIT = "STOPLOSS_LIMIT"  # Stoploss limit order
    STOPLOSS_MARKET = "STOPLOSS_MARKET"  # Stoploss market order


class OrderProductType(Enum):
    DELIVERY = "DELIVERY"  # Cash & Carry for equity (CNC)
    CARRYFORWARD = "CARRYFORWARD"  # Normal for futures and options (NRML)
    MARGIN = "MARGIN"  # Margin Delivery
    INTRADAY = "INTRADAY"  # Margin Intraday Squareoff (MIS)
    BO = "BO"  # Bracket Order (Only for ROBO)
