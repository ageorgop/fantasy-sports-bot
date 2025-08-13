#!/usr/bin/env python3
"""
Quick test to check if your config.yaml has the Discord token
"""

import yaml
import os

def test_config():
    config_file = "config.yaml"
    
    print(f"🔍 Testing config file: {config_file}")
    print(f"📁 Current directory: {os.getcwd()}")
    print(f"📂 File exists: {os.path.exists(config_file)}")
    
    if not os.path.exists(config_file):
        print("❌ config.yaml not found in current directory")
        print("📋 Files in current directory:")
        for file in os.listdir('.'):
            if file.endswith('.yaml') or file.endswith('.yml'):
                print(f"   - {file}")
        return
    
    try:
        with open(config_file, 'r') as file:
            config = yaml.safe_load(file)
            
        print(f"✅ Config file loaded successfully")
        print(f"📋 Top-level keys: {list(config.keys())}")
        
        # Check chat section
        chat_config = config.get('chat', {})
        print(f"💬 Has 'chat' section: {bool(chat_config)}")
        
        if chat_config:
            print(f"📋 Chat keys: {list(chat_config.keys())}")
            
            # Check discord section
            discord_config = chat_config.get('discord', {})
            print(f"🤖 Has 'discord' section: {bool(discord_config)}")
            
            if discord_config:
                print(f"📋 Discord keys: {list(discord_config.keys())}")
                
                # Check token
                token = discord_config.get('bot_token')
                print(f"🔑 Has bot_token: {bool(token)}")
                
                if token:
                    print(f"🔑 Token length: {len(token)}")
                    print(f"🔑 Token preview: {token[:20]}...")
                    print(f"🔑 Token is placeholder: {token == '[YOUR_BOT_TOKEN_HERE]'}")
                else:
                    print("❌ No bot_token found in discord section")
            else:
                print("❌ No discord section found in chat")
        else:
            print("❌ No chat section found in config")
            
    except Exception as e:
        print(f"❌ Error reading config: {e}")

if __name__ == "__main__":
    test_config()
