#!/usr/bin/env python3
"""
Simple Discord Test - Just test Discord messaging without Yahoo API
"""

import discord
from discord.ext import commands
import yaml
import asyncio
from datetime import datetime

async def test_discord_simple():
    """Simple test of Discord bot functionality."""
    
    print("🤖 Simple Discord Bot Test")
    print("=" * 40)
    
    # Load config
    try:
        with open('config.yaml', 'r') as file:
            config = yaml.safe_load(file)
    except FileNotFoundError:
        print("❌ config.yaml not found")
        return
    
    # Get Discord config
    discord_config = config.get('chat', {}).get('discord', {})
    if not discord_config.get('enabled'):
        print("❌ Discord not enabled in config")
        return
        
    token = discord_config.get('bot_token')
    if not token:
        print("❌ No Discord token found")
        return
        
    guild_id = discord_config.get('guild_id')
    channels_config = discord_config.get('channels', {})
    
    print(f"✅ Found Discord config:")
    print(f"   Guild ID: {guild_id}")
    print(f"   Channels: {len(channels_config)}")
    print(f"   Token: {token[:20]}...")
    
    # Set up bot
    intents = discord.Intents.default()
    try:
        intents.message_content = True
    except AttributeError:
        pass
    intents.guilds = True
    
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        print(f'\n🎯 Bot connected as {bot.user}')
        
        # Find guild
        guild = bot.get_guild(guild_id)
        if not guild:
            print(f"❌ Guild {guild_id} not found")
            available_guilds = [f"{g.name} (ID: {g.id})" for g in bot.guilds]
            print(f"Available guilds: {available_guilds}")
            await bot.close()
            return
            
        print(f"✅ Connected to guild: {guild.name}")
        
        # Map channels
        channels = {}
        for event_type, channel_id in channels_config.items():
            channel = guild.get_channel(channel_id)
            if channel:
                channels[event_type] = channel
                print(f"   ✅ {event_type} → #{channel.name}")
            else:
                print(f"   ❌ {event_type} → Channel {channel_id} not found")
        
        print(f"\n📤 Sending test messages...")
        
        # Send startup message to general or first channel
        general_channel = None
        for ch in guild.channels:
            if isinstance(ch, discord.TextChannel) and ch.name == 'general':
                general_channel = ch
                break
        
        if not general_channel and channels:
            general_channel = list(channels.values())[0]
            
        if general_channel:
            startup_embed = discord.Embed(
                title="🤖 Fantasy Football Bot Test",
                description="Testing Discord integration!",
                color=0x00ff00,
                timestamp=datetime.now()
            )
            
            startup_embed.add_field(name="Status", value="🟢 Connected", inline=True)
            startup_embed.add_field(name="Guild", value=guild.name, inline=True)
            startup_embed.add_field(name="Channels", value=len(channels), inline=True)
            
            try:
                await general_channel.send(content="🚀 **Bot Test Started!**", embed=startup_embed)
                print(f"   ✅ Startup message sent to #{general_channel.name}")
            except Exception as e:
                print(f"   ❌ Failed to send startup message: {e}")
        
        # Send test message to each configured channel
        for event_type, channel in channels.items():
            test_embed = discord.Embed(
                title=f"🧪 {event_type.title()} Test",
                description=f"This is a test message for the {event_type} event type.",
                color=0x0099ff,
                timestamp=datetime.now()
            )
            
            test_embed.add_field(name="Event Type", value=event_type, inline=True)
            test_embed.add_field(name="Channel", value=f"#{channel.name}", inline=True)
            test_embed.add_field(name="Test Status", value="✅ Working", inline=True)
            
            try:
                await channel.send(content=f"🧪 **{event_type.title()} Test Message**", embed=test_embed)
                print(f"   ✅ Test message sent to #{channel.name} ({event_type})")
                await asyncio.sleep(1)  # Delay to avoid rate limiting
            except discord.Forbidden:
                print(f"   ❌ No permission to send to #{channel.name}")
            except Exception as e:
                print(f"   ❌ Error sending to #{channel.name}: {e}")
        
        # Send completion message
        if general_channel:
            completion_embed = discord.Embed(
                title="✅ Test Complete",
                description="Discord integration test finished successfully!",
                color=0x00ff00,
                timestamp=datetime.now()
            )
            
            completion_embed.add_field(name="Channels Tested", value=len(channels), inline=True)
            completion_embed.add_field(name="Bot Status", value="🟢 Ready", inline=True)
            
            try:
                await general_channel.send(content="🎉 **Test Completed!**", embed=completion_embed)
                print(f"   ✅ Completion message sent")
            except Exception as e:
                print(f"   ❌ Failed to send completion message: {e}")
        
        print(f"\n🎉 Discord test completed!")
        await bot.close()
    
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Discord bot failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_discord_simple())
