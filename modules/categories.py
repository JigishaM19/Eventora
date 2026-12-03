
import streamlit as st
import pandas as pd

from database import models
from .common import run_db, role_allowed


def get_categories():
    """Fetch categories and their associated book counts."""

    def query(db):
        categories = (
            db.query(models.BookCategory)
            .order_by(models.BookCategory.category_name)
            .all()
        )

        return [
            {
                "category_id": category.category_id,
                "category_name": category.category_name,
                "description": category.description or "",
                "book_count": len(category.books)
            }
            for category in categories
        ]

    return run_db(query)


def add_category(category_name, description):
    """Add a new book category."""

    def operation(db):
        existing = (
            db.query(models.BookCategory)
            .filter(
                models.BookCategory.category_name.ilike(
                    category_name.strip()
                )
            )
            .first()
        )

        if existing:
            return False, "A category with this name already exists."

        category = models.BookCategory(
            category_name=category_name.strip(),
            description=description.strip()
        )

        db.add(category)
        db.commit()

        return True, "Category added successfully."

    return run_db(operation)


def update_category(category_id, category_name, description):
    """Update an existing category."""

    def operation(db):
        category = (
            db.query(models.BookCategory)
            .filter(
                models.BookCategory.category_id == category_id
            )
            .first()
        )

        if not category:
            return False, "Category not found."

        duplicate = (
            db.query(models.BookCategory)
            .filter(
                models.BookCategory.category_name.ilike(
                    category_name.strip()
                ),
                models.BookCategory.category_id != category_id
            )
            .first()
        )

        if duplicate:
            return False, "Another category already uses this name."

        category.category_name = category_name.strip()
        category.description = description.strip()

        db.commit()

        return True, "Category updated successfully."

    return run_db(operation)


def delete_category(category_id):
    """Delete a category only when no books are associated with it."""

    def operation(db):
        category = (
            db.query(models.BookCategory)
            .filter(
                models.BookCategory.category_id == category_id
            )
            .first()
        )

        if not category:
            return False, "Category not found."

        # Prevent deletion if books are associated with this category.
        associated_books = (
            db.query(models.Book)
            .filter(
                models.Book.category_id == category_id
            )
            .count()
        )

        if associated_books > 0:
            return (
                False,
                f"Cannot delete this category because "
                f"{associated_books} book(s) are associated with it. "
                "Reassign or remove those books before deleting this category."
            )

        db.delete(category)
        db.commit()

        return True, "Category deleted successfully."

    return run_db(operation)


def render_categories_module():
    """Main category management interface."""

    st.title("Book Category Management")
    st.write("Add, view, edit, and manage book categories.")

    if not role_allowed("admin", "organizer"):
        st.warning("You do not have permission to manage book categories.")
        return

    tab_add, tab_view, tab_edit, tab_delete = st.tabs(
        ["Add Category", "View Categories", "Edit Category", "Delete Category"]
    )

    # --------------------------------------------------
    # ADD CATEGORY
    # --------------------------------------------------

    with tab_add:
        st.subheader("Add New Category")

        with st.form("add_category_form"):
            category_name = st.text_input(
                "Category Name",
                placeholder="Example: Fiction, Comics, Non-Fiction"
            )

            description = st.text_area(
                "Description",
                placeholder="Enter a short description of this category."
            )

            submitted = st.form_submit_button(
                "Add Category",
                use_container_width=True
            )

            if submitted:
                if not category_name.strip():
                    st.error("Please enter a category name.")

                elif len(category_name.strip()) > 120:
                    st.error("Category name cannot exceed 120 characters.")

                else:
                    try:
                        success, message = add_category(
                            category_name,
                            description
                        )

                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

                    except Exception as error:
                        st.error(f"Unable to add category: {error}")

    # --------------------------------------------------
    # VIEW CATEGORIES
    # --------------------------------------------------

    with tab_view:
        st.subheader("All Book Categories")

        try:
            categories = get_categories()

            if categories:
                search = st.text_input(
                    "Search Categories",
                    placeholder="Search by category name..."
                )

                filtered_categories = [
                    category for category in categories
                    if search.strip().lower()
                    in category["category_name"].lower()
                ]

                if filtered_categories:
                    display_data = [
                        {
                            "Category ID": category["category_id"],
                            "Category Name": category["category_name"],
                            "Description": category["description"],
                            "Associated Books": category["book_count"]
                        }
                        for category in filtered_categories
                    ]

                    st.dataframe(
                        pd.DataFrame(display_data),
                        use_container_width=True,
                        hide_index=True
                    )

                    st.caption(
                        f"Total categories: {len(categories)}"
                    )
                else:
                    st.info("No matching categories found.")

            else:
                st.info("No categories have been added yet.")

        except Exception as error:
            st.error(f"Unable to load categories: {error}")

    # --------------------------------------------------
    # EDIT CATEGORY
    # --------------------------------------------------

    with tab_edit:
        st.subheader("Edit Category")

        try:
            categories = get_categories()

            if categories:
                category_options = {
                    f'{category["category_name"]} '
                    f'(ID: {category["category_id"]})':
                    category["category_id"]
                    for category in categories
                }

                selected_label = st.selectbox(
                    "Select Category to Edit",
                    options=list(category_options.keys()),
                    key="edit_category_select"
                )

                selected_id = category_options[selected_label]

                selected_category = next(
                    category for category in categories
                    if category["category_id"] == selected_id
                )

                with st.form("edit_category_form"):
                    new_name = st.text_input(
                        "Category Name",
                        value=selected_category["category_name"]
                    )

                    new_description = st.text_area(
                        "Description",
                        value=selected_category["description"]
                    )

                    st.caption(
                        f'Associated books: {selected_category["book_count"]}'
                    )

                    update_button = st.form_submit_button(
                        "Update Category",
                        use_container_width=True
                    )

                    if update_button:
                        if not new_name.strip():
                            st.error("Category name cannot be empty.")

                        elif len(new_name.strip()) > 120:
                            st.error(
                                "Category name cannot exceed 120 characters."
                            )

                        else:
                            try:
                                success, message = update_category(
                                    selected_id,
                                    new_name,
                                    new_description
                                )

                                if success:
                                    st.success(message)
                                    st.rerun()
                                else:
                                    st.error(message)

                            except Exception as error:
                                st.error(
                                    f"Unable to update category: {error}"
                                )

            else:
                st.info("No categories available to edit.")

        except Exception as error:
            st.error(f"Unable to load categories: {error}")

    # --------------------------------------------------
    # DELETE CATEGORY
    # --------------------------------------------------

    with tab_delete:
        st.subheader("Delete Category")

        st.warning(
            "A category cannot be deleted while books are associated with it."
        )

        try:
            categories = get_categories()

            if categories:
                category_options = {
                    f'{category["category_name"]} '
                    f'(ID: {category["category_id"]})':
                    category["category_id"]
                    for category in categories
                }

                selected_label = st.selectbox(
                    "Select Category to Delete",
                    options=list(category_options.keys()),
                    key="delete_category_select"
                )

                selected_id = category_options[selected_label]

                selected_category = next(
                    category for category in categories
                    if category["category_id"] == selected_id
                )

                st.write(
                    f'**Category:** {selected_category["category_name"]}'
                )

                st.write(
                    f'**Associated Books:** '
                    f'{selected_category["book_count"]}'
                )

                if selected_category["book_count"] > 0:
                    st.error(
                        "This category cannot be deleted because books "
                        "are associated with it. Reassign or remove the "
                        "associated books first."
                    )

                else:
                    st.info(
                        "This category has no associated books "
                        "and can be deleted."
                    )

                    confirm_delete = st.checkbox(
                        "I confirm that I want to delete this category.",
                        key="confirm_category_delete"
                    )

                    if st.button(
                        "Delete Category",
                        type="primary",
                        disabled=not confirm_delete,
                        use_container_width=True
                    ):
                        try:
                            success, message = delete_category(selected_id)

                            if success:
                                st.success(message)
                                st.rerun()
                            else:
                                st.error(message)

                        except Exception as error:
                            st.error(
                                f"Unable to delete category: {error}"
                            )

            else:
                st.info("No categories available to delete.")

        except Exception as error:
            st.error(f"Unable to load categories: {error}")
