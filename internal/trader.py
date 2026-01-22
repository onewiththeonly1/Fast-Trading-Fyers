"""
Order execution and trading logic
"""
import time
from datetime import datetime
from fyers_apiv3 import fyersModel


class Trader:
    """Handles order placement and execution"""
    
    def __init__(self, fyers_client, pos_mgr, instrument, logger):
        self.fyers = fyers_client
        self.pos_mgr = pos_mgr
        self.instrument = instrument
        self.logger = logger
        self.last_order_time = time.time()
    
    def place_order(self, side: str, lots: int):
        """Place market order"""
        # Rate limiting
        elapsed = time.time() - self.last_order_time
        if elapsed < 0.1:  # 100ms between orders
            time.sleep(0.1 - elapsed)
        self.last_order_time = time.time()
        
        quantity = lots * self.instrument.lot_size
        
        self.logger.info(f"Placing {side} order for {lots} lots ({quantity} units) of {self.instrument.symbol}")
        
        # Prepare order data
        order_data = {
            "symbol": self.instrument.symbol,
            "qty": quantity,
            "type": 2,  # Market order
            "side": 1 if side == "BUY" else -1,
            "productType": self.instrument.product,
            "limitPrice": 0,
            "stopPrice": 0,
            "validity": "DAY",
            "disclosedQty": 0,
            "offlineOrder": False,
            "stopLoss": 0,
            "takeProfit": 0
        }
        
        # Place order
        try:
            response = self.fyers.place_order(data=order_data)
            
            if response['s'] == 'ok':
                order_id = response.get('id', '')
                self.logger.info(f"Order placed successfully! Order ID: {order_id}")
                
                # Wait and fetch order details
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
        """Fetch and update order execution details"""
        try:
            # Get order book
            orders_response = self.fyers.orderbook()
            
            if orders_response['s'] == 'ok':
                orderbook = orders_response.get('orderBook', [])
                
                # Find our order
                for order in orderbook:
                    if order.get('id') == order_id:
                        filled_qty = order.get('filledQty', 0)
                        avg_price = order.get('tradedPrice', 0)
                        status = order.get('status', 0)
                        
                        if filled_qty > 0 and avg_price > 0:
                            filled_lots = filled_qty // self.instrument.lot_size
                            
                            # Add to order history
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
                            
                            # Update position
                            self.pos_mgr.update_position(side, filled_lots, avg_price, self.instrument.lot_size)
                            
                            self.logger.info(f"Order executed: {filled_lots} lots @ ₹{avg_price:.2f}")
                            return
        
        except Exception as e:
            self.logger.warn(f"Could not fetch order details: {e}")
    
    def fetch_current_price(self) -> float:
        """Fetch current market price"""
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
        """Update trading instrument"""
        self.instrument = instrument
        self.logger.info(f"Instrument updated to: {instrument.symbol} ({instrument.exchange}) [{instrument.product}]")
    
    @staticmethod
    def _get_status_text(status: int) -> str:
        """Convert status code to text"""
        status_map = {
            1: "Cancelled",
            2: "Traded",
            4: "Transit",
            5: "Rejected",
            6: "Pending",
            7: "Expired"
        }
        return status_map.get(status, "Unknown")