
import streamlit as st
import pandas as pd

from database import models
from .common import run_db, role_allowed


VISITOR_TYPES = [
    "General",
    "Student",
    "Teacher",
    "Publisher",
    "Guest"
]

REGISTRATION_STATUSES = [
    "confirmed",
    "pending",
    "cancelled"
]


def get_fairs():
    """Fetch all book fairs."""

    def query(db):
        fairs = (
            db.query(models.BookFair)
            .order_by(models.BookFair.start_date)
            .all()
        )

        return [
            {
                "fair_id": fair.fair_id,
                "fair_name": fair.fair_name,
                "start_date": fair.start_date
            }
            for fair in fairs
        ]

    return run_db(query)


def get_registrations():
    """Fetch registrations with visitor and book fair details."""

    def query(db):
        registrations = (
            db.query(models.Registration)
            .all()
        )

        return [
            {
                "registration_id": reg.registration_id,
                "visitor_id": reg.visitor_id,
                "fair_id": reg.fair_id,
                "visitor_name": reg.visitor.full_name,
                "email": reg.visitor.email or "",
                "phone": reg.visitor.phone or "",
                "visitor_category": reg.visitor.visitor_category or "General",
                "fair_name": reg.book_fair.fair_name,
                "registration_date": reg.registration_date,
                "status": reg.registration_status
            }
            for reg in registrations
        ]

    return run_db(query)


def create_registration(
    full_name,
    email,
    phone,
    visitor_category,
    fair_id
):
    """Create a visitor and register them for a book fair."""

    def operation(db):

        email_value = email.strip().lower() or None

        visitor = None

        if email_value:
            visitor = (
                db.query(models.Visitor)
                .filter(
                    models.Visitor.email.ilike(email_value)
                )
                .first()
            )

        if visitor:
            # Reuse an existing visitor record.
            existing = (
                db.query(models.Registration)
                .filter_by(
                    visitor_id=visitor.visitor_id,
                    fair_id=fair_id
                )
                .first()
            )

            if existing:
                raise ValueError(
                    "This visitor is already registered for this fair."
                )

            # Update existing visitor information.
            visitor.full_name = full_name.strip()
            visitor.phone = phone.strip()
            visitor.visitor_category = visitor_category

        else:
            visitor = models.Visitor(
                full_name=full_name.strip(),
                email=email_value,
                phone=phone.strip(),
                visitor_category=visitor_category
            )

            db.add(visitor)
            db.flush()

        registration = models.Registration(
            visitor_id=visitor.visitor_id,
            fair_id=fair_id,
            registration_status="confirmed"
        )

        db.add(registration)
        db.commit()

        return registration.registration_id

    return run_db(operation)


def update_registration(
    registration_id,
    full_name,
    email,
    phone,
    visitor_category,
    fair_id,
    status
):
    """Update visitor and registration details."""

    def operation(db):

        registration = (
            db.query(models.Registration)
            .filter_by(registration_id=registration_id)
            .first()
        )

        if not registration:
            raise ValueError("Registration not found.")

        visitor = registration.visitor

        email_value = email.strip().lower() or None

        # Check whether another visitor already uses this email.
        if email_value:
            duplicate_email = (
                db.query(models.Visitor)
                .filter(
                    models.Visitor.email.ilike(email_value),
                    models.Visitor.visitor_id != visitor.visitor_id
                )
                .first()
            )

            if duplicate_email:
                raise ValueError(
                    "This email address belongs to another visitor."
                )

        # Check for duplicate registration in the selected fair.
        duplicate_registration = (
            db.query(models.Registration)
            .filter(
                models.Registration.visitor_id == visitor.visitor_id,
                models.Registration.fair_id == fair_id,
                models.Registration.registration_id != registration_id
            )
            .first()
        )

        if duplicate_registration:
            raise ValueError(
                "This visitor is already registered for the selected fair."
            )

        visitor.full_name = full_name.strip()
        visitor.email = email_value
        visitor.phone = phone.strip()
        visitor.visitor_category = visitor_category

        registration.fair_id = fair_id
        registration.registration_status = status

        db.commit()

        return True

    return run_db(operation)


def delete_registration(registration_id):
    """Delete a registration without deleting its visitor."""

    def operation(db):

        registration = (
            db.query(models.Registration)
            .filter_by(registration_id=registration_id)
            .first()
        )

        if not registration:
            raise ValueError("Registration not found.")

        # Check whether an admission ticket already exists.
        from sqlalchemy import inspect

        table_names = inspect(db.bind).get_table_names()

        if "admission" in table_names:
            admission = db.execute(
                """
                SELECT registration_id
                FROM admission
                WHERE registration_id = :registration_id
                """,
                {"registration_id": registration_id}
            ).fetchone()

            if admission:
                raise ValueError(
                    "Cannot delete this registration because a ticket "
                    "has already been generated for it."
                )

        db.delete(registration)
        db.commit()

        return True

    return run_db(operation)


def render_registrations_module():

    st.title("Visitor Registration")
    st.write("Manage visitor registrations for your book fairs.")

    if not role_allowed("admin", "organizer", "staff"):
        return

    # --------------------------------------------------
    # LOAD BOOK FAIRS
    # --------------------------------------------------

    try:
        fairs = get_fairs()

        if not fairs:
            st.warning(
                "Create a book fair before registering visitors."
            )
            return

        fair_map = {
            f'{fair["fair_name"]} ({fair["start_date"]}) '
            f'[ID: {fair["fair_id"]}]': fair["fair_id"]
            for fair in fairs
        }

        fair_labels = list(fair_map.keys())

    except Exception as error:
        st.error(f"Unable to load book fairs: {error}")
        return

    # --------------------------------------------------
    # TABS
    # --------------------------------------------------

    tab_add, tab_view, tab_edit, tab_delete = st.tabs([
        "Register Visitor",
        "View Registrations",
        "Edit Registration",
        "Delete Registration"
    ])

    # --------------------------------------------------
    # CREATE REGISTRATION
    # --------------------------------------------------

    with tab_add:

        st.subheader("Register New Visitor")

        with st.form("visitor_registration", clear_on_submit=True):

            full_name = st.text_input("Visitor Full Name")

            email = st.text_input("Email Address")

            phone = st.text_input("Phone Number")

            visitor_category = st.selectbox(
                "Visitor Type",
                VISITOR_TYPES
            )

            fair_label = st.selectbox(
                "Book Fair",
                fair_labels
            )

            submit = st.form_submit_button(
                "Register Visitor",
                use_container_width=True
            )

            if submit:

                if not full_name.strip():
                    st.error("Visitor name is required.")

                elif email.strip() and "@" not in email:
                    st.error("Please enter a valid email address.")

                else:
                    try:
                        registration_id = create_registration(
                            full_name,
                            email,
                            phone,
                            visitor_category,
                            fair_map[fair_label]
                        )

                        st.success(
                            "Registration completed successfully! "
                            f"Registration ID: {registration_id}"
                        )

                        st.rerun()

                    except ValueError as error:
                        st.error(str(error))

                    except Exception as error:
                        st.error(
                            f"Registration failed: {error}"
                        )

    # --------------------------------------------------
    # READ REGISTRATIONS
    # --------------------------------------------------

    with tab_view:

        st.subheader("All Visitor Registrations")

        try:
            data = get_registrations()

            if data:

                search = st.text_input(
                    "Search Registrations",
                    placeholder="Search visitor, email, fair or status..."
                )

                search_term = search.strip().lower()

                filtered = [
                    reg for reg in data
                    if search_term in (
                        str(reg["registration_id"]) + " " +
                        reg["visitor_name"] + " " +
                        reg["email"] + " " +
                        reg["fair_name"] + " " +
                        reg["status"]
                    ).lower()
                ]

                if filtered:

                    display_data = [
                        {
                            "Registration ID": r["registration_id"],
                            "Visitor": r["visitor_name"],
                            "Email": r["email"],
                            "Phone": r["phone"],
                            "Visitor Type": r["visitor_category"],
                            "Book Fair": r["fair_name"],
                            "Date": r["registration_date"],
                            "Status": r["status"]
                        }
                        for r in filtered
                    ]

                    st.dataframe(
                        pd.DataFrame(display_data),
                        use_container_width=True,
                        hide_index=True
                    )

                    st.caption(
                        f"Total registrations: {len(data)}"
                    )

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Total Registrations",
                        len(data)
                    )

                    col2.metric(
                        "Confirmed",
                        sum(
                            1 for r in data
                            if r["status"] == "confirmed"
                        )
                    )

                    col3.metric(
                        "Pending",
                        sum(
                            1 for r in data
                            if r["status"] == "pending"
                        )
                    )

                else:
                    st.info("No matching registrations found.")

            else:
                st.info("No registrations available yet.")

        except Exception as error:
            st.error(
                f"Unable to load registrations: {error}"
            )

    # --------------------------------------------------
    # UPDATE REGISTRATION
    # --------------------------------------------------

    with tab_edit:

        st.subheader("Edit Visitor Registration")

        try:
            data = get_registrations()

            if data:

                registration_options = {
                    (
                        f'{r["visitor_name"]} - {r["fair_name"]} '
                        f'(ID: {r["registration_id"]})'
                    ): r["registration_id"]
                    for r in data
                }

                selected_label = st.selectbox(
                    "Select Registration",
                    list(registration_options.keys()),
                    key="edit_registration_select"
                )

                selected_id = registration_options[selected_label]

                selected = next(
                    r for r in data
                    if r["registration_id"] == selected_id
                )

                with st.form("edit_registration_form"):

                    edit_name = st.text_input(
                        "Visitor Full Name",
                        value=selected["visitor_name"]
                    )

                    edit_email = st.text_input(
                        "Email Address",
                        value=selected["email"]
                    )

                    edit_phone = st.text_input(
                        "Phone Number",
                        value=selected["phone"]
                    )

                    current_type = selected["visitor_category"]

                    type_index = (
                        VISITOR_TYPES.index(current_type)
                        if current_type in VISITOR_TYPES
                        else 0
                    )

                    edit_category = st.selectbox(
                        "Visitor Type",
                        VISITOR_TYPES,
                        index=type_index
                    )

                    current_fair = next(
                        (
                            label for label, fair_id in fair_map.items()
                            if fair_id == selected["fair_id"]
                        ),
                        fair_labels[0]
                    )

                    edit_fair = st.selectbox(
                        "Book Fair",
                        fair_labels,
                        index=fair_labels.index(current_fair)
                    )

                    current_status = selected["status"]

                    status_index = (
                        REGISTRATION_STATUSES.index(current_status)
                        if current_status in REGISTRATION_STATUSES
                        else 0
                    )

                    edit_status = st.selectbox(
                        "Registration Status",
                        REGISTRATION_STATUSES,
                        index=status_index
                    )

                    update = st.form_submit_button(
                        "Update Registration",
                        use_container_width=True
                    )

                    if update:

                        if not edit_name.strip():
                            st.error("Visitor name is required.")

                        elif edit_email.strip() and "@" not in edit_email:
                            st.error("Please enter a valid email address.")

                        else:
                            try:
                                update_registration(
                                    selected_id,
                                    edit_name,
                                    edit_email,
                                    edit_phone,
                                    edit_category,
                                    fair_map[edit_fair],
                                    edit_status
                                )

                                st.success(
                                    "Registration updated successfully."
                                )

                                st.rerun()

                            except ValueError as error:
                                st.error(str(error))

                            except Exception as error:
                                st.error(
                                    f"Unable to update registration: {error}"
                                )

            else:
                st.info("No registrations available to edit.")

        except Exception as error:
            st.error(f"Unable to load registrations: {error}")

    # --------------------------------------------------
    # DELETE REGISTRATION
    # --------------------------------------------------

    with tab_delete:

        st.subheader("Delete Visitor Registration")

        st.warning(
            "Deleting a registration does not delete the visitor's "
            "personal record."
        )

        try:
            data = get_registrations()

            if data:

                delete_options = {
                    (
                        f'{r["visitor_name"]} - {r["fair_name"]} '
                        f'(ID: {r["registration_id"]})'
                    ): r["registration_id"]
                    for r in data
                }

                delete_label = st.selectbox(
                    "Select Registration to Delete",
                    list(delete_options.keys()),
                    key="delete_registration_select"
                )

                delete_id = delete_options[delete_label]

                selected = next(
                    r for r in data
                    if r["registration_id"] == delete_id
                )

                st.write(
                    f'**Visitor:** {selected["visitor_name"]}'
                )

                st.write(
                    f'**Book Fair:** {selected["fair_name"]}'
                )

                st.write(
                    f'**Status:** {selected["status"]}'
                )

                confirm = st.checkbox(
                    "I confirm that I want to delete this registration.",
                    key="confirm_registration_delete"
                )

                if st.button(
                    "Delete Registration",
                    disabled=not confirm,
                    type="primary",
                    use_container_width=True
                ):

                    try:
                        delete_registration(delete_id)

                        st.success(
                            "Registration deleted successfully."
                        )

                        st.rerun()

                    except ValueError as error:
                        st.error(str(error))

                    except Exception as error:
                        st.error(
                            f"Unable to delete registration: {error}"
                        )

            else:
                st.info("No registrations available to delete.")

        except Exception as error:
            st.error(f"Unable to load registrations: {error}")
