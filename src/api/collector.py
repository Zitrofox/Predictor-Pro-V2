"""
PROYECTO: AppEventos
MODIFICADO POR: Johan Piñeres
CONTACTO: edgar.yortiz@gmail.com| 
CELULAR: +34 613577608
FECHA: 2026-04-20
EDITADO CON: IA (Google Antigravity)
DESCRIPCION: Recolector de datos para AppEventos, integra API-Football con sistema de cache local.
HISTORIAL DE CAMBIOS:
2026-04-20 - MODIFICACION: Integración de headers y trazabilidad global - Johan Piñeres
==============================================================================
"""

import requests
# [2026-04-20] MOD: Cliente API con persistencia en cache de disco - Johan Piñeres
import os
from dotenv import load_dotenv
from diskcache import Cache
import time
import logging

load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Collector")

# Configuration
API_KEY = os.getenv("API_FOOTBALL_KEY", "781b6cb302d1d75035599042c7a58661")
BASE_URL = "https://v3.football.api-sports.io"
CACHE_DIR = os.path.join("data", "cache")
cache = Cache(CACHE_DIR)

headers = {
    "x-apisports-key": API_KEY
}

def fetch_with_cache(url, params, expire=3600):
    """
    Generic fetcher with disk caching.
    Default expire: 1 hour.
    """
    # Create a unique key for the request
    cache_key = f"{url}_{str(params)}"
    
    cached_data = cache.get(cache_key)
    if cached_data:
        logger.info(f"Cache Hit: {url}")
        return cached_data
    
    try:
        logger.info(f"API Request: {url}")
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        
        # Store in cache
        cache.set(cache_key, data, expire=expire)
        return data
    except Exception as e:
        logger.error(f"Error fetching from API: {e}")
        return None

def search_team(query):
    """
    Finds team_id by name using fuzzy search.
    """
    url = f"{BASE_URL}/teams"
    params = {"search": query}
    data = fetch_with_cache(url, params, expire=86400 * 7) # Cache for 1 week
    if data and data.get("response"):
        return data["response"][0]["team"]["id"]
    return None

def get_last_fixtures(team_id, last_n=10):
    """
    Fetches the last N fixtures for a given team.
    """
    url = f"{BASE_URL}/fixtures"
    params = {"team": team_id, "last": last_n, "status": "FT"}
    data = fetch_with_cache(url, params, expire=3600 * 6) # Cache for 6 hours
    return data.get("response", []) if data else []

def get_h2h(team1_id, team2_id):
    """
    Fetches Head-to-Head data.
    """
    url = f"{BASE_URL}/fixtures/headtohead"
    params = {"h2h": f"{team1_id}-{team2_id}", "last": 10}
    data = fetch_with_cache(url, params, expire=86400) # Cache for 1 day
    return data.get("response", []) if data else []

def extract_features_from_fixtures(fixtures, team_id):
    """
    Calculates moving averages and specific patterns (HT/FT goals).
    """
    total_matches = len(fixtures)
    if total_matches == 0:
        return {}

    ht_goals_scored = 0
    ft_goals_scored = 0
    ht_goals_conceded = 0
    ft_goals_conceded = 0
    wins = 0

    for f in fixtures:
        is_home = f["teams"]["home"]["id"] == team_id
        
        # Halftime score
        ht_home = f["score"]["halftime"]["home"] if f["score"]["halftime"]["home"] is not None else 0
        ht_away = f["score"]["halftime"]["away"] if f["score"]["halftime"]["away"] is not None else 0
        
        # Fulltime score
        ft_home = f["score"]["fulltime"]["home"] if f["score"]["fulltime"]["home"] is not None else 0
        ft_away = f["score"]["fulltime"]["away"] if f["score"]["fulltime"]["away"] is not None else 0
        
        if is_home:
            ht_goals_scored += ht_home
            ht_goals_conceded += ht_away
            ft_goals_scored += ft_home
            ft_goals_conceded += ft_away
            if ft_home > ft_away: wins += 1
        else:
            ht_goals_scored += ht_away
            ht_goals_conceded += ht_home
            ft_goals_scored += ft_away
            ft_goals_conceded += ft_home
            if ft_away > ft_home: wins += 1

    return {
        "avg_ht_scored": ht_goals_scored / total_matches,
        "avg_ht_conceded": ht_goals_conceded / total_matches,
        "avg_ft_scored": ft_goals_scored / total_matches,
        "avg_ft_conceded": ft_goals_conceded / total_matches,
        "win_rate": wins / total_matches,
        "count": total_matches
    }

def get_historical_data_for_training(league_id, season=2023):
    """
    Utility to fetch a whole season of fixtures for training.
    """
    url = f"{BASE_URL}/fixtures"
    params = {"league": league_id, "season": season, "status": "FT"}
    data = fetch_with_cache(url, params, expire=86400 * 30) # Cache for 1 month
    return data.get("response", []) if data else []
