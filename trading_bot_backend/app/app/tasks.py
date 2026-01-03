import json
import traceback
import logging
from enum import Enum
from datetime import datetime
from typing import Dict, List, Optional
from contextlib import contextmanager

import redis
from redis import Redis
from smartapi_services import (
    get_all_available_tickers,
    PriceTrackerStrategy,
    OrderAPI,
)
import smartapi_services.config as config
from celery import Celery


# Configure logging with date-based rotation
import os
from logging.handlers import TimedRotatingFileHandler

# Create logs directory if it doesn't exist
LOGS_DIR = 'logs'
os.makedirs(LOGS_DIR, exist_ok=True)

def get_daily_log_path(log_name: str) -> str:
    """Generate log file path with current date"""
    current_date = datetime.now().strftime('%Y-%m-%d')
    date_dir = os.path.join(LOGS_DIR, current_date)
    os.makedirs(date_dir, exist_ok=True)
    return os.path.join(date_dir, log_name)

# Configure main logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(get_daily_log_path('trading_audit.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Create separate loggers for different audit trails
order_logger = logging.getLogger('order_audit')
order_handler = logging.FileHandler(get_daily_log_path('order_audit.log'))
order_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
order_logger.addHandler(order_handler)
order_logger.setLevel(logging.INFO)

validation_logger = logging.getLogger('validation_audit')
validation_handler = logging.FileHandler(get_daily_log_path('validation_audit.log'))
validation_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
validation_logger.addHandler(validation_handler)
validation_logger.setLevel(logging.INFO)

# Redis operations logger
redis_logger = logging.getLogger('redis_audit')
redis_handler = logging.FileHandler(get_daily_log_path('redis_operations.log'))
redis_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
redis_logger.addHandler(redis_handler)
redis_logger.setLevel(logging.INFO)

# Performance logger
performance_logger = logging.getLogger('performance_audit')
performance_handler = logging.FileHandler(get_daily_log_path('performance.log'))
performance_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
performance_logger.addHandler(performance_handler)
performance_logger.setLevel(logging.INFO)

logger.info(f"Logging initialized for date: {datetime.now().strftime('%Y-%m-%d')}")


class RedisKeys(Enum):
    STOCK_WATCHLIST = "stock_watchlist"
    SUBSCRIBED_STOCKS = "subscribed_stocks"
    TRADE = "trade"
    TRADING_INITIATED = "TRADINING_INITIATED"  # Keep typo for compatibility
    
    @staticmethod
    def ltp_history(token: str) -> str:
        return f"{token}_ltp_history"
    
    @staticmethod
    def processing_inprogress(token: str) -> str:
        return f"{token}_PROCESSING_INPROGRESS"


class AuditLogger:
    """Centralized audit logging for trading operations"""
    
    @staticmethod
    def log_task_start(message: Dict):
        """Log when a task starts processing"""
        global logger
        logger.info(
            f"TASK_START | Token: {message.get('token')} | "
            f"LTP: {message.get('last_traded_price', 0) / 100} | "
            f"Exchange: {message.get('exchange_type')} | "
            f"Message: {json.dumps(message)}"
        )

    
    @staticmethod
    def log_validation(token: str, symbol: str, status: str, reason: str = ""):
        """Log validation results"""
        validation_logger.info(
            f"VALIDATION | Token: {token} | Symbol: {symbol} | "
            f"Status: {status} | Reason: {reason}"
        )
    
    @staticmethod
    def log_trading_status_check(token: str, trading_enabled: bool):
        """Log trading status checks"""
        global logger
        logger.info(
            f"TRADING_STATUS_CHECK | Token: {token} | "
            f"Trading Enabled: {trading_enabled}"
        )
    
    @staticmethod
    def log_lock_acquired(token: str, symbol: str):
        """Log when processing lock is acquired"""
        global logger
        logger.info(
            f"LOCK_ACQUIRED | Token: {token} | Symbol: {symbol}"
        )
    
    @staticmethod
    def log_lock_released(token: str, symbol: str):
        """Log when processing lock is released"""
        global logger
        logger.info(
            f"LOCK_RELEASED | Token: {token} | Symbol: {symbol}"
        )
    
    @staticmethod
    def log_ltp_update(token: str, symbol: str, ltp: float, history_size: int):
        """Log LTP updates"""
        global logger
        logger.info(
            f"LTP_UPDATE | Token: {token} | Symbol: {symbol} | "
            f"LTP: {ltp} | History Size: {history_size}"
        )
    
    @staticmethod
    def log_market_price_update(symbol: str, old_price: float, new_price: float):
        """Log market price updates"""
        global logger
        logger.info(
            f"MARKET_PRICE_UPDATE | Symbol: {symbol} | "
            f"Old Price: {old_price} | New Price: {new_price}"
        )
    
    @staticmethod
    def log_order_placed(
        order_id: str, 
        token: str, 
        symbol: str, 
        transaction: str, 
        qty: int, 
        price: float,
        exchange: str,
        ltp: float
    ):
        """Log order placement"""
        order_logger.info(
            f"ORDER_PLACED | Order ID: {order_id} | Token: {token} | "
            f"Symbol: {symbol} | Transaction: {transaction} | "
            f"Quantity: {qty} | Price: {price} | Exchange: {exchange} | LTP: {ltp}"
        )
    
    @staticmethod
    def log_order_failed(token: str, symbol: str, transaction: str, reason: str):
        """Log order failures"""
        order_logger.error(
            f"ORDER_FAILED | Token: {token} | Symbol: {symbol} | "
            f"Transaction: {transaction} | Reason: {reason}"
        )
    
    @staticmethod
    def log_order_details_fetched(order_id: str, average_price: float):
        """Log when order details are fetched"""
        order_logger.info(
            f"ORDER_DETAILS_FETCHED | Order ID: {order_id} | "
            f"Average Price: {average_price}"
        )
    
    @staticmethod
    def log_trade_nullified(symbol: str, current_date: str, ltp: float = 0.0):
        """Log trade nullification"""
        order_logger.info(
            f"TRADE_NULLIFIED | Symbol: {symbol} | Date: {current_date} | LTP: {ltp}"
        )
    
    @staticmethod
    def log_strategy_decision(
        symbol: str, 
        ltp: float, 
        orders_count: int, 
        strategy_details: str = ""
    ):
        """Log strategy decisions"""
        logger.info(
            f"STRATEGY_DECISION | Symbol: {symbol} | LTP: {ltp} | "
            f"Orders to Place: {orders_count} | Details: {strategy_details}"
        )
    
    @staticmethod
    def log_redis_operation(operation: str, key: str, success: bool, error: str = ""):
        """Log Redis operations"""
        redis_logger.info(
            f"REDIS_{operation.upper()} | Key: {key} | "
            f"Success: {success} | Error: {error}"
        )
    
    @staticmethod
    def log_stock_inactive(symbol: str):
        """Log when stock is found to be inactive"""
        validation_logger.info(
            f"STOCK_INACTIVE | Symbol: {symbol} | Action: Skipped"
        )
    
    @staticmethod
    def log_task_complete(token: str, symbol: str, duration_ms: float):
        """Log task completion"""
        performance_logger.info(
            f"TASK_COMPLETE | Token: {token} | Symbol: {symbol} | "
            f"Duration: {duration_ms:.2f}ms"
        )
        logger.info(
            f"TASK_COMPLETE | Token: {token} | Symbol: {symbol} | "
            f"Duration: {duration_ms:.2f}ms"
        )
    
    @staticmethod
    def log_error(message: Dict, error: Exception, context: str = ""):
        """Log errors with full context"""
        logger.error(
            f"ERROR | Context: {context} | Message: {json.dumps(message)} | "
            f"Error: {str(error)} | Traceback: {traceback.format_exc()}"
        )


class RedisConnectionPool:
    """Singleton connection pool for Redis"""
    _instance = None
    _pool = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._pool = redis.ConnectionPool(host="localhost", port=6379, db=1, max_connections=70)
            logger.info("Redis connection pool initialized with max_connections=70")
        return cls._instance
    
    def get_connection(self) -> Redis:
        return redis.Redis(connection_pool=self._pool)


# Initialize connections and services
redis_pool = RedisConnectionPool()
instrument_list = get_all_available_tickers()
order_obj = OrderAPI(instrument_list)

app = Celery("tasks", broker="pyamqp://guest@localhost//")


@contextmanager
def processing_lock(redis_conn: Redis, token: str, symbol: str):
    """Context manager for processing lock with audit logging"""
    lock_key = RedisKeys.processing_inprogress(token)
    try:
        redis_conn.set(lock_key, "True", ex=1)
        AuditLogger.log_lock_acquired(token, symbol)
        yield
    finally:
        redis_conn.set(lock_key, "False")
        AuditLogger.log_lock_released(token, symbol)


def get_json_from_redis(redis_conn: Redis, key: str, field: Optional[str] = None) -> Optional[Dict]:
    """Helper to get and decode JSON from Redis with audit logging"""
    try:
        data = redis_conn.hget(key, field) if field else redis_conn.get(key)
        result = json.loads(data.decode()) if data else None
        AuditLogger.log_redis_operation(
            "GET", 
            f"{key}:{field}" if field else key, 
            True
        )
        return result
    except (json.JSONDecodeError, AttributeError) as e:
        AuditLogger.log_redis_operation(
            "GET", 
            f"{key}:{field}" if field else key, 
            False, 
            str(e)
        )
        return None


def set_json_to_redis(redis_conn: Redis, key: str, value: Dict, field: Optional[str] = None):
    """Helper to set JSON to Redis with audit logging"""
    try:
        json_data = json.dumps(value)
        if field:
            redis_conn.hset(key, field, json_data)
        else:
            redis_conn.set(key, json_data)
        AuditLogger.log_redis_operation(
            "SET", 
            f"{key}:{field}" if field else key, 
            True
        )
    except Exception as e:
        AuditLogger.log_redis_operation(
            "SET", 
            f"{key}:{field}" if field else key, 
            False, 
            str(e)
        )
        raise


def manage_ltp_history(redis_conn: Redis, token: str, symbol: str, ltp: float, max_history: int = 300) -> List[float]:
    """Manage LTP history with efficient updates and audit logging"""
    history_key = RedisKeys.ltp_history(token)
    ltp_history = get_json_from_redis(redis_conn, history_key) or []
    
    # Maintain fixed size using list slicing
    if len(ltp_history) >= max_history:
        ltp_history = ltp_history[-(max_history-1):]
    
    ltp_history.append(ltp)
    set_json_to_redis(redis_conn, history_key, ltp_history)
    
    AuditLogger.log_ltp_update(token, symbol, ltp, len(ltp_history))
    return ltp_history


def is_symbol_subscribed(redis_conn: Redis, symbol: str, exchange: str) -> bool:
    """Check if symbol is in subscribed stocks with audit logging"""
    subscribed_stocks = get_json_from_redis(
        redis_conn, 
        RedisKeys.SUBSCRIBED_STOCKS.value, 
        exchange
    ) or []
    
    is_subscribed = symbol in subscribed_stocks
    AuditLogger.log_validation(
        "N/A", 
        symbol, 
        "SUBSCRIBED" if is_subscribed else "NOT_SUBSCRIBED",
        f"Exchange: {exchange}"
    )
    return is_subscribed


def get_exchange_type(exchange_type_code: int) -> str:
    """Map exchange type code to exchange value"""
    token_exchange = config.ExchangeTypeForLiveStreaming(exchange_type_code).name
    
    exchange_map = {
        config.ExchangeTypeForLiveStreaming.NSE_FO.name: config.Exchange.NFO.value,
        config.ExchangeTypeForLiveStreaming.BSE_CM.name: config.Exchange.BSE.value,
    }
    return exchange_map.get(token_exchange, config.Exchange.NSE.value)


def update_market_price_if_needed(
    redis_conn: Redis, 
    symbol: str, 
    stock_details: Dict, 
    ltp: float
) -> Dict:
    """Update stock details with market price if required with audit logging"""
    if (stock_details.get("trade_on_market_price", True) and 
        not stock_details.get("market_price_enabled", False)):
        
        old_price = stock_details.get("price", 0)
        stock_details["price"] = ltp
        stock_details["market_price_enabled"] = True
        
        set_json_to_redis(
            redis_conn, 
            RedisKeys.STOCK_WATCHLIST.value, 
            stock_details, 
            symbol
        )
        
        AuditLogger.log_market_price_update(symbol, old_price, ltp)
    
    return stock_details


def initialize_trade_details(trade_details: Dict) -> tuple:
    """Initialize trade details for current date if not exists"""
    current_date = datetime.now().strftime("%Y%m%d")
    
    if current_date not in trade_details:
        trade_details[current_date] = {
            config.TradeType.NORMAL_TRADE.value: [],
            config.TradeType.SHORTSELL_TRADE.value: [],
            "last_trade": None,
        }
        logger.info(f"TRADE_INIT | Date: {current_date} | Action: Initialized new trade day")
    
    return trade_details, current_date


def process_orders(
    redis_conn: Redis,
    orders_to_place: List[Dict],
    message: Dict,
    trade_details: Dict,
    current_date: str,
    symbol: str,
    token: str,
    exchange_type: str,
    ltp_history: List[float],
    stock_details: Dict
) -> Dict:
    """Process and place orders with comprehensive audit logging"""
    for order_details in orders_to_place:
        # Handle nullify transaction
        if "nullify_transaction" in order_details:
            trade_details[current_date]["last_trade"] = None
            set_json_to_redis(redis_conn, RedisKeys.TRADE.value, trade_details, symbol)
            AuditLogger.log_trade_nullified(symbol, current_date, message["last_traded_price"] / 100)
            return trade_details
        
        # Place order
        order_id, order_desc = order_obj.place_order(
            token,
            order_details["transaction"],
            order_details["qty"],
            order_type=config.OrderType.MARKET.value,
            exchange=exchange_type,
            price=stock_details['price'],
            order_details=order_details,
        )
        
        if order_id is None:
            AuditLogger.log_order_failed(
                token, 
                symbol, 
                order_details["transaction"],
                "Order placement returned None"
            )
            continue
        
        AuditLogger.log_order_placed(
            order_id,
            token,
            symbol,
            order_details["transaction"],
            order_details["qty"],
            stock_details['price'],
            exchange_type,
            message["last_traded_price"] / 100
        )
        
        # Get order price
        order_price = None
        try:
            # order_desc = order_obj.get_order_details(order_id)
            order_price = order_desc["averageprice"]
            AuditLogger.log_order_details_fetched(order_id, order_price)
        except Exception as e:
            AuditLogger.log_error(message, e, "Fetching order details")
            order_price = ltp_history[-1]
            logger.warning(
                f"ORDER_DETAILS_FALLBACK | Order ID: {order_id} | "
                f"Using LTP: {order_price}"
            )
        
        # Update trade details
        trade_entry = {
            order_details["transaction"]: message["last_traded_price"] / 100,
            f"{order_details['transaction']}_order_id": order_id,
            "order_price": order_price,
            "qty": order_details["qty"],
            "new_qty": order_details["new_qty"],
            "exchange": exchange_type,
        }
        
        trade_details[current_date][order_details["current_trade"]].append(trade_entry)
        if order_price and order_price > stock_details.get("price", float('inf')):
            trade_details[current_date]["last_trade"] = order_details["current_trade"]
        
        logger.info(
            f"TRADE_ENTRY_ADDED | Symbol: {symbol} | Date: {current_date} | "
            f"Trade Type: {order_details['current_trade']} | Entry: {json.dumps(trade_entry)}"
        )
    
    return trade_details


@app.task(bind=True, max_retries=3)
def validate_and_place_order(self, message: Dict):
    """
    Optimized task to validate and place orders with comprehensive audit logging
    """
    start_time = datetime.now()
    redis_conn = redis_pool.get_connection()
    token = message["token"]
    ltp = message["last_traded_price"] / 100
    symbol = None
    
    # Log task start
    AuditLogger.log_task_start(message)
    
    try:
        # Early validation checks
        trading_status = redis_conn.get(RedisKeys.TRADING_INITIATED.value)
        trading_enabled = not (trading_status and trading_status.decode() == "False")
        AuditLogger.log_trading_status_check(token, trading_enabled)
        
        if not trading_enabled:
            AuditLogger.log_validation(token, "N/A", "SKIPPED", "Trading disabled")
            return
        
        inprogress_status = redis_conn.get(RedisKeys.processing_inprogress(token))
        if inprogress_status and inprogress_status.decode() == "True":
            AuditLogger.log_validation(token, "N/A", "SKIPPED", "Already processing")
            return
        
        # Get symbol and validate subscription
        symbol = order_obj.ticker_lookup(instrument_list, token)
        if not symbol:
            AuditLogger.log_validation(token, "N/A", "FAILED", "Symbol not found")
            return
        
        symbol = symbol.replace("-EQ", "")
        exchange_type = get_exchange_type(message["exchange_type"])
        
        if not is_symbol_subscribed(redis_conn, symbol, exchange_type):
            AuditLogger.log_validation(
                token, 
                symbol, 
                "FAILED", 
                f"Not subscribed for {exchange_type}"
            )
            return
        
        # Get stock details
        stock_details = get_json_from_redis(
            redis_conn, 
            RedisKeys.STOCK_WATCHLIST.value, 
            symbol
        )
        
        if not stock_details:
            AuditLogger.log_validation(token, symbol, "FAILED", "Stock details not found")
            return
        
        # Check if stock is active
        if not stock_details.get("is_active"):
            AuditLogger.log_stock_inactive(symbol)
            if "market_price_enabled" in stock_details:
                del stock_details["market_price_enabled"]
                set_json_to_redis(
                    redis_conn, 
                    RedisKeys.STOCK_WATCHLIST.value, 
                    stock_details, 
                    symbol
                )
            return
        
        AuditLogger.log_validation(token, symbol, "PASSED", "All checks passed")
        
        # Process with lock
        with processing_lock(redis_conn, token, symbol):
            # Manage LTP history
            ltp_history = manage_ltp_history(redis_conn, token, symbol, ltp)
            
            # Update market price if needed
            stock_details = update_market_price_if_needed(
                redis_conn, symbol, stock_details, ltp
            )
            
            # Get and initialize trade details
            trade_details = get_json_from_redis(
                redis_conn, 
                RedisKeys.TRADE.value, 
                symbol
            ) or {}
            
            trade_details, current_date = initialize_trade_details(trade_details)
            
            # Get trading strategy
            strategy = PriceTrackerStrategy(
                stock_details=stock_details,
                past_trades=trade_details,
                ltp_history=ltp_history,
            )
            
            orders_to_place = strategy.get_buy_or_sell_indicator(ltp, order_obj=order_obj)
            
            AuditLogger.log_strategy_decision(
                symbol,
                ltp,
                len(orders_to_place) if orders_to_place else 0,
                f"Strategy executed at LTP {ltp}"
            )
            
            # Process orders
            if orders_to_place:
                trade_details = process_orders(
                    redis_conn,
                    orders_to_place,
                    message,
                    trade_details,
                    current_date,
                    symbol,
                    token,
                    exchange_type,
                    ltp_history,
                    stock_details
                )
                
                # Save updated trade details
                set_json_to_redis(redis_conn, RedisKeys.TRADE.value, trade_details, symbol)
        
        # Log task completion
        duration = (datetime.now() - start_time).total_seconds() * 1000
        AuditLogger.log_task_complete(token, symbol or "N/A", duration)
    
    except Exception as e:
        AuditLogger.log_error(message, e, "validate_and_place_order")
        # Retry task if configured
        raise self.retry(exc=e, countdown=5)


@app.task
def add(x, y):
    """Simple addition task"""
    return x + y