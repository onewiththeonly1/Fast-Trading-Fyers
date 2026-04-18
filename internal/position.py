"""
Position and order management for trading application

Manages current trading positions, mark-to-market calculations, and order history.
All position updates are thread-safe and track P&L metrics for monitoring.

Classes:
    Order: Represents a single executed order
    Position: Snapshot of current position state
    PositionManager: Manages positions, orders, and P&L calculations
"""

import threading
from datetime import datetime
from typing import List, Dict


class Order:
    """
    Represents a single executed order.
    
    Records details of an order execution including timestamp, type
    (BUY/SELL), quantity, execution price, order ID, and status.
    
    Attributes:
        timestamp (datetime): When order was executed
        order_type (str): 'BUY' or 'SELL'
        quantity (int): Number of lots ordered
        price (float): Execution price
        order_id (str): Exchange order ID
        status (str): Order status from exchange
    """

    def __init__(self, timestamp: datetime, order_type: str, quantity: int,
                 price: float, order_id: str, status: str = ""):
        """
        Initialize order.
        
        Args:
            timestamp: Order execution time
            order_type: 'BUY' or 'SELL'
            quantity: Number of lots
            price: Execution price per unit
            order_id: Exchange order ID
            status: Order status (e.g., 'Traded', 'Pending')
        """
        self.timestamp = timestamp
        self.order_type = order_type  # BUY or SELL
        self.quantity = quantity
        self.price = price
        self.order_id = order_id
        self.status = status

    def to_dict(self) -> Dict:
        """
        Convert order to dictionary for JSON serialization.
        
        Returns:
            dict: Order data with ISO formatted timestamp
        """
        return {
            'timestamp': self.timestamp.isoformat(),
            'type': self.order_type,
            'quantity': self.quantity,
            'price': self.price,
            'order_id': self.order_id,
            'status': self.status
        }


class Position:
    """
    Snapshot of current position state.
    
    Tracks all relevant metrics for the current position including
    quantity, average price, current market price (CMP), mark-to-market
    P&L, and percentage change.
    
    Attributes:
        qty_lots (int): Number of lots held
        qty_units (int): Total units (lots * lot_size)
        total_value (float): Cost value of position
        avg_price (float): Average entry price
        cmp (float): Current market price
        mtm (float): Mark-to-market P&L in rupees
        mtm_change_percent (float): MTM as percentage
    """

    def __init__(self):
        """Initialize empty position."""
        self.qty_lots = 0
        self.qty_units = 0
        self.total_value = 0.0
        self.avg_price = 0.0
        self.cmp = 0.0  # Current market price
        self.mtm = 0.0  # Mark to market P&L
        self.mtm_change_percent = 0.0

    def to_dict(self) -> Dict:
        """
        Convert position to dictionary for JSON serialization.
        
        All values are rounded to 2 decimal places for JSON compatibility.
        
        Returns:
            dict: Position data with rounded values
        """
        return {
            'qty_lots': self.qty_lots,
            'qty_units': self.qty_units,
            'total_value': round(self.total_value, 2),
            'avg_price': round(self.avg_price, 2),
            'cmp': round(self.cmp, 2),
            'mtm': round(self.mtm, 2),
            'mtm_change_percent': round(self.mtm_change_percent, 2)
        }


class PositionManager:
    """
    Manages positions, orders, and P&L calculations.
    
    Thread-safe position manager that tracks:
    - Current open positions (quantity, average price, valuation)
    - Order history for audit and analysis
    - Mark-to-market P&L calculations
    - Position lifecycle (open -> update -> close)
    
    The manager calculates average price using cumulative buy cost to ensure
    accurate P&L metrics even with fractional orders.
    """

    def __init__(self):
        """Initialize position manager with empty state."""
        self.lock = threading.Lock()
        self.position = Position()
        self.order_history: List[Order] = []
        self.total_buy_cost = 0.0
        self.total_buy_units = 0

    def add_order(self, order: Order):
        """
        Add order to history for audit trail.
        
        Args:
            order: Order object to add to history
        """
        with self.lock:
            self.order_history.append(order)

    def update_position(self, txn_type: str, lots: int, price: float, lot_size: int):
        """
        Update position after trade execution.
        
        Handles both BUY (add to position) and SELL (reduce position) updates.
        Recalculates average price based on cumulative cost. Automatically
        resets position when fully closed (qty becomes 0).
        
        Thread-safe via lock.
        
        Args:
            txn_type: 'BUY' or 'SELL'
            lots: Number of lots traded
            price: Execution price per unit
            lot_size: Lot size of instrument (lot_size * lots = units)
        """
        with self.lock:
            units = lots * lot_size
            value = units * price

            if txn_type == "BUY":
                # Track cumulative buy cost and units
                self.total_buy_cost += value
                self.total_buy_units += units

                # Update position quantities
                self.position.qty_units += units
                self.position.qty_lots += lots

                # Recalculate average price
                if self.total_buy_units > 0:
                    self.position.avg_price = self.total_buy_cost / self.total_buy_units

                # Update total value
                self.position.total_value = self.position.qty_units * self.position.avg_price

            else:  # SELL
                self.position.qty_units -= units
                self.position.qty_lots -= lots

                # Reduce tracked buy cost proportionally
                if self.total_buy_units > 0:
                    cost_reduction = (units / self.total_buy_units) * self.total_buy_cost
                    self.total_buy_cost -= cost_reduction
                    self.total_buy_units -= units

                # Reset if position is fully closed
                if self.position.qty_units <= 0:
                    self.position.qty_units = 0
                    self.position.qty_lots = 0
                    self.position.total_value = 0
                    self.position.avg_price = 0
                    self.position.mtm = 0
                    self.position.mtm_change_percent = 0
                    self.total_buy_cost = 0
                    self.total_buy_units = 0
                else:
                    # Recalculate for remaining position
                    self.position.total_value = self.position.qty_units * self.position.avg_price

            # Recalculate MTM with current CMP if available
            if self.position.cmp > 0 and self.position.qty_units > 0:
                self._calculate_mtm()

    def update_cmp(self, price: float):
        """
        Update current market price and recalculate MTM.
        
        Thread-safe update of current market price. Automatically
        recalculates MTM if position is open.
        
        Args:
            price: Current market price per unit
        """
        with self.lock:
            self.position.cmp = price
            if self.position.qty_units > 0:
                self._calculate_mtm()

    def _calculate_mtm(self):
        """
        Calculate mark-to-market P&L (must be called with lock held).
        
        Calculates: MTM = (CMP * Units) - (Avg Price * Units)
        Also calculates: MTM % = (MTM / Total Value) * 100
        
        NOTE: This method must only be called while holding self.lock
        """
        if self.position.qty_units <= 0:
            self.position.mtm = 0
            self.position.mtm_change_percent = 0
            return

        current_value = self.position.qty_units * self.position.cmp
        self.position.mtm = current_value - self.position.total_value

        if self.position.total_value > 0:
            self.position.mtm_change_percent = (self.position.mtm / self.position.total_value) * 100
        else:
            self.position.mtm_change_percent = 0

    def get_position(self) -> Dict:
        """
        Get current position snapshot.
        
        Thread-safe. Returns dictionary representation of current position.
        
        Returns:
            dict: Position data with all metrics
        """
        with self.lock:
            return self.position.to_dict()

    def get_order_history(self) -> List[Dict]:
        """
        Get complete order history.
        
        Thread-safe. Returns list of all executed orders in chronological order.
        
        Returns:
            List[dict]: Order history as dictionaries
        """
        with self.lock:
            return [order.to_dict() for order in self.order_history]

    def get_open_lots(self) -> int:
        """
        Get current open position in lots.
        
        Thread-safe method to check open position quantity.
        
        Returns:
            int: Number of open lots (0 if no position)
        """
        with self.lock:
            return self.position.qty_lots

    def has_open_position(self) -> bool:
        """
        Check if there's an open position.
        
        Useful before allowing instrument changes or other operations
        that require a closed position.
        
        Returns:
            bool: True if any position is open
        """
        with self.lock:
            return self.position.qty_units != 0

    def reset(self):
        """
        Reset all positions and order history.
        
        WARNING: This clears all position data and order history.
        Typically used when switching instruments with closed positions.
        
        Thread-safe via lock.
        """
        with self.lock:
            self.position = Position()
            self.order_history = []
            self.total_buy_cost = 0
            self.total_buy_units = 0