import streamlit as st
import pandas as pd
from sqlalchemy import func
from database import models
from .common import run_db

def render_dashboard_module():
    st.title("Smart Book Fair Dashboard")
    st.write("A live summary of the records stored in EventSphere.")

    def load(db):
        return {
            "fairs": db.query(func.count(models.BookFair.fair_id)).scalar() or 0,
            "books": db.query(func.count(models.Book.book_id)).scalar() or 0,
            "stalls": db.query(func.count(models.Stall.stall_id)).scalar() or 0,
            "visitors": db.query(func.count(models.Visitor.visitor_id)).scalar() or 0,
            "publishers": db.query(func.count(models.Publisher.publisher_id)).scalar() or 0,
            "sales": db.query(func.count(models.BookSale.sale_id)).scalar() or 0,
            "revenue": db.query(func.coalesce(func.sum(models.BookSale.total_amount), 0)).scalar() or 0,
        }
    data = run_db(load)

    cols = st.columns(4)
    for col, label, key in zip(
        cols,
        ["Book fairs", "Books", "Stalls", "Visitors"],
        ["fairs", "books", "stalls", "visitors"]
    ):
        col.metric(label, data[key])

    cols = st.columns(3)
    cols[0].metric("Publishers", data["publishers"])
    cols[1].metric("Sales records", data["sales"])
    cols[2].metric("Total revenue", f"₹{float(data['revenue']):,.2f}")

    st.divider()
    st.subheader("Recent book fairs")
    def fairs(db):
        rows = db.query(models.BookFair).order_by(models.BookFair.start_date.desc()).limit(10).all()
        return [{
            "Fair": x.fair_name, "Start date": x.start_date,
            "End date": x.end_date, "Status": x.status,
            "Expected visitors": x.expected_visitors
        } for x in rows]
    df = pd.DataFrame(run_db(fairs))
    if df.empty:
        st.info("No book fairs have been added yet.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)
