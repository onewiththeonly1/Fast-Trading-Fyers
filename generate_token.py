#!/usr/bin/env python3
"""
Fyers API Access Token Generator

Generates fresh daily access tokens for Fyers API authentication.
Access tokens expire at 6:00 AM IST, requiring daily regeneration.

The workflow:
1. User loads config.json with app_id, app_secret, redirect_uri
2. Script opens OAuth login URL in browser
3. User logs in and is redirected with auth_code
4. User pastes auth_code back into this script
5. Script exchanges auth_code for access_token
6. Token is saved to config.json automatically

Usage:
    python generate_token.py

Prerequisites:
- config.json exists with Fyers app credentials (app_id, app_secret, redirect_uri)
- Get credentials from: https://myapi.fyers.in/dashboard/
- Internet connection for OAuth flow

Note:
    Access tokens are valid until 6:00 AM IST next day.
    Add this to your pre-market routine for daily trading.
"""

import json
import webbrowser
import hashlib
from fyers_apiv3 import fyersModel


def load_config():
    """
    Load configuration from config.json file.
    
    Returns:
        dict: Configuration dictionary with app_id, app_secret, redirect_uri
        
    Raises:
        Exits with status 1 if file not found or JSON invalid
    """
    try:
        with open('config.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print("❌ Error: config.json not found")
        print("\nPlease create config.json with these fields:")
        print("  - app_id: Your Fyers application ID")
        print("  - app_secret: Your Fyers application secret")
        print("  - redirect_uri: Your OAuth redirect URI")
        print("\nGet credentials from: https://myapi.fyers.in/dashboard/")
        exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON in config.json: {e}")
        exit(1)


def save_token(config, access_token):
    """
    Save generated access token to config.json.
    
    Updates the existing config.json with the new access_token field.
    Maintains all existing configuration data.
    
    Args:
        config: Configuration dictionary to update
        access_token: The newly generated access token
    """
    config['access_token'] = access_token
    with open('config.json', 'w') as f:
        json.dump(config, f, indent=2)
    print(f"\n✅ Access token saved to config.json")


def main():
    """
    Main token generation workflow.
    
    Guides user through OAuth flow to obtain and save access token.
    """
    print("=" * 70)
    print("⚡ Fyers API - Access Token Generator")
    print("=" * 70)
    print()

    # Step 0: Load config
    config = load_config()

    app_id = config.get('app_id')
    app_secret = config.get('app_secret')
    redirect_uri = config.get('redirect_uri')

    if not app_id or not app_secret or not redirect_uri:
        print("❌ Error: Missing required fields in config.json")
        print("\nRequired fields:")
        print("  - app_id")
        print("  - app_secret")
        print("  - redirect_uri")
        exit(1)

    # Create Fyers session for OAuth
    session = fyersModel.SessionModel(
        client_id=app_id,
        redirect_uri=redirect_uri,
        response_type="code",
        state="sample_state",
        secret_key=app_secret,
        grant_type="authorization_code"
    )

    # Step 1: Generate auth code URL and open in browser
    print("📍 STEP 1: Fyers Login")
    print("-" * 70)
    print("\nClick the link below or paste in your browser:\n")
    
    auth_url = session.generate_authcode()
    print(auth_url)
    print()

    # Try to open browser automatically
    try:
        webbrowser.open(auth_url, new=1)
        print("✅ Browser opened automatically.")
    except:
        print("⚠️  Could not open browser. Please copy the URL above.")

    # Step 2: Get auth code from user
    print("\n" + "-" * 70)
    print("📍 STEP 2: Get Authorization Code")
    print("-" * 70)
    print("\nAfter logging in, Google will redirect you.")
    print("Copy the 'auth_code' from the URL or error page.")
    
    auth_code = input("\n🔑 Enter auth_code: ").strip()

    if not auth_code:
        print("\n❌ Error: Auth code cannot be empty")
        exit(1)

    # Step 3: Exchange auth code for access token
    print("\n" + "-" * 70)
    print("📍 STEP 3: Generate Access Token")
    print("-" * 70)
    print("\n⏳ Generating access token...")
    
    session.set_token(auth_code)

    try:
        response = session.generate_token()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\n💡 Troubleshooting:")
        print("1. Ensure auth_code is copied correctly (no spaces/extra chars)")
        print("2. Auth codes expire after ~2 minutes")
        print("3. Each auth_code can only be used ONCE")
        print("4. Check your Fyers dashboard for app credentials")
        exit(1)

    # Step 4: Display results and save
    if response['s'] == 'ok':
        access_token = response['access_token']
        
        print("\n" + "=" * 70)
        print("✅ SUCCESS! Access Token Generated")
        print("=" * 70)
        print(f"\n🔐 Your Access Token:")
        print(f"{access_token}")
        print(f"\n⚠️  IMPORTANT INFORMATION:")
        print("=" * 70)
        print("1. ✅ Token automatically saved to config.json")
        print("2. ⏰ Tokens expire at 6:00 AM IST (daily)")
        print("3. 🔄 Generate a new token each day before market opens")
        print("4. 🚫 Each auth_code can only be used ONCE")
        print("5. 🔒 Keep your access_token secure (don't share)")
        print("\n💡 TIP: Schedule this script in your daily pre-market routine!")
        print("=" * 70 + "\n")

        # Save token to config
        save_token(config, access_token)
    else:
        print(f"\n❌ Error: {response.get('message', 'Unknown error')}")
        print("Token generation failed. Please try again.")
        exit(1)


if __name__ == "__main__":
    main()