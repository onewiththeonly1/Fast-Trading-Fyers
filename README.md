# 🚀 Fast Options Trading Application - Fyers Edition

**Ultra-Low Latency | Single-Keystroke Trading | Web Dashboard | Python-Based**

---

## 🎯 What This Application Offers

### ⚡ **Instant Single-Keystroke Trading**

* No `Enter` key — every action is **immediate**
* Buy, sell, close, change instruments, quit — all with **single keys**
* Raw terminal input for zero latency

### ⚡ **Instant Instrument Selection**

* Select instruments using **1–9, A–Z**
* Supports **up to 35 instruments**
* Case-insensitive (`a` = `A`)
* Press `Q` anytime to exit

### 🧼 **Silent Console, Full Visibility**

* Console goes silent after selection
* **Everything logged** to `trading.log`
* Real-time **log viewer in Web UI**
* Clean, distraction-free trading

### 🆓 **Fyers API - Free Tier Compatible**

* Position tracking via **executed order prices**
* Fully usable for **real trading**
* No WebSocket required for basic functionality

### 📈 **Optimized for Options & Equities**

* NIFTY / BANKNIFTY / Equity supported
* INTRADAY / MARGIN / CNC products
* Intraday + positional strategies

---

## 📁 Project Structure

```
fast-trading-fyers/
├── main.py
├── config.json
├── trading.log
├── generate_token.py
├── internal/
│   ├── __init__.py
│   ├── config.py
│   ├── logger.py
│   ├── position.py
│   ├── server.py
│   ├── terminal.py
│   └── trader.py
├── web/
│   └── index.html
└── requirements.txt
```

---

## 🚀 Quick Start

### 1️⃣ Create Project

```bash
mkdir -p ~/fast-trading-fyers/{internal,web}
cd ~/fast-trading-fyers
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2️⃣ Install Dependencies

```bash
pip install fyers-apiv3 flask websocket-client termios
```

Create `requirements.txt`:
```
fyers-apiv3==3.1.8
flask==3.0.0
flask-cors==4.0.0
```

### 3️⃣ Setup Files

Copy all project files as provided below.

---

## 🔐 Fyers API Setup

1. Visit [https://myapi.fyers.in/dashboard/](https://myapi.fyers.in/dashboard/)
2. Create **Personal App**
3. Get `app_id`, `app_secret`, `redirect_uri`
4. Update `config.json`

### Generate Access Token

```bash
python generate_token.py
```

---

## ⚡ Instrument Selection – Single Keystroke

### Key Mapping

| Instrument # | Key     |
| ------------ | ------- |
| 1–9          | `1`–`9` |
| 10–35        | `A`–`Z` |
| Quit         | `Q`     |

**Maximum instruments:** 35

---

## 🎮 Trading Commands (No Enter Ever)

| Key       | Action              |
| --------- | ------------------- |
| `1`–`9`   | Buy lots            |
| `-1`–`-9` | Sell lots           |
| `--`      | Close all positions |
| `C`       | Change instrument   |
| `Q`       | Quit app            |

**Console stays silent — use Web UI**

---

## 🌐 Web Dashboard

### 📊 Features

* Real-time Positions Panel
* Live MTM P&L (₹ and %)
* Order History
* Activity Logs (Live)
* Auto-scroll

Open:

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