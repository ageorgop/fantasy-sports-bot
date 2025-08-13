#!/usr/bin/env python3
"""
Yahoo OAuth Token Manager

Handles automatic token refresh for Yahoo Fantasy API access.
"""

import requests
import base64
import yaml
import time
from datetime import datetime, timedelta
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)

class YahooTokenManager:
    def __init__(self, config_file: str = "config.yaml"):
        """Initialize Yahoo token manager."""
        self.config_file = config_file
        self.config = self._load_config()
        self.yahoo_config = self.config.get('yahoo', {})
        
        # Token expiry tracking
        self.token_expires_at = None
        self.refresh_buffer = 300  # Refresh 5 minutes before expiry
        
        # Calculate current token expiry if we have one
        self._calculate_token_expiry()
    
    def _load_config(self) -> dict:
        """Load configuration from YAML file."""
        try:
            with open(self.config_file, 'r') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file {self.config_file} not found!")
    
    def _save_config(self) -> None:
        """Save configuration back to YAML file."""
        with open(self.config_file, 'w') as file:
            yaml.dump(self.config, file, default_flow_style=False, sort_keys=False)
    
    def _calculate_token_expiry(self) -> None:
        """Calculate when the current token expires."""
        # Yahoo tokens typically last 1 hour (3600 seconds)
        # We'll estimate based on when we might have gotten the token
        # This is imperfect, but refresh_token_if_needed() will handle errors
        
        access_token = self.yahoo_config.get('access_token')
        if access_token:
            # Assume token was issued recently if we don't have exact time
            # The real check happens when we make API calls and get 401 errors
            self.token_expires_at = datetime.now() + timedelta(hours=1)
            logger.info(f"Estimated token expiry: {self.token_expires_at}")
    
    def is_token_expired(self) -> bool:
        """Check if current token is expired or about to expire."""
        if not self.token_expires_at:
            return True
        
        # Consider token expired if it expires within the buffer time
        return datetime.now() >= (self.token_expires_at - timedelta(seconds=self.refresh_buffer))
    
    def refresh_access_token(self) -> bool:
        """Refresh the access token using the refresh token."""
        refresh_token = self.yahoo_config.get('refresh_token')
        client_id = self.yahoo_config.get('client_id')
        client_secret = self.yahoo_config.get('client_secret')
        
        if not all([refresh_token, client_id, client_secret]):
            logger.error("Missing required credentials for token refresh")
            return False
        
        # Prepare authentication header
        client_credentials = f"{client_id}:{client_secret}"
        encoded_credentials = base64.b64encode(client_credentials.encode()).decode()
        
        headers = {
            'Authorization': f'Basic {encoded_credentials}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'refresh_token',
            'refresh_token': refresh_token
        }
        
        token_url = "https://api.login.yahoo.com/oauth2/get_token"
        
        try:
            logger.info("Refreshing Yahoo access token...")
            response = requests.post(token_url, headers=headers, data=data)
            
            if response.status_code == 200:
                token_data = response.json()
                
                new_access_token = token_data.get('access_token')
                new_refresh_token = token_data.get('refresh_token')
                expires_in = token_data.get('expires_in', 3600)
                
                if new_access_token:
                    # Update config with new tokens
                    self.yahoo_config['access_token'] = new_access_token
                    
                    # Update refresh token if provided (some OAuth implementations provide new ones)
                    if new_refresh_token:
                        self.yahoo_config['refresh_token'] = new_refresh_token
                    
                    # Save to file
                    self.config['yahoo'] = self.yahoo_config
                    self._save_config()
                    
                    # Update expiry time
                    self.token_expires_at = datetime.now() + timedelta(seconds=expires_in)
                    
                    logger.info(f"✅ Token refreshed successfully. Expires at: {self.token_expires_at}")
                    return True
                else:
                    logger.error("No access token in refresh response")
                    return False
            else:
                logger.error(f"Token refresh failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Token refresh exception: {e}")
            return False
    
    def get_valid_access_token(self) -> Optional[str]:
        """Get a valid access token, refreshing if necessary."""
        # First, try refreshing if we think it's expired
        if self.is_token_expired():
            logger.info("Token appears to be expired, attempting refresh...")
            if not self.refresh_access_token():
                logger.error("Failed to refresh expired token")
                return None
        
        return self.yahoo_config.get('access_token')
    
    def handle_401_error(self) -> Optional[str]:
        """Handle 401 authentication error by refreshing token."""
        logger.warning("Received 401 error - attempting token refresh...")
        
        if self.refresh_access_token():
            return self.yahoo_config.get('access_token')
        else:
            logger.error("Failed to refresh token after 401 error")
            return None
    
    def make_authenticated_request(self, url: str, params: Optional[Dict] = None, max_retries: int = 2) -> Optional[Dict]:
        """Make an authenticated request to Yahoo API with automatic token refresh."""
        if params is None:
            params = {}
        
        # Ensure we have format=json
        params.setdefault('format', 'json')
        
        for attempt in range(max_retries + 1):
            # Get valid token
            access_token = self.get_valid_access_token()
            if not access_token:
                logger.error("No valid access token available")
                return None
            
            # Make request
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            try:
                response = requests.get(url, headers=headers, params=params)
                
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 401:
                    # Token expired, try to refresh
                    logger.warning(f"Attempt {attempt + 1}: Token expired, refreshing...")
                    new_token = self.handle_401_error()
                    if not new_token:
                        logger.error("Failed to refresh token")
                        return None
                    # Continue to next attempt with new token
                    continue
                else:
                    logger.error(f"Yahoo API error: {response.status_code} - {response.text}")
                    return None
                    
            except Exception as e:
                logger.error(f"Request exception: {e}")
                return None
        
        logger.error(f"Failed after {max_retries + 1} attempts")
        return None

# Integration with the main bot
class YahooAPIClient:
    def __init__(self, config_file: str = "config.yaml"):
        """Initialize Yahoo API client with automatic token management."""
        self.token_manager = YahooTokenManager(config_file)
        self.base_url = "https://fantasysports.yahooapis.com/fantasy/v2"
    
    def get_league_transactions(self, league_key: str) -> Optional[Dict]:
        """Get league transactions with automatic token refresh."""
        url = f"{self.base_url}/league/{league_key}/transactions"
        return self.token_manager.make_authenticated_request(url)
    
    def get_league_scoreboard(self, league_key: str, week: Optional[int] = None) -> Optional[Dict]:
        """Get league scoreboard with automatic token refresh."""
        url = f"{self.base_url}/league/{league_key}/scoreboard"
        params = {}
        if week:
            params['week'] = week
        return self.token_manager.make_authenticated_request(url, params)
    
    def get_league_settings(self, league_key: str) -> Optional[Dict]:
        """Get league settings with automatic token refresh."""
        url = f"{self.base_url}/league/{league_key}/settings"
        return self.token_manager.make_authenticated_request(url)
    
    def get_league_standings(self, league_key: str) -> Optional[Dict]:
        """Get league standings with automatic token refresh."""
        url = f"{self.base_url}/league/{league_key}/standings"
        return self.token_manager.make_authenticated_request(url)
    
    def get_team_roster(self, team_key: str, week: Optional[int] = None) -> Optional[Dict]:
        """Get team roster with automatic token refresh."""
        url = f"{self.base_url}/team/{team_key}/roster"
        params = {}
        if week:
            params['week'] = week
        return self.token_manager.make_authenticated_request(url, params)

# Test function
def test_token_manager():
    """Test the token manager functionality."""
    manager = YahooTokenManager()
    
    print("🔍 Testing Yahoo Token Manager")
    print(f"Current token expires at: {manager.token_expires_at}")
    print(f"Is token expired? {manager.is_token_expired()}")
    
    # Test API client
    client = YahooAPIClient()
    
    # Try to get some data
    print("\n🧪 Testing API request...")
    # You'd replace this with your actual league key
    league_key = "461.l.20079"  # Your 2025 league
    
    settings = client.get_league_settings(league_key)
    if settings:
        print("✅ Successfully retrieved league settings!")
        print(f"League data keys: {list(settings.keys())}")
    else:
        print("❌ Failed to retrieve league settings")

if __name__ == "__main__":
    test_token_manager()
