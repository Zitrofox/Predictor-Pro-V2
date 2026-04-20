"""
PROYECTO: AppEventos
MODIFICADO POR: Johan Piñeres
CONTACTO: edgar.yortiz@gmail.com| 
CELULAR: +34 613577608
FECHA: 2026-04-20
EDITADO CON: IA (Google Antigravity)
DESCRIPCION: Gestión de pagos con Stripe para suscripciones PRO en AppEventos.
HISTORIAL DE CAMBIOS:
2026-04-20 - MODIFICACION: Integración de headers y trazabilidad global - Johan Piñeres
==============================================================================
"""

import stripe
# [2026-04-20] MOD: Manejo de sesiones de checkout y webhooks de Stripe - Johan Piñeres
import os
from fastapi import Request, HTTPException
from sqlalchemy.orm import Session
from . import models
import logging

logger = logging.getLogger("Payments")

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")

# Success URL: Dashboard URL
# Cancel URL: Back to dashboard
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

async def create_checkout_session(user_id: str, email: str):
    try:
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            customer_email=email,
            line_items=[
                {
                    'price': os.getenv("STRIPE_PRO_PRICE_ID"), # Price ID from Stripe Dashboard
                    'quantity': 1,
                },
            ],
            mode='subscription',
            success_url=f"{FRONTEND_URL}?success=true&session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{FRONTEND_URL}?canceled=true",
            client_reference_id=user_id,
        )
        return checkout_session.url
    except Exception as e:
        logger.error(f"Stripe Checkout Error: {e}")
        return None

async def handle_stripe_webhook(request: Request, db: Session):
    payload = await request.body()
    sig_header = request.headers.get('stripe-signature')

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError as e:
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Handle the event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        clerk_id = session.get('client_reference_id')
        customer_id = session.get('customer')
        subscription_id = session.get('subscription')
        
        # Update user status in DB
        db_user = db.query(models.User).filter(models.User.clerk_id == clerk_id).first()
        if db_user:
            db_user.is_pro = True
            db_user.stripe_customer_id = customer_id
            db_user.subscription_id = subscription_id
            db.commit()
            logger.info(f"User {clerk_id} upgraded to PRO")

    elif event['type'] == 'customer.subscription.deleted':
        # Handle cancellation
        subscription = event['data']['object']
        db_user = db.query(models.User).filter(models.User.subscription_id == subscription['id']).first()
        if db_user:
            db_user.is_pro = False
            db.commit()
            logger.info(f"User subscription {subscription['id']} cancelled")

    return {"status": "success"}
