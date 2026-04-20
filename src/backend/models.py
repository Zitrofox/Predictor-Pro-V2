"""
PROYECTO: AppEventos
MODIFICADO POR: Johan Piñeres
CONTACTO: edgar.yortiz@gmail.com| 
CELULAR: +34 613577608
FECHA: 2026-04-20
EDITADO CON: IA (Google Antigravity)
DESCRIPCION: Definición de modelos de datos para AppEventos (Usuarios, Equipos, Predicciones).
HISTORIAL DE CAMBIOS:
2026-04-20 - MODIFICACION: Integración de headers y trazabilidad global - Johan Piñeres
==============================================================================
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Boolean
# [2026-04-20] ADD: Definición de esquemas de tablas para SQLAlchemy - Johan Piñeres
from sqlalchemy.orm import relationship
from .database import Base
import datetime

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    clerk_id = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    is_pro = Column(Boolean, default=False)
    stripe_customer_id = Column(String, nullable=True)
    subscription_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Team(Base):
    __tablename__ = "teams"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    api_id = Column(Integer, unique=True, index=True)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

class Fixture(Base):
    __tablename__ = "fixtures"
    id = Column(Integer, primary_key=True, index=True)
    api_id = Column(Integer, unique=True, index=True)
    home_team_id = Column(Integer, ForeignKey("teams.id"))
    away_team_id = Column(Integer, ForeignKey("teams.id"))
    date = Column(DateTime)
    league_name = Column(String)
    ht_score = Column(String) # For historical record e.g. "1-0"
    ft_score = Column(String)
    raw_data = Column(JSON) # To save API response context

class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True, index=True)
    match_name = Column(String)
    ht_prob = Column(Float)
    ft_prob = Column(Float)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    model_version = Column(String)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
