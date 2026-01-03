from typing import Optional, List, Dict, Any
from datetime import datetime
import logging
import json

import smartapi_services.config as config


# Configure strategy logger
strategy_logger = logging.getLogger('strategy_audit')
strategy_handler = logging.FileHandler('logs/strategy_decisions.log')
strategy_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
strategy_logger.addHandler(strategy_handler)
strategy_logger.setLevel(logging.INFO)

# Configure calculation logger for price analysis
calculation_logger = logging.getLogger('calculation_audit')
calculation_handler = logging.FileHandler('logs/price_calculations.log')
calculation_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
calculation_logger.addHandler(calculation_handler)
calculation_logger.setLevel(logging.INFO)


class StrategyAuditLogger:
    """Centralized logging for trading strategy decisions"""
    
    @staticmethod
    def log_strategy_init(stock_details: Dict, has_past_trades: bool, ltp_history_size: int):
        """Log strategy initialization"""
        strategy_logger.info(
            f"STRATEGY_INIT | Symbol: {stock_details.get('symbol', 'N/A')} | "
            f"Price: {stock_details.get('price', 0)} | "
            f"Qty: {stock_details.get('qty', 0)} | "
            f"Has Past Trades: {has_past_trades} | "
            f"LTP History Size: {ltp_history_size} | "
            f"Short Selling Enabled: {stock_details.get('short_selling', False)}"
        )
    
    @staticmethod
    def log_avg_price_calculation(ltp_history: List[float], avg_price: float):
        """Log average price calculation"""
        calculation_logger.info(
            f"AVG_PRICE_CALC | History Size: {len(ltp_history)} | "
            f"Sum: {sum(ltp_history)} | "
            f"Average: {avg_price} | "
            f"Min: {min(ltp_history)} | Max: {max(ltp_history)}"
        )
    
    @staticmethod
    def log_trade_type_determination(ltp: float, monitored_price: float, trade_type: str):
        """Log trade type determination"""
        strategy_logger.info(
            f"TRADE_TYPE_DETERMINED | LTP: {ltp} | "
            f"Monitored Price: {monitored_price} | "
            f"Trade Type: {trade_type} | "
            f"Logic: {'NORMAL (LTP > Price)' if ltp > monitored_price else 'SHORTSELL (LTP < Price)'}"
        )
    
    @staticmethod
    def log_trade_comparison(
        ltp: float, 
        monitored_price: float, 
        avg_price: float, 
        expected_trade: Optional[str]
    ):
        """Log detailed trade comparison"""
        calculation_logger.info(
            f"TRADE_COMPARISON | LTP: {ltp} | "
            f"Monitored Price: {monitored_price} | "
            f"Avg Price: {avg_price} | "
            f"LTP > Monitored: {ltp > monitored_price} | "
            f"LTP > Avg: {ltp > avg_price} | "
            f"LTP < Monitored: {ltp < monitored_price} | "
            f"LTP < Avg: {ltp < avg_price} | "
            f"Expected Trade: {expected_trade}"
        )
    
    @staticmethod
    def log_last_trade_status(current_date: str, last_trade: Optional[str], trade_details: Optional[Dict]):
        """Log last trade status"""
        strategy_logger.info(
            f"LAST_TRADE_STATUS | Date: {current_date} | "
            f"Last Trade Type: {last_trade or 'None'} | "
            f"Has Details: {trade_details is not None} | "
            f"Details: {json.dumps(trade_details) if trade_details else 'None'}"
        )
    
    @staticmethod
    def log_same_trade_skip(last_trade: str, current_trade: str):
        """Log when same trade type is skipped"""
        strategy_logger.info(
            f"TRADE_SKIPPED | Last Trade: {last_trade} | "
            f"Current Trade: {current_trade} | "
            f"Reason: Same trade type, no action needed"
        )
    
    @staticmethod
    def log_new_trade_decision(
        transaction: str,
        qty: int,
        price: float,
        trade_type: str,
        reason: str
    ):
        """Log new trade decision"""
        strategy_logger.info(
            f"NEW_TRADE_DECISION | Transaction: {transaction} | "
            f"Quantity: {qty} | "
            f"Price: {price} | "
            f"Trade Type: {trade_type} | "
            f"Reason: {reason}"
        )

    @staticmethod
    def log_open_orders_check(open_order_details: List[Dict[str, Any]]):
        """Log square off decision"""
        strategy_logger.info(
            f"OPEN_ORDER_CHECK | Has Open Orders: {open_order_details} ")

    @staticmethod
    def log_square_off_decision(has_open_orders: bool, open_orders_count: int):
        """Log square off decision"""
        strategy_logger.info(
            f"SQUARE_OFF_CHECK | Has Open Orders: {has_open_orders} | "
            f"Open Orders Count: {open_orders_count} | "
            f"Action: {'Square off existing positions' if has_open_orders else 'No open positions'}"
        )
    
    @staticmethod
    def log_short_sell_check(short_selling_enabled: bool, open_orders: int):
        """Log short selling validation"""
        strategy_logger.info(
            f"SHORT_SELL_CHECK | Enabled: {short_selling_enabled} | "
            f"Open Orders: {open_orders} | "
            f"Can Short Sell: {short_selling_enabled or open_orders > 0}"
        )
    
    @staticmethod
    def log_trade_nullification(reason: str):
        """Log trade nullification"""
        strategy_logger.info(
            f"TRADE_NULLIFIED | Reason: {reason}"
        )
    
    @staticmethod
    def log_opposite_trade_decision(
        last_trade: str,
        current_trade: str,
        transaction: str,
        qty: int,
        new_qty: int,
        price: float
    ):
        """Log opposite trade closing decision"""
        strategy_logger.info(
            f"OPPOSITE_TRADE_CLOSE | Last Trade: {last_trade} | "
            f"Current Trade: {current_trade} | "
            f"Transaction: {transaction} | "
            f"Total Qty: {qty} | "
            f"New Qty: {new_qty} | "
            f"Price: {price} | "
            f"Action: Closing previous position"
        )
    
    @staticmethod
    def log_final_orders(orders: List[Dict], symbol: str = "N/A"):
        """Log final orders to be placed"""
        strategy_logger.info(
            f"FINAL_ORDERS | Symbol: {symbol} | "
            f"Orders Count: {len(orders)} | "
            f"Orders: {json.dumps(orders, indent=2)}"
        )


class PriceTrackerStrategy:
    def __init__(
        self,
        stock_details: Dict,
        past_trades: Optional[Dict[str, Any]],
        ltp_history: Optional[List[float]] = None,
    ) -> None:
        self.stock_details = stock_details
        self.past_trades = past_trades
        self.ltp_history = ltp_history or []
        
        # Log strategy initialization
        StrategyAuditLogger.log_strategy_init(
            stock_details,
            past_trades is not None and len(past_trades) > 0,
            len(self.ltp_history)
        )

    def get_avg_price(self) -> float:
        """Calculate average price from LTP history"""
        if not self.ltp_history:
            calculation_logger.warning("AVG_PRICE_CALC | Empty LTP history, returning 0")
            return 0.0
        
        total_ltps = len(self.ltp_history)
        summation = sum(self.ltp_history)
        avg_price = round(summation / total_ltps, 2)
        
        # Log calculation
        StrategyAuditLogger.log_avg_price_calculation(self.ltp_history, avg_price)
        
        return avg_price

    def get_expected_trade_type(self, ltp: float) -> str:
        """Determine expected trade type based on LTP vs monitored price"""
        monitored_price = self.stock_details["price"]
        
        if ltp > monitored_price:
            trade_type = config.TradeType.NORMAL_TRADE.value
        else:
            trade_type = config.TradeType.SHORTSELL_TRADE.value
        
        # Log trade type determination
        StrategyAuditLogger.log_trade_type_determination(ltp, monitored_price, trade_type)
        
        return trade_type

    def get_expected_trade(self, ltp: float, monitored_price: float) -> Optional[str]:
        """Determine expected trade based on LTP, monitored price, and average"""
        avg_price = self.get_avg_price()
        
        # Log comparison details
        print("Comparison")
        print(f"Last Traded Price: {ltp}")
        print(f"Monitored Price: {monitored_price}")
        print(f"Avg Price: {avg_price}")
        print(f"Result: NORMAL_TRADE -> {ltp > monitored_price and ltp > avg_price}")
        print(f"Result: SHORTSELL_TRADE -> {ltp < monitored_price and ltp < avg_price}")
        
        expected_trade = None
        if ltp > monitored_price and ltp > avg_price:
            expected_trade = config.TradeType.NORMAL_TRADE.value
        elif ltp < monitored_price and ltp < avg_price:
            expected_trade = config.TradeType.SHORTSELL_TRADE.value
        
        # Log trade comparison
        StrategyAuditLogger.log_trade_comparison(
            ltp, monitored_price, avg_price, expected_trade
        )
        
        return expected_trade

    def get_buy_or_sell_indicator(self, ltp: float, order_obj=None) -> List[Dict[str, Any]]:
        """
        Main decision logic for determining buy/sell orders
        Returns list of orders to place
        """
        current_date = datetime.now().strftime("%Y%m%d")
        todays_trade = self.past_trades[current_date]
        last_trade = todays_trade["last_trade"]
        trade_details = None
        
        if last_trade:
            trade_details = todays_trade[last_trade][-1]
        
        # Log last trade status
        StrategyAuditLogger.log_last_trade_status(current_date, last_trade, trade_details)
        
        trade = self.get_expected_trade_type(ltp)
        orders_to_place = []
        
        # Check if we should skip (same trade type already executed)
        if last_trade is not None:
            if (
                last_trade == config.TradeType.NORMAL_TRADE.value
                and trade == config.TradeType.NORMAL_TRADE.value
            ):
                StrategyAuditLogger.log_same_trade_skip(last_trade, trade)
                return orders_to_place

            if (
                last_trade == config.TradeType.SHORTSELL_TRADE.value
                and trade == config.TradeType.SHORTSELL_TRADE.value
            ):
                StrategyAuditLogger.log_same_trade_skip(last_trade, trade)
                return orders_to_place

        # New trade logic
        if last_trade is None or True:
            if trade == config.TradeType.NORMAL_TRADE.value:
                order = {
                    "transaction": "BUY",
                    "qty": self.stock_details["qty"],
                    "current_trade": trade,
                    "last_trade": last_trade,
                    "is_new": True,
                    "price": self.stock_details["price"],
                    "new_qty": self.stock_details["qty"],
                }
                orders_to_place.append(order)
                
                StrategyAuditLogger.log_new_trade_decision(
                    "BUY",
                    self.stock_details["qty"],
                    self.stock_details["price"],
                    trade,
                    "LTP above monitored price - initiating NORMAL_TRADE"
                )
                
            elif trade == config.TradeType.SHORTSELL_TRADE.value:
                open_orders = order_obj.get_open_orders() if order_obj else []
                
                StrategyAuditLogger.log_open_orders_check(open_orders)
                # Log short sell check
                StrategyAuditLogger.log_short_sell_check(
                    self.stock_details.get("short_selling", False),
                    len(open_orders)
                )
                
                if self.stock_details.get("short_selling", False) or len(open_orders):
                    is_square_off = len(open_orders) > 0
                    
                    if is_square_off:
                        StrategyAuditLogger.log_square_off_decision(True, len(open_orders))
                    
                    order = {
                        "transaction": "SELL",
                        "qty": self.stock_details["qty"],
                        "current_trade": trade,
                        "last_trade": last_trade,
                        "is_new": True,
                        "price": self.stock_details["price"],
                        "new_qty": self.stock_details["qty"],
                        "square_off_trade": is_square_off,
                        "open_orders": open_orders.to_dict("records") if len(open_orders) else None,
                    }
                    orders_to_place.append(order)
                    
                    StrategyAuditLogger.log_new_trade_decision(
                        "SELL",
                        self.stock_details["qty"],
                        self.stock_details["price"],
                        trade,
                        f"Short selling enabled or squaring off open positions (Open Orders: {len(open_orders)})"
                    )
                    
                if not self.stock_details.get("short_selling", False):
                    # Always nullify after short sell logic
                    orders_to_place.append({"nullify_transaction": True})
                    StrategyAuditLogger.log_trade_nullification(
                        "Short sell trade processed or not allowed"
                    )

            StrategyAuditLogger.log_final_orders(
                orders_to_place, 
                self.stock_details.get('symbol', 'N/A')
            )
            return orders_to_place

        # Check again for same trade type (redundant but kept for safety)
        if (
            last_trade == config.TradeType.NORMAL_TRADE.value
            and trade == config.TradeType.NORMAL_TRADE.value
        ):
            StrategyAuditLogger.log_same_trade_skip(last_trade, trade)
            return orders_to_place

        if (
            last_trade == config.TradeType.SHORTSELL_TRADE.value
            and trade == config.TradeType.SHORTSELL_TRADE.value
        ):
            StrategyAuditLogger.log_same_trade_skip(last_trade, trade)
            return orders_to_place

        # Opposite trade - close previous position
        print("((((((((((((((((((((((((todays_trade))))))))))))))))))))))))")
        print(todays_trade)
        
        transaction = "SELL" if last_trade == config.TradeType.NORMAL_TRADE.value else "BUY"
        total_qty = todays_trade[last_trade][-1]["new_qty"] + self.stock_details["qty"]
        price_adjustment = -1 if last_trade == config.TradeType.NORMAL_TRADE.value else 1
        
        order = {
            "transaction": transaction,
            "qty": total_qty,
            "new_qty": self.stock_details["qty"],
            "price": self.stock_details["price"] + price_adjustment,
            "current_trade": trade,
            "last_trade": last_trade,
            "is_new": False,
        }
        orders_to_place.append(order)
        
        StrategyAuditLogger.log_opposite_trade_decision(
            last_trade,
            trade,
            transaction,
            total_qty,
            self.stock_details["qty"],
            self.stock_details["price"] + price_adjustment
        )
        
        StrategyAuditLogger.log_final_orders(
            orders_to_place,
            self.stock_details.get('symbol', 'N/A')
        )
        
        return orders_to_place