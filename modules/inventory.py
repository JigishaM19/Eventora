
import streamlit as st
import pandas as pd

from sqlalchemy.orm import joinedload
from database import models
from .common import run_db, role_allowed


def get_inventory():
    """Fetch inventory records."""

    def query(db):
        records = (
            db.query(models.BookInventory)
            .options(
                joinedload(models.BookInventory.book),
                joinedload(models.BookInventory.stall).joinedload(
                    models.Stall.book_fair
                )
            )
            .order_by(models.BookInventory.inventory_id.desc())
            .all()
        )

        return [
            {
                "inventory_id": item.inventory_id,
                "book_id": item.book_id,
                "stall_id": item.stall_id,
                "book": item.book.title,
                "stall": item.stall.stall_number,
                "fair": (
                    item.stall.book_fair.fair_name
                    if item.stall.book_fair else "N/A"
                ),
                "available": item.quantity_available,
                "sold": item.quantity_sold,
                "last_updated": item.last_updated
            }
            for item in records
        ]

    return run_db(query)


def add_stock(book_id, stall_id, quantity):
    """Add stock to an existing inventory record or create one."""

    def operation(db):
        item = (
            db.query(models.BookInventory)
            .filter_by(
                book_id=book_id,
                stall_id=stall_id
            )
            .first()
        )

        if item:
            item.quantity_available += quantity
        else:
            item = models.BookInventory(
                book_id=book_id,
                stall_id=stall_id,
                quantity_available=quantity,
                quantity_sold=0
            )
            db.add(item)

        db.commit()
        return True, "Inventory updated successfully."

    return run_db(operation)


def update_stock(inventory_id, quantity):
    """Update the available stock of an inventory record."""

    def operation(db):
        item = (
            db.query(models.BookInventory)
            .filter_by(inventory_id=inventory_id)
            .first()
        )

        if not item:
            return False, "Inventory record not found."

        if quantity < 0:
            return False, "Available quantity cannot be negative."

        item.quantity_available = quantity
        db.commit()

        return True, "Inventory updated successfully."

    return run_db(operation)


def delete_stock(inventory_id):
    """Delete inventory only when no sales are associated with it."""

    def operation(db):
        item = (
            db.query(models.BookInventory)
            .filter_by(inventory_id=inventory_id)
            .first()
        )

        if not item:
            return False, "Inventory record not found."

        # Prevent deletion if books have already been sold.
        sales_count = (
            db.query(models.BookSale)
            .filter(
                models.BookSale.book_id == item.book_id,
                models.BookSale.stall_id == item.stall_id
            )
            .count()
        )

        if item.quantity_sold > 0 or sales_count > 0:
            return (
                False,
                "Cannot delete this inventory record because sales "
                "have been recorded for this book at this stall."
            )

        db.delete(item)
        db.commit()

        return True, "Inventory record deleted successfully."

    return run_db(operation)


def render_inventory_module():

    st.title("Stall Inventory")
    st.write("Manage book stock available at different stalls.")

    if not role_allowed("admin", "organizer", "staff"):
        return

    # --------------------------------------------------
    # LOAD BOOKS AND STALLS
    # --------------------------------------------------

    def get_choices(db):
        books = (
            db.query(models.Book)
            .order_by(models.Book.title)
            .all()
        )

        stalls = (
            db.query(models.Stall)
            .options(joinedload(models.Stall.book_fair))
            .order_by(models.Stall.stall_number)
            .all()
        )

        book_options = [
            {
                "id": book.book_id,
                "label": f"{book.title} (ID: {book.book_id})"
            }
            for book in books
        ]

        stall_options = [
            {
                "id": stall.stall_id,
                "label": (
                    f"{stall.stall_number} - "
                    f"{stall.book_fair.fair_name if stall.book_fair else 'N/A'}"
                )
            }
            for stall in stalls
        ]

        return book_options, stall_options

    try:
        books, stalls = run_db(get_choices)
    except Exception as error:
        st.error(f"Unable to load books and stalls: {error}")
        return

    if not books or not stalls:
        st.info("Add books and stalls before managing inventory.")
        return

    book_map = {
        book["label"]: book["id"]
        for book in books
    }

    stall_map = {
        stall["label"]: stall["id"]
        for stall in stalls
    }

    # --------------------------------------------------
    # INVENTORY TABS
    # --------------------------------------------------

    tab_add, tab_view, tab_edit, tab_delete = st.tabs(
        [
            "Add Stock",
            "View Inventory",
            "Edit Stock",
            "Delete Inventory"
        ]
    )

    # --------------------------------------------------
    # ADD STOCK
    # --------------------------------------------------

    with tab_add:
        st.subheader("Add Books to Stall Inventory")

        with st.form("add_stock_form"):

            book_label = st.selectbox(
                "Select Book",
                list(book_map.keys())
            )

            stall_label = st.selectbox(
                "Select Stall",
                list(stall_map.keys())
            )

            quantity = st.number_input(
                "Quantity to Add",
                min_value=1,
                value=1,
                step=1
            )

            submit = st.form_submit_button(
                "Add Stock",
                use_container_width=True
            )

            if submit:
                try:
                    success, message = add_stock(
                        book_map[book_label],
                        stall_map[stall_label],
                        int(quantity)
                    )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

                except Exception as error:
                    st.error(f"Inventory update failed: {error}")

    # --------------------------------------------------
    # VIEW INVENTORY
    # --------------------------------------------------

    with tab_view:
        st.subheader("Current Stock")

        try:
            data = get_inventory()

            if data:
                search = st.text_input(
                    "Search Inventory",
                    placeholder="Search by book, stall or fair..."
                )

                filtered_data = [
                    item for item in data
                    if search.strip().lower() in (
                        item["book"] + " " +
                        item["stall"] + " " +
                        item["fair"]
                    ).lower()
                ]

                if filtered_data:
                    display_data = [
                        {
                            "Inventory ID": item["inventory_id"],
                            "Book": item["book"],
                            "Stall": item["stall"],
                            "Fair": item["fair"],
                            "Available": item["available"],
                            "Sold": item["sold"],
                            "Last Updated": item["last_updated"]
                        }
                        for item in filtered_data
                    ]

                    st.dataframe(
                        pd.DataFrame(display_data),
                        use_container_width=True,
                        hide_index=True
                    )

                    total_available = sum(
                        item["available"] for item in data
                    )

                    total_sold = sum(
                        item["sold"] for item in data
                    )

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Inventory Records",
                        len(data)
                    )

                    col2.metric(
                        "Available Books",
                        total_available
                    )

                    col3.metric(
                        "Books Sold",
                        total_sold
                    )

                else:
                    st.info("No matching inventory records found.")

            else:
                st.info("No inventory records available.")

        except Exception as error:
            st.error(f"Unable to load inventory: {error}")

    # --------------------------------------------------
    # EDIT INVENTORY
    # --------------------------------------------------

    with tab_edit:
        st.subheader("Edit Available Stock")

        try:
            data = get_inventory()

            if data:
                inventory_map = {
                    (
                        f'{item["book"]} | {item["stall"]} | '
                        f'Inventory ID: {item["inventory_id"]}'
                    ): item["inventory_id"]
                    for item in data
                }

                selected_label = st.selectbox(
                    "Select Inventory Record",
                    list(inventory_map.keys()),
                    key="edit_inventory_select"
                )

                selected_id = inventory_map[selected_label]

                selected_item = next(
                    item for item in data
                    if item["inventory_id"] == selected_id
                )

                st.write(f'**Book:** {selected_item["book"]}')
                st.write(f'**Stall:** {selected_item["stall"]}')
                st.write(f'**Fair:** {selected_item["fair"]}')
                st.write(f'**Books Sold:** {selected_item["sold"]}')

                with st.form("edit_inventory_form"):

                    new_quantity = st.number_input(
                        "Available Quantity",
                        min_value=0,
                        value=int(selected_item["available"]),
                        step=1
                    )

                    update_button = st.form_submit_button(
                        "Update Stock",
                        use_container_width=True
                    )

                    if update_button:
                        try:
                            success, message = update_stock(
                                selected_id,
                                int(new_quantity)
                            )

                            if success:
                                st.success(message)
                                st.rerun()
                            else:
                                st.error(message)

                        except Exception as error:
                            st.error(
                                f"Unable to update inventory: {error}"
                            )

            else:
                st.info("No inventory records available to edit.")

        except Exception as error:
            st.error(f"Unable to load inventory: {error}")

    # --------------------------------------------------
    # DELETE INVENTORY
    # --------------------------------------------------

    with tab_delete:
        st.subheader("Delete Inventory Record")

        st.warning(
            "Inventory records with associated sales cannot be deleted."
        )

        try:
            data = get_inventory()

            if data:
                inventory_map = {
                    (
                        f'{item["book"]} | {item["stall"]} | '
                        f'Inventory ID: {item["inventory_id"]}'
                    ): item["inventory_id"]
                    for item in data
                }

                selected_label = st.selectbox(
                    "Select Inventory Record to Delete",
                    list(inventory_map.keys()),
                    key="delete_inventory_select"
                )

                selected_id = inventory_map[selected_label]

                selected_item = next(
                    item for item in data
                    if item["inventory_id"] == selected_id
                )

                st.write(f'**Book:** {selected_item["book"]}')
                st.write(f'**Stall:** {selected_item["stall"]}')
                st.write(f'**Available:** {selected_item["available"]}')
                st.write(f'**Sold:** {selected_item["sold"]}')

                if selected_item["sold"] > 0:
                    st.error(
                        "This inventory record cannot be deleted "
                        "because books have already been sold."
                    )
                else:
                    confirm_delete = st.checkbox(
                        "I confirm that I want to delete this inventory record.",
                        key="confirm_inventory_delete"
                    )

                    if st.button(
                        "Delete Inventory",
                        type="primary",
                        disabled=not confirm_delete,
                        use_container_width=True
                    ):
                        try:
                            success, message = delete_stock(selected_id)

                            if success:
                                st.success(message)
                                st.rerun()
                            else:
                                st.error(message)

                        except Exception as error:
                            st.error(
                                f"Unable to delete inventory: {error}"
                            )

            else:
                st.info("No inventory records available to delete.")

        except Exception as error:
            st.error(f"Unable to load inventory: {error}")
