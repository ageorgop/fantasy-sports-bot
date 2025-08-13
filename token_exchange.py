#!/usr/bin/env python3
"""
Simple token exchange script for Yahoo OAuth
Use this when you have an authorization code and need to get access tokens
"""

import requests
import base64
import yaml
import json

def exchange_code_for_tokens():
    """Exchange authorization code for access and refresh tokens."""
    
    # Load config
    try:
        with open('config.yaml', 'r') as file:
            config = yaml.safe_load(file)
    except FileNotFoundError:
        print("❌ config.yaml file not found!")
        return False
    
    client_id = config['yahoo']['client_id']
    client_secret = config['yahoo']['client_secret']
    
    # Get the authorization code from user
    auth_code = input("Enter your authorization code (e.g., a26g57t): ").strip()
    
    if not auth_code:
        print("❌ No authorization code provided!")
        return False
    
    print(f"🔄 Exchanging code '{auth_code}' for tokens...")
    
    # Prepare authentication header (Basic Auth with client credentials)
    client_credentials = f"{client_id}:{client_secret}"
    encoded_credentials = base64.b64encode(client_credentials.encode()).decode()
    
    headers = {
        'Authorization': f'Basic {encoded_credentials}',
        'Content-Type': 'application/x-www-form-urlencoded'
    }
    
    # For OOB flow, use "oob" as redirect_uri
    data = {
        'grant_type': 'authorization_code',
        'code': auth_code,
        'redirect_uri': 'oob'
    }
    
    token_url = "https://api.login.yahoo.com/oauth2/get_token"
    
    try:
        print("🌐 Making token request to Yahoo...")
        response = requests.post(token_url, headers=headers, data=data)
        
        print(f"📡 Response status: {response.status_code}")
        print(f"📋 Response headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            token_data = response.json()
            print("✅ Token exchange successful!")
            print("📊 Token data:")
            print(json.dumps(token_data, indent=2))
            
            access_token = token_data.get('access_token')
            refresh_token = token_data.get('refresh_token')
            expires_in = token_data.get('expires_in')
            
            if access_token:
                # Save tokens to config
                config['yahoo']['access_token'] = access_token
                config['yahoo']['refresh_token'] = refresh_token
                
                with open('config.yaml', 'w') as file:
                    yaml.dump(config, file, default_flow_style=False)
                    
                print(f"💾 Tokens saved to config.yaml!")
                print(f"⏰ Access token expires in: {expires_in} seconds ({expires_in/3600:.1f} hours)")
                return True
            else:
                print("❌ No access token in response!")
                return False
                
        else:
            print(f"❌ Token exchange failed!")
            print(f"Response: {response.text}")
            
            # Try to parse error
            try:
                error_data = response.json()
                print(f"Error details: {json.dumps(error_data, indent=2)}")
            except:
                pass
                
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False
    except json.JSONDecodeError as e:
        print(f"❌ Failed to parse JSON response: {e}")
        print(f"Raw response: {response.text}")
        return False

def main():
    print("🔑 Yahoo OAuth Token Exchange")
    print("=" * 40)
    
    success = exchange_code_for_tokens()
    
    if success:
        print("\n🎉 Success! Your tokens are now saved in config.yaml")
        print("You can now use the Yahoo Fantasy API!")
    else:
        print("\n💔 Token exchange failed. Please check the errors above.")

if __name__ == "__main__":
    main()
