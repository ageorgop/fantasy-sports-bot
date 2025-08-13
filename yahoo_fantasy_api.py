import requests
import json
from typing import Dict, List, Optional
import yaml
from requests_oauthlib import OAuth2Session
from urllib.parse import urlencode
import datetime

class YahooFantasyAPI:
    def __init__(self, config_file: str = "config.yaml"):
        """Initialize Yahoo Fantasy API client with configuration."""
        self.config_file = config_file  # Store the config file path
        self.config = self._load_config(config_file)
        self.base_url = "https://fantasysports.yahooapis.com/fantasy/v2"
        self.access_token = None
        self.session = None
        
    def _load_config(self, config_file: str) -> Dict:
        """Load configuration from YAML file."""
        try:
            with open(config_file, 'r') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file {config_file} not found")
    
    def authenticate(self) -> bool:
        """Authenticate with Yahoo API using OAuth 2.0."""
        try:
            # If you have a saved access token, load it
            if 'access_token' in self.config['yahoo']:
                self.access_token = self.config['yahoo']['access_token']
                self.session = requests.Session()
                self.session.headers.update({
                    'Authorization': f'Bearer {self.access_token}',
                    'Content-Type': 'application/json'
                })
                return True
            else:
                print("No access token found. You'll need to complete OAuth flow.")
                return False
        except Exception as e:
            print(f"Authentication failed: {e}")
            return False
    
    def get_user_leagues(self, game_key: str = "nfl") -> Optional[Dict]:
        """Get all leagues for the authenticated user."""
        if not self.session:
            print("Not authenticated. Call authenticate() first.")
            return None
            
        try:
            # Updated URL format for current API
            url = f"{self.base_url}/users;use_login=1/games;game_keys={game_key}/leagues"
            
            # Add format parameter to get JSON instead of XML
            params = {'format': 'json'}
            
            print(f"🌐 Requesting: {url}")
            response = self.session.get(url, params=params)
            
            print(f"📡 Status: {response.status_code}")
            print(f"📋 Content-Type: {response.headers.get('content-type', 'unknown')}")
            
            if response.status_code == 200:
                # Yahoo might still return XML even with format=json
                content_type = response.headers.get('content-type', '')
                
                if 'json' in content_type:
                    return response.json()
                else:
                    # Return the XML as text for now - we can parse it later
                    print("📄 Received XML response:")
                    return {"xml_content": response.text}
            else:
                print(f"❌ Request failed: {response.status_code}")
                print(f"Response: {response.text}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Error fetching user leagues: {e}")
            return None
    
    def get_league_settings(self, league_key: str) -> Optional[Dict]:
        """Get league settings including roster positions and scoring."""
        if not self.session:
            print("Not authenticated. Call authenticate() first.")
            return None
            
        try:
            url = f"{self.base_url}/league/{league_key}/settings"
            params = {'format': 'json'}
            
            print(f"🔍 Fetching league settings: {url}")
            response = self.session.get(url, params=params)
            
            print(f"📡 Settings status: {response.status_code}")
            print(f"📋 Settings content-type: {response.headers.get('content-type', 'unknown')}")
            
            if response.status_code == 200:
                content_type = response.headers.get('content-type', '')
                
                if 'json' in content_type:
                    return response.json()
                else:
                    print("📄 Received XML settings response:")
                    print(f"First 200 chars: {response.text[:200]}")
                    # Try to parse JSON anyway in case the content-type is wrong
                    try:
                        return response.json()
                    except:
                        return {"xml_content": response.text}
            else:
                print(f"❌ Settings request failed: {response.status_code}")
                print(f"Response: {response.text}")
                return None
                
        except json.JSONDecodeError as e:
            print(f"Error parsing league settings JSON: {e}")
            print(f"Raw response: {response.text[:200]}")
            return None
        except requests.exceptions.RequestException as e:
            print(f"Error fetching league settings: {e}")
            return None
    
    def get_league_roster_positions(self, league_key: str) -> Optional[Dict[str, int]]:
        """Extract roster positions from league settings."""
        settings = self.get_league_settings(league_key)
        if not settings:
            print("❌ No settings data received")
            return None
            
        try:
            if 'xml_content' in settings:
                print("📄 League settings returned XML - would need XML parsing")
                # For now, return a default configuration
                return {
                    'QB': 1, 'RB': 2, 'WR': 2, 'TE': 1, 
                    'FLEX': 1, 'K': 1, 'D/ST': 1, 'BN': 6
                }
                
            # Navigate Yahoo's nested JSON structure
            fantasy_content = settings.get('fantasy_content', {})
            league_data = fantasy_content.get('league', {})
            
            print(f"🔍 Debug - league_data type: {type(league_data)}")
            
            # Handle case where league data might be a list (like user data was)
            if isinstance(league_data, list):
                print("📋 League data is a list, converting to dict...")
                league_dict = {}
                for item in league_data:
                    if isinstance(item, dict):
                        league_dict.update(item)
                league_data = league_dict
                print(f"✅ Converted league_data keys: {list(league_data.keys())}")
            
            # Get settings section
            settings_data = league_data.get('settings', {})
            print(f"🔍 Debug - settings_data type: {type(settings_data)}")
            
            if isinstance(settings_data, list):
                print("📋 Settings data is a list, converting to dict...")
                settings_dict = {}
                for item in settings_data:
                    if isinstance(item, dict):
                        settings_dict.update(item)
                settings_data = settings_dict
                print(f"✅ Converted settings_data keys: {list(settings_data.keys())}")
            
            # Get roster positions
            roster_positions_data = settings_data.get('roster_positions', {})
            print(f"🔍 Debug - roster_positions_data type: {type(roster_positions_data)}")
            
            if isinstance(roster_positions_data, list):
                # Sometimes roster_positions itself is a list
                roster_position_list = roster_positions_data
            else:
                roster_position_list = roster_positions_data.get('roster_position', [])
            
            print(f"🔍 Found {len(roster_position_list)} roster positions")
            
            # Debug: show first few roster positions
            if roster_position_list:
                print(f"📋 First roster position: {roster_position_list[0]}")
            
            positions = {}
            for position_wrapper in roster_position_list:
                if isinstance(position_wrapper, dict):
                    # Extract the actual position data from the wrapper
                    position = position_wrapper.get('roster_position', position_wrapper)
                    if isinstance(position, dict):
                        pos_type = position.get('position')
                        pos_count = int(position.get('count', 0))
                        if pos_type:
                            positions[pos_type] = pos_count
                        
            if positions:
                print(f"✅ Found roster positions: {positions}")
                return positions
            else:
                print("⚠️  No roster positions found in settings")
                print("📊 Returning default fantasy positions")
                return {
                    'QB': 1, 'RB': 2, 'WR': 2, 'TE': 1, 
                    'FLEX': 1, 'K': 1, 'D/ST': 1, 'BN': 6
                }
                    
        except (KeyError, ValueError) as e:
            print(f"Error parsing roster positions: {e}")
            print("📊 Returning default fantasy positions")
            return {
                'QB': 1, 'RB': 2, 'WR': 2, 'TE': 1, 
                'FLEX': 1, 'K': 1, 'D/ST': 1, 'BN': 6
            }
        except Exception as e:
            print(f"🐛 Unexpected error parsing roster positions: {e}")
            print("📊 Returning default fantasy positions")
            return {
                'QB': 1, 'RB': 2, 'WR': 2, 'TE': 1, 
                'FLEX': 1, 'K': 1, 'D/ST': 1, 'BN': 6
            }
    
    def get_league_scoring_settings(self, league_key: str) -> Optional[Dict]:
        """Extract scoring settings from league."""
        settings = self.get_league_settings(league_key)
        if not settings:
            return None
            
        try:
            if 'xml_content' in settings:
                print("📄 Scoring settings returned XML")
                return {'scoring_type': 'standard', 'stat_modifiers': {}}
                
            fantasy_content = settings.get('fantasy_content', {})
            league_data = fantasy_content.get('league', {})
            
            # Handle case where league data might be a list
            if isinstance(league_data, list):
                league_dict = {}
                for item in league_data:
                    if isinstance(item, dict):
                        league_dict.update(item)
                league_data = league_dict
            
            # Get settings section
            settings_data = league_data.get('settings', {})
            
            if isinstance(settings_data, list):
                settings_dict = {}
                for item in settings_data:
                    if isinstance(item, dict):
                        settings_dict.update(item)
                settings_data = settings_dict
                
            scoring_type = settings_data.get('scoring_type')
            stat_categories = settings_data.get('stat_categories', {})
            
            # Handle stat_categories if it's a list
            if isinstance(stat_categories, list):
                stat_list = stat_categories
            else:
                stat_list = stat_categories.get('stat', [])
            
            scoring_settings = {
                'scoring_type': scoring_type,
                'stat_modifiers': {}
            }
            
            for stat in stat_list:
                if isinstance(stat, dict):
                    stat_id = stat.get('stat_id')
                    modifier = stat.get('value', 0)
                    if stat_id and modifier:
                        scoring_settings['stat_modifiers'][stat_id] = float(modifier)
                        
            return scoring_settings
            
        except (KeyError, ValueError) as e:
            print(f"Error parsing scoring settings: {e}")
            return {'scoring_type': 'standard', 'stat_modifiers': {}}
        except Exception as e:
            print(f"🐛 Unexpected error parsing scoring settings: {e}")
            return {'scoring_type': 'standard', 'stat_modifiers': {}}

    def parse_leagues_from_response(self, response_data: Dict, game_key: str) -> List[Dict]:
        """Parse league information from Yahoo API response."""
        leagues = []
        
        try:
            if 'xml_content' in response_data:
                print("📄 Received XML - would need XML parsing")
                return leagues
                
            # Handle JSON response - Yahoo's structure is complex with mixed lists/dicts
            fantasy_content = response_data.get('fantasy_content', {})
            users = fantasy_content.get('users', {})
            
            # Navigate Yahoo's nested structure
            if isinstance(users, dict) and '0' in users:
                user_data = users['0']['user']
                
                # user_data is a list, find the games entry
                games_data = None
                for item in user_data:
                    if isinstance(item, dict) and 'games' in item:
                        games_data = item['games']
                        break
                
                if games_data and '0' in games_data:
                    game_data = games_data['0']['game']
                    
                    # game_data is also a list, find the leagues entry
                    leagues_data = None
                    for item in game_data:
                        if isinstance(item, dict) and 'leagues' in item:
                            leagues_data = item['leagues']
                            break
                    
                    if leagues_data:
                        # Process each league
                        for key, league_wrapper in leagues_data.items():
                            if key.isdigit():  # League entries are numbered
                                league_info = league_wrapper.get('league', [])
                                
                                # league_info is a list, convert to dict
                                league_dict = {}
                                for item in league_info:
                                    if isinstance(item, dict):
                                        league_dict.update(item)
                                
                                if league_dict:
                                    leagues.append({
                                        'league_key': league_dict.get('league_key'),
                                        'name': league_dict.get('name'),
                                        'season': league_dict.get('season'),
                                        'game_code': league_dict.get('code'),
                                        'is_finished': league_dict.get('is_finished', '0') == '1',
                                        'current_week': league_dict.get('current_week'),
                                        'start_week': league_dict.get('start_week'),
                                        'end_week': league_dict.get('end_week'),
                                        'num_teams': league_dict.get('num_teams'),
                                        'draft_status': league_dict.get('draft_status'),
                                        'league_type': league_dict.get('league_type'),
                                        'is_game_over': league_dict.get('is_game_over', '0') == '1',
                                        'is_offseason': league_dict.get('is_offseason', '0') == '1'
                                    })
                                    
        except Exception as e:
            print(f"🐛 Debug - Error parsing league data: {e}")
            print(f"🔍 Debug - Response structure: {type(response_data)}")
            
            # Let's debug the structure
            if 'fantasy_content' in response_data:
                fc = response_data['fantasy_content']
                print(f"fantasy_content type: {type(fc)}")
                
                if 'users' in fc:
                    users = fc['users']
                    print(f"users type: {type(users)}")
                    
                    if '0' in users:
                        user = users['0']['user']
                        print(f"user type: {type(user)}")
                        print(f"user content: {user}")
            
        return leagues
    
    def get_all_available_games(self) -> Optional[Dict]:
        """Get all available games for the authenticated user."""
        if not self.session:
            print("Not authenticated. Call authenticate() first.")
            return None
            
        try:
            url = f"{self.base_url}/users;use_login=1/games"
            params = {'format': 'json'}
            
            print(f"🔍 Fetching all available games...")
            response = self.session.get(url, params=params)
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Failed to fetch games: {response.status_code}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Error fetching available games: {e}")
            return None
    
    def find_current_nfl_games(self) -> List[str]:
        """Find all available NFL game keys."""
        games_response = self.get_all_available_games()
        if not games_response:
            return []
            
        nfl_games = []
        try:
            fantasy_content = games_response.get('fantasy_content', {})
            users = fantasy_content.get('users', {})
            
            if isinstance(users, dict) and '0' in users:
                user_data = users['0']['user']
                
                # Find games in user data
                games_data = None
                for item in user_data:
                    if isinstance(item, dict) and 'games' in item:
                        games_data = item['games']
                        break
                
                if games_data:
                    for key, game_wrapper in games_data.items():
                        if key.isdigit():
                            game_info = game_wrapper.get('game', [])
                            
                            # Convert game list to dict
                            game_dict = {}
                            for item in game_info:
                                if isinstance(item, dict):
                                    game_dict.update(item)
                            
                            # Check if it's NFL
                            if game_dict.get('code') == 'nfl':
                                game_key = game_dict.get('game_key')
                                season = game_dict.get('season')
                                name = game_dict.get('name', 'Football')
                                
                                print(f"🏈 Found NFL game: {game_key} - {name} {season}")
                                if game_key:
                                    nfl_games.append(game_key)
                                    
        except Exception as e:
            print(f"Error parsing games: {e}")
            
        return nfl_games
        """Get the current NFL season game key."""
        # NFL season game keys (these change each year)
        # 2024 season: 449, 2023: 414, 2022: 406, etc.
        current_year = datetime.datetime.now().year
        
        # NFL season typically starts in September and the game key 
        # corresponds roughly to the year it starts
        if datetime.datetime.now().month >= 9:  # After September
            season_year = current_year
        else:
            season_year = current_year - 1
            
        # This mapping will need updates each year
        season_map = {
            2024: "449",
            2023: "414", 
            2022: "406",
            2021: "399"
        }
        
        return season_map.get(season_year, "449")  # Default to 2024
    
    def analyze_league_config(self, league_key: str) -> Optional[Dict]:
        """Analyze league and return recommended bot configuration."""
        positions = self.get_league_roster_positions(league_key)
        scoring = self.get_league_scoring_settings(league_key)
        
        if not positions:
            return None
            
        config = {
            'league_key': league_key,
            'roster_positions': positions,
            'scoring_settings': scoring,
            'recommended_monitoring': {
                'positions': [],
                'qb_emphasis': 'standard',
                'depth_monitoring': 'standard'
            }
        }
        
        # Analyze positions for recommendations
        for pos, count in positions.items():
            if pos in ['QB', 'RB', 'WR', 'TE', 'K']:
                config['recommended_monitoring']['positions'].append(pos)
            elif pos in ['D/ST', 'DEF']:
                config['recommended_monitoring']['positions'].append('D/ST')
            elif pos in ['LB', 'CB', 'S', 'DE', 'DT']:
                config['recommended_monitoring']['positions'].append(pos)
                
        # Special configurations
        if positions.get('QB', 0) >= 2:
            config['recommended_monitoring']['qb_emphasis'] = 'high'
            
        total_roster = sum(positions.values())
        if total_roster > 16:
            config['recommended_monitoring']['depth_monitoring'] = 'deep'
            
        return config
    
    def save_bot_configuration(self, league_info: Dict, analysis_config: Dict) -> None:
        """Save the bot configuration to the config file."""
        try:
            # Update the config with bot-specific settings
            if 'bot' not in self.config:
                self.config['bot'] = {}
            
            # Save target league information
            self.config['bot']['target_league'] = {
                'league_key': league_info['league_key'],
                'league_name': league_info['name'],
                'season': league_info['season'],
                'num_teams': league_info['num_teams'],
                'game_code': league_info['game_code']
            }
            
            # Save roster analysis
            self.config['bot']['roster_analysis'] = {
                'positions': analysis_config['roster_positions'],
                'monitoring_positions': analysis_config['recommended_monitoring']['positions'],
                'qb_emphasis': analysis_config['recommended_monitoring']['qb_emphasis'],
                'depth_monitoring': analysis_config['recommended_monitoring']['depth_monitoring']
            }
            
            # Auto-configure notification settings based on analysis
            if 'notifications' not in self.config.get('bot', {}):
                self.config['bot']['notifications'] = {
                    'player_scope': 'all_league_players',
                    'positions': {
                        'offensive_skill': [pos for pos in analysis_config['recommended_monitoring']['positions'] 
                                          if pos in ['QB', 'RB', 'WR', 'TE']],
                        'kickers': ['K'] if 'K' in analysis_config['recommended_monitoring']['positions'] else [],
                        'team_defense': ['D/ST'] if 'D/ST' in analysis_config['recommended_monitoring']['positions'] else [],
                        'offensive_line': [],
                        'individual_defensive': [pos for pos in analysis_config['recommended_monitoring']['positions'] 
                                               if pos in ['LB', 'CB', 'S', 'DE', 'DT']]
                    },
                    'injury_severity': {
                        'enabled_levels': ['day_to_day', 'questionable', 'doubtful', 'out', 'injured_reserve'],
                        'minimum_threshold': 'all'
                    },
                    'content': {
                        'include_facts': True,
                        'include_analysis': False,
                        'include_practice_reports': True,
                        'include_coach_comments': False
                    }
                }
            
            # Save the updated config
            with open(self.config_file, 'w') as file:
                yaml.dump(self.config, file, default_flow_style=False, sort_keys=False)
            
            print(f"\n🎉 Bot configuration saved successfully!")
            print(f"📋 Target League: {league_info['name']} ({league_info['league_key']})")
            print(f"📊 Monitoring Positions: {', '.join(analysis_config['recommended_monitoring']['positions'])}")
            
            if analysis_config['recommended_monitoring']['qb_emphasis'] == 'high':
                print(f"🏈 QB Emphasis: HIGH (2+ QB league detected)")
            
            if analysis_config['recommended_monitoring']['depth_monitoring'] == 'deep':
                print(f"📚 Deep Roster: YES (Large roster detected)")
            
            print(f"\n✨ Next steps:")
            print(f"1. Configure your chat platform webhooks in config.yaml")
            print(f"2. Set up news sources for injury monitoring")
            print(f"3. Run your fantasy football bot!")
            
        except Exception as e:
            print(f"❌ Error saving bot configuration: {e}")


def main():
    """Example usage of the Yahoo Fantasy API."""
    api = YahooFantasyAPI('config.yaml')
    
    if api.authenticate():
        print("✅ Authentication successful!")
        
        # Find all available NFL games
        print(f"\n🔍 Finding available NFL games...")
        nfl_games = api.find_current_nfl_games()
        
        if not nfl_games:
            print("❌ No NFL games found. Using fallback approach...")
            nfl_games = ["449"]  # Fallback to known 2024 game key
        
        # Check each NFL game for leagues
        all_active_leagues = []
        for game_key in nfl_games:
            print(f"\n🏈 Checking game {game_key} for leagues...")
            leagues_response = api.get_user_leagues(game_key)
            
            if leagues_response:
                leagues = api.parse_leagues_from_response(leagues_response, game_key)
                
                if leagues:
                    print(f"📋 Found {len(leagues)} league(s) in game {game_key}:")
                    print("=" * 80)
                    
                    for i, league in enumerate(leagues, 1):
                        status = "🏁 FINISHED" if league['is_finished'] else "🔥 ACTIVE"
                        draft_status = league.get('draft_status', 'unknown')
                        
                        print(f"{i}. {league['name']}")
                        print(f"   League Key: {league['league_key']}")
                        print(f"   Status: {status}")
                        print(f"   Season: {league['season']}")
                        print(f"   Teams: {league['num_teams']}")
                        print(f"   Draft: {draft_status}")
                        print(f"   Weeks: {league['start_week']}-{league['end_week']} (Current: {league['current_week']})")
                        print("   " + "-" * 60)
                        
                        if not league['is_finished']:
                            all_active_leagues.append(league)
        
        # Process all active leagues found across all games
        if all_active_leagues:
            print(f"\n🎯 Found {len(all_active_leagues)} total active league(s) across all NFL games")
            
            if len(all_active_leagues) == 1:
                league_to_analyze = all_active_leagues[0]
                print(f"\n📊 Auto-selecting: {league_to_analyze['name']}")
            else:
                print(f"\n🤔 Multiple active leagues found. Which one would you like to configure the bot for?")
                print("=" * 60)
                
                for i, league in enumerate(all_active_leagues, 1):
                    print(f"{i}. {league['name']} ({league['num_teams']} teams, {league['draft_status']}) - Season {league['season']}")
                
                while True:
                    try:
                        choice = input(f"\nEnter your choice (1-{len(all_active_leagues)}): ").strip()
                        choice_num = int(choice)
                        if 1 <= choice_num <= len(all_active_leagues):
                            league_to_analyze = all_active_leagues[choice_num - 1]
                            print(f"✅ Selected: {league_to_analyze['name']}")
                            break
                        else:
                            print(f"❌ Please enter a number between 1 and {len(all_active_leagues)}")
                    except ValueError:
                        print("❌ Please enter a valid number")
                    except KeyboardInterrupt:
                        print("\n👋 Exiting...")
                        return
            
            print(f"\n📊 Analyzing: {league_to_analyze['name']}")
            
            config = api.analyze_league_config(league_to_analyze['league_key'])
            
            if config:
                print(f"✅ League Analysis Complete!")
                print(f"Roster Positions: {config['roster_positions']}")
                print(f"Recommended Monitoring: {config['recommended_monitoring']['positions']}")
                print(f"QB Emphasis: {config['recommended_monitoring']['qb_emphasis']}")
                print(f"Depth Monitoring: {config['recommended_monitoring']['depth_monitoring']}")
                
                # Save bot configuration
                save_choice = input(f"\n💾 Save this configuration for the bot? (y/N): ").strip().lower()
                if save_choice == 'y':
                    api.save_bot_configuration(league_to_analyze, config)
                else:
                    print("Configuration not saved.")
            else:
                print("❌ Failed to analyze league settings")
        else:
            print("⚠️  No active leagues found in any NFL games")
            
    else:
        print("❌ Authentication failed")


if __name__ == "__main__":
    main()
