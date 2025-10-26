# Basketball Prediction System

An AI-powered college basketball game prediction system using a multi-agent architecture. The system combines statistical modeling with LLM-based reasoning to forecast game outcomes with expert-level insights.

## Overview

This system predicts win probabilities for upcoming Division I college basketball games using:

- **DeepSeek** (cost-efficient): Data fetching, preprocessing, and feature extraction
- **Grok** (premium reasoning): Final probability refinement and expert analysis
- **Statistical Models**: Elo ratings, point differentials, and efficiency metrics
- **Web Interface**: Interactive Flask-based calendar with game details

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Orchestrator                              │
│         (Coordinates multi-agent workflow)                   │
└────────────┬────────────┬──────────────┬────────────────────┘
             │            │              │
             ▼            ▼              ▼
      ┌──────────┐  ┌──────────┐  ┌──────────────┐
      │   Data   │  │  Model   │  │  Forecast    │
      │  Agent   │─▶│  Agent   │─▶│   Agent      │
      │          │  │          │  │              │
      │(DeepSeek)│  │(Stats +  │  │   (Grok)     │
      │          │  │ DeepSeek)│  │              │
      └──────────┘  └──────────┘  └──────────────┘
           │              │               │
           ▼              ▼               ▼
      ┌─────────────────────────────────────┐
      │         Prediction Output           │
      │  - Win Probabilities                │
      │  - Confidence Scores                │
      │  - Expert Insights                  │
      │  - Key Factors                      │
      └─────────────────────────────────────┘
```

## Features

### Core Capabilities
- **Upcoming Game Predictions**: Forecast outcomes for the next 7-30 days
- **High-Confidence Picks**: Filter games with >70% win probability
- **Upset Alerts**: Identify potential upsets based on multiple factors
- **Calendar View**: Interactive monthly calendar showing game predictions
- **Detailed Analysis**: Expert-level reasoning and key factors for each game

### Cost Optimization
- **DeepSeek** for all data processing tasks (cheap, fast)
- **Grok** only for top-priority games requiring reasoning (limited to top N)
- **SQLite caching** to minimize API calls
- **Batch processing** for efficiency

### Prediction Components
1. **Elo Rating System**: Dynamic team strength ratings updated per game
2. **Statistical Models**: Point differential, efficiency ratings, recent form
3. **LLM Reasoning**: Contextual analysis of matchups, trends, and intangibles
4. **Confidence Scoring**: Agreement between multiple prediction methods

## Installation

### Prerequisites
- Python 3.9+
- API Keys:
  - [CollegeBasketballData.com](https://collegefootballdata.com) (CFBD API)
  - [DeepSeek](https://platform.deepseek.com)
  - [Grok/X.AI](https://x.ai)

### Setup

1. **Clone or navigate to the repository:**
```bash
cd prediction_system
```

2. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
# Also install the cbbd library from parent directory
pip install -e ..
```

4. **Configure environment variables:**
```bash
cp .env.example .env
# Edit .env with your API keys
```

Example `.env`:
```
CFBD_API_KEY=your_cfbd_key_here
DEEPSEEK_API_KEY=your_deepseek_key_here
GROK_API_KEY=your_grok_key_here
```

5. **Initialize the system:**
```bash
# The system will auto-initialize on first run
# It will fetch team data and build initial Elo ratings
```

## Usage

### Web Interface

Start the Flask application:

```bash
cd ui
python app.py
```

Access the web interface at `http://localhost:5000`

**Available Views:**
- **Upcoming Games**: Next 7-30 days of predictions
- **High Confidence Picks**: Games with clear favorites
- **Upset Alerts**: Close matchups with upset potential
- **Calendar**: Monthly view with game counts per day

### Programmatic Usage

```python
from src.agents.orchestrator import PredictionOrchestrator
from src.config import (
    CFBD_API_KEY, DEEPSEEK_API_KEY, GROK_API_KEY,
    CACHE_DB_PATH, CURRENT_SEASON
)

# Initialize orchestrator
orchestrator = PredictionOrchestrator(
    cfbd_api_key=CFBD_API_KEY,
    deepseek_api_key=DEEPSEEK_API_KEY,
    grok_api_key=GROK_API_KEY,
    cache_db_path=str(CACHE_DB_PATH)
)

# Initialize system (fetch teams, build Elo ratings)
orchestrator.initialize_system(season=CURRENT_SEASON)

# Get predictions for next 14 days (refine top 10 with Grok)
predictions = orchestrator.predict_upcoming_games(
    days_ahead=14,
    season=CURRENT_SEASON,
    refine_top_n=10
)

# Get high-confidence picks
picks = orchestrator.get_high_confidence_picks(
    days_ahead=7,
    min_confidence=70.0,
    max_picks=10
)

# Get upset alerts
upsets = orchestrator.get_upset_alerts(
    days_ahead=7,
    max_alerts=5
)

# Predict single game
game_prediction = orchestrator.predict_single_game(
    game_id=12345,
    season=CURRENT_SEASON,
    use_grok=True
)
```

## API Endpoints

The Flask app provides REST API endpoints:

### Predictions
- `GET /api/predictions/upcoming?days={N}&refine_top={M}` - Upcoming game predictions
- `GET /api/predictions/daily/{YYYY-MM-DD}` - Predictions for specific date
- `GET /api/predictions/game/{game_id}` - Single game prediction

### Picks & Alerts
- `GET /api/picks/high-confidence?days={N}&max_picks={M}` - High-confidence picks
- `GET /api/alerts/upsets?days={N}&max_alerts={M}` - Upset alerts

### Calendar
- `GET /api/calendar/{year}/{month}` - Calendar view data

### Admin
- `GET /api/stats/cache` - Cache statistics
- `POST /api/admin/refresh-cache` - Refresh expired cache
- `GET /api/health` - Health check

## Configuration

Edit `src/config.py` to customize:

```python
# Season Configuration
CURRENT_SEASON = 2025
SEASON_START_DATE = "2025-11-04"

# Prediction Settings
CONFIDENCE_THRESHOLD_HIGH = 80.0   # High confidence (%)
CONFIDENCE_THRESHOLD_MEDIUM = 65.0  # Medium confidence (%)
PREDICTION_LOOKAHEAD_DAYS = 14      # Default lookahead

# Elo Parameters
ELO_K_FACTOR = 32                   # Elo adjustment rate
ELO_INITIAL_RATING = 1500           # Starting rating
HOME_ADVANTAGE_POINTS = 3.5         # Home court advantage

# Caching
CACHE_EXPIRY_HOURS = 24             # Cache lifetime
```

## Data Sources

### CollegeBasketballData.com API
The system fetches:
- Team information and rosters
- Game schedules and results
- Team statistics (PPG, FG%, etc.)
- Efficiency ratings
- Rankings (AP Poll)
- SRS ratings

### Caching Strategy
- **SQLite database** for local caching
- **24-hour expiration** (configurable)
- Separate tables for teams, games, stats
- Automatic cache refresh on expiration

## Testing

Run unit tests:

```bash
pytest tests/ -v
```

Run specific test file:

```bash
pytest tests/test_statistical_models.py -v
```

## Project Structure

```
prediction_system/
├── src/
│   ├── agents/
│   │   ├── data_agent.py        # Data fetching & preprocessing (DeepSeek)
│   │   ├── model_agent.py       # Statistical modeling (Elo, stats)
│   │   ├── forecast_agent.py    # Final predictions (Grok reasoning)
│   │   └── orchestrator.py      # Multi-agent coordination
│   ├── models/
│   │   └── statistical_models.py # Elo, predictors, probability calcs
│   ├── utils/
│   │   ├── cfbd_client.py       # CFBD API wrapper
│   │   ├── cache_manager.py     # SQLite caching
│   │   └── llm_clients.py       # DeepSeek & Grok integrations
│   └── config.py                # Configuration & settings
├── ui/
│   ├── app.py                   # Flask web application
│   ├── templates/
│   │   └── index.html           # Main UI template
│   └── static/
│       ├── css/style.css        # Styling
│       └── js/app.js            # Frontend logic
├── data/
│   └── cache/                   # SQLite database storage
├── tests/
│   └── test_statistical_models.py
├── requirements.txt
├── .env.example
└── README.md
```

## Cost Considerations

### API Call Strategy
- **DeepSeek**: Used for all data processing, feature extraction (~$0.14 per 1M tokens)
- **Grok**: Used only for top N games requiring reasoning (~$5 per 1M tokens)
- **CFBD**: Rate-limited; cached aggressively to minimize calls

### Example Cost for Daily Run
- 50 games/day
- DeepSeek: ~100K tokens = $0.014
- Grok (top 10 games): ~20K tokens = $0.10
- **Total: ~$0.11/day**

### Optimization Tips
1. Limit `refine_top_n` to top games only
2. Increase cache expiry for historical data
3. Batch API calls where possible
4. Use statistical-only predictions for low-priority games

## Future Enhancements

- [ ] Player injury integration (web scraping or manual input)
- [ ] Multi-model ensemble (combine multiple prediction approaches)
- [ ] Betting odds comparison
- [ ] Historical accuracy tracking
- [ ] Live game updates during season
- [ ] Conference tournament bracket predictions
- [ ] Export predictions to CSV/PDF

## Limitations

1. **No injury data**: API doesn't provide injury info; predictions assume full rosters
2. **Season-dependent**: Accuracy improves as season progresses (more data)
3. **No in-game updates**: Predictions are pre-game only
4. **Rate limits**: CFBD API has rate limits; caching mitigates this

## Disclaimer

**This system is for entertainment and educational purposes only.**

It is NOT:
- Gambling advice
- A guaranteed prediction system
- Professional betting guidance

Always gamble responsibly and within your means.

## License

This project uses the cbbd-python library, which is subject to its own license terms.

## Support

For issues or questions:
1. Check the CFBD API documentation: https://api.collegefootballdata.com/api/docs
2. Verify API keys are correctly set in `.env`
3. Review logs in `data/prediction_system.log`
4. Ensure all dependencies are installed

## Credits

- **Data**: CollegeBasketballData.com
- **LLMs**: DeepSeek (data processing), Grok (reasoning)
- **Framework**: Flask, cbbd-python
- **Statistical Models**: Elo rating system, efficiency metrics

---

**Happy Predicting!** 🏀
