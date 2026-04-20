"""
PROYECTO: AppEventos
MODIFICADO POR: Johan Piñeres
CONTACTO: edgar.yortiz@gmail.com| 
CELULAR: +34 613577608
FECHA: 2026-04-20
EDITADO CON: IA (Google Antigravity)
DESCRIPCION: Punto de entrada principal para el backend de Predictor Pro V2 - Motor de Análisis.
HISTORIAL DE CAMBIOS:
2026-04-20 - MODIFICACION: Integración de headers y trazabilidad global - Johan Piñeres
==============================================================================
"""

from fastapi import FastAPI, Depends, HTTPException, Request
# [2026-04-20] MOD: Importaciones base para el funcionamiento de la API - Johan Piñeres
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
import logging
import datetime

from src.backend.database import engine, Base, get_db
from src.backend import models, auth, payments
from src.api.collector import search_team, get_last_fixtures, get_h2h, extract_features_from_fixtures
from src.ml.feature_engineering import compute_match_features
from src.ml.goal_predictor import GoalPredictor

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("PredictorPro")

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Predictor Pro V2 - Analysis Engine")
predictor = GoalPredictor()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class MatchRequest(BaseModel):
    home: str
    away: str

# --- AUTH & USER OPS ---

@app.get("/api/user/me")
async def get_me(current_user: dict = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    """
    Syncs Clerk user with our SQLite DB and returns status.
    """
    clerk_id = current_user["sub"]
    email = current_user.get("email")
    
    db_user = db.query(models.User).filter(models.User.clerk_id == clerk_id).first()
    if not db_user:
        db_user = models.User(clerk_id=clerk_id, email=email)
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
    
    return {
        "clerk_id": db_user.clerk_id,
        "is_pro": db_user.is_pro,
        "email": db_user.email
    }

# --- PAYMENTS ---

@app.post("/api/payments/checkout")
async def create_stripe_checkout(current_user: dict = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    clerk_id = current_user["sub"]
    email = current_user.get("email") or "customer@example.com"
    
    checkout_url = await payments.create_checkout_session(clerk_id, email)
    if not checkout_url:
        raise HTTPException(status_code=500, detail="Failed to create checkout session")
        
    return {"url": checkout_url}

@app.post("/api/payments/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    return await payments.handle_stripe_webhook(request, db)

# --- CORE PREDICTION ---

@app.post("/api/predict-live")
async def predict_live(
    matches: list[MatchRequest], 
    db: Session = Depends(get_db),
    current_user: dict = Depends(auth.get_current_user)
):
    """
    Analyzes matches. 
    Free users: Limit 1 match per request.
    Pro users: Limit 3 matches.
    """
    clerk_id = current_user["sub"]
    db_user = db.query(models.User).filter(models.User.clerk_id == clerk_id).first()
    
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found in database")

    # Business Logic: Enforcement
    limit = 3 if db_user.is_pro else 1
    if len(matches) > limit:
        raise HTTPException(
            status_code=403, 
            detail=f"Limit exceeded. Your plan ({'PRO' if db_user.is_pro else 'FREE'}) allows {limit} match(es) per analysis."
        )

    results = []
    
    for request in matches[:limit]:
        home_name = request.home
        away_name = request.away
        
        try:
            home_id = search_team(home_name)
            away_id = search_team(away_name)
            
            if not home_id or not away_id:
                results.append({"match": f"{home_name} vs {away_name}", "error": "Teams not found"})
                continue
                
            home_fixtures = get_last_fixtures(home_id)
            away_fixtures = get_last_fixtures(away_id)
            h2h_data = get_h2h(home_id, away_id)
            
            home_stats = extract_features_from_fixtures(home_fixtures, home_id)
            away_stats = extract_features_from_fixtures(away_fixtures, away_id)
            features = compute_match_features(home_stats, away_stats, h2h_data)
            
            ht_prob = predictor.predict_ht_goals(features)
            ft_prob = predictor.predict_ft_goals(features)
            
            # Persist Prediction
            db_prediction = models.Prediction(
                match_name=f"{home_name} vs {away_name}",
                ht_prob=round(ht_prob * 100, 2),
                ft_prob=round(ft_prob * 100, 2),
                model_version="RandomForest-v1",
                user_id=db_user.id
            )
            db.add(db_prediction)
            db.commit()
            
            results.append({
                "match": f"{home_name} vs {away_name}",
                "probabilities": {
                    "ht_over_05": round(ht_prob * 100, 2),
                    "ft_over_25": round(ft_prob * 100, 2)
                },
                "stats_summary": {
                    "home_avg_ht": round(home_stats.get("avg_ht_scored", 0), 2),
                    "away_avg_ht": round(away_stats.get("avg_ht_scored", 0), 2)
                }
            })
            
        except Exception as e:
            logger.error(f"Error processing: {e}")
            results.append({"match": f"{home_name} vs {away_name}", "error": "Internal Error"})
            
    return {"status": "success", "results": results, "quota_used": len(results), "is_pro": db_user.is_pro}

@app.get("/")
def health():
    return {"status": "active", "service": "Predictor Pro V2", "features": ["Auth", "Payments", "ML"]}
