import bcrypt
import time
import streamlit as st
from .account_store import connect, current_user
from datetime import datetime
import sqlite3

def render_authorization_module():
    st.title('EventSphere | Account')
    login, signup = st.tabs(['Login', 'Create user account'])
    with login:
        with st.form('login'):
            email = st.text_input('Email')
            password = st.text_input('Password', type='password')
            submit = st.form_submit_button('Login')
        if submit:
            email=email.strip().lower()
            with connect() as db:
                limit=db.execute('SELECT * FROM login_limits WHERE email=?',(email,)).fetchone()
            if limit and limit['until']>time.time():
                st.error('Too many attempts. Try again later.'); return
            with connect() as db:
                rows = db.execute('SELECT * FROM users WHERE lower(email)=? AND is_active=1', (email.strip().lower(),)).fetchall()
            valid = False
            if len(rows)==1:
                user = rows[0]
                try:
                    valid = bcrypt.checkpw(password.encode(), user['password_hash'].encode())
                except (ValueError, TypeError):
                    pass
            if valid and user['role'] in ('admin','organizer','staff','user'):
                with connect() as db: db.execute("DELETE FROM login_limits WHERE email=?",(email,))
                st.session_state.clear()
                st.session_state.update(current_user_id=user['user_id'], current_user_name=user['full_name'], current_role=user['role'],last_activity=time.time())
                st.rerun()
            else:
                with connect() as db:
                    db.execute('BEGIN IMMEDIATE')
                    old=db.execute('SELECT * FROM login_limits WHERE email=?',(email,)).fetchone()
                    n=(old['attempts'] if old and old['attempts']<5 else 0)+1
                    db.execute('INSERT OR REPLACE INTO login_limits VALUES (?,?,?)',(email,n,time.time()+300 if n>=5 else 0))
                st.error('Invalid credentials or inactive account.')
    with signup:
        with st.form('signup'):
            name = st.text_input('Full name')
            email = st.text_input('Email address')
            phone = st.text_input('Phone')
            password = st.text_input('Choose password', type='password')
            confirm = st.text_input('Confirm password', type='password')
            submit = st.form_submit_button('Create account')
        if submit:
            email = email.strip().lower(); name = name.strip()
            if not name or len(name)>150 or '@' not in email or len(email)>150 or len(phone)>20 or len(password)<8 or len(password.encode())>72 or password!=confirm:
                st.error('Enter valid details and matching passwords (8 characters minimum, 72 bytes maximum).'); return
            hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
            try:
                with connect() as db:
                    db.execute('BEGIN IMMEDIATE')
                    if db.execute('SELECT 1 FROM users WHERE lower(email)=?', (email,)).fetchone():
                        st.error('Email already registered.'); return
                    now = datetime.utcnow().isoformat(' ')
                    uid = db.execute('INSERT INTO users(full_name,email,password_hash,role,phone,is_active,created_at) VALUES(?,?,?,?,?,1,?)',(name,email,hashed,'user',phone,now)).lastrowid
                    vid = db.execute('INSERT INTO visitors(full_name,email,phone,visitor_category,created_at) VALUES(?,?,?,?,?)',(name,email,phone,'General',now)).lastrowid
                    db.execute('INSERT INTO user_visitor_links VALUES (?,?)',(uid,vid))
                st.success('Account created. Login using the Login tab.')
            except sqlite3.IntegrityError:
                st.error('Account could not be created. Check whether the email already exists.')
