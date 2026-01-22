#!/usr/bin/env python3
"""
Fyers API Access Token Generator
Generates access token for daily trading
"""

import json
import webbrowser
import hashlib
from fyers_apiv3 import fyersModel


def load_config():
    """Load configuration from config.json"""
    try:
        with open('config.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print("Error: config.json not found")
        print("Please create config.json with app_id, app_secret, and redirect_uri")
        exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in config.json: {e}")
        exit(1)


def save_token(config, access_token):
    """Save access token to config.json"""
    config['access_token'] = access_token
    with open('config.json', 'w') as f:
        json.dump(config, f, indent=2)
    print(f"\n✅ Access token saved to config.json")


def main():
    print("=== Fyers API - Access Token Generator ===\n")

    # Load config
    config = load_config()

    app_id = config.get('app_id')
    app_secret = config.get('app_secret')
    redirect_uri = config.get('redirect_uri')

    if not app_id or not app_secret or not redirect_uri:
        print("Error: Missing app_id, app_secret, or redirect_uri in config.json")
        exit(1)

    # Create session
    session = fyersModel.SessionModel(
        client_id=app_id,
        redirect_uri=redirect_uri,
        response_type="code",
        state="sample_state",
        secret_key=app_secret,
        grant_type="authorization_code"
    )

    # Step 1: Generate auth code URL
    print("STEP 1: Login to Fyers")
    print("Copy and paste this URL in your browser:\n")
    auth_url = session.generate_authcode()
    print(auth_url)
    print()

    # Open browser automatically
    try:
        webbrowser.open(auth_url, new=1)
        print("Browser opened automatically. If not, copy the URL above.")
    except:
        print("Could not open browser. Please copy the URL above manually.")

    print("\nSTEP 2: After logging in, you'll be redirected to your redirect URL")
    print("Copy the 'auth_code' parameter from the redirected URL")
    
    # Step 2: Get auth code from user
    auth_code = input("\nEnter auth_code: ").strip()

    if not auth_code:
        print("Error: Auth code cannot be empty")
        exit(1)

    # Step 3: Generate access token
    print("\nGenerating access token...")
    session.set_token(auth_code)

    try:
        response = session.generate_token()
    except Exception as e:
        print(f"\nError generating token: {e}")
        print("\nPlease ensure:")
        print("1. Auth code is copied correctly")
        print("2. Token hasn't expired (valid for ~2 minutes)")
        print("3. You haven't used this token before")
        exit(1)

    # Step 4: Display results
    if response['s'] == 'ok':
        access_token = response['access_token']
        print("\n=== ✅ SUCCESS! ===")
        print(f"\nYour Access Token:")
        print(access_token)
        print(f"\n⚠️  IMPORTANT NOTES:")
        print("1. Access token saved to config.json automatically")
        print("2. Access tokens expire at 6:00 AM IST the next day")
        print("3. You'll need to generate a new token daily before market opens")
        print("4. Each auth_code can only be used ONCE")
        print("\n💡 TIP: Add this to your daily pre-market routine!\n")

        # Save token to config
        save_token(config, access_token)
    else:
        print(f"\nError: {response.get('message', 'Unknown error')}")
        print("Token generation failed.")
        exit(1)


if __name__ == "__main__":
    main()