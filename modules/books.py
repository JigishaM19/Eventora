
import streamlit as st
import pandas as pd

from database import models
from .common import run_db, role_allowed, money


def render_books_module():

    st.title("Book Management")

    if not role_allowed("admin", "organizer", "staff"):
        return

    # ------------------------------------------------------
    # LOAD CATEGORIES, AUTHORS AND PUBLISHERS
    # ------------------------------------------------------

    def get_choices(db):

        categories = db.query(models.BookCategory).order_by(
            models.BookCategory.category_name
        ).all()

        authors = db.query(models.Author).order_by(
            models.Author.author_name
        ).all()

        publishers = db.query(models.Publisher).order_by(
            models.Publisher.publisher_name
        ).all()

        return {
            "categories": [
                {"id": x.category_id, "name": x.category_name}
                for x in categories
            ],
            "authors": [
                {"id": x.author_id, "name": x.author_name}
                for x in authors
            ],
            "publishers": [
                {"id": x.publisher_id, "name": x.publisher_name}
                for x in publishers
            ]
        }

    try:
        choices = run_db(get_choices)
    except Exception as e:
        st.error(f"Unable to load book details: {e}")
        return

    categories = choices["categories"]
    authors = choices["authors"]
    publishers = choices["publishers"]

    if not categories:
        st.warning("Create at least one book category before adding books.")
        return

    category_names = {x["id"]: x["name"] for x in categories}
    author_names = {x["id"]: x["name"] for x in authors}
    publisher_names = {x["id"]: x["name"] for x in publishers}

    category_ids = list(category_names)
    author_ids = [None] + list(author_names)
    publisher_ids = [None] + list(publisher_names)

    # ------------------------------------------------------
    # COMMON BOOK FORM
    # ------------------------------------------------------

    def book_form(prefix, existing=None):

        with st.form(prefix):

            title = st.text_input(
                "Book Title",
                value=existing["title"] if existing else ""
            )

            isbn = st.text_input(
                "ISBN",
                value=existing["isbn"] or "" if existing else ""
            )

            description = st.text_area(
                "Description",
                value=existing["description"] or "" if existing else ""
            )

            c1, c2 = st.columns(2)

            category = c1.selectbox(
                "Category",
                category_ids,
                index=(
                    category_ids.index(existing["category_id"])
                    if existing and existing["category_id"] in category_ids
                    else 0
                ),
                format_func=lambda x: category_names[x]
            )

            author = c2.selectbox(
                "Author",
                author_ids,
                index=(
                    author_ids.index(existing["author_id"])
                    if existing and existing["author_id"] in author_ids
                    else 0
                ),
                format_func=lambda x: (
                    "Not Selected" if x is None else author_names[x]
                )
            )

            c3, c4 = st.columns(2)

            publisher = c3.selectbox(
                "Publisher",
                publisher_ids,
                index=(
                    publisher_ids.index(existing["publisher_id"])
                    if existing and existing["publisher_id"] in publisher_ids
                    else 0
                ),
                format_func=lambda x: (
                    "Not Selected" if x is None else publisher_names[x]
                )
            )

            language = c4.text_input(
                "Language",
                value=existing["language"] or "English" if existing else "English"
            )

            c5, c6 = st.columns(2)

            year = c5.number_input(
                "Publication Year",
                min_value=0,
                max_value=2100,
                value=(
                    int(existing["publication_year"] or 0)
                    if existing else 2026
                ),
                step=1
            )

            price = c6.number_input(
                "Price (₹)",
                min_value=0.0,
                value=float(existing["price"] or 0)
                if existing else 0.0,
                step=10.0
            )

            formats = ["Paperback", "Hardcover", "E-book", "Other"]

            current_format = existing["book_format"] if existing else "Paperback"

            if current_format and current_format not in formats:
                formats.append(current_format)

            book_format = st.selectbox(
                "Book Format",
                formats,
                index=formats.index(current_format)
            )

            submit = st.form_submit_button(
                "Save Book",
                use_container_width=True
            )

        return submit, {
            "title": title.strip(),
            "isbn": isbn.strip() or None,
            "description": description.strip(),
            "category_id": category,
            "author_id": author,
            "publisher_id": publisher,
            "language": language.strip() or None,
            "publication_year": int(year) or None,
            "price": float(price),
            "book_format": book_format
        }

    # ------------------------------------------------------
    # VALIDATE BOOK DETAILS
    # ------------------------------------------------------

    def validate_book(data):

        if not data["title"]:
            return "Book title is required."

        if len(data["title"]) > 250:
            return "Book title cannot exceed 250 characters."

        if data["isbn"] and len(data["isbn"]) > 20:
            return "ISBN cannot exceed 20 characters."

        if data["language"] and len(data["language"]) > 50:
            return "Language cannot exceed 50 characters."

        return None

    # ------------------------------------------------------
    # ADD BOOK
    # ------------------------------------------------------

    with st.expander("➕ Add a New Book", expanded=True):

        submitted, data = book_form("add_book_form")

        if submitted:

            error = validate_book(data)

            if error:
                st.error(error)

            else:
                try:

                    def add_book(db):

                        if data["isbn"]:
                            duplicate = db.query(
                                models.Book
                            ).filter(
                                models.Book.isbn == data["isbn"]
                            ).first()

                            if duplicate:
                                raise ValueError(
                                    "This ISBN is already registered."
                                )

                        book = models.Book(**data)

                        db.add(book)
                        db.commit()

                    run_db(add_book)

                    st.success("Book added successfully!")
                    st.rerun()

                except ValueError as e:
                    st.error(str(e))

                except Exception as e:
                    st.error(f"Unable to add book: {e}")

    # ------------------------------------------------------
    # BOOK CATALOGUE
    # ------------------------------------------------------

    st.divider()
    st.subheader("📚 Book Catalogue")

    search = st.text_input(
        "Search by Book Title or ISBN",
        placeholder="Enter title or ISBN..."
    )

    def get_books(db):

        query = db.query(models.Book)

        if search.strip():

            term = f"%{search.strip()}%"

            query = query.filter(
                models.Book.title.ilike(term)
                | models.Book.isbn.ilike(term)
            )

        books = query.order_by(models.Book.title).all()

        return [
            {
                "ID": b.book_id,
                "Title": b.title,
                "ISBN": b.isbn or "",
                "Category": b.category.category_name if b.category else "",
                "Author": b.author.author_name if b.author else "",
                "Publisher": b.publisher.publisher_name if b.publisher else "",
                "Language": b.language or "",
                "Publication Year": b.publication_year or "",
                "Format": b.book_format or "",
                "Price": money(b.price)
            }
            for b in books
        ]

    try:
        book_records = run_db(get_books)

        if book_records:
            st.dataframe(
                pd.DataFrame(book_records),
                use_container_width=True,
                hide_index=True
            )
            st.caption(f"Total books: {len(book_records)}")
        else:
            st.info("No matching books found.")

    except Exception as e:
        st.error(f"Unable to display books: {e}")
        return

    # ------------------------------------------------------
    # LOAD BOOK IDS FOR EDIT AND DELETE
    # ------------------------------------------------------

    def get_book_options(db):

        books = db.query(
            models.Book.book_id,
            models.Book.title,
            models.Book.isbn
        ).order_by(models.Book.title).all()

        return [
            {
                "id": b.book_id,
                "label": f"{b.title} (ID: {b.book_id})"
            }
            for b in books
        ]

    try:
        book_options = run_db(get_book_options)
    except Exception as e:
        st.error(f"Unable to load book options: {e}")
        return

    if not book_options:
        return

    book_labels = {
        b["id"]: b["label"] for b in book_options
    }

    # ------------------------------------------------------
    # EDIT BOOK
    # ------------------------------------------------------

    st.divider()
    st.subheader("✏️ Edit Book")

    selected_book = st.selectbox(
        "Select a book to edit",
        options=[b["id"] for b in book_options],
        format_func=lambda x: book_labels[x],
        key="edit_book_selection"
    )

    def get_book(db):

        book = db.query(models.Book).filter_by(
            book_id=selected_book
        ).first()

        if not book:
            return None

        return {
            "title": book.title,
            "isbn": book.isbn,
            "description": book.description,
            "category_id": book.category_id,
            "author_id": book.author_id,
            "publisher_id": book.publisher_id,
            "language": book.language,
            "publication_year": book.publication_year,
            "price": book.price,
            "book_format": book.book_format
        }

    try:
        existing = run_db(get_book)

        if existing:

            submitted, updated_data = book_form(
                f"edit_book_{selected_book}",
                existing
            )

            if submitted:

                error = validate_book(updated_data)

                if error:
                    st.error(error)

                else:
                    try:

                        def update_book(db):

                            book = db.query(
                                models.Book
                            ).filter_by(
                                book_id=selected_book
                            ).first()

                            if not book:
                                raise ValueError(
                                    "Selected book no longer exists."
                                )

                            if updated_data["isbn"]:

                                duplicate = db.query(
                                    models.Book
                                ).filter(
                                    models.Book.isbn == updated_data["isbn"],
                                    models.Book.book_id != selected_book
                                ).first()

                                if duplicate:
                                    raise ValueError(
                                        "This ISBN belongs to another book."
                                    )

                            for field, value in updated_data.items():
                                setattr(book, field, value)

                            db.commit()

                        run_db(update_book)

                        st.success("Book updated successfully!")
                        st.rerun()

                    except ValueError as e:
                        st.error(str(e))

                    except Exception as e:
                        st.error(f"Unable to update book: {e}")

    except Exception as e:
        st.error(f"Unable to load selected book: {e}")

    # ------------------------------------------------------
    # DELETE BOOK
    # ------------------------------------------------------

    st.divider()
    st.subheader("🗑️ Delete Book")

    delete_book = st.selectbox(
        "Select a book to delete",
        options=[b["id"] for b in book_options],
        format_func=lambda x: book_labels[x],
        key="delete_book_selection"
    )

    confirm_delete = st.checkbox(
        "I understand that this action will permanently delete the book.",
        key="confirm_book_delete"
    )

    if st.button("Delete Selected Book", type="primary"):

        if not confirm_delete:
            st.warning("Please confirm before deleting the book.")

        else:

            try:

                def remove_book(db):

                    book = db.query(
                        models.Book
                    ).filter_by(
                        book_id=delete_book
                    ).first()

                    if not book:
                        raise ValueError(
                            "Selected book does not exist."
                        )

                    # Check dependent records before deletion
                    dependencies = [
                        ("Stall assignments", models.StallBook),
                        ("Inventory records", models.BookInventory),
                        ("Sales records", models.BookSale),
                        ("Reviews", models.BookReview)
                    ]

                    linked_records = []

                    for label, model in dependencies:

                        count = db.query(model).filter_by(
                            book_id=delete_book
                        ).count()

                        if count:
                            linked_records.append(
                                f"{label}: {count}"
                            )

                    if linked_records:
                        raise ValueError(
                            "This book cannot be deleted because it has "
                            "linked records: "
                            + ", ".join(linked_records)
                            + ". Remove or resolve those records first."
                        )

                    db.delete(book)
                    db.commit()

                run_db(remove_book)

                st.success("Book deleted successfully!")
                st.rerun()

            except ValueError as e:
                st.error(str(e))

            except Exception as e:
                st.error(f"Unable to delete book: {e}")
