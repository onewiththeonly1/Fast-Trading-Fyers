"""
Web server for trading dashboard and real-time data

Provides REST API endpoints for the web UI to display real-time positions,
orders, and activity logs. Built on Flask with CORS support.

Classes:
    WebServer: Flask-based web server for trading dashboard
"""
import json
import os
import threading
import time
from pathlib import Path
from flask import Flask, send_file, jsonify
from flask_cors import CORS
import logging


class WebServer:
    """
    Flask-based web server for trading dashboard.
    
    Provides REST API endpoints for the web dashboard to display:
    - Real-time position metrics (quantity, price, P&L)
    - Order history with execution details
    - Live activity logs from the trading engine
    
    Binds to localhost only for security (no external access).
    Runs in a background thread.
    
    Attributes:
        pos_mgr: PositionManager for position/order data
        instrument: Current trading instrument
        logger: Logger for error/info messages
        app: Flask application instance
        project_root: Root directory path for serving static files
    """
    
    def __init__(self, pos_mgr, instrument, logger):
        """
        Initialize web server.
        
        Creates Flask app, configures static file serving, and sets up routes.
        Disables Flask's default werkzeug logging to keep console clean.
        
        Args:
            pos_mgr: PositionManager instance
            instrument: Current trading instrument
            logger: Logger instance for error logging
        """
        self.pos_mgr = pos_mgr
        self.instrument = instrument
        self.logger = logger
        
        # Disable Flask's default console logging
        log = logging.getLogger('werkzeug')
        log.setLevel(logging.ERROR)
        
        # Get the project root directory (parent of internal/)
        self.project_root = Path(__file__).parent.parent
        
        # Create Flask app with static file serving
        self.app = Flask(__name__, 
                        static_folder=str(self.project_root / 'web'),
                        static_url_path='')
        # Enable CORS for localhost access
        CORS(self.app)
        self.ws_clients = []
        
        # Setup API routes
        self._setup_routes()
    
    def _setup_routes(self):
        """
        Setup Flask routes for web UI.
        
        Routes:
        - GET /: Serve index.html dashboard UI
        - GET /api/state: JSON API with current state
        """
        
        @self.app.route('/')
        def home():
            """Serve the dashboard HTML."""
            html_path = self.project_root / 'web' / 'index.html'
            if not html_path.exists():
                return f"Error: index.html not found at {html_path}", 404
            return send_file(str(html_path))
        
        @self.app.route('/api/state')
        def get_state():
            """Get current trading state as JSON."""
            return jsonify(self._get_state_data())
    
    def _get_state_data(self):
        """
        Get current trading state for JSON API response.
        
        Aggregates position, order history, and logs into single
        state object. Called by /api/state endpoint and also by
        broadcast_update for potential WebSocket clients.
        
        Returns:
            dict: Current state with instrument, position, orders, logs
        """
        return {
            'instrument': {
                'symbol': self.instrument.symbol,
                'exchange': self.instrument.exchange,
                'product': self.instrument.product
            },
            'position': self.pos_mgr.get_position(),
            'orderHistory': self.pos_mgr.get_order_history(),
            'logs': self.logger.get_entries(),
            'lastUpdate': time.time()
        }
    
    def start(self, port: str):
        """
        Start web server on specified port.
        
        Binds to localhost (127.0.0.1) only for security.
        Should be run in a background thread via threading.Thread.
        
        Args:
            port: Port number as string (e.g., '8080')
            
        Note:
            Uses debug=False and use_reloader=False for production
        """
        self.logger.info(f"Web server starting on port {port}")
        # Only bind to localhost for security
        self.app.run(host='127.0.0.1', port=int(port), debug=False, 
                    threaded=True, use_reloader=False)
    
    def broadcast_update(self):
        """
        Broadcast update to connected clients.
        
        Currently a no-op for REST API (clients poll).
        Kept for future WebSocket implementation.
        """
        pass
    
    def update_instrument(self, instrument):
        """
        Update current instrument (called on instrument switch).
        
        Args:
            instrument: New trading instrument
        """
        self.instrument = instrument