"""
Orchestrator: Coordinates the multi-agent prediction system.
Manages workflow between DataAgent, ModelAgent, and ForecastAgent.
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from src.agents.data_agent import DataAgent
from src.agents.model_agent import ModelAgent
from src.agents.forecast_agent import ForecastAgent
from src.utils.cfbd_client import CFBDClient
from src.utils.cache_manager import CacheManager
from src.utils.llm_clients import DeepSeekClient, GrokClient

logger = logging.getLogger(__name__)


class PredictionOrchestrator:
    """
    Orchestrates the multi-agent basketball prediction system.

    Workflow:
    1. DataAgent fetches and preprocesses data
    2. ModelAgent generates statistical predictions
    3. ForecastAgent refines with Grok reasoning
    """

    def __init__(
        self,
        cfbd_api_key: str,
        deepseek_api_key: str,
        grok_api_key: str,
        cache_db_path: str,
        cache_expiry_hours: int = 24,
        elo_k_factor: int = 32,
        home_advantage: float = 3.5
    ):
        """
        Initialize the orchestrator.

        Args:
            cfbd_api_key: CFBD API key
            deepseek_api_key: DeepSeek API key
            grok_api_key: Grok API key
            cache_db_path: Path to cache database
            cache_expiry_hours: Cache expiration time
            elo_k_factor: Elo rating K-factor
            home_advantage: Home court advantage in points
        """
        # Initialize clients
        self.cfbd_client = CFBDClient(cfbd_api_key)
        self.cache_manager = CacheManager(cache_db_path, cache_expiry_hours)
        self.deepseek_client = DeepSeekClient(deepseek_api_key)
        self.grok_client = GrokClient(grok_api_key)

        # Initialize agents
        self.data_agent = DataAgent(
            self.cfbd_client,
            self.cache_manager,
            self.deepseek_client
        )

        self.model_agent = ModelAgent(
            elo_k_factor=elo_k_factor,
            initial_rating=1500,
            home_advantage=home_advantage,
            deepseek_client=self.deepseek_client
        )

        self.forecast_agent = ForecastAgent(self.grok_client)

        logger.info("Prediction Orchestrator initialized")

    def initialize_system(self, season: int = 2025):
        """
        Initialize the system by loading team data and ratings.

        Args:
            season: Season year
        """
        logger.info(f"Initializing system for {season} season")

        # Fetch all teams
        teams = self.cfbd_client.get_teams(year=season)

        if teams:
            self.cache_manager.cache_teams(teams, season)

            # Initialize Elo ratings
            teams_data = []
            for team in teams:
                team_stats = self.data_agent.fetch_team_data(team.get('school', ''), season)
                if team_stats:
                    teams_data.append({
                        'name': team.get('school'),
                        'wins': team_stats.get('stats', {}).get('wins', 0),
                        'losses': team_stats.get('stats', {}).get('losses', 0)
                    })

            self.model_agent.initialize_team_ratings(teams_data)
            logger.info(f"Initialized with {len(teams_data)} teams")

        else:
            logger.warning("No teams found for initialization")

    def predict_upcoming_games(
        self,
        days_ahead: int = 14,
        season: int = 2025,
        conference: Optional[str] = None,
        refine_top_n: Optional[int] = 10
    ) -> List[Dict[str, Any]]:
        """
        Generate predictions for upcoming games.

        Args:
            days_ahead: Number of days to look ahead
            season: Season year
            conference: Optional conference filter
            refine_top_n: Number of top games to refine with Grok (None = all)

        Returns:
            List of predictions
        """
        logger.info(f"Predicting games for next {days_ahead} days")

        # Step 1: Fetch upcoming games via DataAgent
        games = self.data_agent.fetch_upcoming_games(
            days_ahead=days_ahead,
            season=season,
            conference=conference
        )

        if not games:
            logger.warning("No upcoming games found")
            return []

        # Step 2: Prepare features
        games_with_features = self.data_agent.get_game_batch(games, season)

        # Step 3: Generate statistical predictions via ModelAgent
        predictions = self.model_agent.predict_game_batch(games_with_features)

        # Step 4: Rank games by value
        ranked = self.model_agent.rank_games_by_value(predictions)

        # Step 5: Refine top games with ForecastAgent (Grok)
        final_predictions = self.forecast_agent.refine_predictions_batch(
            ranked,
            max_refinements=refine_top_n
        )

        logger.info(f"Generated {len(final_predictions)} predictions")

        return final_predictions

    def predict_single_game(
        self,
        game_id: int,
        season: int = 2025,
        use_grok: bool = True
    ) -> Dict[str, Any]:
        """
        Generate detailed prediction for a single game.

        Args:
            game_id: Game ID
            season: Season year
            use_grok: Whether to use Grok refinement

        Returns:
            Prediction dictionary
        """
        logger.info(f"Predicting game {game_id}")

        # Fetch game data
        games = self.cfbd_client.get_upcoming_games(season=season)
        game = next((g for g in games if g.get('id') == game_id), None)

        if not game:
            logger.error(f"Game {game_id} not found")
            return {}

        # Prepare features
        features = self.data_agent.prepare_game_features(game, season)

        # Generate statistical prediction
        stat_prediction = self.model_agent.predict_game(features)

        # Optionally refine with Grok
        if use_grok:
            final_prediction = self.forecast_agent.refine_prediction(
                game, stat_prediction, features
            )

            # Generate insights
            insights = self.forecast_agent.generate_insights(game, final_prediction)
            final_prediction['insights'] = insights
        else:
            final_prediction = stat_prediction

        return {
            'game': game,
            'features': features,
            'prediction': final_prediction
        }

    def get_daily_predictions(
        self,
        date: str,
        season: int = 2025,
        refine_top_n: int = 5
    ) -> Dict[str, Any]:
        """
        Get all predictions for a specific date with summary.

        Args:
            date: Date string (YYYY-MM-DD)
            season: Season year
            refine_top_n: Number of games to refine with Grok

        Returns:
            Dictionary with predictions and summary
        """
        logger.info(f"Getting predictions for {date}")

        # Fetch games for the date
        games = self.cfbd_client.get_upcoming_games(
            start_date=date,
            end_date=date,
            season=season
        )

        if not games:
            return {
                'date': date,
                'games': [],
                'summary': {
                    'total_games': 0,
                    'message': 'No games scheduled for this date'
                }
            }

        # Process predictions
        games_with_features = self.data_agent.get_game_batch(games, season)
        predictions = self.model_agent.predict_game_batch(games_with_features)

        # Rank and refine
        ranked = self.model_agent.rank_games_by_value(predictions)
        final_predictions = self.forecast_agent.refine_predictions_batch(
            ranked,
            max_refinements=refine_top_n
        )

        # Generate summary
        summary = self.forecast_agent.generate_daily_summary(final_predictions, date)

        return {
            'date': date,
            'games': final_predictions,
            'summary': summary
        }

    def get_high_confidence_picks(
        self,
        days_ahead: int = 7,
        season: int = 2025,
        min_confidence: float = 70.0,
        max_picks: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get high-confidence game picks for upcoming days.

        Args:
            days_ahead: Number of days to look ahead
            season: Season year
            min_confidence: Minimum confidence threshold
            max_picks: Maximum number of picks

        Returns:
            List of high-confidence picks
        """
        logger.info("Getting high-confidence picks")

        # Get all predictions
        all_predictions = self.predict_upcoming_games(
            days_ahead=days_ahead,
            season=season,
            refine_top_n=max_picks
        )

        # Filter for high confidence
        high_conf = self.forecast_agent.filter_high_confidence(
            all_predictions,
            min_threshold=min_confidence,
            require_grok=True
        )

        # Limit to max picks
        top_picks = high_conf[:max_picks]

        logger.info(f"Found {len(top_picks)} high-confidence picks")

        return top_picks

    def get_upset_alerts(
        self,
        days_ahead: int = 7,
        season: int = 2025,
        max_alerts: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Identify potential upset games.

        Args:
            days_ahead: Number of days to look ahead
            season: Season year
            max_alerts: Maximum number of alerts

        Returns:
            List of upset alert games
        """
        logger.info("Identifying upset alerts")

        # Get predictions
        predictions = self.predict_upcoming_games(
            days_ahead=days_ahead,
            season=season,
            refine_top_n=15  # Refine more for upset analysis
        )

        # Find upsets
        upsets = self.model_agent.rank_games_by_upset_potential(predictions)

        # Further filter with high Grok upset potential
        high_upset = [
            u for u in upsets
            if u.get('prediction', {}).get('upset_potential', 0) > 60
        ]

        top_upsets = high_upset[:max_alerts]

        logger.info(f"Found {len(top_upsets)} upset alerts")

        return top_upsets

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Cache statistics dictionary
        """
        return self.cache_manager.get_cache_stats()

    def refresh_cache(self):
        """Clean expired cache entries."""
        logger.info("Refreshing cache")
        self.cache_manager.clean_expired()

    def shutdown(self):
        """Clean shutdown of all components."""
        logger.info("Shutting down orchestrator")
        self.cfbd_client.close()
