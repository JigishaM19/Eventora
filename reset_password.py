"""Local administrator utility: run from project root, never expose in web UI."""
import sqlite3
from pathlib import Path
from getpass import getpass
import bcrypt

path=Path(__file__).resolve().parent/'eventsphere_bookfair.db'
if not path.is_file(): raise SystemExit('Database missing')
email=input('Existing account email: ').strip().lower()
p=getpass('New password: ')
if len(p)<8 or len(p.encode())>72 or p!=getpass('Confirm password: '): raise SystemExit('Invalid password or mismatch')
with sqlite3.connect(path) as db:
    rows=db.execute('SELECT user_id FROM users WHERE lower(email)=?',(email,)).fetchall()
    if len(rows)!=1: raise SystemExit('Expected exactly one existing account')
    db.execute('UPDATE users SET password_hash=? WHERE user_id=?',(bcrypt.hashpw(p.encode(),bcrypt.gensalt()).decode(),rows[0][0]))
print('Password updated; role unchanged.')
