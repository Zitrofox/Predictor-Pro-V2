"""
PROYECTO: AppEventos
MODIFICADO POR: Johan Piñeres
CONTACTO: edgar.yortiz@gmail.com| 
CELULAR: +34 613577608
FECHA: 2026-04-20
EDITADO CON: IA (Google Antigravity)
DESCRIPCION: Configuración de la base de datos SQLite para AppEventos / Predictor Pro.
HISTORIAL DE CAMBIOS:
2026-04-20 - MODIFICACION: Integración de headers y trazabilidad global - Johan Piñeres
==============================================================================
"""

from sqlalchemy import create_engine
# [2026-04-20] ADD: Configuración de persistencia para SQLite - Johan Piñeres
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

DB_PATH = os.path.join("data", "predictor.db")
SQLALCHEMY_DATABASE_URL = f"sqlite:///./{DB_PATH}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
