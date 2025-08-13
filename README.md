# Fantasy Football Bot 🏈🤖

A comprehensive Discord bot that monitors Yahoo Fantasy Football leagues and provides real-time notifications for drafts, trades, waivers, scores, and NFL injury news.

## Features ✨

- **🏈 League Monitoring**: Automatic detection of Yahoo Fantasy league events
- **🤖 Discord Integration**: Rich embedded messages in dedicated channels
- **🔄 Auto Token Refresh**: Handles Yahoo OAuth token expiration automatically
- **🚫 Duplicate Prevention**: Smart deduplication prevents spam notifications
- **⚙️ Auto Configuration**: Detects league settings and configures monitoring automatically
- **🐳 Docker Ready**: Complete containerization with persistent storage
- **📊 Admin Dashboard**: Dedicated channel for bot status and error monitoring
- **💾 Data Persistence**: SQLite database for tracking events and preventing duplicates

## Quick Start 🚀

### Prerequisites

- Discord Server (with admin permissions to add bots)
- Yahoo Fantasy Football League
- Docker (recommended) or Python 3.7+

### 1. Discord Bot Setup

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application: "Fantasy Football Bot"
3. Go to "Bot" section → "Add Bot"
4. Copy the bot token (keep it secret!)
5. Enable "Message Content Intent" under "Privileged Gateway Intents"
6. Go to "OAuth2" → "URL Generator"
7. Select scopes: `bot`
8. Select permissions: Send Messages, Embed Links, Attach Files, Read Message History
9. Use the generated URL to invite the bot to your Discord server

### 2. Yahoo API Setup

1. Go to [Yahoo Developer Console](https://developer.yahoo.com/apps/)
2. Create a new application
3. Set Application Type: "Confidential Client"
4. Set API Permissions: "Fantasy Sports - Read"
5. Set Homepage URL: `http://localhost:8080`
6. Set Redirect URI: `http://localhost:8080/callback`
7. Copy your Client ID and Client Secret

### 3. Configuration

Create `config.yaml` with your credentials:

```yaml
yahoo:
  client_id: "YOUR_YAHOO_CLIENT_ID"
  client_secret: "YOUR_YAHOO_CLIENT_SECRET"
  access_token: ""  # Will be populated automatically
  refresh_token: "" # Will be populated automatically

chat:
  discord:
    enabled: true
    bot_token: "YOUR_DISCORD_BOT_TOKEN"
    # Channels will be configured automatically

# Bot configuration will be auto-generated
bot: {}
```

### 4. Initial Setup

#### Option A: Docker (Recommended)

```bash
# Make scripts executable
chmod +x run-docker.sh docker-manage.sh

# Get Yahoo OAuth token
python token_exchange.py

# Configure Discord channels
python discord_setup.py

# Configure league monitoring
python yahoo_fantasy_api.py

# Start the bot in Docker
./run-docker.sh
```

#### Option B: Direct Python

```bash
# Install dependencies
pip install -r requirements.txt

# Get Yahoo OAuth token
python token_exchange.py

# Configure Discord channels
python discord_setup.py

# Configure league monitoring
python yahoo_fantasy_api.py

# Start the bot
python fantasy_bot_main.py
```

## Detailed Setup Guide 📚

### Yahoo OAuth Authentication

1. **Get Authorization Code:**
   - Open: `https://api.login.yahoo.com/oauth2/request_auth?client_id=YOUR_CLIENT_ID&redirect_uri=oob&response_type=code&scope=fspt-r`
   - Login to Yahoo and authorize the app
   - Copy the authorization code

2. **Exchange for Access Token:**
   ```bash
   python token_exchange.py
   # Enter the authorization code when prompted
   ```

### Discord Channel Configuration

Run the channel setup wizard:
```bash
python discord_setup.py
```

This will help you map Discord channels to fantasy events:
- **Draft Updates** → `#draft` or `#draft-updates`
- **Trades** → `#trades` or `#trade-talk`
- **Waiver Wire** → `#waivers` or `#waiver-wire`
- **Scoring Updates** → `#scores` or `#scoring-updates`
- **NFL Injuries & News** → `#injuries` or `#nfl-news`
- **Bot Admin/Debug** → `#admin` or `#bot-status` (optional)

### League Configuration

Run the league analyzer to detect your league settings:
```bash
python yahoo_fantasy_api.py
```

This will:
- Discover all your Yahoo Fantasy leagues
- Let you choose which league to monitor
- Auto-detect roster positions (QB, RB, WR, etc.)
- Configure monitoring settings (2QB leagues, deep benches, etc.)
- Save the configuration automatically

## Docker Management 🐳

### Quick Commands

```bash
# Start the bot
./run-docker.sh

# View real-time logs
./docker-manage.sh logs

# Check bot status
./docker-manage.sh status

# Restart the bot
./docker-manage.sh restart

# Stop the bot
./docker-manage.sh stop

# Backup data
./docker-manage.sh backup

# Update and rebuild
./docker-manage.sh update
```

### Docker Compose (Alternative)

```bash
# Start with docker-compose
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

## File Structure 📁

```
fantasy-football-bot/
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── Dockerfile                   # Docker configuration
├── docker-compose.yml           # Docker Compose configuration
├── run-docker.sh               # Docker startup script
├── docker-manage.sh            # Docker management script
├── config.yaml                 # Bot configuration (you create this)
├── fantasy_bot_main.py         # Main bot application
├── yahoo_auth_manager.py       # Yahoo OAuth token management
├── yahoo_fantasy_api.py        # Yahoo API integration and setup
├── discord_setup.py            # Discord channel configuration
├── token_exchange.py           # Yahoo OAuth token exchange
├── oauth_helper.py             # OAuth setup helper
├── simple_discord_test.py      # Discord connection test
├── config_test.py              # Configuration validation
├── injury_tracker_example.py   # Example injury tracking integration
├── data/                       # Persistent data (created automatically)
│   ├── fantasy_bot.db          # SQLite database
│   └── fantasy_bot.log         # Application logs
└── backups/                    # Backup directory (created when needed)
```

## Configuration Reference ⚙️

### Complete config.yaml Example

```yaml
yahoo:
  client_id: "dj0yJmk9..."
  client_secret: "a242799dc9..."
  access_token: "a4AUMtyb4RqP..."  # Auto-populated
  refresh_token: "ACx6mmj8..."     # Auto-populated

chat:
  discord:
    enabled: true
    bot_token: "MTQwNDYxNTk0..."
    guild_id: 1391861493582135357
    guild_name: "Your Discord Server"
    channels:
      draft: 1391861983275384842
      trades: 1404625798492721284
      waivers: 1404625877312082062
      scores: 1404625965597986978
      injuries: 1404626102344745011
      admin: 1404626102344745012  # Optional

bot:
  target_league:
    league_key: "461.l.20079"
    league_name: "Your League Name"
    season: "2025"
    num_teams: 10
    game_code: "nfl"
  
  roster_analysis:
    positions:
      QB: 1
      RB: 2
      WR: 2
      TE: 1
      FLEX: 1
      K: 1
      DEF: 1
      BN: 7
    monitoring_positions: ["QB", "RB", "WR", "TE", "K", "D/ST"]
    qb_emphasis: "standard"      # "standard" or "high" (for 2QB leagues)
    depth_monitoring: "deep"     # "standard" or "deep" (for large rosters)
  
  notifications:
    player_scope: "all_league_players"  # "all_nfl", "all_league_players", "rostered_only"
    
    positions:
      offensive_skill: ["QB", "RB", "WR", "TE"]
      kickers: ["K"]
      team_defense: ["D/ST"]
      offensive_line: []
      individual_defensive: []  # For IDP leagues: ["LB", "CB", "S", "DE", "DT"]
    
    injury_severity:
      enabled_levels:
        - "day_to_day"
        - "questionable"
        - "doubtful"
        - "out"
        - "injured_reserve"
      minimum_threshold: "all"
    
    content:
      include_facts: true
      include_analysis: false
      include_practice_reports: true
      include_coach_comments: false
```

## Features Deep Dive 🔍

### Automatic Token Management

The bot automatically handles Yahoo OAuth token refresh:
- Tokens refresh 5 minutes before expiration
- Failed requests automatically retry with fresh tokens
- No manual intervention required for long-running bots

### Duplicate Prevention

Smart deduplication system prevents spam:
- Events are hashed based on key identifying information
- Database tracks all processed events
- Same injury reported by multiple sources = single notification
- Automatic cleanup of old events (30+ days)

### Discord Integration

Rich Discord messages with:
- Color-coded embeds based on event type/severity
- Dedicated channels for different event types
- Admin channel for bot status and errors
- Formatted tables and fields for easy reading

### League Auto-Detection

Automatically detects and configures:
- **2QB Leagues**: Enhanced QB injury monitoring
- **Deep Rosters**: Monitors backup players
- **IDP Leagues**: Individual defensive player tracking
- **Custom Positions**: Handles non-standard roster formats

## Monitoring & Maintenance 🔧

### Log Management

```bash
# View recent logs
./docker-manage.sh logs

# Check log file size
ls -lh data/fantasy_bot.log

# Backup before log rotation
./docker-manage.sh backup
```

### Database Management

```bash
# Check database size
ls -lh data/fantasy_bot.db

# Backup database
./docker-manage.sh backup

# View processed events (advanced)
sqlite3 data/fantasy_bot.db "SELECT * FROM processed_events ORDER BY processed_at DESC LIMIT 10;"
```

### Bot Health Monitoring

The bot provides:
- **Hourly status updates** in admin channel
- **Error notifications** with details
- **Startup/shutdown messages**
- **Docker health checks**

## Troubleshooting 🛠️

### Common Issues

**1. Yahoo Token Expired**
```bash
# Refresh token manually
python token_exchange.py
```

**2. Discord Bot Not Responding**
```bash
# Check bot permissions in Discord server
# Restart the container
./docker-manage.sh restart
```

**3. Missing Notifications**
```bash
# Check logs for errors
./docker-manage.sh logs

# Verify league configuration
python yahoo_fantasy_api.py
```

**4. Database Issues**
```bash
# Backup current data
./docker-manage.sh backup

# Reset database (nuclear option)
rm data/fantasy_bot.db
./docker-manage.sh restart
```

### Debug Mode

Enable debug logging by editing the bot code:
```python
logging.basicConfig(level=logging.DEBUG)
```

### Test Components

```bash
# Test Discord connection
python simple_discord_test.py

# Test Yahoo API
python config_test.py

# Test configuration
python yahoo_fantasy_api.py
```

## Customization 🎨

### Adding New Event Types

1. Add event type to `discord_setup.py`
2. Implement parser in `fantasy_bot_main.py`
3. Add duplicate prevention logic
4. Update configuration templates

### Custom News Sources

See `injury_tracker_example.py` for integrating:
- Twitter monitoring
- RSS feeds
- Custom APIs
- Web scraping

### Message Formatting

Customize Discord embeds in:
- `_format_transaction_message()`
- `_format_injury_message()`
- `_send_startup_notification()`

## Security Considerations 🔒

- **Never commit** `config.yaml` to version control
- **Use environment variables** for production deployments
- **Regularly rotate** Discord bot tokens
- **Monitor bot permissions** in Discord
- **Backup configurations** before updates

## API Rate Limits ⚡

- **Yahoo API**: ~1000 requests/hour per app
- **Discord API**: 50 requests/second per bot
- **Bot polling**: 5-minute intervals (configurable)

## Contributing 🤝

1. Fork the repository
2. Create a feature branch
3. Test thoroughly with your own league
4. Submit a pull request

## Support 💬

- Check logs: `./docker-manage.sh logs`
- Verify configuration: `python config_test.py`
- Test components individually
- Review Discord bot permissions

## License 📄

This project is open source. Feel free to modify and distribute.

---

**Happy Fantasy Football! 🏈**

*Built with ❤️ for fantasy football enthusiasts*
