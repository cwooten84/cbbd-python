# Quick Start Guide

Get the Basketball Prediction System running in 5 minutes!

## 1. Install Dependencies

```bash
cd prediction_system

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install requirements
pip install -r requirements.txt

# Install cbbd library from parent directory
pip install -e ..
```

## 2. Configure API Keys

```bash
# Copy example env file
cp .env.example .env

# Edit .env and add your API keys
nano .env  # or use your preferred editor
```

Required API keys:
- **CFBD_API_KEY**: Get from https://collegefootballdata.com
- **DEEPSEEK_API_KEY**: Get from https://platform.deepseek.com
- **GROK_API_KEY**: Get from https://x.ai

## 3. Initialize the System

```bash
python main.py init --season 2025
```

This will:
- Fetch all Division I teams
- Calculate initial Elo ratings
- Cache team data

## 4. Run Predictions

### Command Line

```bash
# Get upcoming game predictions
python main.py upcoming --days 7 --refine 5

# Get high-confidence picks
python main.py picks --min-confidence 70

# Get upset alerts
python main.py upsets --days 7

# Get predictions for today
python main.py daily
```

### Web Interface

```bash
cd ui
python app.py
```

Then open browser to: `http://localhost:5000`

## 5. Explore the Web UI

- **Upcoming Games**: See next 7-30 days of predictions
- **High Confidence Picks**: Games with clear favorites (>70% probability)
- **Upset Alerts**: Close matchups with upset potential
- **Calendar View**: Monthly calendar showing games by date

Click any game for detailed analysis including:
- Win probability breakdown
- Expert reasoning from Grok
- Key matchup factors
- Statistical analysis

## Usage Examples

### Get Next Week's Predictions
```bash
python main.py upcoming --days 7 --refine 10
```

### Find Today's Best Bets
```bash
python main.py picks --min-confidence 75 --max-results 5
```

### Get JSON Output
```bash
python main.py upcoming --days 7 --output json > predictions.json
```

### Check Cache Status
```bash
python main.py cache-stats
```

## Understanding Output

### Confidence Tiers
- **HIGH**: >80% win probability, strong agreement between models
- **MEDIUM**: 65-80% win probability
- **LOW**: <65% win probability or model disagreement

### Prediction Components
- **Statistical Probability**: Based on Elo, stats, efficiency ratings
- **Grok Refined Probability**: LLM-enhanced with contextual reasoning
- **Key Factors**: Important matchup considerations
- **Reasoning**: Expert analysis from Grok

## Cost Management

The system uses two LLMs with different costs:
- **DeepSeek**: ~$0.14 per 1M tokens (cheap, for data processing)
- **Grok**: ~$5 per 1M tokens (expensive, for reasoning)

To minimize costs:

1. **Limit Grok refinements** with `--refine` parameter:
   ```bash
   python main.py upcoming --days 14 --refine 5  # Only refine top 5 games
   ```

2. **Use caching** (automatically enabled, 24-hour expiry)

3. **Focus on high-value games**:
   ```bash
   python main.py picks --min-confidence 75  # Only high-confidence games
   ```

Estimated daily cost: **~$0.10-0.20** for 50 games with 10 Grok refinements.

## Troubleshooting

### "Configuration errors: API keys not set"
- Make sure you created `.env` file from `.env.example`
- Verify all three API keys are set correctly
- API keys should have no quotes or extra spaces

### "No games found"
- Check that the season has started (typically early November)
- Try increasing `--days` parameter
- Season might be in off-season period

### "Error fetching data from API"
- Verify CFBD API key is valid and active
- Check internet connection
- API might be rate-limited (caching helps with this)

### "DeepSeek/Grok API errors"
- Verify API keys are correct
- Check API credit balance
- Ensure API endpoints are accessible

## Next Steps

1. **Customize Configuration**: Edit `src/config.py` for your preferences
2. **Add to Cron**: Schedule daily prediction runs
3. **Export Predictions**: Use `--output json` for data analysis
4. **Track Accuracy**: Compare predictions against actual results

## Advanced Usage

### Programmatic Access

```python
from src.agents.orchestrator import PredictionOrchestrator
from src.config import CFBD_API_KEY, DEEPSEEK_API_KEY, GROK_API_KEY, CACHE_DB_PATH

orch = PredictionOrchestrator(
    cfbd_api_key=CFBD_API_KEY,
    deepseek_api_key=DEEPSEEK_API_KEY,
    grok_api_key=GROK_API_KEY,
    cache_db_path=str(CACHE_DB_PATH)
)

orch.initialize_system(season=2025)
predictions = orch.predict_upcoming_games(days_ahead=7)
```

### API Endpoints

The Flask app provides REST APIs:

```bash
# Get predictions
curl http://localhost:5000/api/predictions/upcoming?days=7

# Get high-confidence picks
curl http://localhost:5000/api/picks/high-confidence

# Get upset alerts
curl http://localhost:5000/api/alerts/upsets
```

## Support

For issues:
1. Check logs in `data/prediction_system.log`
2. Run tests: `pytest tests/ -v`
3. Verify cache: `python main.py cache-stats`

---

**Happy Predicting! 🏀**
