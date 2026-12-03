import io
import streamlit as st
import qrcode
from sqlalchemy.orm import joinedload
from database import models
from .common import run_db, role_allowed

def render_tickets_module():
    st.title("Digital Entry Tickets")
    st.caption("Tickets are generated from confirmed visitor registrations; no separate ticket table is required.")

    if not role_allowed("admin", "organizer", "staff"):
        return

    def get_regs(db):
        return db.query(models.Registration).options(
            joinedload(models.Registration.visitor), joinedload(models.Registration.book_fair)
        ).order_by(models.Registration.registration_date.desc()).all()
    regs = run_db(get_regs)
    if not regs:
        st.info("No registrations found. Register a visitor first.")
        return

    labels = {
        f"#{r.registration_id} — {r.visitor.full_name} — {r.book_fair.fair_name}": r.registration_id
        for r in regs
    }
    selected = st.selectbox("Select a registration", list(labels))
    reg_id = labels[selected]

    def get_reg(db):
        return db.query(models.Registration).options(
            joinedload(models.Registration.visitor), joinedload(models.Registration.book_fair)
        ).filter_by(registration_id=reg_id).first()
    reg = run_db(get_reg)
    ticket_text = (
        f"EVENTSPHERE ENTRY PASS\n"
        f"Registration ID: {reg.registration_id}\n"
        f"Visitor: {reg.visitor.full_name}\n"
        f"Fair: {reg.book_fair.fair_name}\n"
        f"Date: {reg.book_fair.start_date} to {reg.book_fair.end_date}\n"
        f"Status: {reg.registration_status}"
    )
    st.text(ticket_text)

    qr = qrcode.make(f"EVENTSPHERE|REG:{reg.registration_id}|FAIR:{reg.book_fair.fair_id}")
    image_buffer = io.BytesIO()
    qr.save(image_buffer, format="PNG")
    image_buffer.seek(0)
    st.image(image_buffer, caption="Scan at the entry desk")
    st.download_button(
        "Download entry pass (text)",
        data=ticket_text,
        file_name=f"eventsphere_ticket_{reg.registration_id}.txt",
        mime="text/plain"
    )
