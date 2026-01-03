import json
import threading
import time
import logging
from enum import Enum
from datetime import datetime
from typing import Dict, Set

import redis
from smartapi_services import (
    get_all_available_tickers,
    StockStreaming,
    PriceTrackerStrategy,
    OrderAPI,
)

import smartapi_services.config as config
from tasks import validate_and_place_order
from celery import Celery

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Celery app
app = Celery("tasks", broker="pyamqp://guest@localhost//")


def get_redis_conn() -> redis.Redis:
    return redis.Redis(host="localhost", port=6379, db=1)


class RedisKeys(Enum):
    STOCK_WATCHLIST = "stock_watchlist"
    SUBSCRIBED_STOCKS = "subscribed_stocks"
    TRADE = "trade"
    LAST_MESSAGE_PREFIX = "last_message_"  # For tracking latest message per token


class QueueManager:
    """Manages queue to ensure only latest messages are processed"""
    
    def __init__(self, redis_conn: redis.Redis):
        self.redis_conn = redis_conn
        self.app = app
     
    def revoke_pending_tasks_for_token(self, token: str) -> int:
        """Revoke all pending/reserved tasks for a specific token"""
        try:
            from celery import control
            
            i = control.inspect()
            revoked_count = 0
            
            # Check reserved tasks (pending in queue)
            reserved_jobs = i.reserved()
            if reserved_jobs:
                for hostname in reserved_jobs:
                    tasks = reserved_jobs[hostname]
                    for task in tasks:
                        # Check if task contains this token
                        if self._task_contains_token(task, token):
                            self.app.control.revoke(task['id'], terminate=True)
                            revoked_count += 1
                            logger.info(f"REVOKE_PENDING | Token: {token} | Task: {task['id']}")
            
            return revoked_count
        except Exception as e:
            logger.debug(f"REVOKE_SKIP | Token: {token} | Error: {str(e)}")
            return 0
    
    def _task_contains_token(self, task: dict, token: str) -> bool:
        """Check if task arguments contain the specified token"""
        try:
            if 'args' in task and task['args']:
                if len(task['args']) > 0:
                    message = task['args'][0]
                    if isinstance(message, dict) and message.get('token') == token:
                        return True
            return False
        except Exception:
            return False
    
    def purge_all_pending(self):
        """Purge all pending tasks from queue"""
        try:
            result = self.app.control.purge()
            logger.info(f"QUEUE_PURGE_ALL | Purged: {result}")
            return result
        except Exception as e:
            logger.error(f"QUEUE_PURGE_ERROR | Error: {str(e)}")
            return None
    
    def should_process_message(self, token: str, message: dict) -> bool:
        """
        Check if this message should be processed
        Only allows latest message per token
        """
        last_message_key = f"{RedisKeys.LAST_MESSAGE_PREFIX.value}{token}"
        
        try:
            # Store this as the latest message
            message_with_timestamp = {
                **message,
                'queued_at': time.time()
            }
            self.redis_conn.set(
                last_message_key, 
                json.dumps(message_with_timestamp), 
                ex=10  # Expire after 10 seconds
            )
            
            # Revoke any pending tasks for this token
            revoked = self.revoke_pending_tasks_for_token(token)
            if revoked > 0:
                logger.info(f"REVOKED_OLD_TASKS | Token: {token} | Count: {revoked}")
            
            return True
        except Exception as e:
            logger.error(f"MESSAGE_CHECK_ERROR | Token: {token} | Error: {str(e)}")
            return True  # Process anyway if check fails


instrument_list = get_all_available_tickers()
redis_conn = get_redis_conn()
queue_manager = QueueManager(redis_conn)

# Track messages per token to prevent flooding
message_tracker: Dict[str, float] = {}
MIN_MESSAGE_INTERVAL = 1.0  # Minimum 1 second between messages for same token

obj = StockStreaming(
    symbol_list=[
        {
            "exchangeType": config.ExchangeTypeForLiveStreaming.NSE_CM.value,
            "symbols": ["NIFTYBEES"],
        }
    ]
)


def should_throttle_message(token: str) -> bool:
    """
    Throttle messages per token to prevent queue flooding
    Returns True if message should be throttled (skipped)
    """
    current_time = time.time()
    
    if token in message_tracker:
        time_since_last = current_time - message_tracker[token]
        if time_since_last < MIN_MESSAGE_INTERVAL:
            logger.debug(
                f"THROTTLE | Token: {token} | "
                f"Time since last: {time_since_last:.2f}s"
            )
            return True
    
    message_tracker[token] = current_time
    return False


def on_open(wsapp):
    """WebSocket opened - unsubscribe all and start fresh"""
    logger.info("WEBSOCKET_OPEN | Unsubscribing all and resubscribing")
    unsubscribe_and_del()
    obj.sws.subscribe(obj.correlation_id, obj.feed_mode, obj.token_list)


def on_data(wsapp, message):
    """
    WebSocket data received - process with queue management
    OPTIMIZED: Only queues latest message per token
    """
    try:
        logger.debug(f"TICK_RECEIVED | Message: {message}")
        with open('logs/task_messages.log', 'a') as f:
            f.write(f"{json.dumps(message)}\n")
        token = message.get('token')
        if not token:
            logger.warning("TICK_NO_TOKEN | Skipping message without token")
            return
        
        if int(message.get('exchange_type')) != 2:  # NFO exchange
            logger.debug(f"TICK_IGNORED | Non-NFO exchange | Token: {token}")
            return
        
        # Throttle rapid messages for same token
        if should_throttle_message(token):
            logger.debug(f"TICK_THROTTLED | Token: {token}")
            return
        
        # Check if token is in subscribed stocks
        subscribed_stocks_encoded = redis_conn.hget(
            RedisKeys.SUBSCRIBED_STOCKS.value, 
            config.Exchange.NFO.value
        )
        nfo_subscribed_stocks = (
            json.loads(subscribed_stocks_encoded.decode())
            if subscribed_stocks_encoded
            else []
        )
        
        # # Get symbol from token
        # order_obj = OrderAPI(instrument_list)
        # symbol = order_obj.ticker_lookup(instrument_list, token)
        
        # if symbol and symbol not in nfo_subscribed_stocks:
        #     logger.debug(f"TICK_NOT_SUBSCRIBED | Symbol: {symbol} | Token: {token}")
        #     return
        
        # Check if we should process this message (revokes old ones)
        if not queue_manager.should_process_message(token, message):
            logger.info(f"TICK_SKIPPED | Token: {token} | Newer message exists")
            return
        
        # Queue the task
        validate_and_place_order.delay(message)
        logger.info(
            f"TICK_QUEUED | Token: {token} | "
            f"LTP: {message.get('last_traded_price', 0) / 100}"
        )
        
    except Exception as e:
        logger.error(f"TICK_ERROR | Error: {str(e)} | Message: {message}")


def unsubscribe_and_del():
    """Unsubscribe all stocks and clear Redis subscriptions"""
    logger.info("UNSUBSCRIBE_START | Clearing all subscriptions")
    
    exchanges = [
        (config.Exchange.NSE.value, config.ExchangeTypeForLiveStreaming.NSE_CM.value),
        (config.Exchange.NFO.value, config.ExchangeTypeForLiveStreaming.NSE_FO.value),
        (config.Exchange.BSE.value, config.ExchangeTypeForLiveStreaming.BSE_CM.value),
    ]
    
    for exchange, exchange_type in exchanges:
        subscribed_stocks_encoded = redis_conn.hget(
            RedisKeys.SUBSCRIBED_STOCKS.value, exchange
        )
        subscribed_stocks = (
            json.loads(subscribed_stocks_encoded.decode())
            if subscribed_stocks_encoded
            else []
        )
        
        for symbol in subscribed_stocks:
            obj.unsubscribe_symbol([{
                "exchangeType": exchange_type,
                "symbols": [symbol],
            }])
            logger.info(f"UNSUBSCRIBED | Exchange: {exchange} | Symbol: {symbol}")
        
        redis_conn.hdel(RedisKeys.SUBSCRIBED_STOCKS.value, exchange)
    
    logger.info("UNSUBSCRIBE_COMPLETE | All stocks unsubscribed")


def check_and_update_subscription():
    """
    Check Redis for stock watchlist and update WebSocket subscriptions
    OPTIMIZED: Better error handling and logging
    """
    try:
        # Get current subscribed stocks
        current_subscriptions = {
            config.Exchange.NSE.value: get_subscribed_stocks(config.Exchange.NSE.value),
            config.Exchange.NFO.value: get_subscribed_stocks(config.Exchange.NFO.value),
            config.Exchange.BSE.value: get_subscribed_stocks(config.Exchange.BSE.value),
        }
        
        # Get stocks from watchlist
        stock_details = redis_conn.hgetall(RedisKeys.STOCK_WATCHLIST.value) or {}
        
        new_subscriptions = {
            config.Exchange.NSE.value: [],
            config.Exchange.NFO.value: [],
            config.Exchange.BSE.value: [],
        }
        
        # Process watchlist
        for encoded_symbol, stock_info in stock_details.items():
            try:
                details = json.loads(stock_info.decode())
                symbol = encoded_symbol.decode()
                
                if not details.get("is_active"):
                    continue
                
                exchange = details.get("exchange_type", config.Exchange.NSE.value)
                
                # Add to new subscriptions
                new_subscriptions[exchange].append(symbol)
                
                # Subscribe if new
                if symbol not in current_subscriptions[exchange]:
                    subscribe_symbol(symbol, exchange)
                    logger.info(f"SUBSCRIBED_NEW | Exchange: {exchange} | Symbol: {symbol}")
            
            except Exception as e:
                logger.error(f"SUBSCRIPTION_ERROR | Symbol: {encoded_symbol} | Error: {str(e)}")
        
        # Unsubscribe removed stocks
        for exchange in [config.Exchange.NSE.value, config.Exchange.NFO.value, config.Exchange.BSE.value]:
            to_unsubscribe = set(current_subscriptions[exchange]) - set(new_subscriptions[exchange])
            for symbol in to_unsubscribe:
                unsubscribe_symbol(symbol, exchange)
                logger.info(f"UNSUBSCRIBED_REMOVED | Exchange: {exchange} | Symbol: {symbol}")
        
        # Update Redis with new subscriptions
        for exchange, symbols in new_subscriptions.items():
            redis_conn.hset(
                RedisKeys.SUBSCRIBED_STOCKS.value,
                exchange,
                json.dumps(symbols),
            )
        
        logger.info(
            f"SUBSCRIPTION_UPDATE | NSE: {len(new_subscriptions[config.Exchange.NSE.value])} | "
            f"NFO: {len(new_subscriptions[config.Exchange.NFO.value])} | "
            f"BSE: {len(new_subscriptions[config.Exchange.BSE.value])}"
        )
        
    except Exception as e:
        logger.error(f"SUBSCRIPTION_UPDATE_ERROR | Error: {str(e)}")


def get_subscribed_stocks(exchange: str) -> list:
    """Get currently subscribed stocks for an exchange"""
    subscribed_stocks_encoded = redis_conn.hget(
        RedisKeys.SUBSCRIBED_STOCKS.value, exchange
    )
    return (
        json.loads(subscribed_stocks_encoded.decode())
        if subscribed_stocks_encoded
        else []
    )


def subscribe_symbol(symbol: str, exchange: str):
    """Subscribe to a symbol on an exchange"""
    exchange_type_map = {
        config.Exchange.NSE.value: config.ExchangeTypeForLiveStreaming.NSE_CM.value,
        config.Exchange.NFO.value: config.ExchangeTypeForLiveStreaming.NSE_FO.value,
        config.Exchange.BSE.value: config.ExchangeTypeForLiveStreaming.BSE_CM.value,
    }
    
    exchange_type = exchange_type_map.get(exchange)
    if exchange_type:
        obj.subscribe_symbol([{
            "exchangeType": exchange_type,
            "symbols": [symbol],
        }])


def unsubscribe_symbol(symbol: str, exchange: str):
    """Unsubscribe from a symbol on an exchange"""
    exchange_type_map = {
        config.Exchange.NSE.value: config.ExchangeTypeForLiveStreaming.NSE_CM.value,
        config.Exchange.NFO.value: config.ExchangeTypeForLiveStreaming.NSE_FO.value,
        config.Exchange.BSE.value: config.ExchangeTypeForLiveStreaming.BSE_CM.value,
    }
    
    exchange_type = exchange_type_map.get(exchange)
    if exchange_type:
        obj.unsubscribe_symbol([{
            "exchangeType": exchange_type,
            "symbols": [symbol],
        }])


# Setup WebSocket handlers
obj.sws.on_open = on_open
obj.sws.on_data = on_data

# Start WebSocket in daemon thread
threading.Thread(target=obj.connect_feed, daemon=True).start()
logger.info("WEBSOCKET_THREAD_STARTED | Daemon mode")


def cleanup_on_startup():
    """
    OPTIONAL: Clean up queues on startup
    Uncomment if you want to clear all pending tasks when starting
    """
    logger.info("STARTUP_CLEANUP | Purging old tasks...")
    queue_manager.purge_all_pending()
    logger.info("STARTUP_CLEANUP_COMPLETE")


# Uncomment to enable startup cleanup
cleanup_on_startup()


# Main loop
logger.info("MAIN_LOOP_START | Checking subscriptions every 10 seconds")

while True:
    try:
        check_and_update_subscription()
        
        # Debug: Print current state
        subscribed_stocks = redis_conn.hgetall(RedisKeys.SUBSCRIBED_STOCKS.value)
        trades = redis_conn.hgetall(RedisKeys.TRADE.value)
        
        logger.debug(f"SUBSCRIBED_STOCKS: {subscribed_stocks}")
        logger.debug(f"TRADES_COUNT: {len(trades)}")
        
    except Exception as e:
        logger.error(f"MAIN_LOOP_ERROR | Error: {str(e)}")
    
    time.sleep(10)