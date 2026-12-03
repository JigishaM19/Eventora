Run from project directory: python -m pip install -r requirements.txt
Set existing account passwords: python reset_password.py
Run: python -m streamlit run app.py
Existing eventsphere_bookfair.db is retained. Back up before replacing your local project.
New tables created on startup. Legacy pages moved out of Streamlit pages to avoid bypassing navigation.
SMTP: set SMTP_SERVER, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD in environment. Admin Notifications sends queued confirmations.
Limitations: payment gateway, email verification, password recovery, MFA, publisher self-service, full CRUD, comprehensive audit coverage and automated backups are not implemented. Staff registration still uses legacy flow and does not enforce capacity. QR scanner requires external keyboard scanner or pasted token. Forecast is a simple historical mean. No production security assurance.
