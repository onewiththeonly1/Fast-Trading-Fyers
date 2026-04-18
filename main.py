#!/usr/bin/env python3
"""
Fast Trading Application for Fyers - Main Entry Point

Ultra-low latency trading platform with single-keystroke commands and
real-time web dashboard. Perfect for options and equity intraday trading.

Features:
- Single keystroke trading (no Enter required)
- Real-time position tracking with MTM P&L
- Web dashboard on localhost:8080
- Live activity logging
- Support for up to 35 instruments

Usage:
    python main.py

Prerequisites:
- config.json with Fyers API credentials
- Valid access_token (generate with: python generate_token.py)
- Internet connection for API access

Architecture:
- main.py: Application bootstrap and command loop
- internal/config.py: Configuration management
- internal/trader.py: Order execution engine
- internal/position.py: Position tracking and P&L
- internal/logger.py: Application logging
- internal/server.py: Web dashboard server
- internal/terminal.py: Terminal raw mode control
- web/index.html: Web UI dashboard
"""

import sys
import os
import time
import signal
import threading
from datetime import datetime

from internal.config import Config
from internal.logger import Logger
from internal.position import PositionManager
from internal.server import WebServer
from internal.terminal import Terminal
from internal.trader import Trader

from fyers_apiv3 import fyersModel

# Global state variables
cfg = None
fyers = None
pos_mgr = None
trader = None
server = None
logger = None
instrument = None
terminal = None

# Command state machine for handling multi-character commands like "--"
cmd_state = ""
cmd_lock = threading.Lock()


def main():
    """
    Main application entry point.
    
    Initializes all components:
    1. Logger - for application logging
    2. Configuration - loads config.json and validates
    3. Fyers API - authenticates and verifies credentials
    4. Managers - position tracking, web server, trader
    5. Threads - starts background update loop and web server
    6. Command loop - begins interactive trading command processing
    
    Exits with status code 1 on any initialization error.
    """
    global cfg, fyers, pos_mgr, trader, server, logger, instrument, terminal

    # Initialize logger first
    logger = Logger("trading.log")
    logger.info("=== Fast Trading Application Starting ===")

    # Load configuration
    try:
        cfg = Config.load("config.json")
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        print(f"❌ Failed to load config: {e}")
        sys.exit(1)

    # Initialize Fyers API client
    fyers = fyersModel.FyersModel(
        client_id=cfg.app_id,
        token=cfg.access_token,
        is_async=False,
        log_path=""
    )

    # Verify API credentials by fetching profile
    try:
        profile = fyers.get_profile()
        if profile['s'] == 'ok':
            user_name = profile['data']['name']
            fy_id = profile['data']['fy_id']
            logger.info(f"Logged in as: {user_name} ({fy_id})")
            print(f"\n✅ Authenticated as: {user_name} ({fy_id})")
        else:
            raise Exception(f"Login failed: {profile.get('message', 'Unknown error')}")
    except Exception as e:
        logger.error(f"Failed to verify credentials: {e}")
        print(f"\n❌ Authentication failed: {e}")
        print("\nPlease generate a new access token using:")
        print("   python generate_token.py")
        sys.exit(1)

    # Initialize position manager and other components
    pos_mgr = PositionManager()

    # Select trading instrument
    instrument = select_instrument()

    # Initialize trader and web server
    trader = Trader(fyers, pos_mgr, instrument, logger)
    server = WebServer(pos_mgr, instrument, logger)

    # Start web server in background thread
    server_thread = threading.Thread(target=server.start, args=("8080",), daemon=True)
    server_thread.start()

    # Start position update loop (updates market prices every 5 seconds)
    update_thread = threading.Thread(target=update_position_loop, daemon=True)
    update_thread.start()

    # Setup graceful shutdown handlers
    setup_graceful_shutdown()

    # Give web server time to start
    time.sleep(0.5)

    logger.info("Application ready. Waiting for trading commands...")
    print("\n⚡ Web GUI available at: http://localhost:8080")
    print("   Terminal commands: 1-9 (buy), -1 to -9 (sell), -- (close all), C (change instrument), Q (quit)")
    print("\n> ", end="", flush=True)

    # Start command loop
    command_loop()


def select_instrument():
    """
    Interactive instrument selection with single-keystroke input.
    
    Displays numbered list of available instruments from config.json.
    User selects via:
    - Keys 1-9: Select instruments 1-9
    - Keys A-Z: Select instruments 10-35 (A=10, B=11, etc.)
    - Key Q: Quit application
    
    Returns:
        InstrumentConfig: Selected instrument configuration
        
    Exits with status 0 if user presses Q.
    """
    global cfg, logger, terminal

    print("\n📊 Available Instruments:")
    print("=" * 70)
    for i, inst in enumerate(cfg.instruments):
        # Map index to key (1-9, then A-Z)
        if i < 9:
            key = str(i + 1)
        else:
            key = chr(ord('A') + (i - 9))

        product = inst.product if inst.product else "INTRADAY"
        print(f"  [{key:2}] {inst.symbol:20} | {inst.exchange:3} | {product:10} | Lot: {inst.lot_size}")

    print("=" * 70)
    print("\nSelect instrument (1-9, A-Z) or Q to quit: ", end="", flush=True)

    # Initialize terminal for raw input
    terminal = Terminal()
    terminal.set_raw_mode()

    try:
        while True:
            char = terminal.read_char()

            # Handle Quit (Ctrl+C or Q)
            if char.upper() == 'Q':
                terminal.restore()
                print("\nExiting application.")
                logger.info("User quit from instrument selection")
                sys.exit(0)

            # Handle 1-9
            if char.isdigit() and '1' <= char <= '9':
                idx = int(char) - 1
                if idx < len(cfg.instruments):
                    selected = cfg.instruments[idx]
                    terminal.restore()
                    print(f"\n✅ Selected: {selected.symbol} ({selected.exchange}) [{selected.product}]")
                    logger.info(f"Selected instrument: {selected.symbol} ({selected.exchange}) [{selected.product}]")
                    return selected

            # Handle A-Z
            if char.upper().isalpha():
                idx = 9 + (ord(char.upper()) - ord('A'))
                if idx < len(cfg.instruments):
                    selected = cfg.instruments[idx]
                    terminal.restore()
                    print(f"\n✅ Selected: {selected.symbol} ({selected.exchange}) [{selected.product}]")
                    logger.info(f"Selected instrument: {selected.symbol} ({selected.exchange}) [{selected.product}]")
                    return selected

    except KeyboardInterrupt:
        terminal.restore()
        print("\nExiting application.")
        logger.info("User interrupted instrument selection")
        sys.exit(0)


def command_loop():
    """
    Main interactive command loop with single-character input.
    
    Processes trading commands entered without Enter key. Implements
    state machine for multi-character commands (e.g., "-9" for sell 9 lots).
    
    Commands:
    - 1-9: Buy 1-9 lots
    - -1 to -9: Sell 1-9 lots
    - --: Close all open positions
    - C: Change trading instrument
    - Q: Quit application
    - Ctrl+C: Quit application
    
    All commands execute in background threads to keep UI responsive.
    """
    global cmd_state, terminal, logger

    # Set terminal to raw mode for single-character input
    terminal.set_raw_mode()

    try:
        while True:
            char = terminal.read_char()

            # Handle Ctrl+C (ASCII 3)
            if ord(char) == 3:
                logger.info("Received Ctrl+C, shutting down...")
                cleanup()
                sys.exit(0)

            # Handle Quit command (Q)
            if char.upper() == 'Q':
                logger.info("Quit command received")
                cleanup()
                sys.exit(0)

            # Handle Change Instrument command (C)
            if char.upper() == 'C':
                handle_change_instrument()
                continue

            # Handle numeric input and minus (state machine)
            if char.isdigit() or char == '-':
                handle_numeric_input(char)

    except KeyboardInterrupt:
        cleanup()
        sys.exit(0)
    print("\nReady. Enter commands:")
    print("> ", end="", flush=True)

    # Start command loop
    command_loop()


def select_instrument():
    """Select trading instrument with single keystroke"""
    global cfg, logger, terminal

    print("\n=== Available Instruments ===")
    for i, inst in enumerate(cfg.instruments):
        if i < 9:
            key = str(i + 1)
        else:
            key = chr(ord('A') + (i - 9))

        product = inst.product if inst.product else "INTRADAY"
        print(f"{key}. {inst.symbol} ({inst.exchange}) [{product}] - Lot Size: {inst.lot_size}")

    print("\nSelect instrument (1-9, A-Z) or Q to quit: ", end="", flush=True)

    # Initialize terminal for raw input
    terminal = Terminal()
    terminal.set_raw_mode()

    try:
        while True:
            char = terminal.read_char()

            # Handle Quit
            if char.upper() == 'Q':
                terminal.restore()
                print("\nExiting application.")
                sys.exit(0)

            # Handle 1-9
            if char.isdigit() and '1' <= char <= '9':
                idx = int(char) - 1
                if idx < len(cfg.instruments):
                    selected = cfg.instruments[idx]
                    terminal.restore()
                    print(f"\n\nSelected: {selected.symbol} ({selected.exchange}) [{selected.product}]")
                    logger.info(f"Selected instrument: {selected.symbol} ({selected.exchange}) [{selected.product}]")
                    return selected

            # Handle A-Z
            if char.upper().isalpha():
                idx = 9 + (ord(char.upper()) - ord('A'))
                if idx < len(cfg.instruments):
                    selected = cfg.instruments[idx]
                    terminal.restore()
                    print(f"\n\nSelected: {selected.symbol} ({selected.exchange}) [{selected.product}]")
                    logger.info(f"Selected instrument: {selected.symbol} ({selected.exchange}) [{selected.product}]")
                    return selected

    except KeyboardInterrupt:
        terminal.restore()
        print("\nExiting application.")
        sys.exit(0)


def command_loop():
    """Main command processing loop with single-keystroke input"""
    global cmd_state, terminal, logger

    # Set terminal to raw mode for single-character input
    terminal.set_raw_mode()

    try:
        while True:
            char = terminal.read_char()

            # Handle Ctrl+C
            if ord(char) == 3:
                logger.info("Received Ctrl+C, exiting...")
                cleanup()
                sys.exit(0)

            # Handle Quit
            if char.upper() == 'Q':
                logger.info("Quit command received")
                cleanup()
                sys.exit(0)

            # Handle Change Instrument
            if char.upper() == 'C':
                handle_change_instrument()
                continue

            # Handle numeric input and minus
            if char.isdigit() or char == '-':
                handle_numeric_input(char)

    except KeyboardInterrupt:
        cleanup()
        sys.exit(0)


def handle_numeric_input(char):
    """
    Handle numeric command input with state machine.
    
    Implements state machine for multi-character commands:
    
    State transitions:
    - "" (initial): Waiting for first character
        - If '-': Enter "-" state
        - If '1'-'9': Place buy order for that many lots
    - "-" (minus entered): Waiting for second character after minus
        - If '-': Execute close all positions command
        - If '1'-'9': Place sell order for that many lots
        - Otherwise: Return to initial state
    
    Args:
        char: Single character to process
    """
    global cmd_state, cmd_lock

    with cmd_lock:
        if cmd_state == "":
            # Initial state - first character
            if char == '-':
                print("-", end="", flush=True)
                cmd_state = "-"
            elif '1' <= char <= '9':
                print(char, end="", flush=True)
                num = int(char)
                cmd_state = ""
                # Execute buy order in background thread
                threading.Thread(target=place_buy_order, args=(num,), daemon=True).start()
            elif char == '0':
                # Ignore '0' (not valid)
                print("0", end="", flush=True)
                cmd_state = ""

        elif cmd_state == "-":
            # Waiting for second character after minus
            if char == '-':
                # Double minus = close all
                print("-", end="", flush=True)
                cmd_state = ""
                threading.Thread(target=close_all_positions, daemon=True).start()
            elif '1' <= char <= '9':
                # Single minus + digit = sell
                print(char, end="", flush=True)
                num = int(char)
                cmd_state = ""
                # Execute sell order in background thread
                threading.Thread(target=place_sell_order, args=(num,), daemon=True).start()
            elif char == '0':
                # Ignore invalid state
                print("0", end="", flush=True)
                cmd_state = ""
            else:
                # Invalid second character, reset state
                cmd_state = ""


def handle_change_instrument():
    """
    Handle instrument change command (C key).
    
    Safety checks:
    - Prevents instrument change if open positions exist
    - Clears order history and position when switching
    - Re-enters raw mode after interactive selection
    
    Warns user if they try to switch with open positions.
    """
    global instrument, trader, server, pos_mgr, terminal, logger

    # Safety check - prevent switching with open position
    if pos_mgr.has_open_position():
        logger.warn("Attempted instrument change with open positions - rejected")
        print("\n⚠️  Cannot change instrument with open positions. Close or sell all lots first.")
        print("> ", end="", flush=True)
        server.broadcast_update()
        return

    # Clear current position and history
    pos_mgr.reset()
    logger.info("Instrument change initiated")
    terminal.restore()

    print("\n")
    # Let user select new instrument
    instrument = select_instrument()
    
    # Update all components with new instrument
    trader.update_instrument(instrument)
    server.update_instrument(instrument)
    server.broadcast_update()

    # Return to raw mode for command input
    terminal.set_raw_mode()

    print("\nReady. Enter commands:")
    print("> ", end="", flush=True)


def place_buy_order(lots):
    """
    Execute a BUY order in background thread.
    
    Args:
        lots: Number of lots to buy
        
    Note:
        Catches exceptions to prevent thread from crashing.
        Updates web server on completion.
    """
    global trader, server, logger

    try:
        trader.place_order("BUY", lots)
        print(" ", end="", flush=True)
    except Exception as e:
        logger.error(f"Buy order failed: {e}")

    server.broadcast_update()


def place_sell_order(lots):
    """
    Execute a SELL order in background thread.
    
    Args:
        lots: Number of lots to sell
        
    Note:
        Catches exceptions to prevent thread from crashing.
        Updates web server on completion.
    """
    global trader, server, logger

    try:
        trader.place_order("SELL", lots)
        print(" ", end="", flush=True)
    except Exception as e:
        logger.error(f"Sell order failed: {e}")

    server.broadcast_update()


def close_all_positions():
    """
    Close all open positions with single sell order.
    
    Sells all open lots in one order. Safe if no open position
    (just logs warning).
    
    Note:
        Executes in background thread.
    """
    global pos_mgr, trader, server, logger

    lots = pos_mgr.get_open_lots()
    if lots <= 0:
        logger.warn("Close all command with no open positions")
        server.broadcast_update()
        return

    logger.info(f"CLOSE ALL command: selling {lots} open lots")
    try:
        trader.place_order("SELL", lots)
        print(" ", end="", flush=True)
    except Exception as e:
        logger.error(f"Close all failed: {e}")

    server.broadcast_update()


def update_position_loop():
    """
    Background thread loop for updating position prices.
    
    Runs continuously every 5 seconds. Fetches current market price
    for the instrument and updates position MTM metrics if position
    is open. Silently ignores errors.
    
    Updates web server after each price fetch.
    """
    global pos_mgr, trader, server, logger

    while True:
        time.sleep(5)
        try:
            # Only fetch price if there's an open position
            pos_data = pos_mgr.get_position()
            if pos_data['qty_units'] > 0:
                # Fetch latest market price
                price = trader.fetch_current_price()
                if price > 0:
                    pos_mgr.update_cmp(price)
                    server.broadcast_update()
        except Exception as e:
            # Silently ignore errors in background thread
            logger.debug(f"Price fetch cycle skipped: {e}")


def setup_graceful_shutdown():
    """
    Setup signal handlers for graceful shutdown.
    
    Handles SIGINT (Ctrl+C) and SIGTERM signals to properly
    clean up resources (restore terminal, close logger, etc.)
    before exiting.
    """
    def signal_handler(sig, frame):
        logger.info(f"Received shutdown signal ({sig})")
        cleanup()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


def cleanup():
    """
    Cleanup resources before exit.
    
    Responsible for:
    - Restoring terminal to normal mode
    - Closing logger file handle
    - Printing goodbye message
    
    Safe to call multiple times.
    """
    global terminal, logger

    logger.info("Cleaning up resources...")

    # Restore terminal to normal mode
    if terminal:
        terminal.restore()

    # Close logger file handle
    if logger:
        logger.close()

    print("\n👋 Goodbye!")


if __name__ == "__main__":
    main()