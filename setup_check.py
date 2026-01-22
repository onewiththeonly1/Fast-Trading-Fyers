#!/usr/bin/env python3
"""
Setup verification script for Fast Trading Fyers
Checks if all required files and directories exist
"""

import os
import sys
from pathlib import Path

def check_file(filepath, required=True):
    """Check if a file exists"""
    exists = Path(filepath).exists()
    status = "✅" if exists else ("❌" if required else "⚠️")
    req_text = " (required)" if required else " (optional)"
    print(f"{status} {filepath}{req_text if not exists else ''}")
    return exists

def check_directory(dirpath, required=True):
    """Check if a directory exists"""
    exists = Path(dirpath).is_dir()
    status = "✅" if exists else ("❌" if required else "⚠️")
    req_text = " (required)" if required else " (optional)"
    print(f"{status} {dirpath}{req_text if not exists else ''}")
    return exists

def main():
    print("=" * 60)
    print("Fast Trading Fyers - Installation Check")
    print("=" * 60)
    print()
    
    errors = []
    
    # Check directories
    print("📁 Checking directories...")
    if not check_directory("internal"):
        errors.append("Missing 'internal' directory")
    if not check_directory("web"):
        errors.append("Missing 'web' directory")
    print()
    
    # Check main files
    print("📄 Checking main files...")
    if not check_file("main.py"):
        errors.append("Missing main.py")
    if not check_file("generate_token.py"):
        errors.append("Missing generate_token.py")
    if not check_file("config.json"):
        errors.append("Missing config.json")
    check_file("trading.log", required=False)
    print()
    
    # Check internal modules
    print("🔧 Checking internal modules...")
    if not check_file("internal/__init__.py"):
        errors.append("Missing internal/__init__.py")
    if not check_file("internal/config.py"):
        errors.append("Missing internal/config.py")
    if not check_file("internal/logger.py"):
        errors.append("Missing internal/logger.py")
    if not check_file("internal/position.py"):
        errors.append("Missing internal/position.py")
    if not check_file("internal/server.py"):
        errors.append("Missing internal/server.py")
    if not check_file("internal/terminal.py"):
        errors.append("Missing internal/terminal.py")
    if not check_file("internal/trader.py"):
        errors.append("Missing internal/trader.py")
    print()
    
    # Check web files
    print("🌐 Checking web files...")
    if not check_file("web/index.html"):
        errors.append("Missing web/index.html")
    print()
    
    # Check Python dependencies
    print("📦 Checking Python packages...")
    missing_packages = []
    
    try:
        import flask
        print("✅ flask")
    except ImportError:
        print("❌ flask (required)")
        missing_packages.append("flask")
    
    try:
        import flask_cors
        print("✅ flask-cors")
    except ImportError:
        print("❌ flask-cors (required)")
        missing_packages.append("flask-cors")
    
    try:
        import fyers_apiv3
        print("✅ fyers-apiv3")
    except ImportError:
        print("❌ fyers-apiv3 (required)")
        missing_packages.append("fyers-apiv3")
    
    print()
    
    # Summary
    print("=" * 60)
    if errors:
        print("❌ SETUP INCOMPLETE")
        print()
        print("Missing components:")
        for error in errors:
            print(f"  • {error}")
        print()
        if missing_packages:
            print("To install missing packages, run:")
            print(f"  pip install {' '.join(missing_packages)}")
        print()
        sys.exit(1)
    elif missing_packages:
        print("⚠️  ALMOST READY")
        print()
        print("To install missing packages, run:")
        print(f"  pip install {' '.join(missing_packages)}")
        print()
        sys.exit(1)
    else:
        print("✅ ALL CHECKS PASSED!")
        print()
        print("Next steps:")
        print("  1. Update config.json with your Fyers app credentials")
        print("  2. Run: python generate_token.py")
        print("  3. Run: python main.py")
        print()
        sys.exit(0)

if __name__ == "__main__":
    main()