"""
SQLite-based caching layer for API responses.
Reduces API calls and improves performance.
"""

import sqlite3
import json
import hashlib
from datetime import datetime, timedelta
from typing import Any, Optional, Dict
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class CacheManager:
    """Manages SQLite cache for API responses."""

    def __init__(self, db_path: Path, expiry_hours: int = 24):
        """
        Initialize cache manager.

        Args:
            db_path: Path to SQLite database file
            expiry_hours: Number of hours before cache entries expire
        """
        self.db_path = db_path
        self.expiry_hours = expiry_hours

        # Ensure directory exists
        db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize database
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Create cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS api_cache (
                    cache_key TEXT PRIMARY KEY,
                    endpoint TEXT NOT NULL,
                    params_hash TEXT NOT NULL,
                    response_data TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    expires_at TIMESTAMP NOT NULL
                )
            """)

            # Create index on expiration time
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_expires_at
                ON api_cache(expires_at)
            """)

            # Create teams cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS teams (
                    team_id INTEGER PRIMARY KEY,
                    team_name TEXT NOT NULL,
                    school TEXT NOT NULL,
                    conference TEXT,
                    year INTEGER NOT NULL,
                    data TEXT NOT NULL,
                    updated_at TIMESTAMP NOT NULL
                )
            """)

            # Create games cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS games (
                    game_id INTEGER PRIMARY KEY,
                    season INTEGER NOT NULL,
                    game_date TEXT,
                    home_team TEXT,
                    away_team TEXT,
                    data TEXT NOT NULL,
                    updated_at TIMESTAMP NOT NULL
                )
            """)

            # Create stats cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS team_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    team_name TEXT NOT NULL,
                    season INTEGER NOT NULL,
                    data TEXT NOT NULL,
                    updated_at TIMESTAMP NOT NULL,
                    UNIQUE(team_name, season)
                )
            """)

            conn.commit()

    def _generate_cache_key(self, endpoint: str, params: Dict[str, Any]) -> str:
        """
        Generate unique cache key from endpoint and parameters.

        Args:
            endpoint: API endpoint name
            params: Parameters dictionary

        Returns:
            Cache key string
        """
        # Sort params for consistent hashing
        sorted_params = json.dumps(params, sort_keys=True)
        params_hash = hashlib.md5(sorted_params.encode()).hexdigest()
        return f"{endpoint}:{params_hash}"

    def get(self, endpoint: str, params: Dict[str, Any]) -> Optional[Any]:
        """
        Retrieve cached data if available and not expired.

        Args:
            endpoint: API endpoint name
            params: Parameters dictionary

        Returns:
            Cached data or None if not found/expired
        """
        cache_key = self._generate_cache_key(endpoint, params)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT response_data, expires_at
                FROM api_cache
                WHERE cache_key = ?
            """, (cache_key,))

            result = cursor.fetchone()

            if result:
                response_data, expires_at = result
                expires_at = datetime.fromisoformat(expires_at)

                # Check if expired
                if datetime.now() < expires_at:
                    logger.debug(f"Cache hit for {endpoint}")
                    return json.loads(response_data)
                else:
                    # Delete expired entry
                    logger.debug(f"Cache expired for {endpoint}")
                    cursor.execute("DELETE FROM api_cache WHERE cache_key = ?", (cache_key,))
                    conn.commit()

        logger.debug(f"Cache miss for {endpoint}")
        return None

    def set(self, endpoint: str, params: Dict[str, Any], data: Any):
        """
        Store data in cache.

        Args:
            endpoint: API endpoint name
            params: Parameters dictionary
            data: Data to cache
        """
        cache_key = self._generate_cache_key(endpoint, params)
        params_hash = hashlib.md5(json.dumps(params, sort_keys=True).encode()).hexdigest()

        created_at = datetime.now()
        expires_at = created_at + timedelta(hours=self.expiry_hours)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                INSERT OR REPLACE INTO api_cache
                (cache_key, endpoint, params_hash, response_data, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                cache_key,
                endpoint,
                params_hash,
                json.dumps(data),
                created_at.isoformat(),
                expires_at.isoformat()
            ))

            conn.commit()
            logger.debug(f"Cached data for {endpoint}")

    def cache_teams(self, teams: list, year: int):
        """
        Cache team data in dedicated teams table.

        Args:
            teams: List of team dictionaries
            year: Season year
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            updated_at = datetime.now().isoformat()

            for team in teams:
                cursor.execute("""
                    INSERT OR REPLACE INTO teams
                    (team_id, team_name, school, conference, year, data, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    team.get('id'),
                    team.get('name'),
                    team.get('school'),
                    team.get('conference'),
                    year,
                    json.dumps(team),
                    updated_at
                ))

            conn.commit()

    def get_teams(self, year: int, conference: Optional[str] = None) -> list:
        """
        Retrieve cached team data.

        Args:
            year: Season year
            conference: Optional conference filter

        Returns:
            List of team dictionaries
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            if conference:
                cursor.execute("""
                    SELECT data FROM teams
                    WHERE year = ? AND conference = ?
                """, (year, conference))
            else:
                cursor.execute("""
                    SELECT data FROM teams
                    WHERE year = ?
                """, (year,))

            results = cursor.fetchall()
            return [json.loads(row[0]) for row in results]

    def cache_games(self, games: list):
        """
        Cache game data in dedicated games table.

        Args:
            games: List of game dictionaries
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            updated_at = datetime.now().isoformat()

            for game in games:
                cursor.execute("""
                    INSERT OR REPLACE INTO games
                    (game_id, season, game_date, home_team, away_team, data, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    game.get('id'),
                    game.get('season'),
                    game.get('start_date'),
                    game.get('home_team'),
                    game.get('away_team'),
                    json.dumps(game),
                    updated_at
                ))

            conn.commit()

    def get_games(
        self,
        season: Optional[int] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> list:
        """
        Retrieve cached game data.

        Args:
            season: Optional season filter
            start_date: Optional start date filter
            end_date: Optional end date filter

        Returns:
            List of game dictionaries
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            query = "SELECT data FROM games WHERE 1=1"
            params = []

            if season:
                query += " AND season = ?"
                params.append(season)

            if start_date:
                query += " AND game_date >= ?"
                params.append(start_date)

            if end_date:
                query += " AND game_date <= ?"
                params.append(end_date)

            cursor.execute(query, params)
            results = cursor.fetchall()
            return [json.loads(row[0]) for row in results]

    def cache_team_stats(self, team_name: str, season: int, stats: Dict[str, Any]):
        """
        Cache team statistics.

        Args:
            team_name: Team name
            season: Season year
            stats: Statistics dictionary
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            updated_at = datetime.now().isoformat()

            cursor.execute("""
                INSERT OR REPLACE INTO team_stats
                (team_name, season, data, updated_at)
                VALUES (?, ?, ?, ?)
            """, (team_name, season, json.dumps(stats), updated_at))

            conn.commit()

    def get_team_stats(self, team_name: str, season: int) -> Optional[Dict[str, Any]]:
        """
        Retrieve cached team statistics.

        Args:
            team_name: Team name
            season: Season year

        Returns:
            Statistics dictionary or None
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT data FROM team_stats
                WHERE team_name = ? AND season = ?
            """, (team_name, season))

            result = cursor.fetchone()
            return json.loads(result[0]) if result else None

    def clean_expired(self):
        """Remove all expired cache entries."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                DELETE FROM api_cache
                WHERE expires_at < ?
            """, (datetime.now().isoformat(),))

            deleted = cursor.rowcount
            conn.commit()

            logger.info(f"Cleaned {deleted} expired cache entries")

    def clear_all(self):
        """Clear all cache data."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("DELETE FROM api_cache")
            cursor.execute("DELETE FROM teams")
            cursor.execute("DELETE FROM games")
            cursor.execute("DELETE FROM team_stats")

            conn.commit()
            logger.info("Cleared all cache data")

    def get_cache_stats(self) -> Dict[str, int]:
        """
        Get statistics about cached data.

        Returns:
            Dictionary with cache statistics
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            stats = {}

            cursor.execute("SELECT COUNT(*) FROM api_cache")
            stats['api_cache_entries'] = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM teams")
            stats['cached_teams'] = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM games")
            stats['cached_games'] = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM team_stats")
            stats['cached_stats'] = cursor.fetchone()[0]

            cursor.execute("""
                SELECT COUNT(*) FROM api_cache
                WHERE expires_at < ?
            """, (datetime.now().isoformat(),))
            stats['expired_entries'] = cursor.fetchone()[0]

            return stats
