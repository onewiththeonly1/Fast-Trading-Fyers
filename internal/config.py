"""
Configuration management for Fyers trading application

This module handles loading and validating configuration from config.json,
including API credentials and trading instrument definitions.

Classes:
    InstrumentConfig: Represents a single trading instrument configuration
    Config: Main configuration container with validation
"""

import json
from typing import List


class InstrumentConfig:
    """
    Configuration for a single trading instrument.
    
    Represents the configuration parameters for each instrument that can be
    traded through the application, including symbol, exchange, lot size,
    and product type (INTRADAY, MARGIN, CNC).
    
    Attributes:
        symbol (str): Trading symbol (e.g., 'NSE:NIFTY26JAN25000CE')
        exchange (str): Exchange code (e.g., 'NSE', 'BSE')
        lot_size (int): Minimum lot size for this instrument
        product (str): Product type: 'INTRADAY', 'MARGIN', or 'CNC'
    """

    def __init__(self, symbol: str, exchange: str, lot_size: int, product: str = "INTRADAY"):
        """
        Initialize instrument configuration.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange code
            lot_size: Lot size for this instrument
            product: Product type (defaults to 'INTRADAY')
        """
        self.symbol = symbol
        self.exchange = exchange
        self.lot_size = lot_size
        self.product = product or "INTRADAY"


    @classmethod
    def from_dict(cls, data: dict):
        """
        Create InstrumentConfig from dictionary.
        
        Useful for deserializing from JSON configuration files.
        
        Args:
            data: Dictionary containing 'symbol', 'exchange', 'lot_size', and optionally 'product'
            
        Returns:
            InstrumentConfig: New instrument configuration instance
        """
        return cls(
            symbol=data['symbol'],
            exchange=data['exchange'],
            lot_size=data['lot_size'],
            product=data.get('product', 'INTRADAY')
        )


class Config:
    """
    Main application configuration container.
    
    Loads and validates configuration from config.json, including Fyers API
    credentials and trading instrument definitions. Provides validation to
    ensure all required fields are present and valid.
    
    Attributes:
        app_id (str): Fyers API application ID
        app_secret (str): Fyers API application secret
        redirect_uri (str): OAuth redirect URI
        access_token (str): Fyers API access token (generated daily)
        instruments (List[InstrumentConfig]): List of tradeable instruments
        
    Raises:
        Exception: If configuration is missing required fields or invalid
    """

    def __init__(self, app_id: str, app_secret: str, redirect_uri: str,
                 access_token: str, instruments: List[InstrumentConfig]):
        """
        Initialize configuration.
        
        Args:
            app_id: Fyers API application ID
            app_secret: Fyers API application secret
            redirect_uri: OAuth redirect URI
            access_token: Fyers API access token
            instruments: List of InstrumentConfig objects
        """
        self.app_id = app_id
        self.app_secret = app_secret
        self.redirect_uri = redirect_uri
        self.access_token = access_token
        self.instruments = instruments

    @classmethod
    def load(cls, filename: str):
        """
        Load configuration from JSON file.
        
        Loads the configuration from a JSON file and performs comprehensive
        validation including:
        - File existence and valid JSON format
        - Required fields: app_id, access_token, instruments
        - Instrument validity: symbol, exchange, lot_size > 0
        
        Args:
            filename: Path to config.json file
            
        Returns:
            Config: Loaded and validated configuration object
            
        Raises:
            Exception: If file not found, JSON invalid, or validation fails
        """
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
        except FileNotFoundError:
            raise Exception(f"Configuration file {filename} not found. "
                          "Please create config.json with Fyers API credentials.")
        except json.JSONDecodeError as e:
            raise Exception(f"Error decoding {filename}: {e}. "
                          "Ensure JSON is properly formatted.")

        # Validate required fields
        if not data.get('app_id'):
            raise Exception("app_id is required in config.json. Get it from https://myapi.fyers.in/dashboard/")
        if not data.get('access_token'):
            raise Exception("access_token is required in config.json. "
                          "Generate it by running: python generate_token.py")
        if not data.get('instruments') or len(data['instruments']) == 0:
            raise Exception("At least one instrument is required in config.json")

        # Parse and validate instruments
        instruments = []
        for i, inst_data in enumerate(data['instruments']):
            if not inst_data.get('symbol'):
                raise Exception(f"Instrument {i+1}: 'symbol' is required")
            if not inst_data.get('exchange'):
                raise Exception(f"Instrument {i+1}: 'exchange' is required")
            if not inst_data.get('lot_size') or inst_data['lot_size'] <= 0:
                raise Exception(f"Instrument {i+1}: 'lot_size' must be a positive number")

            instruments.append(InstrumentConfig.from_dict(inst_data))

        return cls(
            app_id=data['app_id'],
            app_secret=data.get('app_secret', ''),
            redirect_uri=data.get('redirect_uri', ''),
            access_token=data['access_token'],
            instruments=instruments
        )