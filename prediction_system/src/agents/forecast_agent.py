"""
ForecastAgent: Responsible for final predictions using Grok's reasoning capabilities.
Refines statistical predictions with contextual analysis.
"""

import logging
from typing import Dict, List, Any, Optional

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from src.utils.llm_clients import GrokClient

logger = logging.getLogger(__name__)


class ForecastAgent:
    """Agent for final prediction generation using Grok reasoning."""

    def __init__(self, grok_client: GrokClient):
        """
        Initialize ForecastAgent.

        Args:
            grok_client: Grok client instance
        """
        self.grok = grok_client

    def refine_prediction(
        self,
        game_data: Dict[str, Any],
        statistical_prediction: Dict[str, Any],
        features: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Refine statistical prediction using Grok reasoning.

        Args:
            game_data: Game information
            statistical_prediction: Baseline statistical prediction
            features: Game features

        Returns:
            Refined prediction with reasoning
        """
        home_team = statistical_prediction.get('home_team', 'Team A')
        away_team = statistical_prediction.get('away_team', 'Team B')
        stat_prob = statistical_prediction.get('team_a_win_probability', 50)

        # Build context for Grok
        context = self._build_context(features, statistical_prediction)

        # Get Grok's refined prediction
        grok_result = self.grok.generate_prediction(
            team_a=home_team,
            team_b=away_team,
            statistical_prob=stat_prob,
            features=features,
            context=context
        )

        # Combine with statistical prediction
        final_prediction = {
            **statistical_prediction,
            'final_home_win_probability': grok_result.get('final_probability', stat_prob),
            'final_away_win_probability': 100 - grok_result.get('final_probability', stat_prob),
            'grok_confidence': grok_result.get('confidence', 'medium'),
            'key_factors': grok_result.get('key_factors', []),
            'reasoning': grok_result.get('reasoning', ''),
            'upset_potential': grok_result.get('upset_potential', 50),
            'recommended_action': grok_result.get('recommended_bet', 'avoid'),
            'prediction_sources': {
                'statistical': stat_prob,
                'grok_refined': grok_result.get('final_probability', stat_prob)
            }
        }

        return final_prediction

    def generate_insights(
        self,
        game_data: Dict[str, Any],
        final_prediction: Dict[str, Any]
    ) -> str:
        """
        Generate expert insights for a game.

        Args:
            game_data: Game information
            final_prediction: Final prediction results

        Returns:
            Formatted insights text
        """
        insights = self.grok.generate_game_insights(game_data, final_prediction)
        return insights

    def refine_predictions_batch(
        self,
        predictions: List[Dict[str, Any]],
        max_refinements: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Refine multiple predictions (with optional limit to control costs).

        Args:
            predictions: List of game predictions
            max_refinements: Maximum number to refine (None = all)

        Returns:
            List of refined predictions
        """
        # Sort by value score or confidence to prioritize important games
        sorted_preds = sorted(
            predictions,
            key=lambda p: p.get('value_score', 0) + p['prediction'].get('confidence_score', 0),
            reverse=True
        )

        # Limit refinements if specified
        to_refine = sorted_preds[:max_refinements] if max_refinements else sorted_preds
        no_refinement = sorted_preds[max_refinements:] if max_refinements else []

        refined_predictions = []

        # Refine selected games
        for pred_data in to_refine:
            game = pred_data.get('game', {})
            features = pred_data.get('features', {})
            stat_pred = pred_data.get('prediction', {})

            try:
                refined = self.refine_prediction(game, stat_pred, features)

                refined_predictions.append({
                    'game': game,
                    'features': features,
                    'prediction': refined,
                    'refined_by_grok': True
                })

            except Exception as e:
                logger.error(f"Error refining prediction for game {game.get('id')}: {e}")
                # Fall back to statistical prediction
                refined_predictions.append({
                    **pred_data,
                    'refined_by_grok': False,
                    'refinement_error': str(e)
                })

        # Add unrefined games
        for pred_data in no_refinement:
            refined_predictions.append({
                **pred_data,
                'refined_by_grok': False,
                'reason': 'Cost optimization - lower priority game'
            })

        logger.info(
            f"Refined {len(to_refine)} predictions, "
            f"{len(no_refinement)} kept as statistical only"
        )

        return refined_predictions

    def rank_by_confidence(
        self,
        predictions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Rank predictions by Grok confidence.

        Args:
            predictions: List of predictions

        Returns:
            Ranked list
        """
        confidence_map = {'high': 3, 'medium': 2, 'low': 1}

        ranked = sorted(
            predictions,
            key=lambda p: (
                confidence_map.get(p['prediction'].get('grok_confidence', 'medium'), 2),
                p['prediction'].get('confidence_score', 0)
            ),
            reverse=True
        )

        return ranked

    def filter_high_confidence(
        self,
        predictions: List[Dict[str, Any]],
        min_threshold: float = 70.0,
        require_grok: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Filter for high-confidence predictions.

        Args:
            predictions: List of predictions
            min_threshold: Minimum confidence threshold
            require_grok: Whether to require Grok refinement

        Returns:
            Filtered list
        """
        filtered = []

        for pred in predictions:
            prediction = pred.get('prediction', {})

            # Check if refined by Grok (if required)
            if require_grok and not pred.get('refined_by_grok', False):
                continue

            # Check confidence threshold
            final_prob = prediction.get('final_home_win_probability',
                                       prediction.get('team_a_win_probability', 50))

            # High confidence = clear favorite (>70% or <30%)
            if final_prob >= min_threshold or final_prob <= (100 - min_threshold):
                # Also check Grok confidence
                if prediction.get('grok_confidence') in ['high', 'medium']:
                    filtered.append(pred)

        logger.info(f"Filtered to {len(filtered)} high-confidence predictions")
        return filtered

    def generate_daily_summary(
        self,
        predictions: List[Dict[str, Any]],
        date: str
    ) -> Dict[str, Any]:
        """
        Generate summary for a day's predictions.

        Args:
            predictions: List of predictions for the day
            date: Date string

        Returns:
            Summary dictionary
        """
        high_conf = self.filter_high_confidence(predictions, min_threshold=70)
        upsets = [p for p in predictions if p['prediction'].get('upset_potential', 0) > 60]

        # Top picks
        top_picks = sorted(
            high_conf,
            key=lambda p: p['prediction'].get('final_home_win_probability', 50),
            reverse=True
        )[:5]

        summary = {
            'date': date,
            'total_games': len(predictions),
            'high_confidence_picks': len(high_conf),
            'potential_upsets': len(upsets),
            'top_picks': [
                {
                    'matchup': f"{p['prediction']['home_team']} vs {p['prediction']['away_team']}",
                    'pick': p['prediction']['home_team'] if p['prediction'].get('final_home_win_probability', 0) > 50 else p['prediction']['away_team'],
                    'confidence': p['prediction'].get('final_home_win_probability', 50),
                    'reasoning': p['prediction'].get('reasoning', '')
                }
                for p in top_picks
            ],
            'upset_alerts': [
                {
                    'matchup': f"{p['prediction']['home_team']} vs {p['prediction']['away_team']}",
                    'upset_potential': p['prediction'].get('upset_potential', 0),
                    'key_factors': p['prediction'].get('key_factors', [])
                }
                for p in upsets[:3]
            ]
        }

        return summary

    def _build_context(
        self,
        features: Dict[str, Any],
        statistical_prediction: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Build context dictionary for Grok.

        Args:
            features: Game features
            statistical_prediction: Statistical prediction

        Returns:
            Context dictionary
        """
        home_data = features.get('home_team_data', {})
        away_data = features.get('away_team_data', {})
        matchup = features.get('matchup_context', {})

        context = {
            'home_team': {
                'record': f"{home_data.get('wins', 0)}-{home_data.get('losses', 0)}",
                'ranking': home_data.get('ranking'),
                'streak': home_data.get('recent_form', {}).get('streak', 0),
                'recent_wins': home_data.get('recent_form', {}).get('wins', 0),
                'ppg': home_data.get('ppg', 0),
                'oppg': home_data.get('oppg', 0),
                'conference': home_data.get('conference')
            },
            'away_team': {
                'record': f"{away_data.get('wins', 0)}-{away_data.get('losses', 0)}",
                'ranking': away_data.get('ranking'),
                'streak': away_data.get('recent_form', {}).get('streak', 0),
                'recent_wins': away_data.get('recent_form', {}).get('wins', 0),
                'ppg': away_data.get('ppg', 0),
                'oppg': away_data.get('oppg', 0),
                'conference': away_data.get('conference')
            },
            'head_to_head': matchup.get('head_to_head', {}),
            'statistical_metrics': {
                'elo_prob': statistical_prediction.get('elo_probability'),
                'efficiency_prob': statistical_prediction.get('efficiency_probability'),
                'expected_diff': statistical_prediction.get('expected_point_differential')
            }
        }

        return context
