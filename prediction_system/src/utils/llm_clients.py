"""
LLM client integrations for DeepSeek and Grok.
Handles API calls and response parsing.
"""

import os
import json
import logging
from typing import Dict, Any, Optional, List
from openai import OpenAI

logger = logging.getLogger(__name__)


class DeepSeekClient:
    """Client for DeepSeek API (cost-optimized for data processing)."""

    def __init__(self, api_key: str, model: str = "deepseek-chat"):
        """
        Initialize DeepSeek client.

        Args:
            api_key: DeepSeek API key
            model: Model name to use
        """
        self.api_key = api_key
        self.model = model
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com/v1"
        )

    def extract_features(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract and normalize features from game data.

        Args:
            game_data: Raw game and team data

        Returns:
            Processed features dictionary
        """
        prompt = f"""
Analyze the following basketball game data and extract key features for prediction.
Focus on quantitative metrics that indicate team strength.

Game Data:
{json.dumps(game_data, indent=2)}

Extract and return a JSON object with the following structure:
{{
    "team_a_features": {{
        "offensive_strength": <score 0-100>,
        "defensive_strength": <score 0-100>,
        "recent_form": <score 0-100>,
        "home_advantage": <score 0-100>
    }},
    "team_b_features": {{
        "offensive_strength": <score 0-100>,
        "defensive_strength": <score 0-100>,
        "recent_form": <score 0-100>,
        "home_advantage": <score 0-100>
    }},
    "context_factors": {{
        "conference_strength_diff": <score -100 to 100>,
        "ranking_diff": <score -100 to 100>,
        "rest_advantage": <score -10 to 10>
    }}
}}

Return only the JSON object, no additional text.
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a data analyst specializing in basketball statistics. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1000
            )

            content = response.choices[0].message.content
            # Try to parse JSON from response
            return json.loads(content)

        except Exception as e:
            logger.error(f"Error in feature extraction: {e}")
            return self._get_default_features()

    def weigh_factors(self, factors: Dict[str, Any]) -> Dict[str, float]:
        """
        Determine optimal weights for prediction factors.

        Args:
            factors: Dictionary of factors and their values

        Returns:
            Dictionary of factor weights
        """
        prompt = f"""
Given the following prediction factors for a basketball game, assign optimal weights.
Weights should sum to 1.0.

Factors:
{json.dumps(factors, indent=2)}

Return a JSON object mapping each factor to its weight (0.0 to 1.0):
{{
    "elo_rating": <weight>,
    "point_differential": <weight>,
    "efficiency_rating": <weight>,
    "recent_form": <weight>,
    "home_advantage": <weight>
}}

Consider:
- Elo is historically reliable
- Recent form matters more late in season
- Home advantage is consistent
- Efficiency ratings are predictive

Return only the JSON object.
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a statistician. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=500
            )

            content = response.choices[0].message.content
            return json.loads(content)

        except Exception as e:
            logger.error(f"Error in factor weighing: {e}")
            return {
                "elo_rating": 0.35,
                "point_differential": 0.25,
                "efficiency_rating": 0.20,
                "recent_form": 0.10,
                "home_advantage": 0.10
            }

    def _get_default_features(self) -> Dict[str, Any]:
        """Return default feature structure if extraction fails."""
        return {
            "team_a_features": {
                "offensive_strength": 50,
                "defensive_strength": 50,
                "recent_form": 50,
                "home_advantage": 0
            },
            "team_b_features": {
                "offensive_strength": 50,
                "defensive_strength": 50,
                "recent_form": 50,
                "home_advantage": 0
            },
            "context_factors": {
                "conference_strength_diff": 0,
                "ranking_diff": 0,
                "rest_advantage": 0
            }
        }


class GrokClient:
    """Client for Grok API (premium reasoning for final predictions)."""

    def __init__(self, api_key: str, model: str = "grok-beta"):
        """
        Initialize Grok client.

        Args:
            api_key: Grok API key
            model: Model name to use
        """
        self.api_key = api_key
        self.model = model
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.x.ai/v1"
        )

    def generate_prediction(
        self,
        team_a: str,
        team_b: str,
        statistical_prob: float,
        features: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate final prediction with reasoning.

        Args:
            team_a: First team name
            team_b: Second team name
            statistical_prob: Baseline statistical probability (0-100)
            features: Extracted features
            context: Additional context (rankings, streaks, etc.)

        Returns:
            Prediction with reasoning
        """
        prompt = f"""
You are an expert basketball analyst. Analyze this matchup and provide a refined win probability.

MATCHUP: {team_a} vs {team_b}

STATISTICAL BASELINE:
- Win probability for {team_a}: {statistical_prob:.1f}%

TEAM FEATURES:
{json.dumps(features, indent=2)}

CONTEXT:
{json.dumps(context, indent=2)}

TASK:
1. Analyze all factors step-by-step
2. Consider:
   - Recent performance trends
   - Head-to-head history
   - Strength of schedule
   - Key matchup advantages
   - Home/away splits
   - Conference dynamics
3. Provide final win probability (0-100%)
4. Explain your reasoning concisely

Return JSON:
{{
    "final_probability": <0-100>,
    "confidence": <"high"|"medium"|"low">,
    "key_factors": [<list of 3-5 key factors>],
    "reasoning": "<2-3 sentence explanation>",
    "upset_potential": <0-100>,
    "recommended_bet": <"team_a"|"team_b"|"avoid">
}}
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional basketball analyst with deep statistical knowledge. Use reasoning to refine predictions. Return only valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.4,
                max_tokens=1500
            )

            content = response.choices[0].message.content

            # Try to extract JSON from response
            # Sometimes LLMs wrap JSON in markdown code blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            result = json.loads(content)
            return result

        except Exception as e:
            logger.error(f"Error in prediction generation: {e}")
            return {
                "final_probability": statistical_prob,
                "confidence": "medium",
                "key_factors": ["Statistical baseline used due to processing error"],
                "reasoning": f"Using statistical probability of {statistical_prob:.1f}%",
                "upset_potential": 50,
                "recommended_bet": "avoid"
            }

    def generate_game_insights(
        self,
        game_data: Dict[str, Any],
        prediction: Dict[str, Any]
    ) -> str:
        """
        Generate expert-level insights for a game.

        Args:
            game_data: Game and team data
            prediction: Prediction results

        Returns:
            Formatted insights text
        """
        prompt = f"""
You are a college basketball expert writing preview analysis.

GAME: {game_data.get('home_team')} vs {game_data.get('away_team')}

PREDICTION:
{json.dumps(prediction, indent=2)}

Write a concise 3-4 sentence expert preview covering:
1. Key matchup factors
2. What to watch for
3. Prediction summary

Style: Professional, insightful, specific.
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a professional basketball analyst."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.6,
                max_tokens=300
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            return f"Prediction: {prediction.get('final_probability', 50):.1f}% win probability."

    def batch_rank_games(
        self,
        games: List[Dict[str, Any]],
        criteria: str = "value"
    ) -> List[Dict[str, Any]]:
        """
        Rank multiple games by specified criteria.

        Args:
            games: List of game predictions
            criteria: Ranking criteria ("value", "confidence", "upset_potential")

        Returns:
            Ranked list of games
        """
        # For cost optimization, use simple ranking rather than LLM
        # LLM call for each game would be expensive
        if criteria == "value":
            # Rank by confidence and probability spread
            ranked = sorted(
                games,
                key=lambda g: (
                    g.get('prediction', {}).get('confidence_score', 0) *
                    abs(g.get('prediction', {}).get('team_a_win_probability', 50) - 50)
                ),
                reverse=True
            )
        elif criteria == "upset_potential":
            ranked = sorted(
                games,
                key=lambda g: g.get('prediction', {}).get('upset_potential', 0),
                reverse=True
            )
        else:  # confidence
            ranked = sorted(
                games,
                key=lambda g: g.get('prediction', {}).get('confidence_score', 0),
                reverse=True
            )

        return ranked


def create_llm_clients(deepseek_key: str, grok_key: str) -> tuple:
    """
    Factory function to create LLM clients.

    Args:
        deepseek_key: DeepSeek API key
        grok_key: Grok API key

    Returns:
        Tuple of (DeepSeekClient, GrokClient)
    """
    deepseek = DeepSeekClient(deepseek_key)
    grok = GrokClient(grok_key)
    return deepseek, grok
