
from datetime import date, datetime

import streamlit as st

from .operations import ticket_ui, audit
from .account_store import connect, require_role


# ==========================================================
# BROWSE BOOK FAIRS
# ==========================================================

def render_user_fairs():
    user = require_role("user")

    with connect() as db:
        fairs = db.execute("""
            SELECT
                f.*,
                v.venue_name,
                v.city
            FROM book_fairs f
            JOIN venues v ON v.venue_id = f.venue_id
            WHERE f.status IN ('upcoming', 'ongoing')
              AND f.end_date >= ?
            ORDER BY f.start_date
        """, (date.today().isoformat(),)).fetchall()

    if not fairs:
        st.info("No open book fairs.")
        return

    for fair in fairs:
        with st.container(border=True):
            st.subheader(fair["fair_name"])
            st.write(fair["description"] or "")
            st.write(
                f'{fair["venue_name"]}, {fair["city"]} | '
                f'{fair["start_date"]} to {fair["end_date"]}'
            )

            if st.button(
                "Register for this Fair",
                key=f'register_{fair["fair_id"]}'
            ):
                with connect() as db:
                    db.execute("BEGIN IMMEDIATE")

                    link = db.execute("""
                        SELECT visitor_id
                        FROM user_visitor_links
                        WHERE user_id = ?
                    """, (user["user_id"],)).fetchone()

                    if not link:
                        st.error(
                            "Your account has no linked visitor profile. "
                            "Please contact the administrator."
                        )
                        continue

                    still_open = db.execute("""
                        SELECT 1
                        FROM book_fairs
                        WHERE fair_id = ?
                          AND status IN ('upcoming', 'ongoing')
                          AND end_date >= ?
                    """, (
                        fair["fair_id"],
                        date.today().isoformat()
                    )).fetchone()

                    if not still_open:
                        st.error("Registration is closed.")
                        continue

                    existing = db.execute("""
                        SELECT 1
                        FROM registrations
                        WHERE visitor_id = ?
                          AND fair_id = ?
                    """, (
                        link["visitor_id"],
                        fair["fair_id"]
                    )).fetchone()

                    if existing:
                        st.info(
                            "You already have a registration for this fair."
                        )
                        continue

                    venue_capacity = db.execute("""
                        SELECT v.capacity
                        FROM book_fairs f
                        JOIN venues v ON v.venue_id = f.venue_id
                        WHERE f.fair_id = ?
                    """, (fair["fair_id"],)).fetchone()

                    confirmed_count = db.execute("""
                        SELECT COUNT(*)
                        FROM registrations
                        WHERE fair_id = ?
                          AND registration_status = 'confirmed'
                    """, (fair["fair_id"],)).fetchone()[0]

                    if (
                        venue_capacity
                        and venue_capacity["capacity"]
                        and confirmed_count >= venue_capacity["capacity"]
                    ):
                        st.error("This book fair is full.")
                        continue

                    db.execute("""
                        INSERT INTO registrations (
                            visitor_id,
                            fair_id,
                            registration_date,
                            registration_status
                        )
                        VALUES (?, ?, ?, ?)
                    """, (
                        link["visitor_id"],
                        fair["fair_id"],
                        datetime.utcnow().isoformat(" "),
                        "confirmed"
                    ))

                    db.execute("""
                        INSERT INTO notification_queue(email, message)
                        SELECT email, ?
                        FROM users
                        WHERE user_id = ?
                    """, (
                        "Registration confirmed: " + fair["fair_name"],
                        user["user_id"]
                    ))

                    audit(db, "fair registration")

                st.success("Registered successfully. Open My Tickets.")
                st.rerun()


# ==========================================================
# MY REGISTRATIONS
# ==========================================================

def own_registrations():
    user = require_role("user")

    with connect() as db:
        return db.execute("""
            SELECT
                r.registration_id,
                r.registration_status,
                f.fair_id,
                f.fair_name,
                f.start_date,
                f.end_date,
                f.status,
                v.full_name
            FROM registrations r
            JOIN user_visitor_links l
                ON l.visitor_id = r.visitor_id
            JOIN visitors v
                ON v.visitor_id = r.visitor_id
            JOIN book_fairs f
                ON f.fair_id = r.fair_id
            WHERE l.user_id = ?
            ORDER BY r.registration_date DESC
        """, (user["user_id"],)).fetchall()


def render_my_registrations():
    registrations = own_registrations()

    st.subheader("My Registrations")

    if not registrations:
        st.info("No registrations yet.")
        return

    st.dataframe(
        [dict(registration) for registration in registrations],
        hide_index=True,
        use_container_width=True
    )

    for registration in registrations:
        if (
            registration["registration_status"] == "confirmed"
            and st.button(
                "Cancel " + registration["fair_name"],
                key="cancel_" + str(registration["registration_id"])
            )
        ):
            with connect() as db:
                db.execute("BEGIN IMMEDIATE")

                changed = db.execute("""
                    UPDATE registrations
                    SET registration_status = 'cancelled'
                    WHERE registration_id = ?
                      AND registration_status = 'confirmed'
                      AND NOT EXISTS (
                          SELECT 1
                          FROM admission
                          WHERE registration_id = ?
                            AND entered IS NOT NULL
                      )
                """, (
                    registration["registration_id"],
                    registration["registration_id"]
                )).rowcount

                if changed:
                    audit(db, "registration cancelled")

            if changed:
                st.success("Registration cancelled.")
                st.rerun()
            else:
                st.error("Cannot cancel after entry.")


# ==========================================================
# MY TICKETS
# ==========================================================

def render_my_tickets():
    registrations = [
        registration
        for registration in own_registrations()
        if registration["registration_status"] == "confirmed"
        and registration["status"] in ("upcoming", "ongoing")
        and registration["end_date"] >= date.today().isoformat()
    ]

    st.subheader("My Tickets")

    if not registrations:
        st.info("No active confirmed tickets.")
        return

    for registration in registrations:

        registration_id = registration["registration_id"]

        # Stable readable Ticket ID based on registration ID.
        ticket_id = f"TKT-{registration_id:05d}"

        with st.container(border=True):
            st.subheader(registration["fair_name"])

            col1, col2 = st.columns(2)

            with col1:
                st.write("**Ticket ID**")
                st.code(ticket_id)

                st.write("**Visitor Name**")
                st.write(registration["full_name"])

            with col2:
                st.write("**Registration ID**")
                st.write(registration_id)

                st.write("**Ticket Status**")
                st.success("Confirmed")

            st.caption(
                f'Fair Dates: {registration["start_date"]} '
                f'to {registration["end_date"]}'
            )

            st.divider()

            st.write("**Your Admission QR Code**")

            ticket_ui(
                registration_id,
                f"ticket_{registration_id}"
            )

            st.caption(
                "Present this QR code at the book fair entrance."
            )


# ==========================================================
# BROWSE CATEGORIES
# ==========================================================

def render_user_categories():
    require_role("user")

    st.subheader("Browse Book Categories")
    st.write("Explore the categories of books available at our book fairs.")

    search = st.text_input(
        "Search Categories",
        placeholder="Enter a category name..."
    )

    with connect() as db:
        categories = db.execute("""
            SELECT
                c.category_id,
                c.category_name,
                c.description,
                COUNT(b.book_id) AS book_count,
                GROUP_CONCAT(b.title, ' | ') AS book_titles
            FROM book_categories c
            LEFT JOIN books b
                ON b.category_id = c.category_id
            GROUP BY
                c.category_id,
                c.category_name,
                c.description
            ORDER BY c.category_name
        """).fetchall()

    search_term = search.strip().lower()

    filtered = [
        category for category in categories
        if search_term in category["category_name"].lower()
    ]

    if not filtered:
        st.info("No matching book categories found.")
        return

    st.caption(f"Total categories: {len(filtered)}")

    for category in filtered:
        with st.container(border=True):
            st.subheader(category["category_name"])

            st.write(
                category["description"]
                or "No description available."
            )

            st.caption(
                f'Books available in this category: '
                f'{category["book_count"]}'
            )

            if category["book_titles"]:
                with st.expander("View Books in This Category"):
                    for title in category["book_titles"].split(" | "):
                        st.write(f"• {title}")
            else:
                st.caption("No books have been assigned to this category yet.")


# ==========================================================
# BROWSE STALLS
# ==========================================================

def render_user_stalls():
    require_role("user")

    st.subheader("Browse Exhibition Stalls")
    st.write("Explore stalls and their available books.")

    with connect() as db:
        fairs = db.execute("""
            SELECT fair_id, fair_name
            FROM book_fairs
            ORDER BY fair_name
        """).fetchall()

    if not fairs:
        st.info("No book fairs are available.")
        return

    fair_options = {
        "All Book Fairs": None
    }

    for fair in fairs:
        fair_options[fair["fair_name"]] = fair["fair_id"]

    selected_fair = st.selectbox(
        "Filter by Book Fair",
        list(fair_options.keys())
    )

    status_filter = st.selectbox(
        "Filter by Stall Status",
        ["All", "available", "booked"]
    )

    with connect() as db:
        query = """
            SELECT
                s.stall_id,
                s.stall_number,
                s.hall_name,
                s.rental_price,
                s.capacity,
                s.status,
                f.fair_name,
                GROUP_CONCAT(b.title, ' | ') AS book_titles,
                COALESCE(SUM(i.quantity_available), 0) AS available_books
            FROM stalls s
            LEFT JOIN book_fairs f
                ON f.fair_id = s.fair_id
            LEFT JOIN book_inventory i
                ON i.stall_id = s.stall_id
            LEFT JOIN books b
                ON b.book_id = i.book_id
            WHERE 1 = 1
        """

        params = []

        if fair_options[selected_fair] is not None:
            query += " AND s.fair_id = ?"
            params.append(fair_options[selected_fair])

        if status_filter != "All":
            query += " AND LOWER(s.status) = ?"
            params.append(status_filter)

        query += """
            GROUP BY
                s.stall_id,
                s.stall_number,
                s.hall_name,
                s.rental_price,
                s.capacity,
                s.status,
                f.fair_name
            ORDER BY f.fair_name, s.stall_number
        """

        stalls = db.execute(query, params).fetchall()

    if not stalls:
        st.info("No stalls match the selected filters.")
        return

    st.caption(f"Total stalls found: {len(stalls)}")

    for stall in stalls:
        with st.container(border=True):
            st.subheader(f'Stall {stall["stall_number"]}')

            col1, col2 = st.columns(2)

            with col1:
                st.write("**Book Fair**")
                st.write(stall["fair_name"] or "N/A")

                st.write("**Hall**")
                st.write(stall["hall_name"] or "N/A")

                st.write("**Capacity**")
                st.write(stall["capacity"])

            with col2:
                st.write("**Rental Price**")
                st.write(f'₹{stall["rental_price"]:,.2f}')

                st.write("**Status**")
                if stall["status"] == "available":
                    st.success("Available")
                elif stall["status"] == "booked":
                    st.warning("Booked")
                else:
                    st.info(stall["status"] or "Unknown")

                st.write("**Available Books**")
                st.write(stall["available_books"])

            if stall["book_titles"]:
                with st.expander("View Books at This Stall"):
                    for title in stall["book_titles"].split(" | "):
                        st.write(f"• {title}")
            else:
                st.caption("No books have been assigned to this stall yet.")
