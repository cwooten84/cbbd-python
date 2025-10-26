"""
Statistical models for basketball predictions.
Includes Elo ratings, point differentials, and probability calculations.
"""

import math
from typing import Dict, Tuple, Optional, List
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class TeamRating:
    """Container for team rating information."""
    team_name: str
    elo_rating: float
    offensive_rating: float
    defensive_rating: float
    wins: int
    losses: int
    streak: int  # Positive for wins, negative for losses


class EloRatingSystem:
    """Elo rating system for basketball teams."""

    def __init__(self, k_factor: int = 32, initial_rating: float = 1500):
        """
        Initialize Elo rating system.

        Args:
            k_factor: Maximum rating change per game
            initial_rating: Starting rating for new teams
        """
        self.k_factor = k_factor
        self.initial_rating = initial_rating
        self.ratings: Dict[str, float] = {}

    def get_rating(self, team: str) -> float:
        """
        Get current Elo rating for a team.

        Args:
            team: Team name

        Returns:
            Current Elo rating
        """
        return self.ratings.get(team, self.initial_rating)

    def expected_score(self, rating_a: float, rating_b: float) -> float:
        """
        Calculate expected score for team A vs team B.

        Args:
            rating_a: Elo rating of team A
            rating_b: Elo rating of team B

        Returns:
            Expected score (0 to 1)
        """
        return 1 / (1 + math.pow(10, (rating_b - rating_a) / 400))

    def update_ratings(
        self,
        team_a: str,
        team_b: str,
        score_a: int,
        score_b: int,
        margin_multiplier: bool = True
    ) -> Tuple[float, float]:
        """
        Update Elo ratings after a game.

        Args:
            team_a: First team name
            team_b: Second team name
            score_a: Team A's score
            score_b: Team B's score
            margin_multiplier: Whether to adjust by margin of victory

        Returns:
            Tuple of (new_rating_a, new_rating_b)
        """
        rating_a = self.get_rating(team_a)
        rating_b = self.get_rating(team_b)

        expected_a = self.expected_score(rating_a, rating_b)
        actual_a = 1 if score_a > score_b else (0.5 if score_a == score_b else 0)

        # Calculate margin multiplier
        k = self.k_factor
        if margin_multiplier and score_a != score_b:
            margin = abs(score_a - score_b)
            # Logarithmic margin multiplier (max 2.5x)
            k = self.k_factor * min(2.5, math.log(margin + 1) + 1)

        # Update ratings
        change_a = k * (actual_a - expected_a)
        new_rating_a = rating_a + change_a
        new_rating_b = rating_b - change_a

        self.ratings[team_a] = new_rating_a
        self.ratings[team_b] = new_rating_b

        return new_rating_a, new_rating_b

    def predict_win_probability(
        self,
        team_a: str,
        team_b: str,
        home_advantage: float = 0
    ) -> float:
        """
        Predict win probability for team A vs team B.

        Args:
            team_a: First team name
            team_b: Second team name
            home_advantage: Home court advantage in Elo points (typically 70-100)

        Returns:
            Win probability for team A (0 to 1)
        """
        rating_a = self.get_rating(team_a) + home_advantage
        rating_b = self.get_rating(team_b)

        return self.expected_score(rating_a, rating_b)

    def initialize_from_records(self, team_records: Dict[str, Tuple[int, int]]):
        """
        Initialize Elo ratings based on team records.

        Args:
            team_records: Dictionary mapping team names to (wins, losses)
        """
        for team, (wins, losses) in team_records.items():
            if wins + losses > 0:
                win_pct = wins / (wins + losses)
                # Adjust initial rating based on win percentage
                # 50% win rate = 1500, 100% = ~1800, 0% = ~1200
                self.ratings[team] = self.initial_rating + (win_pct - 0.5) * 600


class StatisticalPredictor:
    """Statistical prediction model using various metrics."""

    def __init__(self, home_advantage_points: float = 3.5):
        """
        Initialize statistical predictor.

        Args:
            home_advantage_points: Average home court advantage in points
        """
        self.home_advantage = home_advantage_points

    def calculate_point_differential_probability(
        self,
        team_a_ppg: float,
        team_a_oppg: float,
        team_b_ppg: float,
        team_b_oppg: float,
        is_team_a_home: bool = False
    ) -> Tuple[float, float]:
        """
        Calculate win probability based on point differentials.

        Args:
            team_a_ppg: Team A points per game
            team_a_oppg: Team A opponent points per game
            team_b_ppg: Team B points per game
            team_b_oppg: Team B opponent points per game
            is_team_a_home: Whether team A is at home

        Returns:
            Tuple of (win_probability, expected_point_differential)
        """
        # Calculate expected scores
        team_a_offense = team_a_ppg
        team_a_defense = team_a_oppg
        team_b_offense = team_b_ppg
        team_b_defense = team_b_oppg

        # Predicted score for team A
        predicted_a = (team_a_offense + team_b_defense) / 2
        predicted_b = (team_b_offense + team_a_defense) / 2

        # Add home advantage
        if is_team_a_home:
            predicted_a += self.home_advantage / 2
            predicted_b -= self.home_advantage / 2

        differential = predicted_a - predicted_b

        # Convert differential to win probability using logistic function
        # Standard deviation ~11 points for college basketball
        win_prob = 1 / (1 + math.exp(-differential / 11))

        return win_prob, differential

    def calculate_efficiency_probability(
        self,
        team_a_off_rating: float,
        team_a_def_rating: float,
        team_b_off_rating: float,
        team_b_def_rating: float,
        is_team_a_home: bool = False
    ) -> float:
        """
        Calculate win probability based on efficiency ratings.

        Args:
            team_a_off_rating: Team A offensive rating (points per 100 possessions)
            team_a_def_rating: Team A defensive rating (points allowed per 100 possessions)
            team_b_off_rating: Team B offensive rating
            team_b_def_rating: Team B defensive rating
            is_team_a_home: Whether team A is at home

        Returns:
            Win probability for team A
        """
        # Net rating = offensive rating - defensive rating
        net_a = team_a_off_rating - team_a_def_rating
        net_b = team_b_off_rating - team_b_def_rating

        differential = net_a - net_b

        # Add home advantage (typically ~3-4 points per 100 possessions)
        if is_team_a_home:
            differential += 3.5

        # Convert to win probability
        win_prob = 1 / (1 + math.exp(-differential / 8))

        return win_prob

    def combine_probabilities(
        self,
        probabilities: List[float],
        weights: Optional[List[float]] = None
    ) -> float:
        """
        Combine multiple probability estimates.

        Args:
            probabilities: List of probability values (0-1)
            weights: Optional weights for each probability (must sum to 1)

        Returns:
            Combined probability
        """
        if not probabilities:
            return 0.5

        if weights is None:
            # Equal weights
            return sum(probabilities) / len(probabilities)

        if len(weights) != len(probabilities):
            raise ValueError("Weights must match probabilities length")

        if abs(sum(weights) - 1.0) > 0.01:
            raise ValueError("Weights must sum to 1.0")

        return sum(p * w for p, w in zip(probabilities, weights))

    def calculate_streak_factor(self, streak: int) -> float:
        """
        Calculate momentum factor based on winning/losing streak.

        Args:
            streak: Number of consecutive wins (positive) or losses (negative)

        Returns:
            Adjustment factor (typically -0.05 to +0.05)
        """
        # Cap at +/- 5 games
        streak = max(-5, min(5, streak))

        # Each game in streak worth ~1% probability
        return streak * 0.01

    def calculate_rest_advantage(
        self,
        team_a_days_rest: int,
        team_b_days_rest: int
    ) -> float:
        """
        Calculate advantage based on days of rest.

        Args:
            team_a_days_rest: Days since team A's last game
            team_b_days_rest: Days since team B's last game

        Returns:
            Probability adjustment for team A
        """
        rest_diff = team_a_days_rest - team_b_days_rest

        # Teams with 3+ more days rest have small advantage
        if abs(rest_diff) >= 3:
            return 0.02 if rest_diff > 0 else -0.02

        return 0.0


class PredictionModel:
    """Combined prediction model using Elo and statistical features."""

    def __init__(
        self,
        elo_system: EloRatingSystem,
        statistical_predictor: StatisticalPredictor
    ):
        """
        Initialize prediction model.

        Args:
            elo_system: Elo rating system instance
            statistical_predictor: Statistical predictor instance
        """
        self.elo = elo_system
        self.stats = statistical_predictor

    def predict_game(
        self,
        team_a: str,
        team_b: str,
        team_a_stats: Dict,
        team_b_stats: Dict,
        is_team_a_home: bool = False,
        team_a_streak: int = 0,
        team_b_streak: int = 0
    ) -> Dict[str, float]:
        """
        Generate comprehensive game prediction.

        Args:
            team_a: First team name
            team_b: Second team name
            team_a_stats: Team A statistics dictionary
            team_b_stats: Team B statistics dictionary
            is_team_a_home: Whether team A is at home
            team_a_streak: Team A's current streak
            team_b_streak: Team B's current streak

        Returns:
            Dictionary with prediction results
        """
        # Calculate Elo-based probability
        home_adv = 70 if is_team_a_home else (-70 if not is_team_a_home else 0)
        elo_prob = self.elo.predict_win_probability(team_a, team_b, home_adv)

        # Calculate point differential probability
        ppg_prob, expected_diff = self.stats.calculate_point_differential_probability(
            team_a_stats.get('ppg', 70),
            team_a_stats.get('oppg', 70),
            team_b_stats.get('ppg', 70),
            team_b_stats.get('oppg', 70),
            is_team_a_home
        )

        # Calculate efficiency probability if available
        efficiency_prob = None
        if all(k in team_a_stats for k in ['offensive_rating', 'defensive_rating']) and \
           all(k in team_b_stats for k in ['offensive_rating', 'defensive_rating']):
            efficiency_prob = self.stats.calculate_efficiency_probability(
                team_a_stats['offensive_rating'],
                team_a_stats['defensive_rating'],
                team_b_stats['offensive_rating'],
                team_b_stats['defensive_rating'],
                is_team_a_home
            )

        # Combine probabilities
        probabilities = [elo_prob, ppg_prob]
        weights = [0.4, 0.4]

        if efficiency_prob:
            probabilities.append(efficiency_prob)
            weights = [0.35, 0.35, 0.3]

        base_prob = self.stats.combine_probabilities(probabilities, weights)

        # Apply streak adjustments
        streak_adj = (
            self.stats.calculate_streak_factor(team_a_streak) -
            self.stats.calculate_streak_factor(team_b_streak)
        )

        final_prob = max(0.01, min(0.99, base_prob + streak_adj))

        return {
            'team_a_win_probability': final_prob * 100,
            'team_b_win_probability': (1 - final_prob) * 100,
            'expected_point_differential': expected_diff,
            'elo_probability': elo_prob * 100,
            'statistical_probability': ppg_prob * 100,
            'efficiency_probability': efficiency_prob * 100 if efficiency_prob else None,
            'streak_adjustment': streak_adj * 100,
            'confidence_score': self._calculate_confidence(probabilities)
        }

    def _calculate_confidence(self, probabilities: List[float]) -> float:
        """
        Calculate confidence score based on agreement between models.

        Args:
            probabilities: List of probability estimates

        Returns:
            Confidence score (0-100)
        """
        if len(probabilities) < 2:
            return 50.0

        # Calculate standard deviation
        mean = sum(probabilities) / len(probabilities)
        variance = sum((p - mean) ** 2 for p in probabilities) / len(probabilities)
        std_dev = math.sqrt(variance)

        # Lower std dev = higher confidence
        # Map std dev of 0-0.2 to confidence of 100-50
        confidence = max(50, 100 - (std_dev * 250))

        return confidence
