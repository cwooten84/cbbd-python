"""
Flask web application for Basketball Prediction System.
Provides calendar view and game details.
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
import logging

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from flask import Flask, render_template, jsonify, request
from flask_cors import CORS

from src.config import (
    CFBD_API_KEY, DEEPSEEK_API_KEY, GROK_API_KEY,
    CACHE_DB_PATH, CACHE_EXPIRY_HOURS,
    ELO_K_FACTOR, HOME_ADVANTAGE_POINTS,
    CURRENT_SEASON, FLASK_HOST, FLASK_PORT, FLASK_DEBUG
)
from src.agents.orchestrator import PredictionOrchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize orchestrator
orchestrator = None


def get_orchestrator():
    """Get or create orchestrator instance."""
    global orchestrator
    if orchestrator is None:
        orchestrator = PredictionOrchestrator(
            cfbd_api_key=CFBD_API_KEY,
            deepseek_api_key=DEEPSEEK_API_KEY,
            grok_api_key=GROK_API_KEY,
            cache_db_path=str(CACHE_DB_PATH),
            cache_expiry_hours=CACHE_EXPIRY_HOURS,
            elo_k_factor=ELO_K_FACTOR,
            home_advantage=HOME_ADVANTAGE_POINTS
        )
        # Initialize system
        orchestrator.initialize_system(season=CURRENT_SEASON)
    return orchestrator


@app.route('/')
def index():
    """Home page with calendar view."""
    return render_template('index.html')


@app.route('/api/predictions/upcoming')
def get_upcoming_predictions():
    """
    API endpoint for upcoming predictions.

    Query params:
    - days: Number of days ahead (default: 14)
    - conference: Optional conference filter
    - refine_top: Number to refine with Grok (default: 10)
    """
    try:
        days = int(request.args.get('days', 14))
        conference = request.args.get('conference')
        refine_top = int(request.args.get('refine_top', 10))

        orch = get_orchestrator()
        predictions = orch.predict_upcoming_games(
            days_ahead=days,
            season=CURRENT_SEASON,
            conference=conference,
            refine_top_n=refine_top
        )

        return jsonify({
            'success': True,
            'predictions': predictions,
            'count': len(predictions)
        })

    except Exception as e:
        logger.error(f"Error getting predictions: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/predictions/daily/<date>')
def get_daily_predictions(date):
    """
    API endpoint for predictions on a specific date.

    Args:
        date: Date string (YYYY-MM-DD)
    """
    try:
        orch = get_orchestrator()
        result = orch.get_daily_predictions(
            date=date,
            season=CURRENT_SEASON,
            refine_top_n=5
        )

        return jsonify({
            'success': True,
            **result
        })

    except Exception as e:
        logger.error(f"Error getting daily predictions: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/predictions/game/<int:game_id>')
def get_game_prediction(game_id):
    """
    API endpoint for single game prediction with details.

    Args:
        game_id: Game ID
    """
    try:
        use_grok = request.args.get('grok', 'true').lower() == 'true'

        orch = get_orchestrator()
        result = orch.predict_single_game(
            game_id=game_id,
            season=CURRENT_SEASON,
            use_grok=use_grok
        )

        return jsonify({
            'success': True,
            **result
        })

    except Exception as e:
        logger.error(f"Error getting game prediction: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/picks/high-confidence')
def get_high_confidence_picks():
    """
    API endpoint for high-confidence picks.

    Query params:
    - days: Number of days ahead (default: 7)
    - min_confidence: Minimum confidence threshold (default: 70)
    - max_picks: Maximum number of picks (default: 10)
    """
    try:
        days = int(request.args.get('days', 7))
        min_confidence = float(request.args.get('min_confidence', 70.0))
        max_picks = int(request.args.get('max_picks', 10))

        orch = get_orchestrator()
        picks = orch.get_high_confidence_picks(
            days_ahead=days,
            season=CURRENT_SEASON,
            min_confidence=min_confidence,
            max_picks=max_picks
        )

        return jsonify({
            'success': True,
            'picks': picks,
            'count': len(picks)
        })

    except Exception as e:
        logger.error(f"Error getting high-confidence picks: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/alerts/upsets')
def get_upset_alerts():
    """
    API endpoint for upset alerts.

    Query params:
    - days: Number of days ahead (default: 7)
    - max_alerts: Maximum number of alerts (default: 5)
    """
    try:
        days = int(request.args.get('days', 7))
        max_alerts = int(request.args.get('max_alerts', 5))

        orch = get_orchestrator()
        alerts = orch.get_upset_alerts(
            days_ahead=days,
            season=CURRENT_SEASON,
            max_alerts=max_alerts
        )

        return jsonify({
            'success': True,
            'alerts': alerts,
            'count': len(alerts)
        })

    except Exception as e:
        logger.error(f"Error getting upset alerts: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/calendar/<year>/<month>')
def get_calendar_data(year, month):
    """
    API endpoint for calendar view data.

    Args:
        year: Year
        month: Month (1-12)
    """
    try:
        # Get first and last day of month
        year_int = int(year)
        month_int = int(month)

        start_date = datetime(year_int, month_int, 1)
        if month_int == 12:
            end_date = datetime(year_int + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = datetime(year_int, month_int + 1, 1) - timedelta(days=1)

        # Get predictions for the month
        days_in_month = (end_date - start_date).days + 1

        orch = get_orchestrator()
        predictions = orch.predict_upcoming_games(
            days_ahead=days_in_month,
            season=CURRENT_SEASON,
            refine_top_n=20
        )

        # Group by date
        games_by_date = {}
        for pred in predictions:
            game_date = pred.get('game', {}).get('start_date', '')
            if game_date:
                date_str = game_date.split('T')[0]
                if date_str not in games_by_date:
                    games_by_date[date_str] = []
                games_by_date[date_str].append(pred)

        return jsonify({
            'success': True,
            'year': year_int,
            'month': month_int,
            'games_by_date': games_by_date
        })

    except Exception as e:
        logger.error(f"Error getting calendar data: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/stats/cache')
def get_cache_stats():
    """API endpoint for cache statistics."""
    try:
        orch = get_orchestrator()
        stats = orch.get_cache_stats()

        return jsonify({
            'success': True,
            'cache_stats': stats
        })

    except Exception as e:
        logger.error(f"Error getting cache stats: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/admin/refresh-cache', methods=['POST'])
def refresh_cache():
    """API endpoint to refresh cache."""
    try:
        orch = get_orchestrator()
        orch.refresh_cache()

        return jsonify({
            'success': True,
            'message': 'Cache refreshed successfully'
        })

    except Exception as e:
        logger.error(f"Error refreshing cache: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/health')
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'service': 'basketball-prediction-system',
        'timestamp': datetime.now().isoformat()
    })


if __name__ == '__main__':
    app.run(
        host=FLASK_HOST,
        port=FLASK_PORT,
        debug=FLASK_DEBUG
    )
