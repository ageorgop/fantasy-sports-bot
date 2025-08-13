#!/usr/bin/env python3
"""
Discord Bot Setup Helper

This script helps you set up a Discord bot, discover channels,
and configure channel mappings for the fantasy football bot.

Usage: python discord_setup.py
"""

import discord
from discord.ext import commands
import yaml
import asyncio
from typing import Dict, List, Optional

class DiscordSetupBot:
    def __init__(self, config_file: str = "config.yaml"):
        """Initialize Discord setup helper."""
        self.config_file = config_file
        self.config = self._load_config()
        self.bot = None
        self.guild = None
        
    def _load_config(self) -> dict:
        """Load configuration from YAML file."""
        try:
            with open(self.config_file, 'r') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            print(f"❌ Configuration file {self.config_file} not found!")
            return {}
    
    def _save_config(self) -> None:
        """Save configuration to YAML file."""
        with open(self.config_file, 'w') as file:
            yaml.dump(self.config, file, default_flow_style=False, sort_keys=False)
    
    async def setup_bot(self, token: str, guild_id: Optional[int] = None) -> bool:
        """Set up the Discord bot and connect to server."""
        try:
            intents = discord.Intents.default()
            # Try to set message_content intent if available (newer discord.py versions)
            try:
                intents.message_content = True
            except AttributeError:
                # Older version of discord.py, skip this intent
                pass
            intents.guilds = True
            
            self.bot = commands.Bot(command_prefix='!', intents=intents)
            
            @self.bot.event
            async def on_ready():
                print(f'✅ Bot connected as {self.bot.user}')
                
                # Find the target guild
                if guild_id:
                    self.guild = self.bot.get_guild(guild_id)
                else:
                    # If no guild specified, list available guilds
                    guilds = self.bot.guilds
                    if len(guilds) == 1:
                        self.guild = guilds[0]
                    else:
                        print(f"\n🔍 Bot is in {len(guilds)} servers:")
                        for i, guild in enumerate(guilds, 1):
                            print(f"{i}. {guild.name} (ID: {guild.id})")
                        
                        while True:
                            try:
                                choice = input(f"\nSelect server (1-{len(guilds)}): ").strip()
                                choice_num = int(choice)
                                if 1 <= choice_num <= len(guilds):
                                    self.guild = guilds[choice_num - 1]
                                    break
                                else:
                                    print(f"❌ Please enter a number between 1 and {len(guilds)}")
                            except ValueError:
                                print("❌ Please enter a valid number")
                
                if self.guild:
                    print(f"🎯 Using server: {self.guild.name}")
                    await self.discover_channels()
                else:
                    print("❌ No server selected")
                    await self.bot.close()
            
            # Start the bot (this will block)
            await self.bot.start(token)
            return True
            
        except discord.LoginFailure:
            print("❌ Invalid Discord bot token")
            return False
        except Exception as e:
            print(f"❌ Error setting up Discord bot: {e}")
            return False
    
    async def discover_channels(self) -> None:
        """Discover and list all text channels in the guild."""
        if not self.guild:
            print("❌ No guild selected")
            return
        
        # Get all text channels
        text_channels = [channel for channel in self.guild.channels 
                        if isinstance(channel, discord.TextChannel)]
        
        print(f"\n📋 Found {len(text_channels)} text channels in {self.guild.name}:")
        print("=" * 60)
        
        # Display channels with numbers
        for i, channel in enumerate(text_channels, 1):
            print(f"{i:2d}. #{channel.name}")
            if channel.topic:
                print(f"    Topic: {channel.topic}")
            print(f"    ID: {channel.id}")
            print()
        
        # Map fantasy bot events to channels
        await self.configure_channel_mappings(text_channels)
    
    async def configure_channel_mappings(self, channels: List[discord.TextChannel]) -> None:
        """Configure channel mappings for fantasy bot events."""
        print("🎯 Let's configure which channels to use for different fantasy events:")
        print("=" * 70)
        
        # Fantasy event types
        event_types = {
            'draft': {
                'name': 'Draft Updates',
                'description': 'Live draft picks, draft results',
                'suggested': ['draft', 'draft-updates', 'general']
            },
            'trades': {
                'name': 'Trades', 
                'description': 'Trade proposals, accepted/rejected trades',
                'suggested': ['trade', 'trades', 'trade-talk', 'general']
            },
            'waivers': {
                'name': 'Waiver Wire',
                'description': 'Waiver claims, free agent pickups/drops',
                'suggested': ['waiver', 'waivers', 'waiver-wire', 'moves', 'general']
            },
            'scores': {
                'name': 'Scoring Updates',
                'description': 'Live scores, weekly results, standings',
                'suggested': ['scores', 'scoring', 'results', 'general']
            },
            'injuries': {
                'name': 'NFL Injuries & News',
                'description': 'Player injuries, NFL roster moves, news',
                'suggested': ['injuries', 'injury', 'news', 'nfl-news', 'general']
            },
            'admin': {
                'name': 'Bot Admin/Debug',
                'description': 'Bot startup messages, status updates, errors',
                'suggested': ['admin', 'bot', 'debug', 'bot-status', 'general']
            }
        }
        
        channel_mappings = {}
        
        for event_key, event_info in event_types.items():
            print(f"\n🏈 {event_info['name']}")
            print(f"   {event_info['description']}")
            
            # Find suggested channels
            suggested_channels = []
            for i, channel in enumerate(channels):
                if any(suggestion in channel.name.lower() for suggestion in event_info['suggested']):
                    suggested_channels.append((i + 1, channel))
            
            if suggested_channels:
                print(f"   💡 Suggested channels:")
                for idx, channel in suggested_channels:
                    print(f"      {idx}. #{channel.name}")
            
            while True:
                try:
                    choice = input(f"   Select channel number (1-{len(channels)}) or 's' to skip: ").strip()
                    
                    if choice.lower() == 's':
                        print(f"   ⏭️  Skipping {event_info['name']}")
                        break
                    
                    choice_num = int(choice)
                    if 1 <= choice_num <= len(channels):
                        selected_channel = channels[choice_num - 1]
                        channel_mappings[event_key] = {
                            'channel_id': selected_channel.id,
                            'channel_name': selected_channel.name
                        }
                        print(f"   ✅ {event_info['name']} → #{selected_channel.name}")
                        break
                    else:
                        print(f"   ❌ Please enter a number between 1 and {len(channels)}")
                except ValueError:
                    print("   ❌ Please enter a valid number or 's' to skip")
        
        # Save configuration
        if channel_mappings:
            await self.save_discord_config(channel_mappings)
        
        print(f"\n🎉 Discord setup complete!")
        print(f"You can now run your fantasy football bot with Discord integration.")
        
        # Close the bot
        await self.bot.close()
    
    async def save_discord_config(self, channel_mappings: Dict) -> None:
        """Save Discord configuration to config file."""
        # Update Discord settings (preserve existing settings)
        if 'chat' not in self.config:
            self.config['chat'] = {}
        if 'discord' not in self.config['chat']:
            self.config['chat']['discord'] = {}
            
        # Add/update channel mappings
        if 'channels' not in self.config['chat']['discord']:
            self.config['chat']['discord']['channels'] = {}
            
        self.config['chat']['discord']['guild_id'] = self.guild.id
        self.config['chat']['discord']['guild_name'] = self.guild.name
        
        # Add channel mappings
        for event_type, channel_info in channel_mappings.items():
            self.config['chat']['discord']['channels'][event_type] = channel_info['channel_id']
        
        # Save to file
        self._save_config()
        
        print(f"\n💾 Configuration saved to {self.config_file}")
        print(f"📋 Guild: {self.guild.name} (ID: {self.guild.id})")
        print(f"📺 Configured {len(channel_mappings)} channels:")
        
        for event_type, channel_info in channel_mappings.items():
            print(f"   {event_type}: #{channel_info['channel_name']} ({channel_info['channel_id']})")

def main():
    """Main function to run Discord setup."""
    print("🤖 Fantasy Football Bot - Discord Setup")
    
    # Try to load token from config first
    setup_bot = DiscordSetupBot()
    
    print(f"🔍 Looking for token in {setup_bot.config_file}...")
    
    # Get token from config
    chat_config = setup_bot.config.get('chat', {})
    discord_config = chat_config.get('discord', {})
    token = discord_config.get('bot_token')
    
    print(f"📋 Config check:")
    print(f"   - Has 'chat' section: {bool(chat_config)}")
    print(f"   - Has 'discord' section: {bool(discord_config)}")
    print(f"   - Token found: {bool(token)}")
    if token:
        print(f"   - Token preview: {token[:20]}...")
    
    if not token or token.strip() == '' or token == '[YOUR_BOT_TOKEN_HERE]':
        print("❌ No valid token found in config")
        token = input("\nEnter your Discord bot token: ").strip()
        
        if not token:
            print("❌ No token provided. Exiting.")
            return
            
        # Save token to config
        if 'chat' not in setup_bot.config:
            setup_bot.config['chat'] = {}
        if 'discord' not in setup_bot.config['chat']:
            setup_bot.config['chat']['discord'] = {}
        
        setup_bot.config['chat']['discord']['bot_token'] = token
        setup_bot._save_config()
        print("✅ Token saved to config.yaml")
    else:
        print("✅ Found valid Discord token in config.yaml")
    
    # Optional: Get guild ID
    guild_input = input("\nEnter Discord server ID (optional, leave blank to choose): ").strip()
    guild_id = int(guild_input) if guild_input.isdigit() else None
    
    # Run the setup
    try:
        asyncio.run(setup_bot.setup_bot(token, guild_id))
    except KeyboardInterrupt:
        print("\n👋 Setup cancelled by user")
    except Exception as e:
        print(f"❌ Setup failed: {e}")

if __name__ == "__main__":
    main()
