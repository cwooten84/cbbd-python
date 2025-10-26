"""
ModelAgent: Responsible for statistical modeling and baseline predictions.
Uses DeepSeek for feature weighing and Elo/statistical models.
"""

import logging
from typing import Dict, List, Any, Optional

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from src.models.statistical_models import (
    EloRatingSystem,
    StatisticalPredictor,
    PredictionModel
)
from src.utils.llm_clients import DeepSeekClient

logger = logging.getLogger(__name__)


class ModelAgent:
    """Agent for statistical modeling and baseline predictions."""

    def __init__(
        self,
        elo_k_factor: int = 32,
        initial_rating: float = 1500,
        home_advantage: float = 3.5,
        deepseek_client: Optional[DeepSeekClient] = None
    ):
        """
        Initialize ModelAgent.

        Args:
            elo_k_factor: Elo K-factor for rating updates
            initial_rating: Initial Elo rating
            home_advantage: Home court advantage in points
            deepseek_client: Optional DeepSeek client for feature weighing
        """
        self.elo_system = EloRatingSystem(k_factor=elo_k_factor, initial_rating=initial_rating)
        self.statistical_predictor = StatisticalPredictor(home_advantage_points=home_advantage)
        self.prediction_model = PredictionModel(self.elo_system, self.statistical_predictor)
        self.deepseek = deepseek_client

    def initialize_team_ratings(self, teams_data: List[Dict[str, Any]]):
        """
        Initialize Elo ratings from team records.

        Args:
            teams_data: List of team data dictionaries with wins/losses
        """
        team_records = {}

        for team in teams_data:
            name = team.get('name')
            wins = team.get('wins', 0)
            losses = team.get('losses', 0)

            if name:
                team_records[name] = (wins, losses)

        self.elo_system.initialize_from_records(team_records)
        logger.info(f"Initialized Elo ratings for {len(team_records)} teams")

    def predict_game(
        self,
        game_features: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate baseline statistical prediction for a game.

        Args:
            game_features: Game features from DataAgent

        Returns:
            Prediction dictionary with probabilities and metrics
        """
        home_data = game_features.get('home_team_data', {})
        away_data = game_features.get('away_team_data', {})
        game_info = game_features.get('game_info', {})

        home_team = home_data.get('name')
        away_team = away_data.get('name')

        if not home_team or not away_team:
            logger.warning("Missing team names in features")
            return self._get_default_prediction()

        # Check if neutral site
        is_neutral = game_info.get('neutral_site', False)

        # Prepare team stats
        home_stats = {
            'ppg': home_data.get('ppg', 70),
            'oppg': home_data.get('oppg', 70),
            'offensive_rating': home_data.get('offensive_rating', 100),
            'defensive_rating': home_data.get('defensive_rating', 100)
        }

        away_stats = {
            'ppg': away_data.get('ppg', 70),
            'oppg': away_data.get('oppg', 70),
            'offensive_rating': away_data.get('offensive_rating', 100),
            'defensive_rating': away_data.get('defensive_rating', 100)
        }

        # Get streaks
        home_streak = home_data.get('recent_form', {}).get('streak', 0)
        away_streak = away_data.get('recent_form', {}).get('streak', 0)

        # Generate prediction
        prediction = self.prediction_model.predict_game(
            team_a=home_team,
            team_b=away_team,
            team_a_stats=home_stats,
            team_b_stats=away_stats,
            is_team_a_home=not is_neutral,
            team_a_streak=home_streak,
            team_b_streak=away_streak
        )

        # Add team names to prediction
        prediction['home_team'] = home_team
        prediction['away_team'] = away_team
        prediction['is_neutral_site'] = is_neutral

        # Calculate confidence tier
        home_prob = prediction['team_a_win_probability']
        if home_prob > 80 or home_prob < 20:
            prediction['confidence_tier'] = 'high'
        elif home_prob > 65 or home_prob < 35:
            prediction['confidence_tier'] = 'medium'
        else:
            prediction['confidence_tier'] = 'low'

        return prediction

    def predict_game_batch(
        self,
        games_features: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Generate predictions for multiple games.

        Args:
            games_features: List of game feature dictionaries

        Returns:
            List of predictions
        """
        predictions = []

        for game_data in games_features:
            features = game_data.get('features', {})
            prediction = self.predict_game(features)

            predictions.append({
                'game': game_data.get('game'),
                'features': features,
                'prediction': prediction
            })

        logger.info(f"Generated {len(predictions)} predictions")
        return predictions

    def update_elo_from_result(
        self,
        home_team: str,
        away_team: str,
        home_score: int,
        away_score: int
    ):
        """
        Update Elo ratings after a game result.

        Args:
            home_team: Home team name
            away_team: Away team name
            home_score: Home team score
            away_score: Away team score
        """
        new_home, new_away = self.elo_system.update_ratings(
            home_team, away_team, home_score, away_score, margin_multiplier=True
        )

        logger.info(
            f"Updated Elo: {home_team} {new_home:.1f}, {away_team} {new_away:.1f}"
        )

    def rank_games_by_value(
        self,
        predictions: List[Dict[str, Any]],
        min_confidence: float = 65.0
    ) -> List[Dict[str, Any]]:
        """
        Rank games by betting value (high confidence + clear favorite).

        Args:
            predictions: List of game predictions
            min_confidence: Minimum confidence threshold

        Returns:
            Ranked list of games
        """
        # Filter by minimum confidence
        high_conf_games = [
            p for p in predictions
            if p['prediction'].get('confidence_score', 0) >= min_confidence
        ]

        # Calculate value score
        for game in high_conf_games:
            pred = game['prediction']
            home_prob = pred.get('team_a_win_probability', 50)

            # Value = confidence * probability spread
            prob_spread = abs(home_prob - 50)
            confidence = pred.get('confidence_score', 50)

            game['value_score'] = (confidence / 100) * prob_spread

        # Sort by value score
        ranked = sorted(
            high_conf_games,
            key=lambda g: g.get('value_score', 0),
            reverse=True
        )

        logger.info(f"Ranked {len(ranked)} games by value")
        return ranked

    def rank_games_by_upset_potential(
        self,
        predictions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Identify games with upset potential (close matchups, ranked underdog, etc.).

        Args:
            predictions: List of game predictions

        Returns:
            Ranked list of potential upsets
        """
        upset_candidates = []

        for game in predictions:
            pred = game['prediction']
            features = game.get('features', {})

            home_prob = pred.get('team_a_win_probability', 50)
            home_data = features.get('home_team_data', {})
            away_data = features.get('away_team_data', {})

            home_rank = home_data.get('ranking')
            away_rank = away_data.get('ranking')

            # Check for upset scenarios
            upset_score = 0

            # Close game (45-55% probability)
            if 45 <= home_prob <= 55:
                upset_score += 30

            # Ranked underdog
            if home_rank and away_rank:
                if (home_prob < 50 and home_rank < away_rank) or \
                   (home_prob > 50 and away_rank < home_rank):
                    upset_score += 40

            # Strong recent form for underdog
            home_streak = home_data.get('recent_form', {}).get('streak', 0)
            away_streak = away_data.get('recent_form', {}).get('streak', 0)

            if (home_prob < 50 and home_streak > 2) or \
               (home_prob > 50 and away_streak > 2):
                upset_score += 20

            # Momentum (underdog on winning streak, favorite on losing streak)
            if (home_prob < 50 and home_streak > 0 and away_streak < 0) or \
               (home_prob > 50 and away_streak > 0 and home_streak < 0):
                upset_score += 10

            game['upset_score'] = upset_score

            if upset_score > 30:
                upset_candidates.append(game)

        # Sort by upset score
        ranked = sorted(
            upset_candidates,
            key=lambda g: g.get('upset_score', 0),
            reverse=True
        )

        logger.info(f"Identified {len(ranked)} potential upsets")
        return ranked

    def get_team_rating(self, team_name: str) -> float:
        """
        Get current Elo rating for a team.

        Args:
            team_name: Team name

        Returns:
            Elo rating
        """
        return self.elo_system.get_rating(team_name)

    def _get_default_prediction(self) -> Dict[str, Any]:
        """Return default prediction when data is insufficient."""
        return {
            'team_a_win_probability': 50.0,
            'team_b_win_probability': 50.0,
            'expected_point_differential': 0.0,
            'confidence_score': 0.0,
            'confidence_tier': 'low',
            'error': 'Insufficient data for prediction'
        }
