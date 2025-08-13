#!/usr/bin/env python3
"""
Chat Provider Interface

Base interface for all chat providers (Discord, Slack, Teams, etc.)
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional, Any
import logging

logger = logging.getLogger(__name__)

class ChatProvider(ABC):
    """Abstract base class for chat providers."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize chat provider with configuration."""
        self.config = config
        self.is_connected = False
        self.channels = {}
    
    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize the chat provider connection."""
        pass
    
    @abstractmethod
    async def send_message(self, channel_type: str, message: str, **kwargs) -> bool:
        """Send a message to the specified channel type."""
        pass
    
    @abstractmethod
    async def send_embed(self, channel_type: str, title: str, description: str, 
                        color: int = 0x0099ff, fields: Optional[Dict] = None, **kwargs) -> bool:
        """Send a rich embed message."""
        pass
    
    @abstractmethod
    async def close(self) -> None:
        """Close the chat provider connection."""
        pass
    
    # Common helper methods that all providers can use
    def is_enabled(self) -> bool:
        """Check if this chat provider is enabled in configuration."""
        return self.config.get('enabled', False)
    
    def get_channel_id(self, channel_type: str) -> Optional[str]:
        """Get channel ID for a specific event type."""
        return self.channels.get(channel_type)
    
    def log_message_sent(self, channel_type: str, success: bool) -> None:
        """Log message sending result."""
        if success:
            logger.info(f"Message sent successfully to {channel_type}")
        else:
            logger.error(f"Failed to send message to {channel_type}")
    
    # Standard event type formatting
    def format_draft_message(self, data: Dict) -> tuple:
        """Format draft event data into message and embed data."""
        team_name = data.get('team_name', 'Unknown Team')
        player_name = data.get('player_name', 'Unknown Player')
        position = data.get('position', 'Unknown')
        round_num = data.get('round', 'Unknown')
        pick_num = data.get('pick', 'Unknown')
        
        message = f"🏈 **DRAFT**: {team_name} selects {player_name} ({position})"
        
        embed_data = {
            'title': '🏈 Draft Pick',
            'color': 0x00ff00,
            'fields': {
                'Team': team_name,
                'Player': f"{player_name} ({position})",
                'Pick': f"Round {round_num}, Pick {pick_num}"
            }
        }
        
        return message, embed_data
    
    def format_trade_message(self, data: Dict) -> tuple:
        """Format trade event data into message and embed data."""
        status = data.get('status', 'proposed')
        team_a = data.get('team_a', {})
        team_b = data.get('team_b', {})
        
        team_a_name = team_a.get('name', 'Team A')
        team_a_players = ', '.join(team_a.get('players', []))
        team_b_name = team_b.get('name', 'Team B')
        team_b_players = ', '.join(team_b.get('players', []))
        
        if status == 'proposed':
            message = f"📋 **TRADE PROPOSED**: {team_a_name} ↔ {team_b_name}"
            color = 0xffaa00  # Orange
            title = "📋 Trade Proposed"
        elif status == 'accepted':
            message = f"✅ **TRADE COMPLETED**: {team_a_name} ↔ {team_b_name}"
            color = 0x00ff00  # Green
            title = "✅ Trade Completed"
        else:
            message = f"❌ **TRADE REJECTED**: {team_a_name} ↔ {team_b_name}"
            color = 0xff0000  # Red
            title = "❌ Trade Rejected"
        
        embed_data = {
            'title': title,
            'color': color,
            'fields': {
                f"{team_a_name} sends": team_a_players or "Nothing",
                f"{team_b_name} sends": team_b_players or "Nothing"
            }
        }
        
        return message, embed_data
    
    def format_waiver_message(self, data: Dict) -> tuple:
        """Format waiver wire event data into message and embed data."""
        team_name = data.get('team_name', 'Unknown Team')
        action = data.get('action', 'unknown')
        player_added = data.get('player_added')
        player_dropped = data.get('player_dropped')
        
        if action == 'claim' and player_added and player_dropped:
            message = f"📋 **{team_name}** claims **{player_added}**, drops **{player_dropped}**"
            fields = {
                'Team': team_name,
                'Claimed': player_added,
                'Dropped': player_dropped
            }
        elif action == 'add' and player_added:
            message = f"➕ **{team_name}** adds **{player_added}**"
            fields = {
                'Team': team_name,
                'Added': player_added
            }
        elif action == 'drop' and player_dropped:
            message = f"➖ **{team_name}** drops **{player_dropped}**"
            fields = {
                'Team': team_name,
                'Dropped': player_dropped
            }
        else:
            message = f"📋 **{team_name}** made a roster move"
            fields = {'Team': team_name}
        
        embed_data = {
            'title': '📋 Waiver Wire',
            'color': 0x9932cc,  # Purple
            'fields': fields
        }
        
        return message, embed_data
    
    def format_injury_message(self, data: Dict) -> tuple:
        """Format injury event data into message and embed data."""
        player_name = data.get('player_name', 'Unknown Player')
        team = data.get('team', 'Unknown Team')
        position = data.get('position', 'Unknown')
        status = data.get('status', 'Unknown')
        description = data.get('description', '')
        
        message = f"🚨 **{player_name}** ({team} {position}) - {status}"
        
        # Color based on severity
        if 'out' in status.lower() or 'ir' in status.lower():
            color = 0xff0000  # Red for serious
        elif 'questionable' in status.lower() or 'doubtful' in status.lower():
            color = 0xffaa00  # Orange for moderate
        elif 'day' in status.lower():
            color = 0xffff00  # Yellow for minor
        else:
            color = 0xff0000  # Default red
        
        fields = {
            'Player': f"{player_name} ({position})",
            'Team': team,
            'Status': status
        }
        
        if description:
            fields['Details'] = description[:500]  # Truncate long descriptions
        
        embed_data = {
            'title': '🚨 NFL Injury Report',
            'color': color,
            'fields': fields
        }
        
        return message, embed_data
    
    def format_score_message(self, data: Dict) -> tuple:
        """Format scoring update data into message and embed data."""
        week = data.get('week', 'Current')
        matchups = data.get('matchups', [])
        
        message = f"📊 **Week {week} Scores Updated**"
        
        fields = {'Week': str(week)}
        
        # Add up to 5 matchups to avoid embed size limits
        for i, matchup in enumerate(matchups[:5]):
            team_a = matchup.get('team_a', {})
            team_b = matchup.get('team_b', {})
            
            team_a_name = team_a.get('name', 'Team A')
            team_a_score = team_a.get('score', 0)
            team_b_name = team_b.get('name', 'Team B')
            team_b_score = team_b.get('score', 0)
            
            matchup_text = f"{team_a_name}: {team_a_score}\n{team_b_name}: {team_b_score}"
            fields[f"Matchup {i+1}"] = matchup_text
        
        embed_data = {
            'title': '📊 Scoring Update',
            'color': 0xff6600,  # Orange
            'fields': fields
        }
        
        return message, embed_data
    
    def format_admin_message(self, message: str, level: str = "info", details: Dict = None) -> tuple:
        """Format admin/debug message."""
        # Color code by level
        colors = {
            'error': 0xff0000,    # Red
            'warning': 0xffaa00,  # Orange  
            'info': 0x0099ff,     # Blue
            'success': 0x00ff00   # Green
        }
        
        embed_data = {
            'title': f"🤖 Bot {level.title()}",
            'color': colors.get(level, 0x0099ff),
            'fields': details or {}
        }
        
        return message, embed_data
