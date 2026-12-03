import streamlit as st
from database.connection import SessionLocal

def run_db(action):
    """Open a short-lived SQLAlchemy session and always close it."""
    db = SessionLocal()
    try:
        return action(db)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def require_login():
    if not st.session_state.get("current_user_id"):
        st.warning("Please sign in from the Authorization page first.")
        return False
    return True

def current_role():
    return st.session_state.get("current_role", "guest")

def role_allowed(*roles):
    if not require_login():
        return False
    if current_role() not in roles:
        st.error("Your current role does not have permission to open this module.")
        return False
    return True

def money(value):
    return f"₹{float(value or 0):,.2f}"
