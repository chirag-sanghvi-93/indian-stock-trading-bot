"""
Position Monitor Script
Monitors open positions and resets last_trade to None when no positions are open
Runs independently every 5 seconds
"""

import json
import time
import logging
import os
from datetime import datetime
from typing import Dict, List, Set
from enum import Enum

import redis
import pandas as pd
from smartapi_services import get_all_available_tickers, OrderAPI
import smartapi_services.config as config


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
        logging.FileHandler(get_daily_log_path('position_monitor.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Position check audit logger
position_audit_logger = logging.getLogger('position_audit')
position_audit_handler = logging.FileHandler(get_daily_log_path('position_audit.log'))
position_audit_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
position_audit_logger.addHandler(position_audit_handler)
position_audit_logger.setLevel(logging.INFO)

# Reset action audit logger
reset_audit_logger = logging.getLogger('reset_audit')
reset_audit_handler = logging.FileHandler(get_daily_log_path('reset_audit.log'))
reset_audit_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
reset_audit_logger.addHandler(reset_audit_handler)
reset_audit_logger.setLevel(logging.INFO)

# API call audit logger
api_audit_logger = logging.getLogger('api_audit')
api_audit_handler = logging.FileHandler(get_daily_log_path('api_calls.log'))
api_audit_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
api_audit_logger.addHandler(api_audit_handler)
api_audit_logger.setLevel(logging.INFO)


class RedisKeys(Enum):
    STOCK_WATCHLIST = "stock_watchlist"
    SUBSCRIBED_STOCKS = "subscribed_stocks"
    TRADE = "trade"
    POSITION_CHECK = "position_check_last_run"


def get_redis_conn() -> redis.Redis:
    """Get Redis connection"""
    return redis.Redis(host="localhost", port=6379, db=1)


instrument_list = get_all_available_tickers()
order_api = OrderAPI(instrument_list)

class PositionMonitor:
    """Monitors positions and syncs with Redis trade data"""
    
    def __init__(self):
        self.redis_conn = get_redis_conn()

        self.current_date = datetime.now().strftime("%Y%m%d")
        
        logger.info("POSITION_MONITOR_INIT | Monitor initialized")
    
    def get_open_positions(self) -> pd.DataFrame:
        """
        Get all open positions from Angel One
        Uses the official smartApi.position() method
        Returns DataFrame with position details
        
        Reference: https://github.com/angel-one/smartapi-python/blob/main/test/api_test.py
        Example response structure:
        {
            "status": true,
            "data": [
                {
                    "exchange": "NFO",
                    "symboltoken": "48230",
                    "producttype": "INTRADAY",
                    "tradingsymbol": "NIFTY16DEC2526150CE",
                    "symbolname": "NIFTY",
                    "instrumenttype": "OPTIDX",
                    "priceden": "1.00",
                    "pricenum": "1.00",
                    "genden": "1.00",
                    "gennum": "1.00",
                    "precision": "2",
                    "multiplier": "-1",
                    "boardlotsize": "1",
                    "buyqty": "75",
                    "sellqty": "0",
                    "buyamount": "2407.50",
                    "sellamount": "0.00",
                    "symbolgroup": "XX",
                    "strikeprice": "26150.00",
                    "optiontype": "CE",
                    "expirydate": "16DEC2025",
                    "lotsize": "75",
                    "cfbuyqty": "0",
                    "cfsellqty": "0",
                    "cfbuyamount": "0.00",
                    "cfsellamount": "0.00",
                    "buyavgprice": "32.10",
                    "sellavgprice": "0.00",
                    "avgnetprice": "32.10",
                    "netvalue": "2407.50",
                    "netqty": "75",  # ← This is what we check for open positions
                    "totalbuyvalue": "2407.50",
                    "totalsellvalue": "0.00",
                    "cfbuyavgprice": "0.00",
                    "cfsellavgprice": "0.00",
                    "totalbuyavgprice": "32.10",
                    "totalsellavgprice": "0.00",
                    "netprice": "32.10"
                }
            ]
        }
        """
        try:
            # Official SmartAPI method
            response = order_api.trading_obj.position()
            
            if not response:
                logger.warning("POSITION_API_EMPTY | Empty response from position()")
                return pd.DataFrame()
            
            if response.get('status') is False:
                error_msg = response.get('message', 'Unknown error')
                logger.error(f"POSITION_API_ERROR | Status: False | Message: {error_msg}")
                return pd.DataFrame()
            
            positions_data = response.get('data', [])
            if not positions_data:
                logger.info("POSITIONS_EMPTY | No positions data found")
                return pd.DataFrame()
            
            df = pd.DataFrame(positions_data)
            
            # Filter for open positions (netqty != 0 and != '0')
            if 'netqty' in df.columns:
                # Handle both string and numeric types
                df['netqty_numeric'] = pd.to_numeric(df['netqty'], errors='coerce').fillna(0)
                open_positions = df[df['netqty_numeric'] != 0]
                
                logger.info(
                    f"POSITIONS_FETCHED | Total: {len(df)} | "
                    f"Open: {len(open_positions)}"
                )
                return open_positions
            else:
                logger.warning("POSITIONS_NO_NETQTY | 'netqty' column not found in response")
                return pd.DataFrame()
        
        except Exception as e:
            logger.error(f"POSITIONS_ERROR | Error fetching positions: {str(e)}")
            import traceback
            logger.error(f"POSITIONS_TRACEBACK | {traceback.format_exc()}")
            return pd.DataFrame()
    
    def get_symbols_with_positions(self) -> Set[str]:
        """
        Get set of symbols that have open positions
        Returns set of symbol names
        """
        open_positions = self.get_open_positions()
        
        if open_positions.empty:
            logger.info("POSITIONS_CHECK | No open positions")
            position_audit_logger.info("POSITION_ANALYSIS | Open Positions: 0 | Symbols: []")
            return set()
        
        symbols = set()
        position_details = []
        
        for _, position in open_positions.iterrows():
            symbol = position.get('tradingsymbol', '')
            if symbol:
                # Clean symbol name (remove -EQ, etc)
                clean_symbol = symbol.replace('-EQ', '')
                symbols.add(clean_symbol)
                
                # Collect position details for audit
                position_info = {
                    'symbol': clean_symbol,
                    'netqty': position.get('netqty', 0),
                    'exchange': position.get('exchange', 'N/A'),
                    'buyqty': position.get('buyqty', 0),
                    'sellqty': position.get('sellqty', 0),
                    'avgnetprice': position.get('avgnetprice', 0),
                    'producttype': position.get('producttype', 'N/A')
                }
                position_details.append(position_info)
                
                logger.info(
                    f"POSITION_OPEN | Symbol: {clean_symbol} | "
                    f"Qty: {position.get('netqty', 0)} | "
                    f"Exchange: {position.get('exchange', 'N/A')} | "
                    f"Avg Price: {position.get('avgnetprice', 0)}"
                )
        
        # Audit log all positions
        position_audit_logger.info(
            f"POSITION_ANALYSIS | Open Positions: {len(symbols)} | "
            f"Symbols: {sorted(list(symbols))} | "
            f"Details: {json.dumps(position_details)}"
        )
        
        logger.info(f"POSITIONS_SUMMARY | Symbols with open positions: {len(symbols)}")
        return symbols
    
    def get_watched_symbols(self) -> Dict[str, Dict]:
        """
        Get all symbols from watchlist in Redis
        Returns dict of {symbol: stock_details}
        """
        try:
            stock_details = self.redis_conn.hgetall(RedisKeys.STOCK_WATCHLIST.value) or {}
            
            watched = {}
            for encoded_symbol, stock_info in stock_details.items():
                try:
                    symbol = encoded_symbol.decode()
                    details = json.loads(stock_info.decode())
                    watched[symbol] = details
                except Exception as e:
                    logger.error(f"WATCHLIST_PARSE_ERROR | Symbol: {encoded_symbol} | Error: {str(e)}")
            
            logger.info(f"WATCHLIST_LOADED | Symbols: {len(watched)}")
            return watched
        
        except Exception as e:
            logger.error(f"WATCHLIST_ERROR | Error loading watchlist: {str(e)}")
            return {}
    
    def reset_last_trade_for_symbol(self, symbol: str) -> bool:
        """
        Reset last_trade to None for a specific symbol
        Returns True if reset was performed
        """
        try:
            # Get current trade details
            trade_details_encoded = self.redis_conn.hget(RedisKeys.TRADE.value, symbol)
            
            if not trade_details_encoded:
                logger.debug(f"RESET_SKIP | Symbol: {symbol} | No trade details found")
                return False
            
            trade_details = json.loads(trade_details_encoded.decode())
            
            # Check if current date exists
            if self.current_date not in trade_details:
                logger.debug(f"RESET_SKIP | Symbol: {symbol} | No trades for {self.current_date}")
                return False
            
            # Check if last_trade is already None
            current_last_trade = trade_details[self.current_date].get('last_trade')
            
            if current_last_trade is None:
                logger.debug(f"RESET_SKIP | Symbol: {symbol} | last_trade already None")
                return False
            
            # Reset last_trade to None
            trade_details[self.current_date]['last_trade'] = None
            
            # Save back to Redis
            self.redis_conn.hset(
                RedisKeys.TRADE.value,
                symbol,
                json.dumps(trade_details)
            )
            
            logger.info(
                f"RESET_SUCCESS | Symbol: {symbol} | "
                f"Previous last_trade: {current_last_trade} → None"
            )
            return True
        
        except Exception as e:
            logger.error(f"RESET_ERROR | Symbol: {symbol} | Error: {str(e)}")
            return False
    
    def check_and_reset_positions(self):
        """
        Main logic: Check positions and reset last_trade for symbols without positions
        """
        try:
            logger.info("="*60)
            logger.info(f"MONITOR_START | Time: {datetime.now().isoformat()}")
            
            # Get symbols with open positions
            symbols_with_positions = self.get_symbols_with_positions()
            
            # Get all watched symbols
            watched_symbols = self.get_watched_symbols()
            
            if not watched_symbols:
                logger.info("MONITOR_SKIP | No watched symbols")
                return
            
            # Check each watched symbol
            reset_count = 0
            for symbol, details in watched_symbols.items():
                # Skip if not active
                if not details.get('is_active', False):
                    logger.debug(f"MONITOR_SKIP | Symbol: {symbol} | Not active")
                    continue
                
                # If symbol has no open position, reset last_trade
                if symbol not in symbols_with_positions:
                    logger.info(
                        f"MONITOR_CHECK | Symbol: {symbol} | "
                        f"No open position - resetting last_trade"
                    )
                    if self.reset_last_trade_for_symbol(symbol):
                        reset_count += 1
                else:
                    logger.info(
                        f"MONITOR_CHECK | Symbol: {symbol} | "
                        f"Has open position - keeping last_trade"
                    )
            
            # Log summary
            logger.info(
                f"MONITOR_COMPLETE | Checked: {len(watched_symbols)} | "
                f"With Positions: {len(symbols_with_positions)} | "
                f"Reset: {reset_count}"
            )
            
            # Update last run timestamp
            self.redis_conn.set(
                RedisKeys.POSITION_CHECK.value,
                datetime.now().isoformat()
            )
        
        except Exception as e:
            logger.error(f"MONITOR_ERROR | Error in check_and_reset: {str(e)}")
    
    def run_forever(self, interval_seconds: int = 5):
        """
        Run monitor continuously
        Args:
            interval_seconds: Time between checks (default: 5 seconds)
        """
        logger.info(
            f"MONITOR_RUNNING | Checking positions every {interval_seconds} seconds"
        )
        logger.info("Press Ctrl+C to stop")
        
        try:
            while True:
                try:
                    self.check_and_reset_positions()
                except Exception as e:
                    logger.error(f"MONITOR_LOOP_ERROR | Error: {str(e)}")
                
                # Wait for next check
                time.sleep(interval_seconds)
        
        except KeyboardInterrupt:
            logger.info("MONITOR_STOPPED | Stopped by user")
        except Exception as e:
            logger.error(f"MONITOR_FATAL | Fatal error: {str(e)}")


def main():
    """Main entry point"""
    # Initialize monitor
    monitor = PositionMonitor()
    
    # Run forever (checks every 5 seconds)
    monitor.run_forever(interval_seconds=5)


if __name__ == "__main__":
    main()


# =============================================================================
# ALTERNATIVE: Run as a single check (useful for cron jobs)
# =============================================================================

def run_single_check():
    """
    Run a single position check and exit
    Useful for running via cron or scheduled task
    """
    monitor = PositionMonitor()
    monitor.check_and_reset_positions()


# Uncomment below to run as single check instead of continuous loop
# if __name__ == "__main__":
#     run_single_check()


# =============================================================================
# SYSTEMD SERVICE EXAMPLE
# =============================================================================

"""
Create file: /etc/systemd/system/position-monitor.service

[Unit]
Description=Position Monitor Service
After=network.target redis.service

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/your/project
ExecStart=/usr/bin/python3 /path/to/position_monitor.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target


Enable and start:
sudo systemctl enable position-monitor
sudo systemctl start position-monitor
sudo systemctl status position-monitor

View logs:
sudo journalctl -u position-monitor -f
"""


# =============================================================================
# CRON EXAMPLE (Alternative to continuous running)
# =============================================================================

"""
Add to crontab (runs every 5 seconds is not possible with cron, 
but here's every minute):

# Edit crontab
crontab -e

# Add this line (runs every minute)
* * * * * /usr/bin/python3 /path/to/position_monitor.py run_single_check >> /var/log/position_monitor.log 2>&1

# For "every 5 seconds", you need to use systemd timer or run continuously
"""


# =============================================================================
# DOCKER COMPOSE EXAMPLE
# =============================================================================

"""
Add to docker-compose.yml:

services:
  position-monitor:
    build: .
    command: python position_monitor.py
    environment:
      - REDIS_HOST=redis
      - REDIS_PORT=6379
    depends_on:
      - redis
    restart: always
    volumes:
      - ./logs:/app/logs
"""