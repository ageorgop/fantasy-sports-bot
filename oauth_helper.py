#!/usr/bin/env python3
"""
Yahoo Fantasy OAuth Setup Helper

This script helps you complete the OAuth flow to get access tokens
for the Yahoo Fantasy API. Run this once to set up authentication.

Usage: python oauth_helper.py
"""

import webbrowser
import yaml
import requests
from urllib.parse import urlencode, parse_qs, urlparse
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import time
import base64

class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """HTTP handler to capture OAuth callback."""
    
    def do_GET(self):
        """Handle GET request from OAuth callback."""
        self.server.auth_code = None
        self.server.error = None
        
        # Parse the callback URL
        parsed_url = urlparse(self.path)
        query_params = parse_qs(parsed_url.query)
        
        if 'code' in query_params:
            self.server.auth_code = query_params['code'][0]
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b'''
            <html>
            <body>
                <h1>Authorization Successful!</h1>
                <p>You can close this window and return to the terminal.</p>
                <script>setTimeout(function(){window.close();}, 3000);</script>
            </body>
            </html>
            ''')
        elif 'error' in query_params:
            self.server.error = query_params['error'][0]
            self.send_response(400)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(f'''
            <html>
            <body>
                <h1>Authorization Failed</h1>
                <p>Error: {query_params.get('error', ['Unknown'])[0]}</p>
                <p>Description: {query_params.get('error_description', ['No description'])[0]}</p>
            </body>
            </html>
            '''.encode())
    
    def log_message(self, format, *args):
        """Suppress log messages."""
        pass

class YahooOAuthHelper:
    def __init__(self, config_file: str = "config.yaml"):
        """Initialize OAuth helper with configuration."""
        self.config_file = config_file
        self.config = self._load_config()
        self.redirect_uri = "http://localhost:8080/callback"
        self.auth_base_url = "https://api.login.yahoo.com/oauth2/request_auth"
        self.token_url = "https://api.login.yahoo.com/oauth2/get_token"
        
    def _load_config(self) -> dict:
        """Load configuration from YAML file."""
        try:
            with open(self.config_file, 'r') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            print(f"❌ Configuration file {self.config_file} not found!")
            print("Please make sure you have a config.yaml file with your Yahoo API credentials.")
            exit(1)
            
    def _save_config(self, access_token: str, refresh_token: str) -> None:
        """Save tokens to configuration file."""
        self.config['yahoo']['access_token'] = access_token
        self.config['yahoo']['refresh_token'] = refresh_token
        
        with open(self.config_file, 'w') as file:
            yaml.dump(self.config, file, default_flow_style=False)
            
    def get_authorization_url(self) -> str:
        """Generate the authorization URL."""
        params = {
            'client_id': self.config['yahoo']['client_id'],
            'redirect_uri': self.redirect_uri,
            'response_type': 'code',
            'scope': 'fspt-r',  # Fantasy Sports Read permission
            'language': 'en-us'
        }
        
        return f"{self.auth_base_url}?{urlencode(params)}"
    
    def start_callback_server(self) -> tuple:
        """Start local server to handle OAuth callback."""
        server = HTTPServer(('localhost', 8080), OAuthCallbackHandler)
        server.auth_code = None
        server.error = None
        
        # Start server in a separate thread
        server_thread = threading.Thread(target=server.serve_forever)
        server_thread.daemon = True
        server_thread.start()
        
        return server, server_thread
    
    def exchange_code_for_token(self, auth_code: str) -> tuple:
        """Exchange authorization code for access token."""
        # Prepare authentication header
        client_credentials = f"{self.config['yahoo']['client_id']}:{self.config['yahoo']['client_secret']}"
        encoded_credentials = base64.b64encode(client_credentials.encode()).decode()
        
        headers = {
            'Authorization': f'Basic {encoded_credentials}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'authorization_code',
            'code': auth_code,
            'redirect_uri': self.redirect_uri
        }
        
        try:
            response = requests.post(self.token_url, headers=headers, data=data)
            response.raise_for_status()
            
            token_data = response.json()
            access_token = token_data.get('access_token')
            refresh_token = token_data.get('refresh_token')
            expires_in = token_data.get('expires_in')
            
            if access_token and refresh_token:
                return access_token, refresh_token, expires_in
            else:
                raise Exception("Missing tokens in response")
                
        except requests.exceptions.RequestException as e:
            raise Exception(f"Token exchange failed: {e}")
    
    def run_oauth_flow(self) -> bool:
        """Run the complete OAuth flow."""
        print("🚀 Starting Yahoo Fantasy OAuth Setup...")
        print("=" * 50)
        
        # Validate config
        if not self.config.get('yahoo', {}).get('client_id'):
            print("❌ Missing client_id in config.yaml")
            return False
            
        if not self.config.get('yahoo', {}).get('client_secret'):
            print("❌ Missing client_secret in config.yaml")
            return False
            
        print("✅ Configuration loaded successfully")
        
        # Start local server
        print("🌐 Starting local callback server on port 8080...")
        server, server_thread = self.start_callback_server()
        
        try:
            # Generate authorization URL
            auth_url = self.get_authorization_url()
            
            print("\n📋 Opening Yahoo authorization page in your browser...")
            print(f"If it doesn't open automatically, go to: {auth_url}")
            
            # Open browser
            webbrowser.open(auth_url)
            
            # Wait for callback
            print("\n⏳ Waiting for authorization (you have 2 minutes)...")
            print("Please log in to Yahoo and authorize the application.")
            
            timeout = 120  # 2 minutes
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                if server.auth_code:
                    print("✅ Authorization code received!")
                    break
                elif server.error:
                    print(f"❌ Authorization failed: {server.error}")
                    return False
                time.sleep(1)
            else:
                print("⏰ Timeout waiting for authorization")
                return False
            
            # Exchange code for tokens
            print("🔄 Exchanging authorization code for access token...")
            
            access_token, refresh_token, expires_in = self.exchange_code_for_token(server.auth_code)
            
            print("✅ Tokens received successfully!")
            print(f"Access token expires in: {expires_in} seconds ({expires_in/3600:.1f} hours)")
            
            # Save tokens to config
            print("💾 Saving tokens to config file...")
            self._save_config(access_token, refresh_token)
            
            print("\n🎉 OAuth setup complete!")
            print("You can now use the Yahoo Fantasy API with your saved tokens.")
            
            return True
            
        except Exception as e:
            print(f"❌ OAuth flow failed: {e}")
            return False
            
        finally:
            # Cleanup
            server.shutdown()
            print("\n🧹 Cleaning up local server...")

def main():
    """Main function to run OAuth setup."""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                 Yahoo Fantasy OAuth Setup                    ║
║                                                              ║
║  This script will help you authenticate with Yahoo Fantasy  ║
║  and save your access tokens for the bot to use.           ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Check if config file exists
    try:
        with open('config.yaml', 'r') as f:
            config = yaml.safe_load(f)
            
        # Check if tokens already exist
        if config.get('yahoo', {}).get('access_token'):
            print("🤔 You already have an access token in your config.")
            response = input("Do you want to refresh it? (y/N): ").lower()
            if response != 'y':
                print("👋 Exiting. Your existing tokens are unchanged.")
                return
                
    except FileNotFoundError:
        print("❌ config.yaml file not found!")
        print("Please create a config.yaml file with your Yahoo API credentials first.")
        return
    
    # Run OAuth flow
    helper = YahooOAuthHelper()
    success = helper.run_oauth_flow()
    
    if success:
        print("\n✨ Next steps:")
        print("1. Your tokens are saved in config.yaml")
        print("2. You can now run the main Yahoo Fantasy API script")
        print("3. Test it with: python yahoo_fantasy_api.py")
    else:
        print("\n💔 Setup failed. Please check the errors above and try again.")

if __name__ == "__main__":
    main()
