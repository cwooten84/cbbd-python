"""
DataAgent: Responsible for fetching, caching, and preprocessing basketball data.
Uses DeepSeek for cost-efficient data processing.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from src.utils.cfbd_client import CFBDClient
from src.utils.cache_manager import CacheManager
from src.utils.llm_clients import DeepSeekClient

logger = logging.getLogger(__name__)


class DataAgent:
    """Agent for data fetching and preprocessing using DeepSeek."""

    def __init__(
        self,
        cfbd_client: CFBDClient,
        cache_manager: CacheManager,
        deepseek_client: DeepSeekClient
    ):
        """
        Initialize DataAgent.

        Args:
            cfbd_client: CFBD API client
            cache_manager: Cache manager instance
            deepseek_client: DeepSeek client for preprocessing
        """
        self.cfbd = cfbd_client
        self.cache = cache_manager
        self.deepseek = deepseek_client

    def fetch_upcoming_games(
        self,
        days_ahead: int = 14,
        season: int = 2025,
        conference: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch upcoming games within specified days.

        Args:
            days_ahead: Number of days to look ahead
            season: Season year
            conference: Optional conference filter

        Returns:
            List of upcoming games
        """
        start_date = datetime.now().strftime("%Y-%m-%d")
        end_date = (datetime.now() + timedelta(days=days_ahead)).strftime("%Y-%m-%d")

        # Try cache first
        cache_key = f"upcoming_games_{season}_{start_date}_{end_date}_{conference}"
        cached = self.cache.get("games", {"key": cache_key})

        if cached:
            logger.info(f"Retrieved {len(cached)} games from cache")
            return cached

        # Fetch from API
        logger.info(f"Fetching upcoming games from {start_date} to {end_date}")
        games = self.cfbd.get_upcoming_games(
            start_date=start_date,
            end_date=end_date,
            season=season,
            conference=conference
        )

        # Filter for future games only
        today = datetime.now()
        future_games = [
            g for g in games
            if g.get('start_date') and datetime.fromisoformat(g['start_date'].replace('Z', '+00:00')) > today
        ]

        # Cache results
        self.cache.set("games", {"key": cache_key}, future_games)
        self.cache.cache_games(future_games)

        logger.info(f"Fetched {len(future_games)} upcoming games")
        return future_games

    def fetch_team_data(
        self,
        team_name: str,
        season: int = 2025
    ) -> Dict[str, Any]:
        """
        Fetch comprehensive team data including stats, rankings, and ratings.

        Args:
            team_name: Team name
            season: Season year

        Returns:
            Dictionary with team data
        """
        # Check cache
        cached_stats = self.cache.get_team_stats(team_name, season)
        if cached_stats:
            logger.debug(f"Retrieved {team_name} stats from cache")
            return cached_stats

        # Fetch from API
        logger.info(f"Fetching data for {team_name}")

        team_data = {
            'name': team_name,
            'season': season,
            'stats': {},
            'rankings': {},
            'ratings': {},
            'recent_games': []
        }

        # Get team stats
        stats = self.cfbd.get_team_stats(year=season, team=team_name)
        if stats:
            team_data['stats'] = stats[0] if isinstance(stats, list) else stats

        # Get efficiency ratings
        efficiency = self.cfbd.get_adjusted_efficiency(year=season, team=team_name)
        if efficiency:
            team_data['ratings']['efficiency'] = efficiency[0] if isinstance(efficiency, list) else efficiency

        # Get SRS ratings
        srs = self.cfbd.get_srs_ratings(year=season, team=team_name)
        if srs:
            team_data['ratings']['srs'] = srs[0] if isinstance(srs, list) else srs

        # Get rankings
        rankings = self.cfbd.get_rankings(year=season)
        team_ranking = [r for r in rankings if r.get('school') == team_name]
        if team_ranking:
            team_data['rankings'] = team_ranking[0]

        # Get recent games
        recent_games = self.cfbd.get_game_stats(year=season, team=team_name)
        if recent_games:
            # Sort by date and get last 5
            sorted_games = sorted(
                recent_games,
                key=lambda g: g.get('game_date', ''),
                reverse=True
            )
            team_data['recent_games'] = sorted_games[:5]

        # Cache the data
        self.cache.cache_team_stats(team_name, season, team_data)

        return team_data

    def prepare_game_features(
        self,
        game: Dict[str, Any],
        season: int = 2025
    ) -> Dict[str, Any]:
        """
        Prepare comprehensive features for a game prediction.

        Args:
            game: Game dictionary
            season: Season year

        Returns:
            Feature dictionary ready for prediction
        """
        home_team = game.get('home_team')
        away_team = game.get('away_team')

        if not home_team or not away_team:
            logger.warning(f"Game missing team information: {game}")
            return {}

        # Fetch team data
        home_data = self.fetch_team_data(home_team, season)
        away_data = self.fetch_team_data(away_team, season)

        # Build feature set
        features = {
            'game_info': {
                'game_id': game.get('id'),
                'date': game.get('start_date'),
                'venue': game.get('venue'),
                'neutral_site': game.get('neutral_site', False),
                'home_team': home_team,
                'away_team': away_team
            },
            'home_team_data': self._extract_team_features(home_data, is_home=True),
            'away_team_data': self._extract_team_features(away_data, is_home=False),
            'matchup_context': self._get_matchup_context(home_team, away_team, season)
        }

        return features

    def _extract_team_features(
        self,
        team_data: Dict[str, Any],
        is_home: bool
    ) -> Dict[str, Any]:
        """
        Extract relevant features from team data.

        Args:
            team_data: Raw team data
            is_home: Whether team is home team

        Returns:
            Extracted features
        """
        stats = team_data.get('stats', {})
        ratings = team_data.get('ratings', {})
        recent_games = team_data.get('recent_games', [])

        # Calculate recent form (last 5 games)
        recent_wins = sum(1 for g in recent_games if self._is_win(g, team_data['name']))
        recent_losses = len(recent_games) - recent_wins

        # Calculate streak
        streak = 0
        if recent_games:
            is_winning = self._is_win(recent_games[0], team_data['name'])
            streak = 1
            for game in recent_games[1:]:
                if self._is_win(game, team_data['name']) == is_winning:
                    streak += 1
                else:
                    break
            if not is_winning:
                streak = -streak

        return {
            'name': team_data['name'],
            'is_home': is_home,
            'ppg': stats.get('points_per_game', 70),
            'oppg': stats.get('opponent_points_per_game', 70),
            'fg_pct': stats.get('field_goal_percentage', 0.45),
            'three_pct': stats.get('three_point_percentage', 0.35),
            'ft_pct': stats.get('free_throw_percentage', 0.70),
            'rebounds_pg': stats.get('rebounds_per_game', 35),
            'assists_pg': stats.get('assists_per_game', 15),
            'turnovers_pg': stats.get('turnovers_per_game', 12),
            'wins': stats.get('wins', 0),
            'losses': stats.get('losses', 0),
            'offensive_rating': ratings.get('efficiency', {}).get('offensive_rating', 100),
            'defensive_rating': ratings.get('efficiency', {}).get('defensive_rating', 100),
            'srs_rating': ratings.get('srs', {}).get('rating', 0),
            'recent_form': {
                'wins': recent_wins,
                'losses': recent_losses,
                'streak': streak
            },
            'ranking': team_data.get('rankings', {}).get('rank'),
            'conference': stats.get('conference')
        }

    def _is_win(self, game: Dict[str, Any], team_name: str) -> bool:
        """Check if game was a win for the team."""
        if game.get('home_team') == team_name:
            return game.get('home_points', 0) > game.get('away_points', 0)
        else:
            return game.get('away_points', 0) > game.get('home_points', 0)

    def _get_matchup_context(
        self,
        team_a: str,
        team_b: str,
        season: int
    ) -> Dict[str, Any]:
        """
        Get matchup-specific context (head-to-head, etc.).

        Args:
            team_a: First team
            team_b: Second team
            season: Season year

        Returns:
            Matchup context dictionary
        """
        # Get head-to-head history
        h2h_games = self.cfbd.get_head_to_head(team_a, team_b, season)

        team_a_wins = sum(
            1 for g in h2h_games
            if (g.get('home_team') == team_a and g.get('home_points', 0) > g.get('away_points', 0)) or
               (g.get('away_team') == team_a and g.get('away_points', 0) > g.get('home_points', 0))
        )

        return {
            'head_to_head': {
                'games_played': len(h2h_games),
                'team_a_wins': team_a_wins,
                'team_b_wins': len(h2h_games) - team_a_wins,
                'recent_games': h2h_games[:3] if h2h_games else []
            }
        }

    def get_game_batch(
        self,
        games: List[Dict[str, Any]],
        season: int = 2025
    ) -> List[Dict[str, Any]]:
        """
        Prepare features for a batch of games.

        Args:
            games: List of games
            season: Season year

        Returns:
            List of games with features
        """
        processed_games = []

        for game in games:
            try:
                features = self.prepare_game_features(game, season)
                if features:
                    processed_games.append({
                        'game': game,
                        'features': features
                    })
            except Exception as e:
                logger.error(f"Error processing game {game.get('id')}: {e}")

        logger.info(f"Processed {len(processed_games)} games")
        return processed_games
