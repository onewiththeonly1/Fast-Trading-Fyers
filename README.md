# ⚡ Fast Trading Application - Fyers Edition

**Ultra-Low Latency | Single-Keystroke Trading | Real-Time Web Dashboard | Python 3.8+**

A high-performance stock options and equity trading platform built for Fyers broker. Execute trades with a single keystroke, monitor live P&L through a web dashboard, and track all activity through comprehensive logging.

---

## 🎯 Key Features

### ⚡ Single-Keystroke Trading
- **No Enter key required** — every command executes immediately
- Trade commands: `1-9` (buy), `-1` to `-9` (sell), `--` (close all)
- Instant instrument switching with `C` key
- Quit application with `Q` key

### 📊 Real-Time Web Dashboard
- Live position monitoring with MTM P&L calculations
- Order history with fill prices and timestamps
- Activity logs with level filtering (DEBUG/INFO/WARN/ERROR)
- Auto-refreshing every 500ms — no manual refresh needed

### 🔐 Secure & Reliable
- Binds to localhost only (no remote access risk)
- Thread-safe position tracking
- Graceful shutdown with resource cleanup
- Comprehensive error logging to file

### 🌍 Support for Multiple Instruments
- Configure up to **35 instruments** in config.json
- Switch instruments mid-session (with closed positions)
- Support for NIFTY, BANKNIFTY, equities, and more
- INTRADAY, MARGIN, and CNC products

---

## 📁 Project Structure

```
fast-trading-fyers/
├── main.py                 # Application entry point & command loop
├── generate_token.py       # Daily access token generator
├── setup_check.py          # Installation verification script
├── config.json             # Fyers API credentials & instruments
├── requirements.txt        # Python package dependencies
├── trading.log             # Activity log (auto-generated)
│
├── internal/               # Core trading engine modules
│   ├── __init__.py
│   ├── config.py           # Configuration management
│   ├── logger.py           # Thread-safe logging system
│   ├── position.py         # Position & order tracking
│   ├── trader.py           # Order execution engine
│   ├── terminal.py         # Terminal raw mode control
│   └── server.py           # Web dashboard server (Flask)
│
└── web/                    # Web dashboard UI
    └── index.html          # Real-time dashboard (JavaScript)
```

---

## 🚀 Quick Start Guide

### Prerequisites
- **Python 3.8+** (download from [python.org](https://www.python.org/downloads/))
- **Fyers Trading Account** ([https://trade.fyers.in](https://trade.fyers.in))
- **Fyers API App Credentials** ([https://myapi.fyers.in/dashboard/](https://myapi.fyers.in/dashboard/))

### 1️⃣ Clone/Download Project

```bash
# Option A: Download ZIP and extract
unzip fast-trading-fyers.zip
cd fast-trading-fyers

# Option B: Git clone (if available)
git clone <repository-url>
cd fast-trading-fyers
```

### 2️⃣ Create Python Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate          # On macOS/Linux
# or
venv\Scripts\activate              # On Windows
```

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

Or manually:
```bash
pip install fyers-apiv3==3.1.8 flask==3.0.0 flask-cors==4.0.0
```

### 4️⃣ Create config.json

Create `config.json` in project root with your Fyers credentials:

```json
{
  "app_id": "YOUR_APP_ID",
  "app_secret": "YOUR_APP_SECRET",
  "redirect_uri": "https://trade.fyers.in/api-login/redirect-uri/index.html",
  "access_token": "",
  "instruments": [
    {
      "symbol": "NSE:NIFTY26JAN25000CE",
      "exchange": "NSE",
      "lot_size": 65,
      "product": "MARGIN"
    },
    {
      "symbol": "NSE:BANKNIFTY26JAN59000CE",
      "exchange": "NSE",
      "lot_size": 30,
      "product": "INTRADAY"
    },
    {
      "symbol": "NSE:SBIN-EQ",
      "exchange": "NSE",
      "lot_size": 1,
      "product": "CNC"
    }
  ]
}
```

**Get Credentials from:** [Fyers Dashboard](https://myapi.fyers.in/dashboard/)

### 5️⃣ Generate Access Token

```bash
python generate_token.py
```

Follow the OAuth flow:
1. Browser opens Fyers login page
2. Log in with your credentials
3. Copy the auth_code from redirect URL
4. Paste into terminal
5. Token automatically saves to config.json

**⚠️  NOTE:** Access tokens expire at 6:00 AM IST. Generate a new one daily.

### 6️⃣ Verify Installation

```bash
python setup_check.py
```

Should show all ✅ checks passed.

### 7️⃣ Start Trading!

```bash
python main.py
```

Output:
```
✅ Authenticated as: [Your Name] ([Your ID])
📊 Available Instruments:
[1] NSE:NIFTY26JAN25000CE | NSE | MARGIN | Lot: 65
[2] NSE:BANKNIFTY26JAN59000CE | NSE | INTRADAY | Lot: 30
[3] NSE:SBIN-EQ | NSE | CNC | Lot: 1

Select instrument (1-9, A-Z) or Q to quit: 
```

Select an instrument and start trading!

---

## 🎮 Trading Commands

All commands execute **immediately without pressing Enter**. Commands are processed by a **finite state machine** for maximum responsiveness.

### Quick Reference

| Key/Command | Action | Example | Notes |
|-------------|--------|---------|-------|
| `1` to `9` | Buy 1-9 lots | Press `3` to buy 3 lots | State: `""` → BUY → State: `""` |
| `-1` to `-9` | Sell 1-9 lots | Press `-5` to sell 5 lots | State: `""` → `-` → State: `"-"` → `5` → SELL → State: `""` |
| `--` | Close ALL open positions | Press `-` twice | State: `""` → `-` → State: `"-"` → `-` → CLOSE ALL |
| `C` | Change instrument | Switch to different stock | Blocked if open position exists |
| `Q` | Quit application | Safe exit | Triggers cleanup |
| `Ctrl+C` | Emergency exit | Force quit | Restores terminal |

### How It Works: The State Machine

The application uses a **2-state finite state machine** for order processing:

- **State `""`** (Empty): Ready to accept BUY command or MINUS
- **State `"-"`** (Minus): Waiting for second character (0-9 for SELL or `-` for CLOSE ALL)

See [**Complete State Machine Documentation**](#the-state-machine-core-of-fast-order-execution) below for full details, state diagrams, and all edge cases.

### Example Trading Sequence

```
> 2         # State: "" → Input: '2' → BUY 2 lots → State: ""
> -1        # State: "" → Input: '-' → State: "-"
            # State: "-" → Input: '1' → SELL 1 lot → State: ""
> 3         # State: "" → Input: '3' → BUY 3 more → State: ""
> --        # State: "" → Input: '-' → State: "-"
            # State: "-" → Input: '-' → CLOSE ALL 4 lots → State: ""
> C         # Change to different instrument (must be closed first)
> Q         # Exit application
```

### State Machine Behavior Examples

**Normal Buy (1 keystroke):**
```
Press: 5
Result: BUY 5 lots immediately
```

**Normal Sell (2 keystrokes):**
```
Press: -
Press: 3
Result: SELL 3 lots immediately
```

**Close All (2 keystrokes):**
```
Press: -
Press: -
Result: Close ALL open positions
```

**⚠️ Edge Case - Delayed Sell (Dangerous):**
```
Press: -     (at 10:15:00)
[5 minute delay...]
Press: 2     (at 10:20:00)
Result: SELL 2 lots - even though you intended to BUY!
        (State machine persists across time)
WARNING: No timeout resets the "-" state!
```

---

## 🌐 Web Dashboard

Open in browser while application is running:

**URL:** [http://localhost:8080](http://localhost:8080)

### Dashboard Sections

| Section | Information |
|---------|------------|
| **📊 Open Position** | Current lots held, average price, CMP, total position value |
| **📈 MTM P&L** | Mark-to-Market profit/loss in rupees and percentage |
| **📋 Order History** | All executed orders with buy/sell, price, quantity, timestamp |
| **📝 Activity Log** | Real-time application logs (INFO, WARN, ERROR, DEBUG) |
| **🔌 Status** | Connection status and last update timestamp |

### Dashboard Features
- ✅ **Auto-refresh**: Updates every 500ms
- ✅ **Live P&L**: Tracks MTM with current market price
- ✅ **Order History**: Chronological list of executed trades
- ✅ **Log Viewer**: Expandable activity log with all events
- ✅ **Responsive Design**: Works on desktop and tablet

---

## 📋 Configuration Reference

### config.json Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `app_id` | string | ✅ Yes | Fyers API Application ID |
| `app_secret` | string | ✅ Yes | Fyers API Application Secret |
| `redirect_uri` | string | ✅ Yes | OAuth Redirect URI (usually constant) |
| `access_token` | string | ✅ Yes | Generated daily via `generate_token.py` |
| `instruments` | array | ✅ Yes | Array of trading instruments (min 1, max 35) |

### Instrument Configuration

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `symbol` | string | ✅ Yes | Trading symbol (e.g., "NSE:NIFTY26JAN25000CE") |
| `exchange` | string | ✅ Yes | Exchange code ("NSE" or "BSE") |
| `lot_size` | integer | ✅ Yes | Minimum lot size for this instrument (must be > 0) |
| `product` | string | ✅ Yes | "INTRADAY", "MARGIN", or "CNC" |

### Example: Full config.json

```json
{
  "app_id": "KEHFYZ0IKU-100",
  "app_secret": "A40CH4KC3K",
  "redirect_uri": "https://trade.fyers.in/api-login/redirect-uri/index.html",
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "instruments": [
    {
      "symbol": "NSE:NIFTY26JAN25000CE",
      "exchange": "NSE",
      "lot_size": 65,
      "product": "MARGIN"
    },
    {
      "symbol": "NSE:BANKNIFTY26JAN59000CE",
      "exchange": "NSE",
      "lot_size": 30,
      "product": "INTRADAY"
    }
  ]
}
```

---

## 📊 Artifacts & Code Files

Complete reference of all files, their purposes, and how they interact:

| File | Type | Purpose | Key Classes/Functions | Logs To |
|------|------|---------|----------------------|----------|
| **main.py** | Script | Application bootstrap and command loop | `main()`, `command_loop()`, `select_instrument()`, `place_buy_order()`, `place_sell_order()`, `close_all_positions()` | trading.log |
| **generate_token.py** | Script | Daily access token generation | `main()`, `load_config()`, `save_token()` | Console only |
| **setup_check.py** | Script | Installation verification | `check_file()`, `check_directory()` | Console only |
| **config.json** | Data | Fyers API credentials & instruments | — | — |
| **requirements.txt** | Data | Python package dependencies | — | — |
| **trading.log** | Log | Application activity log (auto-generated) | — | Append mode |
| **internal/config.py** | Module | Configuration loading & validation | `Config`, `InstrumentConfig` | trading.log |
| **internal/logger.py** | Module | Thread-safe logging system | `Logger`, `LogEntry` | trading.log + memory |
| **internal/position.py** | Module | Position & order tracking | `Position`, `PositionManager`, `Order` | — |
| **internal/terminal.py** | Module | Terminal raw mode for keystroke input | `Terminal` | — |
| **internal/trader.py** | Module | Order execution via Fyers API | `Trader` | trading.log |
| **internal/server.py** | Module | Flask web server for dashboard | `WebServer` | trading.log |
| **web/index.html** | Web UI | Real-time dashboard (frontend) | JavaScript: `updateUI()`, `fetchData()`, `toggleLogs()` | Browser console |

---

## 🔄 Application Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                   main.py (Entry Point)                     │
│                                                               │
│  1. Initialize Logger → trading.log                          │
│  2. Load Config → config.json                                │
│  3. Authenticate → Fyers API                                 │
│  4. Select Instrument → User input                           │
│  5. Start Web Server → localhost:8080                        │
│  6. Start Price Update Loop → 5 second refresh               │
│  7. Enter Command Loop → Keystroke trading                   │
└─────────────────────────────────────────────────────────────┘
         │
         ├─ traders.py → Fyers API (Orders)
         ├─ position.py → Track P&L
         ├─ server.py → Web Dashboard
         └─ terminal.py → Raw Input
```

---

## 🐛 Trading Engine Architecture

### The State Machine: Core of Fast Order Execution

The application uses a **finite state machine (FSM)** for ultra-low latency command processing. This is the heart of single-keystroke trading.

#### **State Machine Specification**

States:
- **`""`** (empty string): Initial/idle state, waiting for first character
- **`"-"`** (minus): Intermediate state, waiting for second character after minus

| State | Input | Action | Output | New State |
|-------|-------|--------|--------|-----------|
| `""` | `'1'` to `'9'` | Execute BUY N lots | Echo char, launch `place_buy_order(N)` | `""` |
| `""` | `'-'` | Enter minus mode | Echo `-`, store state | `"-"` |
| `""` | `'0'` | No-op | Echo `0`, do nothing | `""` |
| `""` | Other | Ignore | No output, no state change | `""` |
| `"-"` | `'-'` | Close all positions | Echo `-`, launch `close_all_positions()` | `""` |
| `"-"` | `'1'` to `'9'` | Execute SELL N lots | Echo char, launch `place_sell_order(N)` | `""` |
| `"-"` | `'0'` | No-op | Echo `0`, do nothing | `""` |
| `"-"` | Other | Abandon minus | Reset state, no output | `""` |

#### **State Transition Diagram**

```
                    ┌─────────────────────────────────┐
                    │  START STATE: ""                │
                    │  (Ready for Buy/Minus)          │
                    └──────────┬──────────────────────┘
                               │
                 ┌─────────────┼──────────────┐
                 │             │              │
          ['1'-'9']          ['-']         [Other]
        (Buy Order)      (Enter Minus)    (Ignored)
           │                  │              │
           │                  │              │
      Execute BUY      Echo "-"          No action
      Return to ""     → "-" State       Stay in ""
           │                  │
           │         ┌────────┴────────────────┐
           │         │  MINUS STATE: "-"      │
           │         │  (Waiting 2nd char)    │
           │         └─────────┬──────────────┘
           │                   │
           │      ┌────────────┼──────────────┐
           │      │            │              │
           │    ['-']      ['1'-'9']        [Other]
           │ (Close All)  (Sell Order)   (Abandon Minus)
           │      │            │              │
           │   Execute      Execute        Reset to ""
           │  CLOSE ALL       SELL          (No feedback)
           │      │            │              │
           └──────┴────────────┴──────────────┘
                       │
                       ↓
                   Return to ""
```

#### **Command Processing Flow**

```
User Input (Terminal Raw Mode)
    ↓
handle_numeric_input(char) - STATE MACHINE [main.py:374-429]
    ├─ Check current cmd_state (locked by cmd_lock)
    ├─ If state="" and char='1-9':
    │  ├─ Echo character
    │  ├─ Launch place_buy_order(N) in thread
    │  └─ Reset state to ""
    │
    ├─ If state="" and char='-':
    │  ├─ Echo "-"
    │  └─ Set state to "-"
    │
    └─ If state="-":
       ├─ If char='-':
       │  ├─ Echo "-"
       │  ├─ Launch close_all_positions() in thread
       │  └─ Reset state to ""
       │
       └─ If char='1-9':
          ├─ Echo character
          ├─ Launch place_sell_order(N) in thread
          └─ Reset state to ""
    ↓
Trader.place_order("BUY"/"SELL", N) → Fyers API
    ↓
PositionManager.update_position() → MTM Calc
    ↓
WebServer.broadcast_update() → Dashboard
    ↓
Web UI (index.html) → Display
```

#### **Complete Edge Cases and Examples**

##### **Case 1: Normal Buy Order**
```
User presses: 3
State: ""  →  Input: '3'  →  Prints: "3"  →  Executes: BUY 3 lots  →  State: ""
```
✅ **Result:** Order placed successfully

---

##### **Case 2: Normal Sell Order**
```
User presses: - (wait) 5
State: ""  →  Input: '-'   →  Prints: "-"  →  State: "-"
State: "-" →  Input: '5'   →  Prints: "5"  →  Executes: SELL 5 lots  →  State: ""
```
✅ **Result:** Sell order placed, state reset

---

##### **Case 3: Close All Positions**
```
User presses: - (wait) -
State: ""  →  Input: '-'   →  Prints: "-"  →  State: "-"
State: "-" →  Input: '-'   →  Prints: "-"  →  Executes: CLOSE ALL  →  State: ""
```
✅ **Result:** All lots sold, positions closed

---

##### **Case 4: Accidental Minus (No Order Follows)**
```
User presses: - (waits 30 seconds, then presses 5)
State: ""  →  Input: '-'   →  Prints: "-"  →  State: "-"
[Long pause: State PERSISTS]
State: "-" →  Input: '5'   →  Prints: "5"  →  Executes: SELL 5 lots  →  State: ""
```
⚠️ **Issue:** User sees "-" then much later presses "5" with intent to BUY, but it SELLS instead!
**Impact:** Order is executed with wrong side (BUY vs SELL)
**Caveat:** NO TIMEOUT resets state — persistent state can trap user

---

##### **Case 5: Minus Followed by Invalid Character**
```
User presses: - (then accidental key 'x')
State: ""  →  Input: '-'   →  Prints: "-"  →  State: "-"
State: "-" →  Input: 'x'   →  Prints: nothing  →  No action  →  State: ""
```
⚠️ **Issue:** User sees "-x" on screen (misleading)
- The 'x' is silently rejected
- State resets but no feedback
- User sees partial command on display

---

##### **Case 6: Zero Input (Corner Case)**
```
User presses: 0
State: ""  →  Input: '0'   →  Prints: "0"  →  No action  →  State: ""
```
⚠️ **Issue:** '0' is accepted and echoed but does nothing
- Documented command table (1-9) doesn't include 0
- Code prints and resets (dead code path)
- User expects either "invalid" error or "buy 0 lots" behavior

---

##### **Case 7: Minus from "-" State to Invalid Char**
```
User presses: - 7 (autocorrect types extra char, e.g., '7a')
State: ""  →  Input: '-'   →  Prints: "-"  →  State: "-"
State: "-" →  Input: '7'   →  Prints: "7"  →  Executes: SELL 7  →  State: ""
State: ""  →  Input: 'a'   →  No action  →  State: ""
```
✅ **Result:** Order placed correctly, extra 'a' ignored

---

##### **Case 8: Multiple Digits Pressed Rapidly**
```
User presses rapidly: 1 2 3
Input: '1'    →  State: ""  →  Print: "1"  →  Launch BUY 1  →  State: ""
Input: '2'    →  State: ""  →  Print: "2"  →  Launch BUY 2  →  State: ""
Input: '3'    →  State: ""  →  Print: "3"  →  Launch BUY 3  →  State: ""
```
✅ **Result:** Three separate BUY orders placed (1, 2, 3 lots) - by design

---

##### **Case 9: Minus State Timeout Risk**
```
Scenario: User presses '-' at 10:15:23.000, then gets distracted
State: "-"  (10:15:23.000)
[Wait 5 minutes...]
User presses: '2'  (10:20:23.000)
State: "-"  →  Input: '2'  →  Prints: "2"  →  Executes: SELL 2 lots
```
⚠️ **CRITICAL ISSUE:** 
- User forgot they had pressed '-' 5 minutes ago
- Intended to BUY 2 lots but sells instead
- No visual indication that state was waiting
- No timeout resets the state

**Recommendation:** TIMEOUT needed (e.g., 2-3 seconds)

---

##### **Case 10: Rapid Minus-Minus (Race Condition Risk)**
```
User presses: - - very quickly (e.g., 100ms apart)
Lock acquired  →  State: ""  →  Input: '-'  →  State: "-"
[Lock released, other thread could theoretically run here]
Lock acquired  →  State: "-"  →  Input: '-'  →  Execute CLOSE ALL  →  State: ""
```
✅ **Result:** Correct (mutex lock properly prevents race conditions)

---

#### **State Machine Thread Safety**

The state machine uses a **threading lock** (`cmd_lock`) to ensure atomicity:

```python
with cmd_lock:
    if cmd_state == "":
        # ... execute transition ...
        cmd_state = ""  # New state
```

✅ **Protected:** All state transitions are atomic (can't be interrupted)
✅ **Safe:** Multiple threads can't corrupt state simultaneously
✅ **Performance:** Lock scope is minimal (microseconds only)

---

#### **Summary of Caveats**

| Issue | Severity | Impact | Status |
|-------|----------|--------|--------|
| No timeout on `"-"` state | 🔴 HIGH | User can accidentally SELL instead of BUY after delay | **KNOWN** |
| Zero (0) is dead code | 🟡 MEDIUM | Confusing input handling | **KNOWN** |
| No feedback on invalid chars | 🟡 MEDIUM | User sees "-x" but doesn't know 'x' was invalid | **KNOWN** |
| Persistent state across orders | 🟡 MEDIUM | State remains if user closes socket/terminal | **DESIGNED** |

---

### Position Tracking

```
Order Execution
    ↓
PositionManager.add_order() → Order History
PositionManager.update_position() → Position Update
    ├─ Update qty_lots & qty_units
    ├─ Recalculate avg_price
    ├─ Calculate total_value
    └─ Calculate MTM P&L
    ↓
update_position_loop() → Fetch Market Price Every 5s
    ↓
PositionManager.update_cmp() → Update Current Price
    ↓
Web Dashboard Refresh → Display MTM
```

---

## 🔧 Troubleshooting

### Issue: "config.json not found"
**Solution:** Create config.json with Fyers credentials (see Quick Start Step 4)

### Issue: "Authentication failed"
**Solution:** Generate new access token: `python generate_token.py`
- Tokens expire at 6:00 AM IST
- Generate before market opens each day

### Issue: "Terminal mode error" (on Linux/Mac)
**Solution:** Already handled gracefully. App continues in normal mode.
- Commands still work but require pressing Enter

### Issue: Web dashboard shows "Disconnected"
**Solution:** Check if Flask server started
- Look for error message in terminal
- Ensure port 8080 is not in use: `lsof -i :8080`

### Issue: Orders not executing
**Solution:** Check in order of priority:
1. Verify sufficient margin/funds in Fyers account
2. Check market hours (9:15 AM - 3:30 PM IST)
3. Verify symbol exists and is tradable
4. Check trading.log for error details

### Issue: Web dashboard unresponsive
**Solution:**
1. Refresh page (Ctrl+R / Cmd+R)
2. Check browser console (F12) for errors
3. Verify `http://localhost:8080` is accessible

---

## 📝 Logging

### Log File: trading.log

Located in project root. Contains all trading activity.

**Format:** `[YYYY-MM-DD HH:MM:SS] [LEVEL] Message`

**Log Levels:**
- `DEBUG`: Detailed diagnostic information
- `INFO`: General informational messages
- `WARN`: Warning messages about potential issues
- `ERROR`: Error messages for failed operations

**Example Log:**
```
[2024-04-18 10:15:23] [INFO] === Fast Trading Application Starting ===
[2024-04-18 10:15:24] [INFO] Logged in as: John Doe (XS05563)
[2024-04-18 10:15:25] [INFO] Selected instrument: NSE:NIFTY26JAN25000CE (NSE) [MARGIN]
[2024-04-18 10:15:26] [INFO] Web server starting on port 8080
[2024-04-18 10:15:28] [INFO] Placing BUY order for 2 lots (130 units) of NSE:NIFTY26JAN25000CE
[2024-04-18 10:15:29] [INFO] Order placed successfully! Order ID: 2024041800001234
[2024-04-18 10:15:29] [INFO] Order executed: 2 lots @ ₹450.50
```

---

## 🔒 Security Considerations

1. **Access Token**: Never share or commit to version control
2. **config.json**: Contains sensitive data — add to `.gitignore`
3. **Local-Only Server**: Web server binds to localhost only
4. **No Remote Access**: Secure by default, no external network exposure
5. **CORS Enabled**: Only for localhost access

---

## 📦 Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| **fyers-apiv3** | 3.1.8 | Fyers broker API client |
| **flask** | 3.0.0 | Web server framework |
| **flask-cors** | 4.0.0 | CORS support |

Full list in [`requirements.txt`](requirements.txt)

---

## 🔄 Update & Maintenance

### Updating Instruments

Edit `config.json` and add/remove from `instruments` array:

```json
{
  "instruments": [
    { "symbol": "NSE:NIFTY26JAN25000CE", "exchange": "NSE", "lot_size": 65, "product": "MARGIN" },
    { "symbol": "NSE:INFY-EQ", "exchange": "NSE", "lot_size": 1, "product": "CNC" }
  ]
}
```

Restart application afterward.

### Daily Access Token Generation

Set up a daily task to generate tokens before market opens:

**macOS/Linux (Crontab):**
```bash
# 8:00 AM IST = 2:30 AM UTC (adjust for your timezone)
30 2 * * 1-5 cd ~/fast-trading-fyers && python generate_token.py
```

**Windows (Task Scheduler):**
1. Create task → Run at 8:00 AM IST
2. Action: `python C:\path\to\generate_token.py`

---

## 📚 Further Reading

| Topic | Link |
|-------|------|
| **Fyers API Documentation** | [https://api.fyers.in/](https://api.fyers.in/) |
| **Fyers Dashboard** | [https://myapi.fyers.in/dashboard/](https://myapi.fyers.in/dashboard/) |
| **Fyers Trading Platform** | [https://trade.fyers.in](https://trade.fyers.in) |
| **Python Documentation** | [https://docs.python.org/3/](https://docs.python.org/3/) |
| **Flask Documentation** | [https://flask.palletsprojects.com/](https://flask.palletsprojects.com/) |

---

## ✅ Testing Checklist

Before live trading, verify:

- [ ] config.json created with credentials
- [ ] Access token generated successfully
- [ ] `python setup_check.py` passes all checks
- [ ] Application starts: `python main.py`
- [ ] Web dashboard accessible: [http://localhost:8080](http://localhost:8080)
- [ ] Can place test order (small qty)
- [ ] Order appears in history
- [ ] Position MTM updates correctly
- [ ] Logs appear in trading.log

---

## 📞 Support & Issues

### Getting Help

1. Check **trading.log** for error details
2. Verify **config.json** credentials
3. Run **setup_check.py** to verify environment
4. Check **Fyers API status** ([api status](https://api.fyers.in/))
5. Review application terminal output for error messages

### Common Issues

See **Troubleshooting** section above for detailed solutions.

---

## 📄 License

This project is provided as-is for educational and personal trading use.

---

## ⚖️ Risk Disclaimer

**TRADING DISCLAIMER:** This application facilitates live trading with real money. 

- ⚠️ **Use at your own risk** — losses are possible
- ⚠️ **Test thoroughly** before live trading
- ⚠️ **Start small** with single lot orders
- ⚠️ **Monitor positions** actively
- ⚠️ **Understand risks** of derivatives/options trading
- ⚠️ **Never trade** with money you can't afford to lose

Consult with a financial advisor before trading.

---

## 🎉 Happy Trading!

Built with ❤️ for fast, efficient, and responsive trading.

Questions? Check the application logs and this README first!

---

**Last Updated:** April 18, 2024
**Python Version:** 3.8+
**Status:** Production Ready

```
http://localhost:8080
```

---

## 🔄 Change Instrument During Trading

Press `C` (only when no open positions):

```
=== Available Instruments ===
1. NSE:NIFTY26JAN25100CE [MARGIN]
2. NSE:BANKNIFTY26JAN58700CE [INTRADAY]

Select instrument (1-9, A-Z) or Q to quit: 2
```

---

## 🧠 Best Practices

### Organize Instruments

* 1–3 → Intraday options
* 4–6 → Positional
* 7–9 → Equity

### Daily Routine

1. Generate token (8:30 AM)
2. Update weekly expiry symbols
3. Start app before market open

---

## 📝 Example config.json

```json
{
  "app_id": "YOUR_APP_ID",
  "app_secret": "YOUR_APP_SECRET",
  "redirect_uri": "https://trade.fyers.in/api-login/redirect-uri/index.html",
  "access_token": "YOUR_ACCESS_TOKEN",
  "instruments": [
    {
      "symbol": "NSE:NIFTY26JAN25000CE",
      "exchange": "NSE",
      "lot_size": 65,
      "product": "MARGIN"
    },
    {
      "symbol": "NSE:BANKNIFTY26JAN59000CE",
      "exchange": "NSE",
      "lot_size": 30,
      "product": "INTRADAY"
    },
    {
      "symbol": "NSE:SBIN-EQ",
      "exchange": "NSE",
      "lot_size": 1,
      "product": "CNC"
    }
  ]
}
```

## Product Type (possible values)

* CNC	    :   For equity only
* INTRADAY	:   Applicable for all segments
* MARGIN	:   Applicable only for derivatives
* CO	    :   Cover Order
* BO	    :   Bracket Order
* MTF	    :   Margin Trading Facility


---

## 📝 Logs

```bash
tail -f trading.log
grep ERROR trading.log
```

---

## 🎓 Example Trading Session

```
python main.py
Press: 1 → Buy 1 lot
Press: 2 → Buy 2 lots
Press: -1 → Sell 1 lot
Press: -- → Close all
Press: Q → Exit
```

---

## ✅ Setup Verification

Run the setup check script:

```bash
python setup_check.py
```

This will verify:
- All required directories exist
- All Python files are present
- All dependencies are installed

## 🔧 Troubleshooting

### Issue: "FileNotFoundError: web/index.html"

**Cause:** Flask is looking in the wrong directory.

**Solution:**
```bash
# Verify file structure
ls -la web/index.html
ls -la internal/server.py

# Your structure should be:
# fast-trading-fyers/
# ├── internal/
# │   └── server.py
# └── web/
#     └── index.html
```

### Issue: Flask shows multiple network addresses

This is normal Flask behavior. The app binds to localhost (127.0.0.1) only for security.
Only use: `http://127.0.0.1:8080` or `http://localhost:8080`

### Issue: Import errors

```bash
# Ensure virtual environment is activated
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: Terminal not responding to keystrokes

**Cause:** IDE console doesn't support raw terminal mode.

**Solution:** Run from a proper terminal (not IDE):
```bash
# From system terminal, not IDE console
cd ~/fast-trading-fyers
source venv/bin/activate
python main.py
```

## ✅ Final Checklist

* [ ] Python 3.8+
* [ ] All files verified with `setup_check.py`
* [ ] Fyers app created
* [ ] Token generated with `generate_token.py`
* [ ] Weekly symbols updated in `config.json`
* [ ] Run from proper terminal (not IDE)
* [ ] Web UI opens at http://localhost:8080
* [ ] Test order works

---

## Broker Master Symbol List

Source: https://myapi.fyers.in/docsv3#tag/Broker-Config/paths/~1Broker%20Config/patch

You can get all the latest symbols of all the exchanges from the symbol master json files.

NSE – Currency Derivatives:
https://public.fyers.in/sym_details/NSE_CD_sym_master.json

NSE – Equity Derivatives:
https://public.fyers.in/sym_details/NSE_FO_sym_master.json

NSE – Commodity:
https://public.fyers.in/sym_details/NSE_COM_sym_master.json

NSE – Capital Market:
https://public.fyers.in/sym_details/NSE_CM_sym_master.json

BSE – Capital Market:
https://public.fyers.in/sym_details/BSE_CM_sym_master.json

BSE - Equity Derivatives:
https://public.fyers.in/sym_details/BSE_FO_sym_master.json

MCX - Commodity:
https://public.fyers.in/sym_details/MCX_COM_sym_master.json