#!/usr/bin/env python3
"""
Discord Chat Provider

Handles Discord-specific messaging for the Fantasy Football Bot.
"""

import discord
from discord.ext import commands
import asyncio
from datetime import datetime
from typing import Dict, Optional, Any
import logging

from chat_provider import ChatProvider

logger = logging.getLogger(__name__)

class DiscordProvider(ChatProvider):
    """Discord-specific chat provider implementation."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Discord provider."""
        super().__init__(config)
        self.bot = None
        self.guild = None
        self.startup_complete = False
    
    async def initialize(self) -> bool:
        """Initialize Discord bot connection."""
        if not self.is_enabled():
            logger.info("Discord provider is disabled")
            return False
            
        token = self.config.get('bot_token')
        if not token:
            logger.error("No Discord bot token found")
            return False
        
        try:
            # Set up Discord bot
            intents = discord.Intents.default()
            try:
                intents.message_content = True  # For newer discord.py versions
            except AttributeError:
                pass  # Older versions don't have this
            intents.guilds = True
            
            self.bot = commands.Bot(command_prefix='!', intents=intents)
            
            @self.bot.event
            async def on_ready():
                logger.info(f'Discord bot connected as {self.bot.user}')
                await self._setup_channels()
                self.is_connected = True
                self.startup_complete = True
                logger.info("Discord provider ready")
            
            # Start Discord bot
            asyncio.create_task(self.bot.start(token))
            
            # Wait for startup to complete
            while not self.startup_complete:
                await asyncio.sleep(0.1)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Discord: {e}")
            return False
    
    async def _setup_channels(self) -> None:
        """Set up Discord channel references."""
        guild_id = self.config.get('guild_id')
        channel_mappings = self.config.get('channels', {})
        
        if not guild_id:
            logger.error("No guild_id in Discord configuration")
            return
        
        self.guild = self.bot.get_guild(guild_id)
        if not self.guild:
            logger.error(f"Bot not in guild {guild_id}")
            return
        
        logger.info(f"Connected to Discord guild: {self.guild.name}")
        
        # Map channel types to Discord channel objects
        for event_type, channel_id in channel_mappings.items():
            channel = self.guild.get_channel(channel_id)
            if channel:
                self.channels[event_type] = channel
                logger.info(f"Mapped {event_type} → #{channel.name}")
            else:
                logger.warning(f"Channel {channel_id} not found for {event_type}")
    
    async def send_message(self, channel_type: str, message: str, **kwargs) -> bool:
        """Send a simple text message to Discord channel."""
        if not self.is_connected:
            logger.error("Discord not connected")
            return False
        
        channel = self.channels.get(channel_type)
        if not channel:
            logger.error(f"No Discord channel configured for {channel_type}")
            return False
        
        try:
            await channel.send(content=message)
            self.log_message_sent(channel_type, True)
            return True
        except discord.Forbidden:
            logger.error(f"No permission to send to #{channel.name}")
            return False
        except Exception as e:
            logger.error(f"Failed to send message to #{channel.name}: {e}")
            return False
    
    async def send_embed(self, channel_type: str, title: str, description: str, 
                        color: int = 0x0099ff, fields: Optional[Dict] = None, **kwargs) -> bool:
        """Send a rich embed message to Discord channel."""
        if not self.is_connected:
            logger.error("Discord not connected")
            return False
        
        channel = self.channels.get(channel_type)
        if not channel:
            logger.error(f"No Discord channel configured for {channel_type}")
            return False
        
        try:
            embed = discord.Embed(
                title=title,
                description=description,
                color=color,
                timestamp=datetime.now()
            )
            
            # Add fields if provided
            if fields:
                for name, value in fields.items():
                    embed.add_field(name=name, value=str(value), inline=True)
            
            # Send with optional message content
            content = kwargs.get('message', '')
            await channel.send(content=content, embed=embed)
            
            self.log_message_sent(channel_type, True)
            return True
            
        except discord.Forbidden:
            logger.error(f"No permission to send to #{channel.name}")
            return False
        except Exception as e:
            logger.error(f"Failed to send embed to #{channel.name}: {e}")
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
        """Send administrative message to admin channel."""
        msg, embed_data = self.format_admin_message(message, level, details)
        
        # Try admin channel first, fallback to general
        channel_type = 'admin'
        if 'admin' not in self.channels:
            # Find general channel as fallback
            for ch in self.guild.channels:
                if isinstance(ch, discord.TextChannel) and ch.name == 'general':
                    self.channels['admin'] = ch
                    break
            
            # If still no admin channel, use first available
            if 'admin' not in self.channels and self.channels:
                self.channels['admin'] = list(self.channels.values())[0]
        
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
        
        if self.channels:
            channel_list = ', '.join([f"#{ch.name}" for ch in self.channels.values()])
            details['Configured Channels'] = channel_list
        
        return await self.send_admin_message("🚀 Fantasy Bot Online!", "success", details)
    
    async def send_shutdown_notification(self) -> bool:
        """Send bot shutdown notification."""
        details = {
            'Reason': 'Manual shutdown or restart',
            'Status': '🔴 Offline'
        }
        
        result = await self.send_admin_message("👋 Bot Shutting Down", "warning", details)
        
        # Give time for message to send
        await asyncio.sleep(2)
        return result
    
    async def close(self) -> None:
        """Close Discord connection."""
        if self.bot and not self.bot.is_closed():
            await self.bot.close()
        self.is_connected = False
        logger.info("Discord provider closed")

# Test function
async def test_discord_provider():
    """Test Discord provider functionality."""
    config = {
        'enabled': True,
        'bot_token': 'YOUR_BOT_TOKEN',
        'guild_id': 1234567890,
        'channels': {
            'draft': 1234567891,
            'trades': 1234567892,
            'admin': 1234567893
        }
    }
    
    provider = DiscordProvider(config)
    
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
    # Run test
    asyncio.run(test_discord_provider())
