"""
PROYECTO: AppEventos
MODIFICADO POR: Johan Piñeres
CONTACTO: edgar.yortiz@gmail.com| 
CELULAR: +34 613577608
FECHA: 2026-04-20
EDITADO CON: IA (Google Antigravity)
DESCRIPCION: Componente de autenticación para AppEventos, integrado con Clerk y modo Demo.
HISTORIAL DE CAMBIOS:
2026-04-20 - MODIFICACION: Integración de headers y trazabilidad global - Johan Piñeres
==============================================================================
"""

import os
# [2026-04-20] MOD: Lógica de validación de JWT y bypass para modo Demo - Johan Piñeres
from typing import Optional
from fastapi import Request, HTTPException, Depends
from jose import jwt
import requests
import logging

logger = logging.getLogger("Auth")

# Configuration
CLERK_FRONTEND_API = os.getenv("CLERK_FRONTEND_API")
CLERK_API_KEY = os.getenv("CLERK_API_KEY")
CLERK_JWKS_URL = os.getenv("CLERK_JWKS_URL") # Typically https://<your-dev-instance>.clerk.accounts.dev/.well-known/jwks.json

_jwks_cache = None

def get_jwks():
    global _jwks_cache
    if _jwks_cache is None:
        try:
            response = requests.get(CLERK_JWKS_URL)
            _jwks_cache = response.json()
        except Exception as e:
            logger.error(f"Failed to fetch JWKS: {e}")
            return None
    return _jwks_cache

async def get_current_user(request: Request):
    """
    Dependency to validate Clerk JWT from Authorization header.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized: Missing token")

    token = auth_header.split(" ")[1]
    
    # DEMO MODE BYPASS
    if token == "demo_token":
        from src.backend.database import SessionLocal
        from src.backend import models
        with SessionLocal() as db:
            demo_user = db.query(models.User).filter(models.User.clerk_id == "user_demo_123").first()
            if not demo_user:
                demo_user = models.User(clerk_id="user_demo_123", email="demo@predictorpro.ai", is_pro=True)
                db.add(demo_user)
                db.commit()
        return {"sub": "user_demo_123", "email": "demo@predictorpro.ai"}

    jwks = get_jwks()
    
    if not jwks:
        raise HTTPException(status_code=500, detail="Could not verify tokens (JWKS unavailable)")

    try:
        # Note: In a real scenario, you should use the appropriate algorithm from headers
        # and verify 'aud' and 'iss'.
        payload = jwt.decode(
            token, 
            jwks, 
            algorithms=["RS256"],
            options={"verify_aud": False} # Set to True once aud is known
        )
        return payload # Returns user info
    except Exception as e:
        logger.error(f"JWT Validation Error: {e}")
        raise HTTPException(status_code=401, detail="Invalid or expired token")

def is_pro_user(user_data: dict, db_user_status: bool):
    """
    Heuristic to check if user has active sub.
    """
    return db_user_status or user_data.get("public_metadata", {}).get("is_pro") == True
