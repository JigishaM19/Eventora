
from datetime import date, datetime

import streamlit as st
import pandas as pd

from .account_store import connect, require_role


# ==========================================================
# BOOK FAIR MANAGEMENT
# ==========================================================

def render_bookfairs_module():

    # Check logged-in user's role
    user = require_role("admin", "organizer", "staff")
    role = user["role"]

    st.subheader("Book Fair Management")

    # ------------------------------------------------------
    # DISPLAY EXISTING BOOK FAIRS
    # ------------------------------------------------------

    try:
        with connect() as db:

            fairs = db.execute(
                """
                SELECT
                    f.fair_id,
                    f.fair_name,
                    f.start_date,
                    f.end_date,
                    f.status,
                    v.venue_name
                FROM book_fairs f
                LEFT JOIN venues v
                    ON f.venue_id = v.venue_id
                ORDER BY f.start_date
                """
            ).fetchall()

        fair_data = [dict(record) for record in fairs]

        if fair_data:
            st.dataframe(
                pd.DataFrame(fair_data),
                hide_index=True,
                use_container_width=True
            )
        else:
            st.info("No book fairs have been created yet.")

    except Exception as error:
        st.error(f"Unable to load book fairs: {error}")
        return

    # ------------------------------------------------------
    # STAFF CAN ONLY VIEW BOOK FAIRS
    # ------------------------------------------------------

    if role == "staff":
        st.info("You have view-only access to book fair management.")
        return

    # Only admins and organizers can manage book fairs
    require_role("admin", "organizer")

    # ------------------------------------------------------
    # LOAD VENUES AND ORGANIZERS
    # ------------------------------------------------------

    try:
        with connect() as db:

            venues = {
                record["venue_id"]: record["venue_name"]
                for record in db.execute(
                    """
                    SELECT venue_id, venue_name
                    FROM venues
                    ORDER BY venue_name
                    """
                )
            }

            organizers = {
                record["user_id"]: record["full_name"]
                for record in db.execute(
                    """
                    SELECT user_id, full_name
                    FROM users
                    WHERE is_active = 1
                    AND role IN ('admin', 'organizer')
                    ORDER BY full_name
                    """
                )
            }

    except Exception as error:
        st.error(f"Unable to load venues and organizers: {error}")
        return

    if not venues:
        st.warning("Please create a venue before creating a book fair.")
        return

    if not organizers:
        st.warning("Please create an active organizer or admin account first.")
        return

    # ------------------------------------------------------
    # CREATE OR EDIT BOOK FAIR
    # ------------------------------------------------------

    options = {
        record["fair_id"]: record["fair_name"]
        for record in fair_data
    }

    selected = st.selectbox(
        "Create or Edit Book Fair",
        options=[None, *options.keys()],
        format_func=lambda value: (
            "New Book Fair"
            if value is None
            else f"{options[value]} (#{value})"
        ),
        key="bookfair_selection"
    )

    # ------------------------------------------------------
    # LOAD SELECTED BOOK FAIR
    # ------------------------------------------------------

    try:
        with connect() as db:

            old = (
                db.execute(
                    """
                    SELECT *
                    FROM book_fairs
                    WHERE fair_id = ?
                    """,
                    (selected,)
                ).fetchone()
                if selected is not None
                else None
            )

    except Exception as error:
        st.error(f"Unable to load selected book fair: {error}")
        return

    # Convert stored dates safely
    if old:

        old_start = (
            date.fromisoformat(str(old["start_date"])[:10])
            if old["start_date"]
            else date.today()
        )

        old_end = (
            date.fromisoformat(str(old["end_date"])[:10])
            if old["end_date"]
            else old_start
        )

    else:
        old_start = date.today()
        old_end = date.today()

    # ------------------------------------------------------
    # BOOK FAIR FORM
    # ------------------------------------------------------

    with st.form("bookfair_form"):

        name = st.text_input(
            "Fair Name",
            value=old["fair_name"] if old else ""
        )

        description = st.text_area(
            "Description",
            value=(old["description"] or "") if old else ""
        )

        start = st.date_input(
            "Start Date",
            value=old_start
        )

        end = st.date_input(
            "End Date",
            value=old_end
        )

        expected = st.number_input(
            "Expected Visitors",
            min_value=0,
            step=100,
            value=(
                int(old["expected_visitors"] or 0)
                if old else 0
            )
        )

        venue_ids = list(venues.keys())
        organizer_ids = list(organizers.keys())

        venue_index = (
            venue_ids.index(old["venue_id"])
            if old and old["venue_id"] in venue_ids
            else 0
        )

        organizer_index = (
            organizer_ids.index(old["organizer_id"])
            if old and old["organizer_id"] in organizer_ids
            else 0
        )

        venue = st.selectbox(
            "Venue",
            options=venue_ids,
            index=venue_index,
            format_func=lambda value: venues[value]
        )

        organizer = st.selectbox(
            "Organizer",
            options=organizer_ids,
            index=organizer_index,
            format_func=lambda value: organizers[value]
        )

        statuses = [
            "upcoming",
            "ongoing",
            "completed",
            "cancelled"
        ]

        current_status = old["status"] if old else "upcoming"

        if current_status and current_status not in statuses:
            statuses.append(current_status)

        status_index = (
            statuses.index(current_status)
            if current_status in statuses
            else 0
        )

        status = st.selectbox(
            "Fair Status",
            options=statuses,
            index=status_index
        )

        submit = st.form_submit_button(
            "Save Book Fair",
            use_container_width=True
        )

    # ------------------------------------------------------
    # VALIDATION AND DATABASE SAVE
    # ------------------------------------------------------

    if submit:

        # Validate inputs
        if not name.strip():
            st.error("Fair name is required.")
            return

        if len(name.strip()) > 200:
            st.error("Fair name cannot exceed 200 characters.")
            return

        if end < start:
            st.error("End date cannot be earlier than start date.")
            return

        if expected < 0:
            st.error("Expected visitors cannot be negative.")
            return

        values = (
            name.strip(),
            description.strip(),
            start.isoformat(),
            end.isoformat(),
            int(expected),
            status,
            venue,
            organizer
        )

        try:
            with connect() as db:

                if selected is not None:

                    db.execute(
                        """
                        UPDATE book_fairs
                        SET
                            fair_name = ?,
                            description = ?,
                            start_date = ?,
                            end_date = ?,
                            expected_visitors = ?,
                            status = ?,
                            venue_id = ?,
                            organizer_id = ?
                        WHERE fair_id = ?
                        """,
                        (*values, selected)
                    )

                    action = "book fair updated"

                else:

                    db.execute(
                        """
                        INSERT INTO book_fairs(
                            fair_name,
                            description,
                            start_date,
                            end_date,
                            expected_visitors,
                            status,
                            venue_id,
                            organizer_id,
                            created_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            *values,
                            datetime.utcnow().isoformat(" ")
                        )
                    )

                    action = "book fair created"

                # Record the operation in the audit log
                db.execute(
                    """
                    INSERT INTO audit_log(user_id, action)
                    VALUES (?, ?)
                    """,
                    (
                        user["user_id"],
                        action
                    )
                )

            st.success("Book fair saved successfully!")
            st.rerun()

        except Exception as error:
            st.error(f"Unable to save book fair: {error}")
