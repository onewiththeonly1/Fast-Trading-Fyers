"""
Order execution and trading logic for Fyers API

Handles all order placement, execution, and market data retrieval.
Implements rate limiting and provides real-time market price updates.

Classes:
    Trader: Main order execution engine
"""
import time
from datetime import datetime
from fyers_apiv3 import fyersModel


class Trader:
    """
    Handles order placement and market operations via Fyers API.
    
    Manages order placement with rate limiting, execution verification,
    and market price tracking. Supports both BUY and SELL orders with
    automatic quantity calculation based on lot sizes.
    
    Implements rate limiting (minimum 100ms between orders) to prevent
    API throttling and order pile-up issues.
    
    Attributes:
        fyers: Fyers API client instance
        pos_mgr: PositionManager for tracking execution results
        instrument: Current trading instrument
        logger: Logger for debug/info/error messages
        last_order_time: Timestamp of last order (for rate limiting)
    """
    
    def __init__(self, fyers_client, pos_mgr, instrument, logger):
        """
        Initialize trader.
        
        Args:
            fyers_client: fyersModel.FyersModel authenticated client
            pos_mgr: PositionManager instance for position tracking
            instrument: InstrumentConfig with symbol, exchange, lot_size
            logger: Logger instance for logging
        """
        self.fyers = fyers_client
        self.pos_mgr = pos_mgr
        self.instrument = instrument
        self.logger = logger
        self.last_order_time = time.time()
    
    def place_order(self, side: str, lots: int):
        """
        Place market order with automatic quantity calculation.
        
        Converts lot count to actual units using instrument's lot_size,
        creates market order (type=2), and submits via Fyers API.
        Implements 100ms rate limiting between orders.
        
        After order placement, verifies execution by fetching order details
        and updating position tracking accordingly.
        
        Args:
            side: 'BUY' or 'SELL'
            lots: Number of lots to trade
            
        Raises:
            Exception: If order placement fails ('s' != 'ok' in response)
                      Message includes Fyers error details
            
        Note:
            Rate limiting: minimum 100ms between consecutive orders
        """
        # Rate limiting - minimum 100ms between orders
        elapsed = time.time() - self.last_order_time
        if elapsed < 0.1:  # 100ms between orders
            time.sleep(0.1 - elapsed)
        self.last_order_time = time.time()
        
        quantity = lots * self.instrument.lot_size
        
        self.logger.info(f"Placing {side} order for {lots} lots ({quantity} units) of {self.instrument.symbol}")
        
        # Prepare order data for Fyers API
        order_data = {
            "symbol": self.instrument.symbol,
            "qty": quantity,
            "type": 2,  # Market order (1=Limit, 2=Market)
            "side": 1 if side == "BUY" else -1,  # 1=BUY, -1=SELL
            "productType": self.instrument.product,  # INTRADAY, MARGIN, CNC
            "limitPrice": 0,
            "stopPrice": 0,
            "validity": "DAY",
            "disclosedQty": 0,
            "offlineOrder": False,
            "stopLoss": 0,
            "takeProfit": 0
        }
        
        # Place order via API
        try:
            response = self.fyers.place_order(data=order_data)
            
            if response['s'] == 'ok':
                order_id = response.get('id', '')
                self.logger.info(f"Order placed successfully! Order ID: {order_id}")
                
                # Wait and fetch order details to confirm execution
                time.sleep(0.5)
                self._update_order_details(order_id, side, lots)
            else:
                error_msg = response.get('message', 'Unknown error')
                self.logger.error(f"Order placement failed: {error_msg}")
                raise Exception(f"Order failed: {error_msg}")
                
        except Exception as e:
            self.logger.error(f"Order placement exception: {e}")
            raise
    
    def _update_order_details(self, order_id: str, side: str, lots: int):
        """
        Fetch and update order execution details from orderbook.
        
        Queries the Fyers API orderbook to find the placed order,
        extracts execution details (filled quantity, average price),
        and updates position tracking via PositionManager.
        
        Args:
            order_id: Exchange order ID to locate
            side: 'BUY' or 'SELL'
            lots: Original lot count ordered
            
        Note:
            If order not found or not yet filled, logs warning but
            doesn't raise exception (order may fill shortly).
        """
        try:
            # Get order book from API
            orders_response = self.fyers.orderbook()
            
            if orders_response['s'] == 'ok':
                orderbook = orders_response.get('orderBook', [])
                
                # Find our order in the book
                for order in orderbook:
                    if order.get('id') == order_id:
                        filled_qty = order.get('filledQty', 0)
                        avg_price = order.get('tradedPrice', 0)
                        status = order.get('status', 0)
                        
                        if filled_qty > 0 and avg_price > 0:
                            filled_lots = filled_qty // self.instrument.lot_size
                            
                            # Create Order object for history
                            from internal.position import Order
                            order_obj = Order(
                                timestamp=datetime.now(),
                                order_type=side,
                                quantity=filled_lots,
                                price=avg_price,
                                order_id=order_id,
                                status=self._get_status_text(status)
                            )
                            self.pos_mgr.add_order(order_obj)
                            
                            # Update position tracking
                            self.pos_mgr.update_position(side, filled_lots, avg_price, self.instrument.lot_size)
                            
                            self.logger.info(f"Order executed: {filled_lots} lots @ ₹{avg_price:.2f}")
                            return
        
        except Exception as e:
            self.logger.warn(f"Could not fetch order details: {e}")
    
    def fetch_current_price(self) -> float:
        """
        Fetch current market price for current instrument.
        
        Queries Fyers quotes API for the current instrument's
        last traded price (LTP).
        
        Returns:
            float: Current market price (LTP) or 0 if fetch fails
            
        Note:
            Returns 0 on any error rather than raising exception.
            Errors are logged at DEBUG level to avoid noise.
        """
        try:
            response = self.fyers.quotes(data={"symbols": self.instrument.symbol})
            
            if response['s'] == 'ok' and 'd' in response:
                for item in response['d']:
                    if item.get('n') == self.instrument.symbol and item.get('s') == 'ok':
                        ltp = item['v'].get('lp', 0)
                        if ltp > 0:
                            return ltp
            
            return 0
        except Exception as e:
            self.logger.debug(f"Price fetch failed: {e}")
            return 0
    
    def update_instrument(self, instrument):
        """
        Update trading instrument (for instrument switching).
        
        Called when user changes to a different instrument.
        Logs the switch for audit trail.
        
        Args:
            instrument: New InstrumentConfig to trade
        """
        self.instrument = instrument
        self.logger.info(f"Instrument updated to: {instrument.symbol} ({instrument.exchange}) [{instrument.product}]")
    
    @staticmethod
    def _get_status_text(status: int) -> str:
        """
        Convert Fyers order status code to human-readable text.
        
        Maps Fyers API status integers to descriptive strings.
        
        Args:
            status: Fyers order status code
            
        Returns:
            str: Status description (e.g., 'Traded', 'Pending')
        """
        status_map = {
            1: "Cancelled",
            2: "Traded",
            4: "Transit",
            5: "Rejected",
            6: "Pending",
            7: "Expired"
        }
        return status_map.get(status, "Unknown")