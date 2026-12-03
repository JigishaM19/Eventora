import streamlit as st
import pandas as pd
from sqlalchemy.orm import joinedload
from database import models
from .common import run_db, role_allowed, money

def render_sales_module():
    st.title("Book Sales")
    if not role_allowed("admin", "organizer", "staff"):
        return

    def get_stock(db):
        return db.query(models.BookInventory).options(
            joinedload(models.BookInventory.book), joinedload(models.BookInventory.stall)
        ).filter(models.BookInventory.quantity_available > 0).all()
    stock_rows = run_db(get_stock)
    if not stock_rows:
        st.warning("There is no available stock. Add inventory before recording a sale.")
        return

    options = {
        f"{x.book.title} | Stall {x.stall.stall_number} | Available: {x.quantity_available}": x.inventory_id
        for x in stock_rows
    }
    visitors = run_db(lambda db: db.query(models.Visitor).order_by(models.Visitor.full_name).all())
    visitor_options = {"Walk-in / not recorded": None, **{
        f"{v.full_name} (ID {v.visitor_id})": v.visitor_id for v in visitors
    }}

    with st.form("record_sale"):
        stock_label = st.selectbox("Book and stall", list(options))
        visitor_label = st.selectbox("Visitor", list(visitor_options))
        quantity = st.number_input("Quantity", min_value=1, value=1)
        payment_method = st.selectbox("Payment method", ["UPI", "Cash", "Card", "Other"])
        submit = st.form_submit_button("Record sale")
    if submit:
        try:
            def save(db):
                stock = db.get(models.BookInventory, options[stock_label])
                if int(quantity) > stock.quantity_available:
                    raise ValueError(f"Only {stock.quantity_available} copies are available.")
                unit_price = float(stock.book.price or 0)
                sale = models.BookSale(
                    book_id=stock.book_id, stall_id=stock.stall_id,
                    visitor_id=visitor_options[visitor_label],
                    quantity=int(quantity), unit_price=unit_price,
                    total_amount=unit_price * int(quantity),
                    payment_method=payment_method, payment_status="completed"
                )
                stock.quantity_available -= int(quantity)
                stock.quantity_sold += int(quantity)
                db.add(sale)
                db.commit()
                return sale.sale_id, sale.total_amount
            sale_id, total = run_db(save)
            st.success(f"Sale #{sale_id} recorded. Total: {money(total)}")
            st.rerun()
        except ValueError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Sale could not be recorded: {e}")

    def rows(db):
        sales = db.query(models.BookSale).order_by(models.BookSale.sale_date.desc()).all()
        return [{
            "Sale ID": x.sale_id, "Book": x.book.title, "Stall": x.stall.stall_number,
            "Visitor": x.visitor.full_name if x.visitor else "Walk-in",
            "Quantity": x.quantity, "Unit price": money(x.unit_price),
            "Total": money(x.total_amount), "Payment": x.payment_method,
            "Status": x.payment_status, "Date": x.sale_date
        } for x in sales]
    data = run_db(rows)
    st.subheader("Sales history")
    if data:
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
    else:
        st.info("No sales recorded yet.")
