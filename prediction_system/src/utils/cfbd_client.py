"""
CFBD API Client wrapper for basketball data.
Provides easy-to-use functions for accessing basketball data from CollegeBasketballData.com
"""

import sys
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
import logging

# Add parent directory to path to import cbbd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../..'))

import cbbd
from cbbd.rest import ApiException

logger = logging.getLogger(__name__)


class CFBDClient:
    """Client wrapper for College Basketball Data API."""

    def __init__(self, api_key: str):
        """
        Initialize CFBD API client.

        Args:
            api_key: API key for CollegeBasketballData.com
        """
        self.configuration = cbbd.Configuration(
            host="https://api.collegebasketballdata.com"
        )
        self.configuration.access_token = api_key
        self.api_client = cbbd.ApiClient(self.configuration)

        # Initialize API instances
        self.games_api = cbbd.GamesApi(self.api_client)
        self.teams_api = cbbd.TeamsApi(self.api_client)
        self.stats_api = cbbd.StatsApi(self.api_client)
        self.rankings_api = cbbd.RankingsApi(self.api_client)
        self.ratings_api = cbbd.RatingsApi(self.api_client)
        self.conferences_api = cbbd.ConferencesApi(self.api_client)

    def get_teams(self, year: int, conference: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get teams for a given year.

        Args:
            year: Season year
            conference: Optional conference filter

        Returns:
            List of team dictionaries
        """
        try:
            teams = self.teams_api.get_teams(year=year, conference=conference)
            return [team.to_dict() for team in teams]
        except ApiException as e:
            logger.error(f"Error fetching teams: {e}")
            return []

    def get_upcoming_games(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        season: Optional[int] = None,
        conference: Optional[str] = None,
        team: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get upcoming games within a date range.

        Args:
            start_date: Start date (YYYY-MM-DD format)
            end_date: End date (YYYY-MM-DD format)
            season: Season year
            conference: Optional conference filter
            team: Optional team filter

        Returns:
            List of game dictionaries
        """
        try:
            games = self.games_api.get_games(
                year=season,
                start_date=start_date,
                end_date=end_date,
                conference=conference,
                team=team
            )
            return [game.to_dict() for game in games]
        except ApiException as e:
            logger.error(f"Error fetching games: {e}")
            return []

    def get_team_stats(
        self,
        year: int,
        team: Optional[str] = None,
        conference: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get team season statistics.

        Args:
            year: Season year
            team: Optional team filter
            conference: Optional conference filter

        Returns:
            List of team statistics dictionaries
        """
        try:
            stats = self.stats_api.get_team_season_stats(
                year=year,
                team=team,
                conference=conference
            )
            return [stat.to_dict() for stat in stats]
        except ApiException as e:
            logger.error(f"Error fetching team stats: {e}")
            return []

    def get_game_stats(
        self,
        year: int,
        team: Optional[str] = None,
        game_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get game-level team statistics.

        Args:
            year: Season year
            team: Optional team filter
            game_id: Optional specific game ID

        Returns:
            List of game statistics dictionaries
        """
        try:
            stats = self.games_api.get_game_teams(year=year, team=team, game_id=game_id)
            return [stat.to_dict() for stat in stats]
        except ApiException as e:
            logger.error(f"Error fetching game stats: {e}")
            return []

    def get_rankings(
        self,
        year: int,
        week: Optional[int] = None,
        season_type: Optional[str] = "regular"
    ) -> List[Dict[str, Any]]:
        """
        Get AP Poll rankings.

        Args:
            year: Season year
            week: Optional week number
            season_type: Season type (regular, postseason)

        Returns:
            List of ranking dictionaries
        """
        try:
            rankings = self.rankings_api.get_rankings(
                year=year,
                week=week,
                season_type=season_type
            )
            return [ranking.to_dict() for ranking in rankings]
        except ApiException as e:
            logger.error(f"Error fetching rankings: {e}")
            return []

    def get_adjusted_efficiency(
        self,
        year: int,
        team: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get adjusted efficiency ratings (similar to KenPom).

        Args:
            year: Season year
            team: Optional team filter

        Returns:
            List of efficiency rating dictionaries
        """
        try:
            ratings = self.ratings_api.get_adjusted_efficiency(year=year, team=team)
            return [rating.to_dict() for rating in ratings]
        except ApiException as e:
            logger.error(f"Error fetching efficiency ratings: {e}")
            return []

    def get_srs_ratings(
        self,
        year: int,
        team: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get Simple Rating System (SRS) ratings.

        Args:
            year: Season year
            team: Optional team filter

        Returns:
            List of SRS rating dictionaries
        """
        try:
            ratings = self.ratings_api.get_srs(year=year, team=team)
            return [rating.to_dict() for rating in ratings]
        except ApiException as e:
            logger.error(f"Error fetching SRS ratings: {e}")
            return []

    def get_conferences(self, year: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get list of conferences.

        Args:
            year: Optional year filter

        Returns:
            List of conference dictionaries
        """
        try:
            conferences = self.conferences_api.get_conferences(year=year)
            return [conf.to_dict() for conf in conferences]
        except ApiException as e:
            logger.error(f"Error fetching conferences: {e}")
            return []

    def get_head_to_head(
        self,
        team1: str,
        team2: str,
        year: Optional[int] = None,
        season_type: str = "regular"
    ) -> List[Dict[str, Any]]:
        """
        Get head-to-head game history between two teams.

        Args:
            team1: First team name
            team2: Second team name
            year: Optional year filter
            season_type: Season type filter

        Returns:
            List of games between the two teams
        """
        try:
            games = self.games_api.get_games(
                year=year,
                team=team1,
                season_type=season_type
            )

            # Filter for games against team2
            h2h_games = [
                game.to_dict() for game in games
                if (hasattr(game, 'home_team') and game.home_team == team2) or
                   (hasattr(game, 'away_team') and game.away_team == team2)
            ]

            return h2h_games
        except ApiException as e:
            logger.error(f"Error fetching head-to-head games: {e}")
            return []

    def get_team_roster(self, team: str, year: int) -> List[Dict[str, Any]]:
        """
        Get team roster for a given year.

        Args:
            team: Team name
            year: Season year

        Returns:
            List of player dictionaries
        """
        try:
            roster = self.teams_api.get_team_roster(team=team, year=year)
            if roster:
                return [player.to_dict() for player in roster]
            return []
        except ApiException as e:
            logger.error(f"Error fetching roster: {e}")
            return []

    def close(self):
        """Close the API client."""
        if self.api_client:
            self.api_client.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def create_client(api_key: str) -> CFBDClient:
    """
    Factory function to create a CFBD client.

    Args:
        api_key: API key for CollegeBasketballData.com

    Returns:
        CFBDClient instance
    """
    return CFBDClient(api_key)
