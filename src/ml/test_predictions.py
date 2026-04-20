from src.api.collector import search_team, get_last_fixtures, get_h2h, extract_features_from_fixtures
from src.ml.feature_engineering import compute_match_features
from src.ml.goal_predictor import GoalPredictor
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Test")

def run_test():
    predictor = GoalPredictor()
    
    # Test teams: Real Madrid vs Barcelona (IDs are usually known: 541, 529)
    # But let's use search to test the whole flow
    home_name = "Real Madrid"
    away_name = "Barcelona"
    
    logger.info(f"Testing flow for {home_name} vs {away_name}")
    
    home_id = search_team(home_name)
    away_id = search_team(away_name)
    
    if not home_id or not away_id:
        logger.error("Could not find teams. Check API Key.")
        return

    logger.info(f"IDs found: {home_id} vs {away_id}")
    
    home_fixtures = get_last_fixtures(home_id)
    away_fixtures = get_last_fixtures(away_id)
    h2h_data = get_h2h(home_id, away_id)
    
    home_stats = extract_features_from_fixtures(home_fixtures, home_id)
    away_stats = extract_features_from_fixtures(away_fixtures, away_id)
    
    features = compute_match_features(home_stats, away_stats, h2h_data)
    
    ht_prob = predictor.predict_ht_goals(features)
    ft_prob = predictor.predict_ft_goals(features)
    
    print("\n" + "="*40)
    print(f"PREDICTION RESULTS: {home_name} vs {away_name}")
    print(f"Probability Over 0.5 HT: {ht_prob*100:.2f}%")
    print(f"Probability Over 2.5 FT: {ft_prob*100:.2f}%")
    print("="*40 + "\n")

if __name__ == "__main__":
    run_test()
