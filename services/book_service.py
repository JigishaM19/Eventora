from sqlalchemy.orm import joinedload
from database.connection import SessionLocal
from database.models import Book

def get_all_books():
    db = SessionLocal()
    try:
        books = (
            db.query(Book)
            .options(
                joinedload(Book.category),
                joinedload(Book.author),
                joinedload(Book.publisher)
            )
            .order_by(Book.book_id.desc())
            .all()
        )
        return books
    finally:
        db.close()

def add_book(book_data):
    db = SessionLocal()
    try:
        book = Book(**book_data)
        db.add(book)
        db.commit()
        return True, "Book added successfully!"
    except Exception as e:
        db.rollback()
        return False, str(e)
    finally:
        db.close()


def update_book(book_id, book_data):
    db = SessionLocal()
    try:
        book = db.query(Book).filter(
            Book.book_id == book_id
        ).first()

        if not book:
            return False, "Book not found."

        for key, value in book_data.items():
            setattr(book, key, value)

        db.commit()
        return True, "Book updated successfully!"

    except Exception as e:
        db.rollback()
        return False, str(e)
    finally:
        db.close()


def delete_book(book_id):
    db = SessionLocal()
    try:
        book = db.query(Book).filter(
            Book.book_id == book_id
        ).first()

        if not book:
            return False, "Book not found."

        db.delete(book)
        db.commit()
        return True, "Book deleted successfully!"

    except Exception as e:
        db.rollback()
        return False, str(e)
    finally:
        db.close()
