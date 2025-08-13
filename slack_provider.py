#!/usr/bin/env python3
"""
Slack Chat Provider

Handles Slack-specific messaging for the Fantasy Football Bot.
"""

import requests
import json
from datetime import datetime
from typing import Dict, Optional, Any
import logging

from chat_provider import ChatProvider

logger = logging.getLogger(__name__)

class SlackProvider(ChatProvider):
    """Slack-specific chat provider implementation."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Slack provider."""
        super().__init__(config)
        self.webhook_urls = {}
    
    async def initialize(self) -> bool:
        """Initialize Slack provider."""
        if not self.is_enabled():
            logger.info("Slack provider is disabled")
            return False
        
        # For webhook-based Slack integration, we just need to validate URLs
        webhook_url = self.config.get('webhook_url')
        channel_webhooks = self.config.get('channels', {})
        
        if webhook_url:
            # Single webhook for all channels
            for channel_type in ['draft', 'trades', 'waivers', 'scores', 'injuries', 'admin']:
                self.webhook_urls[channel_type] = webhook_url
        elif channel_webhooks:
            # Individual webhooks per channel
            self.webhook_urls = channel_webhooks
        else:
            logger.error("No Slack webhook URLs configured")
            return False
        
        # Test connection with a simple ping
        test_success = await self._test_connection()
        if test_success:
            self.is_connected = True
            logger.info("Slack provider ready")
            return True
        else:
            logger.error("Slack connection test failed")
            return False
    
    async def _test_connection(self) -> bool:
        """Test Slack connection by sending a test message."""
        if not self.webhook_urls:
            return False
        
        # Use first available webhook for testing
        test_webhook = list(self.webhook_urls.values())[0]
        
        try:
            payload = {
                "text": "🤖 Fantasy Bot connection test",
                "username": "Fantasy Bot",
                "icon_emoji": ":football:"
            }
            
            response = requests.post(test_webhook, json=payload, timeout=10)
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Slack connection test failed: {e}")
            return False
    
    async def send_message(self, channel_type: str, message: str, **kwargs) -> bool:
        """Send a simple text message to Slack channel."""
        if not self.is_connected:
            logger.error("Slack not connected")
            return False
        
        webhook_url = self.webhook_urls.get(channel_type)
        if not webhook_url:
            logger.error(f"No Slack webhook configured for {channel_type}")
            return False
        
        try:
            payload = {
                "text": message,
                "username": "Fantasy Bot",
                "icon_emoji": ":football:"
            }
            
            response = requests.post(webhook_url, json=payload, timeout=10)
            success = response.status_code == 200
            
            self.log_message_sent(channel_type, success)
            return success
            
        except Exception as e:
            logger.error(f"Failed to send Slack message to {channel_type}: {e}")
            return False
    
    async def send_embed(self, channel_type: str, title: str, description: str, 
                        color: int = 0x0099ff, fields: Optional[Dict] = None, **kwargs) -> bool:
        """Send a rich message to Slack using blocks."""
        if not self.is_connected:
            logger.error("Slack not connected")
            return False
        
        webhook_url = self.webhook_urls.get(channel_type)
        if not webhook_url:
            logger.error(f"No Slack webhook configured for {channel_type}")
            return False
        
        try:
            # Convert hex color to Slack color format
            color_hex = f"#{color:06x}"
            
            # Build Slack attachment
            attachment = {
                "color": color_hex,
                "title": title,
                "text": description,
                "ts": int(datetime.now().timestamp()),
                "footer": "Fantasy Football Bot",
                "footer_icon": ":football:"
            }
            
            # Add fields if provided
            if fields:
                attachment["fields"] = []
                for name, value in fields.items():
                    attachment["fields"].append({
                        "title": name,
                        "value": str(value),
                        "short": True
                    })
            
            payload = {
                "username": "Fantasy Bot",
                "icon_emoji": ":football:",
                "attachments": [attachment]
            }
            
            # Add optional message content
            if kwargs.get('message'):
                payload["text"] = kwargs['message']
            
            response = requests.post(webhook_url, json=payload, timeout=10)
            success = response.status_code == 200
            
            self.log_message_sent(channel_type, success)
            return success
            
        except Exception as e:
            logger.error(f"Failed to send Slack embed to {channel_type}: {e}")
            return False
    
    async def send_draft_update(self, data: Dict) -> bool:
        """Send a draft pick notification."""
        message, embed_data = self.format_draft_message(data)
        return await self.send_embed('draft', **embed_data, message=message)
    
    async def send_trade_update(self, data: Dict) -> bool:
        """Send a trade notification."""
        message, embed_data = self.format_trade_message(data)
        return await self.send_embed('trades', **embed_data, message=message)
    
    async def send_waiver_update(self, data: Dict) -> bool:
        """Send a waiver wire notification."""
        message, embed_data = self.format_waiver_message(data)
        return await self.send_embed('waivers', **embed_data, message=message)
    
    async def send_injury_update(self, data: Dict) -> bool:
        """Send an injury/news notification."""
        message, embed_data = self.format_injury_message(data)
        return await self.send_embed('injuries', **embed_data, message=message)
    
    async def send_score_update(self, data: Dict) -> bool:
        """Send a scoring update notification."""
        message, embed_data = self.format_score_message(data)
        return await self.send_embed('scores', **embed_data, message=message)
    
    async def send_admin_message(self, message: str, level: str = "info", details: Dict = None) -> bool:
        """Send administrative message."""
        msg, embed_data = self.format_admin_message(message, level, details)
        
        # Use admin channel if available, otherwise use first webhook
        channel_type = 'admin' if 'admin' in self.webhook_urls else list(self.webhook_urls.keys())[0]
        return await self.send_embed(channel_type, **embed_data, message=msg)
    
    async def send_startup_notification(self, bot_config: Dict) -> bool:
        """Send bot startup notification."""
        league_name = bot_config.get('target_league', {}).get('league_name', 'Unknown League')
        league_key = bot_config.get('target_league', {}).get('league_key', 'Unknown')
        monitoring_positions = bot_config.get('roster_analysis', {}).get('monitoring_positions', [])
        
        details = {
            'Target League': league_name,
            'League Key': league_key,
            'Status': '🟢 Monitoring'
        }
        
        if monitoring_positions:
            details['Monitoring Positions'] = ', '.join(monitoring_positions)
        
        details['Configured Channels'] = len(self.webhook_urls)
        
        return await self.send_admin_message("🚀 Fantasy Bot Online!", "success", details)
    
    async def send_shutdown_notification(self) -> bool:
        """Send bot shutdown notification."""
        details = {
            'Reason': 'Manual shutdown or restart',
            'Status': '🔴 Offline'
        }
        
        return await self.send_admin_message("👋 Bot Shutting Down", "warning", details)
    
    async def close(self) -> None:
        """Close Slack connection (nothing to close for webhooks)."""
        self.is_connected = False
        logger.info("Slack provider closed")

# Test function
async def test_slack_provider():
    """Test Slack provider functionality."""
    config = {
        'enabled': True,
        'webhook_url': 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
    }
    
    provider = SlackProvider(config)
    
    try:
        await provider.initialize()
        
        # Test various message types
        await provider.send_draft_update({
            'team_name': 'Test Team',
            'player_name': 'Test Player',
            'position': 'QB',
            'round': 1,
            'pick': 5
        })
        
        await provider.send_admin_message("Test admin message", "info", {'Test': 'Value'})
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
    finally:
        await provider.close()

if __name__ == "__main__":
    import asyncio
    # Run test
    asyncio.run(test_slack_provider())
