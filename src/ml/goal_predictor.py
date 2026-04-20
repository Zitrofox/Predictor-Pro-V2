import joblib
import os
import numpy as np
import logging

logger = logging.getLogger("Predictor")

class GoalPredictor:
    """
    Intelligent Predictor using Random Forest models trained on historical data.
    """
    def __init__(self, model_ht_path="data/model_ht_rf.joblib", model_ft_path="data/model_ft_rf.joblib"):
        self.model_ht = None
        self.model_ft = None
        
        if os.path.exists(model_ht_path):
            self.model_ht = joblib.load(model_ht_path)
            logger.info(f"Loaded HT model from {model_ht_path}")
        else:
            logger.warning(f"HT model not found at {model_ht_path}. Using fallback logic.")

        if os.path.exists(model_ft_path):
            self.model_ft = joblib.load(model_ft_path)
            logger.info(f"Loaded FT model from {model_ft_path}")
        else:
            logger.warning(f"FT model not found at {model_ft_path}. Using fallback logic.")

    def _prepare_vector(self, features: dict):
        """
        Ensures the feature dictionary matches the model's expected input format.
        """
        # Feature order must match Trainer's order:
        # home_avg_ht_scored, home_avg_ht_conceded, away_avg_ht_scored, 
        # away_avg_ht_conceded, h2h_avg_ht_goals, h2h_avg_ft_goals, 
        # home_win_rate, away_win_rate, total_ht_power
        
        vector = [
            features.get("home_avg_ht_scored", 0),
            features.get("home_avg_ht_conceded", 0),
            features.get("away_avg_ht_scored", 0),
            features.get("away_avg_ht_conceded", 0),
            features.get("h2h_avg_ht_goals", 0),
            features.get("h2h_avg_ft_goals", 0),
            features.get("home_win_rate", 0),
            features.get("away_win_rate", 0),
            features.get("total_ht_power", 0)
        ]
        return np.array(vector).reshape(1, -1)

    def predict_ht_goals(self, features: dict):
        """
        Predicts probability of Over 0.5 HT.
        """
        if self.model_ht:
            X = self._prepare_vector(features)
            # predict_proba returns [prob_0, prob_1]
            prob = self.model_ht.predict_proba(X)[0][1]
            return float(prob)
        
        # Fallback deterministic logic
        h_pow = features["home_avg_ht_scored"] * 1.5
        a_pow = features["away_avg_ht_scored"] * 1.5
        weighted_score = (h_pow + a_pow) / 2.0
        return min(max(1 / (1 + (2.718 ** - (weighted_score - 1.0))), 0.05), 0.95)

    def predict_ft_goals(self, features: dict):
        """
        Predicts probability of Over 2.5 FT.
        """
        if self.model_ft:
            X = self._prepare_vector(features)
            prob = self.model_ft.predict_proba(X)[0][1]
            return float(prob)
            
        # Fallback deterministic
        ht_prob = self.predict_ht_goals(features)
        ft_weighted = (ht_prob * 0.4) + ((features["home_avg_ft_scored"] + features["away_avg_ft_scored"]) / 3.0 * 0.4)
        return min(max(1 / (1 + (2.718 ** - (ft_weighted - 1.5))), 0.05), 1.0)
