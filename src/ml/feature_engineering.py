def compute_match_features(home_stats, away_stats, h2h_fixtures):
    """
    Combines Home and Away statistics + H2H into a single feature vector.
    Removed Pandas dependency to avoid DLL blocks.
    """
    
    # Calculate H2H averages
    h2h_goles_total = 0
    h2h_goles_ht = 0
    for h in h2h_fixtures:
        h2h_goles_total += (h["score"]["fulltime"]["home"] or 0) + (h["score"]["fulltime"]["away"] or 0)
        h2h_goles_ht += (h["score"]["halftime"]["home"] or 0) + (h["score"]["halftime"]["away"] or 0)
    
    avg_h2h_ft = h2h_goles_total / len(h2h_fixtures) if h2h_fixtures else 2.5
    avg_h2h_ht = h2h_goles_ht / len(h2h_fixtures) if h2h_fixtures else 1.0

    features = {
        # Home Features
        "home_avg_ht_scored": home_stats.get("avg_ht_scored", 0),
        "home_avg_ht_conceded": home_stats.get("avg_ht_conceded", 0),
        "home_win_rate": home_stats.get("win_rate", 0),
        
        # Away Features
        "away_avg_ht_scored": away_stats.get("avg_ht_scored", 0),
        "away_avg_ht_conceded": away_stats.get("avg_ht_conceded", 0),
        "away_win_rate": away_stats.get("win_rate", 0),
        
        # Combined context
        "h2h_avg_ft_goals": avg_h2h_ft,
        "h2h_avg_ht_goals": avg_h2h_ht,
        
        # Sum of attacks (HT goals trend)
        "total_ht_power": home_stats.get("avg_ht_scored", 0) + away_stats.get("avg_ht_scored", 0)
    }
    
    return features
