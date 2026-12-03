
import os
import io
import secrets
import smtplib

from datetime import date
from email.message import EmailMessage

import qrcode
import streamlit as st

from .account_store import connect, require_role


# ==========================================================
# CONSTANTS
# ==========================================================

MANAGERS = ("admin", "organizer", "staff")


# ==========================================================
# DATABASE INITIALIZATION
# ==========================================================

def initialize():
    """Create additional operational tables if they do not exist."""

    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS admission (
                registration_id INTEGER PRIMARY KEY
                    REFERENCES registrations(registration_id),
                token TEXT UNIQUE NOT NULL,
                entered TEXT,
                exited TEXT
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY,
                user_id INTEGER REFERENCES users(user_id),
                action TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS login_limits (
                email TEXT PRIMARY KEY,
                attempts INTEGER,
                until REAL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS notification_queue (
                id INTEGER PRIMARY KEY,
                email TEXT,
                message TEXT,
                sent INTEGER DEFAULT 0
            )
        """)


# ==========================================================
# AUDIT LOGGING
# ==========================================================

def audit(db, action):
    """Record an action performed by the logged-in user."""

    db.execute(
        """
        INSERT INTO audit_log(user_id, action)
        VALUES (?, ?)
        """,
        (
            st.session_state.get("current_user_id"),
            action
        )
    )


# ==========================================================
# DATABASE HELPER FUNCTIONS
# ==========================================================

def rows(sql, args=()):
    """Execute a query and return rows as dictionaries."""

    with connect() as db:
        result = db.execute(sql, args).fetchall()
        return [dict(row) for row in result]


def show(sql, args=()):
    """Display database records in Streamlit."""

    data = rows(sql, args)

    if data:
        st.dataframe(data, hide_index=True, use_container_width=True)
    else:
        st.info("No records available.")


def choose(label, sql, key=None):
    """Display a dropdown using database records."""

    data = rows(sql)

    if not data:
        st.warning(f"No records available for {label}.")
        return None

    return st.selectbox(
        label,
        options=[record["id"] for record in data],
        format_func=lambda value: next(
            str(record["label"])
            for record in data
            if record["id"] == value
        ),
        key=key
    )


def write(sql, args, action):
    """Execute a database modification and record its audit entry."""

    try:
        with connect() as db:
            db.execute(sql, args)
            audit(db, action)

        st.success("Saved successfully.")

    except Exception as error:
        st.error(f"Unable to save record: {error}")


# ==========================================================
# GENERIC CATALOG MANAGEMENT
# ==========================================================

def catalog(table, pk, name, fields):
    """Add, view and edit publishers or authors."""

    require_role("admin", "organizer")

    show(f"SELECT * FROM {table}")

    existing = choose(
        "Edit existing (optional)",
        f"SELECT {pk} AS id, {name} AS label FROM {table}"
    )

    edit = st.checkbox("Edit selected record")

    old = (
        rows(
            f"SELECT * FROM {table} WHERE {pk}=?",
            (existing,)
        )
        if edit and existing is not None
        else []
    )

    with st.form(f"{table}_form"):

        values = []

        for field in fields:
            default_value = (
                str(old[0].get(field) or "")
                if old else ""
            )

            values.append(
                st.text_input(
                    field.replace("_", " ").title(),
                    value=default_value
                )
            )

        submit = st.form_submit_button("Save")

    if submit:

        if not values[0].strip():
            st.error("Name is required.")
            return

        if edit and existing is not None:

            write(
                f"""
                UPDATE {table}
                SET {",".join(field + "=?" for field in fields)}
                WHERE {pk}=?
                """,
                (*values, existing),
                table + " updated"
            )

        else:

            write(
                f"""
                INSERT INTO {table} ({",".join(fields)})
                VALUES ({",".join("?" for _ in fields)})
                """,
                values,
                table + " created"
            )


# ==========================================================
# PUBLISHER MANAGEMENT
# ==========================================================

def publishers():
    catalog(
        "publishers",
        "publisher_id",
        "publisher_name",
        [
            "publisher_name",
            "contact_person",
            "email",
            "phone",
            "city"
        ]
    )


# ==========================================================
# AUTHOR MANAGEMENT
# ==========================================================

def authors():
    catalog(
        "authors",
        "author_id",
        "author_name",
        [
            "author_name",
            "nationality",
            "biography",
            "email"
        ]
    )


# ==========================================================
# STALL MANAGEMENT
# ==========================================================

def stalls():
    """Create, view, update and delete exhibition stalls."""

    require_role("admin", "organizer")

    st.subheader("Stall Management")

    # --------------------------------------------------
    # FETCH DATA
    # --------------------------------------------------

    def get_fairs():
        return rows("""
            SELECT fair_id AS id, fair_name AS label
            FROM book_fairs
            ORDER BY fair_name
        """)

    def get_stalls():
        return rows("""
            SELECT
                s.stall_id,
                s.fair_id,
                s.stall_number,
                s.hall_name,
                s.rental_price,
                s.capacity,
                s.status,
                f.fair_name
            FROM stalls s
            LEFT JOIN book_fairs f
                ON s.fair_id = f.fair_id
            ORDER BY s.stall_id DESC
        """)

    fairs = get_fairs()

    if not fairs:
        st.info("Please create a book fair before managing stalls.")
        return

    fair_map = {
        fair["label"]: fair["id"]
        for fair in fairs
    }

    fair_labels = list(fair_map.keys())

    # --------------------------------------------------
    # VIEW STALLS
    # --------------------------------------------------

    st.markdown("### Existing Stalls")

    try:
        stall_data = get_stalls()

        if stall_data:
            st.dataframe(
                [
                    {
                        "Stall ID": s["stall_id"],
                        "Book Fair": s["fair_name"],
                        "Stall Number": s["stall_number"],
                        "Hall": s["hall_name"],
                        "Rental Price": s["rental_price"],
                        "Capacity": s["capacity"],
                        "Status": s["status"]
                    }
                    for s in stall_data
                ],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No stalls have been created yet.")

    except Exception as error:
        st.error(f"Unable to fetch stalls: {error}")
        return

    st.divider()

    # --------------------------------------------------
    # CREATE STALL
    # --------------------------------------------------

    st.markdown("### Add New Stall")

    with st.form("create_stall_form"):

        selected_fair = st.selectbox(
            "Select Book Fair",
            fair_labels,
            key="create_stall_fair"
        )

        number = st.text_input(
            "Stall Number",
            placeholder="Example: A-101"
        )

        hall = st.text_input(
            "Hall Name",
            placeholder="Example: Hall A"
        )

        col1, col2 = st.columns(2)

        with col1:
            rent = st.number_input(
                "Rental Price",
                min_value=0.0,
                value=0.0,
                step=100.0
            )

        with col2:
            capacity = st.number_input(
                "Capacity",
                min_value=1,
                value=1,
                step=1
            )

        submit = st.form_submit_button("Create Stall")

        if submit:

            if not number.strip():
                st.error("Stall number is required.")

            else:
                try:
                    with connect() as db:

                        duplicate = db.execute("""
                            SELECT stall_id
                            FROM stalls
                            WHERE fair_id = ?
                            AND LOWER(stall_number) = LOWER(?)
                        """, (
                            fair_map[selected_fair],
                            number.strip()
                        )).fetchone()

                        if duplicate:
                            st.error(
                                "This stall number already exists "
                                "in the selected book fair."
                            )

                        else:
                            db.execute("""
                                INSERT INTO stalls (
                                    fair_id,
                                    stall_number,
                                    hall_name,
                                    rental_price,
                                    capacity,
                                    status
                                )
                                VALUES (?, ?, ?, ?, ?, ?)
                            """, (
                                fair_map[selected_fair],
                                number.strip(),
                                hall.strip(),
                                float(rent),
                                int(capacity),
                                "available"
                            ))

                            audit(db, "stall created")

                    if not duplicate:
                        st.success("Stall created successfully.")
                        st.rerun()

                except Exception as error:
                    st.error(f"Unable to create stall: {error}")

    st.divider()

    # --------------------------------------------------
    # UPDATE STALL
    # --------------------------------------------------

    st.markdown("### Edit Stall")

    stall_data = get_stalls()

    if stall_data:

        stall_options = {
            (
                f"{s['stall_number']} - {s['fair_name']} "
                f"(ID: {s['stall_id']})"
            ): s["stall_id"]
            for s in stall_data
        }

        selected_label = st.selectbox(
            "Select Stall to Edit",
            list(stall_options.keys()),
            key="edit_stall_selection"
        )

        selected_id = stall_options[selected_label]

        selected = next(
            s for s in stall_data
            if s["stall_id"] == selected_id
        )

        with st.form("update_stall_form"):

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

            edit_number = st.text_input(
                "Stall Number",
                value=str(selected["stall_number"])
            )

            edit_hall = st.text_input(
                "Hall Name",
                value=selected["hall_name"] or ""
            )

            col1, col2 = st.columns(2)

            with col1:
                edit_rent = st.number_input(
                    "Rental Price",
                    min_value=0.0,
                    value=float(selected["rental_price"] or 0),
                    step=100.0
                )

            with col2:
                edit_capacity = st.number_input(
                    "Capacity",
                    min_value=1,
                    value=max(1, int(selected["capacity"] or 1)),
                    step=1
                )

            status_options = ["available", "booked"]

            current_status = selected["status"] or "available"

            if current_status not in status_options:
                status_options.append(current_status)

            edit_status = st.selectbox(
                "Status",
                status_options,
                index=status_options.index(current_status)
            )

            update = st.form_submit_button("Update Stall")

            if update:

                if not edit_number.strip():
                    st.error("Stall number is required.")

                else:
                    try:
                        with connect() as db:

                            duplicate = db.execute("""
                                SELECT stall_id
                                FROM stalls
                                WHERE fair_id = ?
                                AND LOWER(stall_number) = LOWER(?)
                                AND stall_id != ?
                            """, (
                                fair_map[edit_fair],
                                edit_number.strip(),
                                selected_id
                            )).fetchone()

                            if duplicate:
                                st.error(
                                    "Another stall already has this "
                                    "number in the selected book fair."
                                )

                            else:
                                db.execute("""
                                    UPDATE stalls
                                    SET fair_id = ?,
                                        stall_number = ?,
                                        hall_name = ?,
                                        rental_price = ?,
                                        capacity = ?,
                                        status = ?
                                    WHERE stall_id = ?
                                """, (
                                    fair_map[edit_fair],
                                    edit_number.strip(),
                                    edit_hall.strip(),
                                    float(edit_rent),
                                    int(edit_capacity),
                                    edit_status,
                                    selected_id
                                ))

                                audit(db, "stall updated")

                        if not duplicate:
                            st.success("Stall updated successfully.")
                            st.rerun()

                    except Exception as error:
                        st.error(f"Unable to update stall: {error}")

    else:
        st.info("No stalls available to edit.")

    st.divider()

    # --------------------------------------------------
    # DELETE STALL
    # --------------------------------------------------

    st.markdown("### Delete Stall")

    stall_data = get_stalls()

    if stall_data:

        delete_options = {
            (
                f"{s['stall_number']} - {s['fair_name']} "
                f"(ID: {s['stall_id']})"
            ): s["stall_id"]
            for s in stall_data
        }

        delete_label = st.selectbox(
            "Select Stall to Delete",
            list(delete_options.keys()),
            key="delete_stall_selection"
        )

        delete_id = delete_options[delete_label]

        confirm = st.checkbox(
            "I confirm that I want to delete this stall.",
            key="confirm_delete_stall"
        )

        if st.button(
            "Delete Stall",
            disabled=not confirm,
            type="primary"
        ):

            try:
                with connect() as db:

                    # Check whether the stall has dependent records.
                    dependencies = [
                        ("stall_bookings", "stall_id"),
                        ("stall_books", "stall_id"),
                        ("book_inventory", "stall_id"),
                        ("book_sales", "stall_id"),
                        ("resources", "stall_id")
                    ]

                    linked_records = []

                    for table, column in dependencies:

                        count = db.execute(
                            f"SELECT COUNT(*) FROM {table} WHERE {column} = ?",
                            (delete_id,)
                        ).fetchone()[0]

                        if count > 0:
                            linked_records.append(table)

                    if linked_records:
                        st.error(
                            "Cannot delete this stall because it is "
                            "associated with records in: "
                            + ", ".join(linked_records)
                        )

                    else:
                        db.execute(
                            "DELETE FROM stalls WHERE stall_id = ?",
                            (delete_id,)
                        )

                        audit(db, "stall deleted")

                if not linked_records:
                    st.success("Stall deleted successfully.")
                    st.rerun()

            except Exception as error:
                st.error(f"Unable to delete stall: {error}")

    else:
        st.info("No stalls available to delete.")


# ==========================================================
# STALL BOOKING MANAGEMENT
# ==========================================================

def bookings():

    require_role("admin", "organizer")

    st.subheader("Stall Bookings")

    show("SELECT * FROM stall_bookings")

    publisher = choose(
        "Select Publisher",
        """
        SELECT publisher_id AS id,
               publisher_name AS label
        FROM publishers
        """
    )

    stall = choose(
        "Select Available Stall",
        """
        SELECT s.stall_id AS id,
               s.stall_number || ' / Fair ' || s.fair_id AS label
        FROM stalls s
        WHERE s.status = 'available'
        AND NOT EXISTS (
            SELECT 1
            FROM stall_bookings b
            WHERE b.stall_id = s.stall_id
            AND b.booking_status = 'confirmed'
        )
        """
    )

    if st.button("Reserve Stall"):

        if publisher is None or stall is None:
            st.error("Please select a publisher and an available stall.")
            return

        try:
            with connect() as db:

                db.execute("BEGIN IMMEDIATE")

                available = db.execute(
                    """
                    SELECT stall_id
                    FROM stalls
                    WHERE stall_id = ? AND status = 'available'
                    """,
                    (stall,)
                ).fetchone()

                if not available:
                    st.error("This stall is no longer available.")
                    return

                db.execute(
                    """
                    INSERT INTO stall_bookings(
                        publisher_id,
                        stall_id,
                        booking_date,
                        payment_status,
                        booking_status,
                        amount_paid
                    )
                    VALUES (?, ?, CURRENT_TIMESTAMP, 'pending', 'confirmed', 0)
                    """,
                    (publisher, stall)
                )

                db.execute(
                    """
                    UPDATE stalls
                    SET status = 'booked'
                    WHERE stall_id = ?
                    """,
                    (stall,)
                )

                audit(db, "stall reserved")

            st.success("Stall reserved successfully.")
            st.rerun()

        except Exception as error:
            st.error(f"Unable to reserve stall: {error}")


# ==========================================================
# USER MANAGEMENT
# ==========================================================

def users():

    me = require_role("admin")

    st.subheader("User Management")

    show(
        """
        SELECT user_id, full_name, email, role, is_active
        FROM users
        """
    )

    uid = choose(
        "Select Account",
        """
        SELECT user_id AS id, email AS label
        FROM users
        """,
    )

    if uid is None:
        return

    if uid == me["user_id"]:
        st.warning("You cannot modify your own account here.")
        return

    role = st.selectbox(
        "Role",
        ["user", "staff", "organizer", "admin"]
    )

    active = st.checkbox("Account Active", value=True)

    if st.button("Update Account"):

        write(
            """
            UPDATE users
            SET role=?, is_active=?
            WHERE user_id=?
            """,
            (role, int(active), uid),
            "account updated"
        )


# ==========================================================
# TICKET GENERATION
# ==========================================================

def ticket(reg):
    """Generate or retrieve a secure ticket token."""

    with connect() as db:

        registration = db.execute(
            """
            SELECT registration_id
            FROM registrations
            WHERE registration_id=?
            """,
            (reg,)
        ).fetchone()

        if not registration:
            raise ValueError("Registration does not exist.")

        existing = db.execute(
            """
            SELECT token
            FROM admission
            WHERE registration_id=?
            """,
            (reg,)
        ).fetchone()

        if existing:
            return existing["token"]

        token = secrets.token_urlsafe(32)

        db.execute(
            """
            INSERT INTO admission(registration_id, token)
            VALUES (?, ?)
            """,
            (reg, token)
        )

        return token


def ticket_ui(reg, key):
    """Display and download a registration QR ticket."""

    try:
        token = ticket(reg)

        buffer = io.BytesIO()

        qrcode.make(token).save(
            buffer,
            format="PNG"
        )

        image_data = buffer.getvalue()

        st.image(image_data, width=160)

        st.download_button(
            "Download QR Ticket",
            image_data,
            file_name=f"ticket_{reg}.png",
            mime="image/png",
            key=key
        )

    except Exception as error:
        st.error(f"Unable to generate ticket: {error}")


# ==========================================================
# TICKET CHECK-IN / CHECK-OUT
# ==========================================================

def checkin():

    require_role(*MANAGERS)

    st.subheader("Ticket Verification")

    token = st.text_input(
        "Scan QR using a keyboard scanner or paste ticket token"
    )

    action = st.radio(
        "Select Action",
        ["Check in", "Check out"]
    )

    if st.button("Verify Ticket"):

        if not token.strip():
            st.error("Please enter a ticket token.")
            return

        try:
            with connect() as db:

                db.execute("BEGIN IMMEDIATE")

                record = db.execute(
                    """
                    SELECT
                        a.*,
                        r.registration_status,
                        f.start_date,
                        f.end_date,
                        f.status
                    FROM admission a
                    JOIN registrations r
                        ON a.registration_id = r.registration_id
                    JOIN book_fairs f
                        ON r.fair_id = f.fair_id
                    WHERE a.token = ?
                    """,
                    (token.strip(),)
                ).fetchone()

                if not record:
                    st.error("Invalid ticket.")
                    return

                today = date.today().isoformat()

                if record["registration_status"] != "confirmed":
                    st.error("Registration is not confirmed.")
                    return

                if record["status"] not in ("upcoming", "ongoing"):
                    st.error("Book fair is not active.")
                    return

                if not (
                    record["start_date"]
                    <= today
                    <= record["end_date"]
                ):
                    st.error("Ticket is outside the valid fair dates.")
                    return

                if action == "Check in":

                    if record["entered"]:
                        st.error("Visitor has already checked in.")
                        return

                    db.execute(
                        """
                        UPDATE admission
                        SET entered = CURRENT_TIMESTAMP
                        WHERE registration_id = ?
                        """,
                        (record["registration_id"],)
                    )

                else:

                    if not record["entered"] or record["exited"]:
                        st.error("Invalid check-out operation.")
                        return

                    db.execute(
                        """
                        UPDATE admission
                        SET exited = CURRENT_TIMESTAMP
                        WHERE registration_id = ?
                        """,
                        (record["registration_id"],)
                    )

                audit(db, action)

            st.success(f"{action} recorded successfully.")

        except Exception as error:
            st.error(f"Ticket verification failed: {error}")

    st.subheader("Current Visitor Occupancy")

    show(
        """
        SELECT
            f.fair_name,
            COUNT(a.entered) - COUNT(a.exited) AS occupancy
        FROM book_fairs f
        LEFT JOIN registrations r
            ON f.fair_id = r.fair_id
        LEFT JOIN admission a
            ON r.registration_id = a.registration_id
        GROUP BY f.fair_id, f.fair_name
        """
    )


# ==========================================================
# LITERARY ACTIVITIES
# ==========================================================

def activities():

    require_role(*MANAGERS)

    st.subheader("Literary Activities")

    show("SELECT * FROM literary_activities")

    fair = choose(
        "Select Book Fair",
        """
        SELECT fair_id AS id, fair_name AS label
        FROM book_fairs
        """
    )

    name = st.text_input("Activity Name")
    day = st.date_input("Activity Date")
    speaker = st.text_input("Speaker Name")

    if st.button("Add Activity"):

        if fair is None or not name.strip():
            st.error("Please select a fair and enter an activity name.")
            return

        write(
            """
            INSERT INTO literary_activities(
                fair_id,
                activity_name,
                activity_date,
                speaker_name
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                fair,
                name.strip(),
                day.isoformat(),
                speaker.strip()
            ),
            "activity created"
        )


# ==========================================================
# RESOURCE MANAGEMENT
# ==========================================================


def resources():
    """Create, view, update and delete book fair resources."""

    require_role(*MANAGERS)

    st.subheader("Resource Management")

    # --------------------------------------------------
    # FETCH RESOURCES
    # --------------------------------------------------

    def get_resources():
        return rows("""
            SELECT
                r.resource_id,
                r.resource_name,
                r.resource_category,
                r.quantity_total,
                r.quantity_available,
                r.description,
                r.fair_id,
                f.fair_name
            FROM resources r
            LEFT JOIN book_fairs f
                ON r.fair_id = f.fair_id
            ORDER BY r.resource_id DESC
        """)

    # --------------------------------------------------
    # VIEW RESOURCES
    # --------------------------------------------------

    st.markdown("### Existing Resources")

    try:
        resource_data = get_resources()

        if resource_data:
            st.dataframe(
                [
                    {
                        "Resource ID": r["resource_id"],
                        "Resource Name": r["resource_name"],
                        "Category": r["resource_category"],
                        "Book Fair": r["fair_name"],
                        "Total Quantity": r["quantity_total"],
                        "Available Quantity": r["quantity_available"],
                        "Description": r["description"]
                    }
                    for r in resource_data
                ],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No resources have been added yet.")

    except Exception as error:
        st.error(f"Unable to load resources: {error}")
        return

    st.divider()

    # --------------------------------------------------
    # BOOK FAIR OPTIONS
    # --------------------------------------------------

    fairs = rows("""
        SELECT fair_id AS id, fair_name AS label
        FROM book_fairs
        ORDER BY fair_name
    """)

    if not fairs:
        st.info("Create a book fair before adding resources.")
        return

    fair_map = {
        fair["label"]: fair["id"]
        for fair in fairs
    }

    fair_labels = list(fair_map.keys())

    # --------------------------------------------------
    # CREATE RESOURCE
    # --------------------------------------------------

    st.markdown("### Add New Resource")

    with st.form("add_resource_form"):

        selected_fair = st.selectbox(
            "Select Book Fair",
            fair_labels
        )

        name = st.text_input(
            "Resource Name",
            placeholder="Example: Chairs, Tables, Projectors"
        )

        category = st.text_input(
            "Resource Category",
            placeholder="Example: Furniture, Equipment, Electrical"
        )

        description = st.text_area("Description")

        col1, col2 = st.columns(2)

        with col1:
            total_qty = st.number_input(
                "Total Quantity",
                min_value=0,
                value=0,
                step=1
            )

        with col2:
            available_qty = st.number_input(
                "Available Quantity",
                min_value=0,
                value=0,
                step=1
            )

        submit = st.form_submit_button("Add Resource")

        if submit:

            if not name.strip():
                st.error("Resource name is required.")

            elif available_qty > total_qty:
                st.error(
                    "Available quantity cannot exceed total quantity."
                )

            else:
                try:
                    with connect() as db:

                        db.execute("""
                            INSERT INTO resources (
                                fair_id,
                                resource_name,
                                resource_category,
                                quantity_total,
                                quantity_available,
                                description
                            )
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            fair_map[selected_fair],
                            name.strip(),
                            category.strip(),
                            int(total_qty),
                            int(available_qty),
                            description.strip()
                        ))

                        audit(db, "resource created")

                    st.success("Resource added successfully.")
                    st.rerun()

                except Exception as error:
                    st.error(f"Unable to add resource: {error}")

    st.divider()

    # --------------------------------------------------
    # UPDATE RESOURCE
    # --------------------------------------------------

    st.markdown("### Edit Resource")

    resource_data = get_resources()

    if resource_data:

        resource_options = {
            (
                f"{r['resource_name']} - {r['fair_name']} "
                f"(ID: {r['resource_id']})"
            ): r["resource_id"]
            for r in resource_data
        }

        selected_label = st.selectbox(
            "Select Resource to Edit",
            list(resource_options.keys()),
            key="edit_resource_selection"
        )

        selected_id = resource_options[selected_label]

        selected = next(
            r for r in resource_data
            if r["resource_id"] == selected_id
        )

        with st.form("edit_resource_form"):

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

            edit_name = st.text_input(
                "Resource Name",
                value=selected["resource_name"] or ""
            )

            edit_category = st.text_input(
                "Resource Category",
                value=selected["resource_category"] or ""
            )

            edit_description = st.text_area(
                "Description",
                value=selected["description"] or ""
            )

            col1, col2 = st.columns(2)

            with col1:
                edit_total = st.number_input(
                    "Total Quantity",
                    min_value=0,
                    value=int(selected["quantity_total"] or 0),
                    step=1
                )

            with col2:
                edit_available = st.number_input(
                    "Available Quantity",
                    min_value=0,
                    value=int(selected["quantity_available"] or 0),
                    step=1
                )

            update = st.form_submit_button("Update Resource")

            if update:

                if not edit_name.strip():
                    st.error("Resource name is required.")

                elif edit_available > edit_total:
                    st.error(
                        "Available quantity cannot exceed total quantity."
                    )

                else:
                    try:
                        with connect() as db:

                            db.execute("""
                                UPDATE resources
                                SET fair_id = ?,
                                    resource_name = ?,
                                    resource_category = ?,
                                    quantity_total = ?,
                                    quantity_available = ?,
                                    description = ?
                                WHERE resource_id = ?
                            """, (
                                fair_map[edit_fair],
                                edit_name.strip(),
                                edit_category.strip(),
                                int(edit_total),
                                int(edit_available),
                                edit_description.strip(),
                                selected_id
                            ))

                            audit(db, "resource updated")

                        st.success("Resource updated successfully.")
                        st.rerun()

                    except Exception as error:
                        st.error(f"Unable to update resource: {error}")

    else:
        st.info("No resources available to edit.")

    st.divider()

    # --------------------------------------------------
    # DELETE RESOURCE
    # --------------------------------------------------

    st.markdown("### Delete Resource")

    resource_data = get_resources()

    if resource_data:

        delete_options = {
            (
                f"{r['resource_name']} - {r['fair_name']} "
                f"(ID: {r['resource_id']})"
            ): r["resource_id"]
            for r in resource_data
        }

        delete_label = st.selectbox(
            "Select Resource to Delete",
            list(delete_options.keys()),
            key="delete_resource_selection"
        )

        delete_id = delete_options[delete_label]

        confirm = st.checkbox(
            "I confirm that I want to delete this resource.",
            key="confirm_resource_delete"
        )

        if st.button(
            "Delete Resource",
            disabled=not confirm,
            type="primary"
        ):

            try:
                with connect() as db:

                    existing = db.execute("""
                        SELECT resource_id
                        FROM resources
                        WHERE resource_id = ?
                    """, (delete_id,)).fetchone()

                    if not existing:
                        st.error("Resource not found.")

                    else:
                        db.execute("""
                            DELETE FROM resources
                            WHERE resource_id = ?
                        """, (delete_id,))

                        audit(db, "resource deleted")

                if existing:
                    st.success("Resource deleted successfully.")
                    st.rerun()

            except Exception as error:
                st.error(f"Unable to delete resource: {error}")

    else:
        st.info("No resources available to delete.")


# ==========================================================
# SMART BOOK FINDER AND SALES INSIGHTS
# ==========================================================

def smart():

    user = require_role("user", *MANAGERS)

    st.subheader("Smart Book Finder")

    query = st.text_input("Search Book or Category")

    search_term = "%" + query.strip() + "%"

    show(
        """
        SELECT
            b.title,
            c.category_name,
            s.stall_number,
            f.fair_name,
            i.quantity_available
        FROM book_inventory i
        JOIN books b
            ON i.book_id = b.book_id
        JOIN book_categories c
            ON b.category_id = c.category_id
        JOIN stalls s
            ON i.stall_id = s.stall_id
        JOIN book_fairs f
            ON s.fair_id = f.fair_id
        WHERE i.quantity_available > 0
        AND (
            b.title LIKE ?
            OR c.category_name LIKE ?
        )
        """,
        (search_term, search_term)
    )

    st.subheader("Popular Books / Recommendations")

    show(
        """
        SELECT
            b.title,
            COALESCE(SUM(s.quantity), 0) AS copies_sold
        FROM books b
        LEFT JOIN book_sales s
            ON b.book_id = s.book_id
        GROUP BY b.book_id, b.title
        ORDER BY copies_sold DESC
        LIMIT 10
        """
    )

    if user["role"] != "user":

        st.subheader("Low Stock")

        show(
            """
            SELECT
                b.title,
                i.stall_id,
                i.quantity_available
            FROM book_inventory i
            JOIN books b
                ON i.book_id = b.book_id
            WHERE i.quantity_available <= 5
            """
        )

        st.subheader("Daily Sales")

        data = rows(
            """
            SELECT
                date(sale_date) AS day,
                SUM(quantity) AS copies
            FROM book_sales
            GROUP BY date(sale_date)
            ORDER BY day
            """
        )

        if data:

            st.dataframe(
                data,
                hide_index=True,
                use_container_width=True
            )

            recent_sales = data[-7:]

            estimate = (
                sum(item["copies"] for item in recent_sales)
                / len(recent_sales)
            )

            st.metric(
                "Average Daily Sales (Last 7 Recorded Days)",
                round(estimate, 1)
            )

        else:
            st.info("No sales records available yet.")


# ==========================================================
# USER PROFILE
# ==========================================================

def profile():

    user = require_role("user", *MANAGERS)

    uid = user["user_id"]

    profile_data = rows(
        """
        SELECT phone
        FROM users
        WHERE user_id=?
        """,
        (uid,)
    )

    current_phone = (
        profile_data[0]["phone"] or ""
        if profile_data else ""
    )

    st.subheader("My Profile")

    name = st.text_input(
        "Full Name",
        value=user["full_name"]
    )

    phone = st.text_input(
        "Phone Number",
        value=current_phone
    )

    if st.button("Save Profile"):

        if not name.strip():
            st.error("Name cannot be empty.")
            return

        if len(name.strip()) > 150 or len(phone) > 20:
            st.error("Please enter valid profile details.")
            return

        try:
            with connect() as db:

                db.execute(
                    """
                    UPDATE users
                    SET full_name=?, phone=?
                    WHERE user_id=?
                    """,
                    (
                        name.strip(),
                        phone.strip(),
                        uid
                    )
                )

                db.execute(
                    """
                    UPDATE visitors
                    SET full_name=?, phone=?
                    WHERE visitor_id=(
                        SELECT visitor_id
                        FROM user_visitor_links
                        WHERE user_id=?
                    )
                    """,
                    (
                        name.strip(),
                        phone.strip(),
                        uid
                    )
                )

                audit(db, "profile updated")

            st.success("Profile updated successfully.")
            st.rerun()

        except Exception as error:
            st.error(f"Unable to update profile: {error}")


# ==========================================================
# BOOK REVIEWS
# ==========================================================

def reviews():

    user = require_role("user")

    st.subheader("Book Reviews")

    book = choose(
        "Select Book",
        """
        SELECT book_id AS id, title AS label
        FROM books
        """
    )

    rating = st.slider(
        "Rating",
        min_value=1,
        max_value=5,
        value=5
    )

    review = st.text_area("Write Your Review")

    if st.button("Save Review"):

        if book is None:
            st.error("No books are available for review.")
            return

        try:
            with connect() as db:

                visitor = db.execute(
                    """
                    SELECT visitor_id
                    FROM user_visitor_links
                    WHERE user_id=?
                    """,
                    (user["user_id"],)
                ).fetchone()

                if not visitor:
                    st.error("Visitor profile is not linked to this account.")
                    return

                db.execute(
                    """
                    INSERT INTO book_reviews(
                        book_id,
                        visitor_id,
                        rating,
                        review_text,
                        review_date
                    )
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(book_id, visitor_id)
                    DO UPDATE SET
                        rating=excluded.rating,
                        review_text=excluded.review_text
                    """,
                    (
                        book,
                        visitor["visitor_id"],
                        rating,
                        review.strip()
                    )
                )

                audit(db, "review saved")

            st.success("Review saved successfully.")

        except Exception as error:
            st.error(f"Unable to save review: {error}")


# ==========================================================
# AUDIT LOG
# ==========================================================

def logs():

    require_role("admin")

    st.subheader("System Audit Log")

    show(
        """
        SELECT *
        FROM audit_log
        ORDER BY id DESC
        """
    )


# ==========================================================
# NOTIFICATION MANAGEMENT
# ==========================================================

def notifications():

    require_role("admin")

    st.subheader("Email Notifications")

    show(
        """
        SELECT *
        FROM notification_queue
        ORDER BY id DESC
        """
    )

    if st.button("Send Queued Emails"):

        host = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        sender = os.getenv("SMTP_USERNAME", "")
        password = os.getenv("SMTP_PASSWORD", "")
        port = int(os.getenv("SMTP_PORT", "587"))

        if not all((host, sender, password)):
            st.error(
                "Configure SMTP_SERVER, SMTP_USERNAME "
                "and SMTP_PASSWORD first."
            )
            return

        try:

            pending = rows(
                """
                SELECT *
                FROM notification_queue
                WHERE sent=0
                ORDER BY id
                """
            )

            if not pending:
                st.info("No pending emails.")
                return

            sent_count = 0

            with smtplib.SMTP(
                host,
                port,
                timeout=15
            ) as smtp:

                smtp.starttls()
                smtp.login(sender, password)

                for record in pending:

                    message = EmailMessage()

                    message["From"] = sender
                    message["To"] = record["email"]
                    message["Subject"] = "EventSphere Registration"

                    message.set_content(record["message"])

                    smtp.send_message(message)

                    with connect() as db:

                        db.execute(
                            """
                            UPDATE notification_queue
                            SET sent=1
                            WHERE id=?
                            """,
                            (record["id"],)
                        )

                        audit(db, "email sent")

                    sent_count += 1

            st.success(
                f"{sent_count} email(s) sent successfully."
            )

            st.rerun()

        except Exception as error:
            st.error(f"Email sending failed: {error}")
