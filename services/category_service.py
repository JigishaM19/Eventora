
from database.connection import SessionLocal
from database.models import BookCategory, Book


def get_all_categories():
    """Fetch all book categories."""
    db = SessionLocal()
    try:
        return (
            db.query(BookCategory)
            .order_by(BookCategory.category_id.desc())
            .all()
        )
    finally:
        db.close()


def add_category(category_name, description=None):
    """Add a new book category."""
    db = SessionLocal()
    try:
        category_name = category_name.strip()

        if not category_name:
            return False, "Category name cannot be empty."

        existing = db.query(BookCategory).filter(
            BookCategory.category_name.ilike(category_name)
        ).first()

        if existing:
            return False, "This category already exists."

        category = BookCategory(
            category_name=category_name,
            description=description.strip() if description else None
        )

        db.add(category)
        db.commit()

        return True, "Category added successfully!"

    except Exception as error:
        db.rollback()
        return False, f"Error adding category: {error}"

    finally:
        db.close()


def update_category(category_id, category_name, description=None):
    """Update an existing category."""
    db = SessionLocal()
    try:
        category = db.query(BookCategory).filter_by(
            category_id=category_id
        ).first()

        if not category:
            return False, "Category not found."

        category_name = category_name.strip()

        if not category_name:
            return False, "Category name cannot be empty."

        duplicate = db.query(BookCategory).filter(
            BookCategory.category_name.ilike(category_name),
            BookCategory.category_id != category_id
        ).first()

        if duplicate:
            return False, "Another category already has this name."

        category.category_name = category_name
        category.description = description.strip() if description else None

        db.commit()
        return True, "Category updated successfully!"

    except Exception as error:
        db.rollback()
        return False, f"Error updating category: {error}"

    finally:
        db.close()


def delete_category(category_id):
    """Delete a category only if no books use it."""
    db = SessionLocal()
    try:
        category = db.query(BookCategory).filter_by(
            category_id=category_id
        ).first()

        if not category:
            return False, "Category not found."

        linked_books = db.query(Book).filter_by(
            category_id=category_id
        ).count()

        if linked_books > 0:
            return False, (
                f"Cannot delete this category. "
                f"{linked_books} book(s) are linked to it."
            )

        db.delete(category)
        db.commit()

        return True, "Category deleted successfully!"

    except Exception as error:
        db.rollback()
        return False, f"Error deleting category: {error}"

    finally:
        db.close()
