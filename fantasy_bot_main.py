#!/usr/bin/env python3
"""
Fantasy Football Bot - Main Application

Continuously monitors Yahoo Fantasy league and sends Discord notifications.
"""

import asyncio
import discord
from discord.ext import commands
import yaml
from datetime import datetime, timedelta
import sqlite3
import json
import time
from typing import Dict, List, Optional, Any
import logging

# Import our token manager
from yahoo_auth_manager import YahooAPIClient

# Set up logging
import os
data_dir = '/app/data' if os.path.exists('/app/data') else './data'
os.makedirs(data_dir, exist_ok=True)
log_file = os.path.join(data_dir, 'fantasy_bot.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class FantasyFootballBot:
    def __init__(self, config_file: str = "config.yaml"):
        """Initialize the Fantasy Football Bot."""
        self.config_file = config_file
        self.config = self._load_config()
        self.discord_bot = None
        self.guild = None
        self.channels = {}
        self.is_running = False
        self.last_checked = {}
        
        # Initialize Yahoo API client with automatic token management
        self.yahoo_client = YahooAPIClient(config_file)
        
        # Initialize database
        self._init_database()
        
        # Get configurations
        self.discord_config = self.config.get('chat', {}).get('discord', {})
        self.bot_config = self.config.get('bot', {})
        self.target_league = self.bot_config.get('target_league', {})
        
        logger.info(f"Bot initialized for league: {self.target_league.get('league_name', 'Unknown')}")
    
    def _load_config(self) -> dict:
        """Load configuration from YAML file."""
        try:
            with open(self.config_file, 'r') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file {self.config_file} not found!")
    
    def _init_database(self) -> None:
        """Initialize SQLite database for tracking events."""
        # Use data directory for Docker persistence
        import os
        data_dir = '/app/data' if os.path.exists('/app/data') else './data'
        os.makedirs(data_dir, exist_ok=True)
        
        db_path = os.path.join(data_dir, 'fantasy_bot.db')
        self.db_conn = sqlite3.connect(db_path)
        cursor = self.db_conn.cursor()
        
        # Create tables for tracking processed events
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS processed_events (
                id TEXT PRIMARY KEY,
                event_type TEXT,
                league_key TEXT,
                processed_at TIMESTAMP,
                details TEXT
            )
        ''')
        
        # Check if hash column exists, add it if not (migration)
        cursor.execute("PRAGMA table_info(processed_events)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'hash' not in columns:
            logger.info("Adding hash column to processed_events table")
            cursor.execute('ALTER TABLE processed_events ADD COLUMN hash TEXT')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS player_status (
                player_id TEXT PRIMARY KEY,
                name TEXT,
                team TEXT,
                position TEXT,
                injury_status TEXT,
                last_updated TIMESTAMP
            )
        ''')
        
        # Add indexes for better performance (only if they don't exist)
        try:
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_processed_events_type_league 
                ON processed_events(event_type, league_key)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_processed_events_hash 
                ON processed_events(hash)
            ''')
        except sqlite3.OperationalError as e:
            # Indexes might fail if columns don't exist yet, that's okay
            logger.debug(f"Index creation note: {e}")
        
        self.db_conn.commit()
        logger.info(f"Database initialized at {db_path}")
    
    def _generate_event_hash(self, event_type: str, event_data: dict) -> str:
        """Generate a unique hash for an event to prevent duplicates."""
        import hashlib
        
        # Create a consistent string representation of the event
        if event_type == 'transaction':
            # For transactions, use transaction_id if available, or combine key details
            key_data = {
                'type': event_data.get('type'),
                'player_key': event_data.get('player_key'),
                'team_key': event_data.get('team_key'),
                'timestamp': event_data.get('timestamp'),
                'transaction_key': event_data.get('transaction_key')
            }
        elif event_type == 'injury':
            # For injuries, use player + status + timestamp (rounded to hour)
            timestamp = event_data.get('timestamp', '')
            # Round timestamp to hour to avoid duplicates from minor timing differences
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    rounded_timestamp = dt.replace(minute=0, second=0, microsecond=0)
                    timestamp = rounded_timestamp.isoformat()
                except:
                    pass
            
            key_data = {
                'player_name': event_data.get('player_name'),
                'status': event_data.get('status'),
                'timestamp_hour': timestamp
            }
        elif event_type == 'score_update':
            # For scores, use week + matchup details
            key_data = {
                'week': event_data.get('week'),
                'matchup_key': event_data.get('matchup_key'),
                'team_keys': sorted([event_data.get('team_a_key'), event_data.get('team_b_key')])
            }
        elif event_type == 'trade':
            # For trades, use trade_key or participating teams + timestamp
            key_data = {
                'trade_key': event_data.get('trade_key'),
                'teams': sorted(event_data.get('teams', [])),
                'status': event_data.get('status'),
                'timestamp': event_data.get('timestamp')
            }
        else:
            # Generic fallback
            key_data = event_data
        
        # Create hash from consistent string representation
        hash_string = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(hash_string.encode()).hexdigest()
    
    def _is_event_processed(self, event_hash: str) -> bool:
        """Check if an event has already been processed."""
        cursor = self.db_conn.cursor()
        cursor.execute('SELECT 1 FROM processed_events WHERE hash = ?', (event_hash,))
        return cursor.fetchone() is not None
    
    def _mark_event_processed(self, event_type: str, event_data: dict, event_hash: str) -> None:
        """Mark an event as processed to prevent future duplicates."""
        cursor = self.db_conn.cursor()
        
        # Generate a unique ID for this event
        event_id = f"{event_type}_{event_hash}_{int(time.time())}"
        league_key = self.target_league.get('league_key', '')
        
        cursor.execute('''
            INSERT OR REPLACE INTO processed_events 
            (id, event_type, league_key, processed_at, details, hash)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            event_id,
            event_type,
            league_key,
            datetime.now().isoformat(),
            json.dumps(event_data),
            event_hash
        ))
        
        self.db_conn.commit()
        logger.debug(f"Marked {event_type} event as processed: {event_hash}")
    
    def _cleanup_old_events(self, days_to_keep: int = 30) -> None:
        """Clean up old processed events to prevent database bloat."""
        cursor = self.db_conn.cursor()
        cutoff_date = (datetime.now() - timedelta(days=days_to_keep)).isoformat()
        
        cursor.execute('DELETE FROM processed_events WHERE processed_at < ?', (cutoff_date,))
        deleted_count = cursor.rowcount
        self.db_conn.commit()
        
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old processed events")
    
    async def process_event(self, event_type: str, event_data: dict, 
                           message: str, embed: Optional[discord.Embed] = None) -> bool:
        """Process an event with duplicate prevention."""
        
        # Generate hash for this event
        event_hash = self._generate_event_hash(event_type, event_data)
        
        # Check if we've already processed this event
        if self._is_event_processed(event_hash):
            logger.debug(f"Skipping duplicate {event_type} event: {event_hash}")
            return False
        
        # Send the message to Discord
        success = await self.send_discord_message(event_type, message, embed)
        
        if success:
            # Mark as processed only if Discord message was sent successfully
            self._mark_event_processed(event_type, event_data, event_hash)
            logger.info(f"Processed new {event_type} event: {event_hash}")
            return True
        else:
            logger.warning(f"Failed to send {event_type} message, not marking as processed")
            return False
    
    async def initialize_discord(self) -> bool:
        """Initialize Discord bot connection."""
        if not self.discord_config.get('enabled', False):
            logger.error("Discord is not enabled in configuration")
            return False
            
        token = self.discord_config.get('bot_token')
        if not token:
            logger.error("No Discord bot token found")
            return False
        
        try:
            # Set up Discord bot
            intents = discord.Intents.default()
            try:
                intents.message_content = True
            except AttributeError:
                pass
            intents.guilds = True
            
            self.discord_bot = commands.Bot(command_prefix='!', intents=intents)
            
            @self.discord_bot.event
            async def on_ready():
                logger.info(f'Discord bot connected as {self.discord_bot.user}')
                await self._setup_discord_channels()
                
                # Send startup notification
                await self._send_startup_notification()
                
                self.is_running = True
                logger.info("Fantasy Football Bot is now running!")
            
            # Start Discord bot in background
            asyncio.create_task(self.discord_bot.start(token))
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Discord: {e}")
            return False
    
    async def _setup_discord_channels(self) -> None:
        """Set up Discord channel references."""
        guild_id = self.discord_config.get('guild_id')
        channel_mappings = self.discord_config.get('channels', {})
        
        self.guild = self.discord_bot.get_guild(guild_id)
        if not self.guild:
            logger.error(f"Bot not in guild {guild_id}")
            return
        
        logger.info(f"Connected to Discord guild: {self.guild.name}")
        
        # Map channels
        for event_type, channel_id in channel_mappings.items():
            channel = self.guild.get_channel(channel_id)
            if channel:
                self.channels[event_type] = channel
                logger.info(f"Mapped {event_type} → #{channel.name}")
    
    async def _send_startup_notification(self) -> None:
        """Send bot startup notification to admin channel."""
        admin_channel = self.channels.get('admin')
        
        # Fallback to general if no admin channel configured
        if not admin_channel:
            for ch in self.guild.channels:
                if isinstance(ch, discord.TextChannel) and ch.name == 'general':
                    admin_channel = ch
                    break
        
        # If still no channel, use first available
        if not admin_channel and self.channels:
            admin_channel = list(self.channels.values())[0]
        
        if not admin_channel:
            logger.warning("No channel available for startup notification")
            return
        
        embed = discord.Embed(
            title="🤖 Fantasy Football Bot Started",
            description="Bot is now monitoring your league for updates!",
            color=0x00ff00,
            timestamp=datetime.now()
        )
        
        league_name = self.target_league.get('league_name', 'Unknown League')
        league_key = self.target_league.get('league_key', 'Unknown')
        
        embed.add_field(name="Target League", value=league_name, inline=True)
        embed.add_field(name="League Key", value=league_key, inline=True)
        embed.add_field(name="Status", value="🟢 Monitoring", inline=True)
        
        monitoring_positions = self.bot_config.get('roster_analysis', {}).get('monitoring_positions', [])
        if monitoring_positions:
            embed.add_field(name="Monitoring Positions", value=", ".join(monitoring_positions), inline=False)
        
        # Show configured channels
        if self.channels:
            channel_list = "\n".join([f"• {event}: #{channel.name}" for event, channel in self.channels.items()])
            embed.add_field(name="Configured Channels", value=channel_list, inline=False)
        
        try:
            await admin_channel.send(content="🚀 **Fantasy Bot Online!**", embed=embed)
            logger.info(f"Startup notification sent to #{admin_channel.name}")
        except Exception as e:
            logger.error(f"Failed to send startup notification: {e}")
    
    async def send_admin_message(self, message: str, embed: Optional[discord.Embed] = None, level: str = "info") -> bool:
        """Send administrative/debug message to admin channel."""
        admin_channel = self.channels.get('admin')
        
        # Fallback to general if no admin channel
        if not admin_channel:
            for ch in self.guild.channels:
                if isinstance(ch, discord.TextChannel) and ch.name == 'general':
                    admin_channel = ch
                    break
        
        if not admin_channel:
            return False
        
        # Color code by level
        colors = {
            'error': 0xff0000,    # Red
            'warning': 0xffaa00,  # Orange  
            'info': 0x0099ff,     # Blue
            'success': 0x00ff00   # Green
        }
        
        if embed:
            embed.color = colors.get(level, 0x0099ff)
        
        try:
            await admin_channel.send(content=message, embed=embed)
            return True
        except Exception as e:
            logger.error(f"Failed to send admin message: {e}")
            return False
    
    async def send_discord_message(self, event_type: str, message: str, embed: Optional[discord.Embed] = None) -> bool:
        """Send message to Discord channel."""
        if event_type not in self.channels:
            logger.warning(f"No channel configured for {event_type}")
            return False
        
        channel = self.channels[event_type]
        try:
            if embed:
                await channel.send(content=message, embed=embed)
            else:
                await channel.send(content=message)
            logger.info(f"Sent {event_type} message to #{channel.name}")
            return True
        except Exception as e:
            logger.error(f"Failed to send message to #{channel.name}: {e}")
            return False
    
    async def check_league_updates(self) -> None:
        """Check for league updates and send notifications."""
        league_key = self.target_league.get('league_key')
        if not league_key:
            logger.error("No target league configured")
            return
        
        logger.info(f"Checking updates for league {league_key}")
        
        # Check different types of updates
        await self._check_transactions()
        await self._check_scores()
        await self._check_trades()
    
    async def _check_transactions(self) -> None:
        """Check for new transactions (waivers, adds, drops)."""
        league_key = self.target_league.get('league_key')
        
        try:
            data = self.yahoo_client.get_league_transactions(league_key)
            if not data:
                logger.warning("No transaction data received")
                return
            
            # Parse Yahoo's transaction format and process each transaction
            transactions = self._parse_yahoo_transactions(data)
            
            for transaction in transactions:
                # Create event data for duplicate checking
                event_data = {
                    'transaction_key': transaction.get('transaction_key'),
                    'type': transaction.get('type'),
                    'player_key': transaction.get('player_key'),
                    'team_key': transaction.get('team_key'),
                    'timestamp': transaction.get('timestamp')
                }
                
                # Create Discord message
                message, embed = self._format_transaction_message(transaction)
                
                # Process with duplicate prevention
                if transaction.get('type') in ['add', 'drop', 'trade']:
                    event_type = 'waivers' if transaction.get('type') in ['add', 'drop'] else 'trades'
                    await self.process_event(event_type, event_data, message, embed)
            
            logger.info("Checked transactions - auto token refresh handled")
            
        except Exception as e:
            logger.error(f"Error checking transactions: {e}")
    
    def _parse_yahoo_transactions(self, data: dict) -> List[dict]:
        """Parse Yahoo transaction data into standardized format."""
        transactions = []
        
        try:
            # Navigate Yahoo's nested JSON structure for transactions
            # This is a simplified parser - Yahoo's actual structure is complex
            fantasy_content = data.get('fantasy_content', {})
            league = fantasy_content.get('league', {})
            
            # Handle list format if needed
            if isinstance(league, list):
                league_dict = {}
                for item in league:
                    if isinstance(item, dict):
                        league_dict.update(item)
                league = league_dict
            
            transaction_data = league.get('transactions', {})
            if isinstance(transaction_data, dict):
                for key, trans_wrapper in transaction_data.items():
                    if key.isdigit():
                        transaction = trans_wrapper.get('transaction', {})
                        if isinstance(transaction, list):
                            trans_dict = {}
                            for item in transaction:
                                if isinstance(item, dict):
                                    trans_dict.update(item)
                            transaction = trans_dict
                        
                        if transaction:
                            transactions.append(transaction)
        
        except Exception as e:
            logger.error(f"Error parsing transactions: {e}")
        
        return transactions
    
    def _format_transaction_message(self, transaction: dict) -> tuple:
        """Format transaction data into Discord message and embed."""
        trans_type = transaction.get('type', 'unknown')
        
        if trans_type == 'add':
            message = f"📋 **Waiver Claim**: {transaction.get('team_name', 'Team')} adds {transaction.get('player_name', 'Player')}"
        elif trans_type == 'drop':
            message = f"📋 **Player Drop**: {transaction.get('team_name', 'Team')} drops {transaction.get('player_name', 'Player')}"
        elif trans_type == 'trade':
            message = f"🤝 **Trade**: {transaction.get('description', 'Trade completed')}"
        else:
            message = f"📋 **Transaction**: {transaction.get('description', 'League transaction')}"
        
        embed = discord.Embed(
            title=f"📋 {trans_type.title()} Transaction",
            color=0x9932cc,
            timestamp=datetime.now()
        )
        
        embed.add_field(name="Type", value=trans_type.title(), inline=True)
        if transaction.get('team_name'):
            embed.add_field(name="Team", value=transaction.get('team_name'), inline=True)
        if transaction.get('player_name'):
            embed.add_field(name="Player", value=transaction.get('player_name'), inline=True)
        
        return message, embed
    
    async def _check_scores(self) -> None:
        """Check for score updates."""
        league_key = self.target_league.get('league_key')
        
        try:
            data = self.yahoo_client.get_league_scoreboard(league_key)
            if not data:
                logger.warning("No scoreboard data received")
                return
            
            logger.info("Checked scores - auto token refresh handled")
            
        except Exception as e:
            logger.error(f"Error checking scores: {e}")
    
    async def _check_trades(self) -> None:
        """Check for trade proposals/updates."""
        league_key = self.target_league.get('league_key')
        
        try:
            # Yahoo API doesn't have a specific trades endpoint, trades are in transactions
            data = self.yahoo_client.get_league_transactions(league_key)
            if not data:
                logger.warning("No transaction data received for trades")
                return
            
            # Filter for trade transactions specifically
            logger.info("Checked trades - auto token refresh handled")
            
        except Exception as e:
            logger.error(f"Error checking trades: {e}")
    
    async def monitoring_loop(self) -> None:
        """Main monitoring loop."""
        logger.info("Starting monitoring loop")
        
        loop_count = 0
        last_status_update = datetime.now()
        last_cleanup = datetime.now()
        
        while self.is_running:
            try:
                await self.check_league_updates()
                loop_count += 1
                
                # Send periodic status update to admin channel (every hour)
                if datetime.now() - last_status_update >= timedelta(hours=1):
                    await self._send_status_update(loop_count)
                    last_status_update = datetime.now()
                
                # Cleanup old events (daily)
                if datetime.now() - last_cleanup >= timedelta(days=1):
                    self._cleanup_old_events()
                    last_cleanup = datetime.now()
                
                # Wait 5 minutes before next check
                await asyncio.sleep(300)
                
            except KeyboardInterrupt:
                logger.info("Monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                
                # Send error notification to admin channel
                await self._send_error_notification(str(e))
                
                await asyncio.sleep(60)  # Wait 1 minute on error
    
    async def _send_status_update(self, loop_count: int) -> None:
        """Send periodic status update to admin channel."""
        embed = discord.Embed(
            title="📊 Bot Status Update",
            description="Periodic status report",
            color=0x0099ff,
            timestamp=datetime.now()
        )
        
        embed.add_field(name="Status", value="🟢 Running", inline=True)
        embed.add_field(name="Monitoring Cycles", value=str(loop_count), inline=True)
        embed.add_field(name="League", value=self.target_league.get('league_name', 'Unknown'), inline=True)
        
        # Check token status
        token_status = "🟢 Valid"
        try:
            if hasattr(self.yahoo_client.token_manager, 'is_token_expired'):
                if self.yahoo_client.token_manager.is_token_expired():
                    token_status = "🟡 Refreshing"
        except:
            token_status = "❓ Unknown"
        
        embed.add_field(name="Yahoo Token", value=token_status, inline=True)
        embed.add_field(name="Configured Channels", value=len(self.channels), inline=True)
        embed.add_field(name="Next Check", value="5 minutes", inline=True)
        
        await self.send_admin_message("📊 **Hourly Status Report**", embed, "info")
    
    async def _send_error_notification(self, error_message: str) -> None:
        """Send error notification to admin channel."""
        embed = discord.Embed(
            title="❌ Bot Error Detected",
            description="An error occurred during monitoring",
            color=0xff0000,
            timestamp=datetime.now()
        )
        
        # Truncate long error messages
        if len(error_message) > 1000:
            error_message = error_message[:1000] + "..."
        
        embed.add_field(name="Error Details", value=f"```{error_message}```", inline=False)
        embed.add_field(name="Action", value="Bot will retry in 1 minute", inline=False)
        
        await self.send_admin_message("⚠️ **Error Alert**", embed, "error")
    
    async def start(self) -> None:
        """Start the fantasy football bot."""
        logger.info("Starting Fantasy Football Bot...")
        
        # Initialize Discord
        if not await self.initialize_discord():
            logger.error("Failed to initialize Discord")
            return
        
        # Wait for Discord to be ready
        while not self.is_running:
            await asyncio.sleep(1)
        
        # Start monitoring loop
        await self.monitoring_loop()
    
    async def stop(self) -> None:
        """Stop the bot gracefully."""
        logger.info("Stopping Fantasy Football Bot...")
        
        # Send shutdown notification
        if self.is_running and self.channels:
            embed = discord.Embed(
                title="🛑 Fantasy Football Bot Stopping",
                description="Bot is shutting down gracefully",
                color=0xff6600,
                timestamp=datetime.now()
            )
            
            embed.add_field(name="Reason", value="Manual shutdown or restart", inline=True)
            embed.add_field(name="Status", value="🔴 Offline", inline=True)
            
            await self.send_admin_message("👋 **Bot Shutting Down**", embed, "warning")
            
            # Give time for message to send
            await asyncio.sleep(2)
        
        self.is_running = False
        
        if self.discord_bot:
            await self.discord_bot.close()
        
        if self.db_conn:
            self.db_conn.close()
        
        logger.info("Bot stopped")

async def main():
    """Main function to run the bot."""
    bot = FantasyFootballBot()
    
    try:
        await bot.start()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Bot failed: {e}")
    finally:
        await bot.stop()

if __name__ == "__main__":
    asyncio.run(main())
