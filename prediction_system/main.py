#!/usr/bin/env python
"""
Main entry point for Basketball Prediction System.
Can be run from command line for quick predictions.
"""

import sys
import argparse
import json
import logging
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import (
    CFBD_API_KEY, DEEPSEEK_API_KEY, GROK_API_KEY,
    CACHE_DB_PATH, CURRENT_SEASON,
    ELO_K_FACTOR, HOME_ADVANTAGE_POINTS, CACHE_EXPIRY_HOURS,
    validate_config
)
from src.agents.orchestrator import PredictionOrchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main command-line interface."""
    parser = argparse.ArgumentParser(
        description='Basketball Prediction System - AI-powered game forecasts'
    )

    parser.add_argument(
        'command',
        choices=['upcoming', 'picks', 'upsets', 'daily', 'init', 'cache-stats'],
        help='Command to execute'
    )

    parser.add_argument(
        '--days',
        type=int,
        default=14,
        help='Number of days to look ahead (default: 14)'
    )

    parser.add_argument(
        '--date',
        type=str,
        help='Specific date for daily predictions (YYYY-MM-DD)'
    )

    parser.add_argument(
        '--refine',
        type=int,
        default=10,
        help='Number of games to refine with Grok (default: 10)'
    )

    parser.add_argument(
        '--min-confidence',
        type=float,
        default=70.0,
        help='Minimum confidence threshold for picks (default: 70.0)'
    )

    parser.add_argument(
        '--max-results',
        type=int,
        default=10,
        help='Maximum number of results to show (default: 10)'
    )

    parser.add_argument(
        '--output',
        type=str,
        choices=['text', 'json'],
        default='text',
        help='Output format (default: text)'
    )

    parser.add_argument(
        '--season',
        type=int,
        default=CURRENT_SEASON,
        help=f'Season year (default: {CURRENT_SEASON})'
    )

    args = parser.parse_args()

    try:
        # Validate configuration
        validate_config()

        # Initialize orchestrator
        logger.info("Initializing prediction system...")
        orchestrator = PredictionOrchestrator(
            cfbd_api_key=CFBD_API_KEY,
            deepseek_api_key=DEEPSEEK_API_KEY,
            grok_api_key=GROK_API_KEY,
            cache_db_path=str(CACHE_DB_PATH),
            cache_expiry_hours=CACHE_EXPIRY_HOURS,
            elo_k_factor=ELO_K_FACTOR,
            home_advantage=HOME_ADVANTAGE_POINTS
        )

        # Execute command
        if args.command == 'init':
            logger.info(f"Initializing system for {args.season} season...")
            orchestrator.initialize_system(season=args.season)
            print(f"\nSystem initialized successfully for {args.season} season!")
            print("Team Elo ratings have been calculated.")

        elif args.command == 'upcoming':
            logger.info(f"Getting predictions for next {args.days} days...")
            predictions = orchestrator.predict_upcoming_games(
                days_ahead=args.days,
                season=args.season,
                refine_top_n=args.refine
            )

            if args.output == 'json':
                print(json.dumps(predictions, indent=2, default=str))
            else:
                print_upcoming_games(predictions, args.max_results)

        elif args.command == 'picks':
            logger.info("Getting high-confidence picks...")
            picks = orchestrator.get_high_confidence_picks(
                days_ahead=args.days,
                season=args.season,
                min_confidence=args.min_confidence,
                max_picks=args.max_results
            )

            if args.output == 'json':
                print(json.dumps(picks, indent=2, default=str))
            else:
                print_picks(picks)

        elif args.command == 'upsets':
            logger.info("Identifying upset alerts...")
            upsets = orchestrator.get_upset_alerts(
                days_ahead=args.days,
                season=args.season,
                max_alerts=args.max_results
            )

            if args.output == 'json':
                print(json.dumps(upsets, indent=2, default=str))
            else:
                print_upsets(upsets)

        elif args.command == 'daily':
            if not args.date:
                args.date = datetime.now().strftime("%Y-%m-%d")

            logger.info(f"Getting predictions for {args.date}...")
            result = orchestrator.get_daily_predictions(
                date=args.date,
                season=args.season,
                refine_top_n=5
            )

            if args.output == 'json':
                print(json.dumps(result, indent=2, default=str))
            else:
                print_daily_predictions(result)

        elif args.command == 'cache-stats':
            stats = orchestrator.get_cache_stats()
            print("\n=== Cache Statistics ===")
            for key, value in stats.items():
                print(f"{key}: {value}")

        # Cleanup
        orchestrator.shutdown()

    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


def print_upcoming_games(predictions, max_results):
    """Print upcoming games in text format."""
    print("\n" + "="*80)
    print(f"UPCOMING GAME PREDICTIONS (showing top {min(max_results, len(predictions))})")
    print("="*80)

    for i, pred in enumerate(predictions[:max_results], 1):
        game = pred.get('game', {})
        prediction = pred.get('prediction', {})

        home_team = prediction.get('home_team', game.get('home_team', 'Home'))
        away_team = prediction.get('away_team', game.get('away_team', 'Away'))
        home_prob = prediction.get('final_home_win_probability',
                                   prediction.get('team_a_win_probability', 50))

        print(f"\n{i}. {home_team} vs {away_team}")
        print(f"   Date: {game.get('start_date', 'TBD')}")
        print(f"   Prediction: {home_team} {home_prob:.1f}% - {away_team} {100-home_prob:.1f}%")
        print(f"   Confidence: {prediction.get('confidence_tier', 'N/A').upper()}")

        if prediction.get('reasoning'):
            print(f"   Analysis: {prediction['reasoning']}")


def print_picks(picks):
    """Print high-confidence picks in text format."""
    print("\n" + "="*80)
    print(f"HIGH CONFIDENCE PICKS ({len(picks)} games)")
    print("="*80)

    for i, pick in enumerate(picks, 1):
        prediction = pick.get('prediction', {})

        home_team = prediction.get('home_team', 'Home')
        away_team = prediction.get('away_team', 'Away')
        home_prob = prediction.get('final_home_win_probability',
                                   prediction.get('team_a_win_probability', 50))

        winner = home_team if home_prob > 50 else away_team
        win_prob = max(home_prob, 100 - home_prob)

        print(f"\n{i}. {home_team} vs {away_team}")
        print(f"   PICK: {winner} ({win_prob:.1f}% confidence)")

        if prediction.get('reasoning'):
            print(f"   Reason: {prediction['reasoning']}")

        if prediction.get('key_factors'):
            print("   Key Factors:")
            for factor in prediction['key_factors'][:3]:
                print(f"     - {factor}")


def print_upsets(upsets):
    """Print upset alerts in text format."""
    print("\n" + "="*80)
    print(f"UPSET ALERTS ({len(upsets)} games)")
    print("="*80)

    for i, upset in enumerate(upsets, 1):
        prediction = upset.get('prediction', {})

        home_team = prediction.get('home_team', 'Home')
        away_team = prediction.get('away_team', 'Away')
        upset_potential = prediction.get('upset_potential', 0)

        print(f"\n{i}. {home_team} vs {away_team}")
        print(f"   Upset Potential: {upset_potential}%")

        if prediction.get('reasoning'):
            print(f"   Why: {prediction['reasoning']}")


def print_daily_predictions(result):
    """Print daily predictions with summary."""
    print("\n" + "="*80)
    print(f"PREDICTIONS FOR {result.get('date')}")
    print("="*80)

    summary = result.get('summary', {})
    print(f"\nTotal Games: {summary.get('total_games', 0)}")
    print(f"High Confidence Picks: {summary.get('high_confidence_picks', 0)}")
    print(f"Potential Upsets: {summary.get('potential_upsets', 0)}")

    top_picks = summary.get('top_picks', [])
    if top_picks:
        print("\n--- TOP PICKS ---")
        for pick in top_picks:
            print(f"\n{pick.get('matchup')}")
            print(f"  PICK: {pick.get('pick')} ({pick.get('confidence', 0):.1f}%)")
            if pick.get('reasoning'):
                print(f"  {pick['reasoning']}")


if __name__ == '__main__':
    main()
