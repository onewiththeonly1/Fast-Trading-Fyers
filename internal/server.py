"""
Web server for dashboard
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
    """Flask-based web server for trading dashboard"""
    
    def __init__(self, pos_mgr, instrument, logger):
        self.pos_mgr = pos_mgr
        self.instrument = instrument
        self.logger = logger
        
        # Disable Flask's default logging to console
        log = logging.getLogger('werkzeug')
        log.setLevel(logging.ERROR)
        
        # Get the project root directory (parent of internal/)
        self.project_root = Path(__file__).parent.parent
        
        self.app = Flask(__name__, 
                        static_folder=str(self.project_root / 'web'),
                        static_url_path='')
        CORS(self.app)
        self.ws_clients = []
        
        # Setup routes
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def home():
            # Use absolute path from project root
            html_path = self.project_root / 'web' / 'index.html'
            if not html_path.exists():
                return f"Error: index.html not found at {html_path}", 404
            return send_file(str(html_path))
        
        @self.app.route('/api/state')
        def get_state():
            return jsonify(self._get_state_data())
    
    def _get_state_data(self):
        """Get current state data"""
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
        """Start web server"""
        self.logger.info(f"Web server starting on port {port}")
        # Only bind to localhost for security
        self.app.run(host='127.0.0.1', port=int(port), debug=False, 
                    threaded=True, use_reloader=False)
    
    def broadcast_update(self):
        """Broadcast update to connected clients (no-op for REST API)"""
        pass
    
    def update_instrument(self, instrument):
        """Update instrument"""
        self.instrument = instrument