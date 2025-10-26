"""
Unit tests for statistical models.
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from src.models.statistical_models import (
    EloRatingSystem,
    StatisticalPredictor,
    PredictionModel
)


class TestEloRatingSystem:
    """Tests for Elo rating system."""

    def test_initialization(self):
        """Test Elo system initialization."""
        elo = EloRatingSystem(k_factor=32, initial_rating=1500)
        assert elo.k_factor == 32
        assert elo.initial_rating == 1500

    def test_get_rating_new_team(self):
        """Test getting rating for new team."""
        elo = EloRatingSystem(initial_rating=1500)
        rating = elo.get_rating("Duke")
        assert rating == 1500

    def test_expected_score(self):
        """Test expected score calculation."""
        elo = EloRatingSystem()
        # Equal ratings should give 0.5 expected score
        expected = elo.expected_score(1500, 1500)
        assert abs(expected - 0.5) < 0.01

        # Higher rating should have higher expected score
        expected_high = elo.expected_score(1600, 1500)
        assert expected_high > 0.5

    def test_update_ratings(self):
        """Test rating updates after game."""
        elo = EloRatingSystem(k_factor=32, initial_rating=1500)

        # Team A wins
        new_a, new_b = elo.update_ratings("Duke", "UNC", 80, 70)

        # Winner rating should increase
        assert new_a > 1500
        # Loser rating should decrease
        assert new_b < 1500

        # Ratings should be symmetric
        assert abs((new_a - 1500) + (new_b - 1500)) < 0.1

    def test_initialize_from_records(self):
        """Test initialization from team records."""
        elo = EloRatingSystem(initial_rating=1500)

        records = {
            "Duke": (20, 5),  # 80% win rate
            "UNC": (10, 15),  # 40% win rate
        }

        elo.initialize_from_records(records)

        duke_rating = elo.get_rating("Duke")
        unc_rating = elo.get_rating("UNC")

        # Duke should have higher rating
        assert duke_rating > unc_rating
        # Duke rating should be above initial
        assert duke_rating > 1500
        # UNC rating should be below initial
        assert unc_rating < 1500


class TestStatisticalPredictor:
    """Tests for statistical predictor."""

    def test_initialization(self):
        """Test predictor initialization."""
        predictor = StatisticalPredictor(home_advantage_points=3.5)
        assert predictor.home_advantage == 3.5

    def test_point_differential_probability(self):
        """Test point differential probability calculation."""
        predictor = StatisticalPredictor()

        # Even teams
        prob, diff = predictor.calculate_point_differential_probability(
            70, 70, 70, 70, is_team_a_home=False
        )

        assert abs(prob - 0.5) < 0.1
        assert abs(diff) < 1.0

    def test_home_advantage(self):
        """Test home advantage effect."""
        predictor = StatisticalPredictor(home_advantage_points=3.5)

        # Same stats, one at home
        prob_neutral, _ = predictor.calculate_point_differential_probability(
            70, 70, 70, 70, is_team_a_home=False
        )

        prob_home, diff_home = predictor.calculate_point_differential_probability(
            70, 70, 70, 70, is_team_a_home=True
        )

        # Home team should have higher probability
        assert prob_home > prob_neutral
        # Expected differential should favor home team
        assert diff_home > 0

    def test_combine_probabilities(self):
        """Test probability combination."""
        predictor = StatisticalPredictor()

        probs = [0.6, 0.7, 0.8]

        # Equal weights
        combined = predictor.combine_probabilities(probs)
        assert abs(combined - 0.7) < 0.01

        # Custom weights
        weights = [0.5, 0.3, 0.2]
        combined_weighted = predictor.combine_probabilities(probs, weights)
        assert 0.6 < combined_weighted < 0.7

    def test_streak_factor(self):
        """Test streak factor calculation."""
        predictor = StatisticalPredictor()

        # Winning streak
        factor_win = predictor.calculate_streak_factor(3)
        assert factor_win > 0

        # Losing streak
        factor_loss = predictor.calculate_streak_factor(-3)
        assert factor_loss < 0

        # Factors should be symmetric
        assert abs(factor_win + factor_loss) < 0.001


class TestPredictionModel:
    """Tests for combined prediction model."""

    def test_predict_game(self):
        """Test game prediction."""
        elo = EloRatingSystem()
        predictor = StatisticalPredictor()
        model = PredictionModel(elo, predictor)

        # Initialize ratings
        elo.initialize_from_records({
            "Duke": (20, 5),
            "UNC": (10, 15)
        })

        team_a_stats = {
            'ppg': 75,
            'oppg': 65,
            'offensive_rating': 110,
            'defensive_rating': 95
        }

        team_b_stats = {
            'ppg': 68,
            'oppg': 72,
            'offensive_rating': 100,
            'defensive_rating': 105
        }

        prediction = model.predict_game(
            team_a="Duke",
            team_b="UNC",
            team_a_stats=team_a_stats,
            team_b_stats=team_b_stats,
            is_team_a_home=True,
            team_a_streak=3,
            team_b_streak=-2
        )

        # Check prediction structure
        assert 'team_a_win_probability' in prediction
        assert 'team_b_win_probability' in prediction
        assert 'expected_point_differential' in prediction
        assert 'confidence_score' in prediction

        # Probabilities should sum to ~100
        total_prob = prediction['team_a_win_probability'] + prediction['team_b_win_probability']
        assert abs(total_prob - 100) < 0.1

        # Duke should be favored (better record, home, better stats, winning streak)
        assert prediction['team_a_win_probability'] > 50


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
