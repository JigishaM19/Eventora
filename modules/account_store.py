from contextlib import contextmanager
from pathlib import Path
import sqlite3
import streamlit as st

DB_PATH = Path(__file__).resolve().parent.parent / 'eventsphere_bookfair.db'

@contextmanager
def connect():
    if not DB_PATH.is_file():
        raise RuntimeError('Existing database not found')
    db = sqlite3.connect(DB_PATH, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def initialize_accounts():
    with connect() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS user_visitor_links (
            user_id INTEGER PRIMARY KEY REFERENCES users(user_id),
            visitor_id INTEGER NOT NULL UNIQUE REFERENCES visitors(visitor_id))''')

def current_user():
    uid = st.session_state.get('current_user_id')
    if uid is None:
        return None
    with connect() as db:
        return db.execute('SELECT user_id, full_name, role FROM users WHERE user_id=? AND is_active=1', (uid,)).fetchone()

def require_role(*roles):
    user = current_user()
    if user is None or user['role'] not in roles:
        st.error('Access denied.'); st.stop()
    return user
