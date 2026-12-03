
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Date,
    DateTime,
    Time,
    ForeignKey,
    Float,
    Boolean,
    UniqueConstraint,
    CheckConstraint
)

from sqlalchemy.orm import relationship
from datetime import datetime

from database.connection import Base


# ==========================================================
# 1. USERS TABLE
# Stores admin, organizers and staff accounts
# ==========================================================

class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="organizer")
    phone = Column(String(20))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    organized_fairs = relationship(
        "BookFair",
        back_populates="organizer"
    )


# ==========================================================
# 2. VENUES TABLE
# Stores the physical location of book fairs
# ==========================================================

class Venue(Base):
    __tablename__ = "venues"

    venue_id = Column(Integer, primary_key=True, index=True)
    venue_name = Column(String(150), nullable=False)
    address = Column(Text, nullable=False)
    city = Column(String(100), nullable=False)
    state = Column(String(100))
    pincode = Column(String(10))
    capacity = Column(Integer)
    number_of_halls = Column(Integer, default=1)
    contact_number = Column(String(20))

    book_fairs = relationship(
        "BookFair",
        back_populates="venue"
    )


# ==========================================================
# 3. BOOK FAIRS TABLE
# Stores book fair event details
# ==========================================================

class BookFair(Base):
    __tablename__ = "book_fairs"

    fair_id = Column(Integer, primary_key=True, index=True)
    fair_name = Column(String(200), nullable=False)
    description = Column(Text)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    expected_visitors = Column(Integer, default=0)
    status = Column(String(50), default="upcoming")

    venue_id = Column(
        Integer,
        ForeignKey("venues.venue_id"),
        nullable=False
    )

    organizer_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )

    created_at = Column(DateTime, default=datetime.utcnow)

    venue = relationship(
        "Venue",
        back_populates="book_fairs"
    )

    organizer = relationship(
        "User",
        back_populates="organized_fairs"
    )

    stalls = relationship(
        "Stall",
        back_populates="book_fair"
    )

    registrations = relationship(
        "Registration",
        back_populates="book_fair"
    )

    activities = relationship(
        "LiteraryActivity",
        back_populates="book_fair"
    )

    resources = relationship(
        "Resource",
        back_populates="book_fair"
    )

    __table_args__ = (
        CheckConstraint(
            "end_date >= start_date",
            name="check_fair_dates"
        ),
    )


# ==========================================================
# 4. PUBLISHERS TABLE
# Stores publisher and publishing company details
# ==========================================================

class Publisher(Base):
    __tablename__ = "publishers"

    publisher_id = Column(Integer, primary_key=True, index=True)
    publisher_name = Column(String(200), nullable=False)
    contact_person = Column(String(150))
    email = Column(String(150), unique=True)
    phone = Column(String(20))
    address = Column(Text)
    city = Column(String(100))
    website = Column(String(200))
    registration_status = Column(
        String(50),
        default="pending"
    )

    books = relationship(
        "Book",
        back_populates="publisher"
    )

    stall_bookings = relationship(
        "StallBooking",
        back_populates="publisher"
    )


# ==========================================================
# 5. AUTHORS TABLE
# Stores author information
# ==========================================================

class Author(Base):
    __tablename__ = "authors"

    author_id = Column(Integer, primary_key=True, index=True)
    author_name = Column(String(150), nullable=False)
    biography = Column(Text)
    nationality = Column(String(100))
    email = Column(String(150))
    website = Column(String(200))

    books = relationship(
        "Book",
        back_populates="author"
    )


# ==========================================================
# 6. BOOK CATEGORIES TABLE
# Stores different types of books
# ==========================================================

class BookCategory(Base):
    __tablename__ = "book_categories"

    category_id = Column(Integer, primary_key=True, index=True)
    category_name = Column(String(120), unique=True, nullable=False)
    description = Column(Text)

    books = relationship(
        "Book",
        back_populates="category"
    )


# ==========================================================
# 7. BOOKS TABLE
# Stores individual book details
# ==========================================================

class Book(Base):
    __tablename__ = "books"

    book_id = Column(Integer, primary_key=True, index=True)
    title = Column(String(250), nullable=False)
    isbn = Column(String(20), unique=True)
    description = Column(Text)
    language = Column(String(50))
    publication_year = Column(Integer)
    price = Column(Float)
    book_format = Column(String(50))
    cover_image = Column(String(300))
    created_at = Column(DateTime, default=datetime.utcnow)

    category_id = Column(
        Integer,
        ForeignKey("book_categories.category_id"),
        nullable=False
    )

    author_id = Column(
        Integer,
        ForeignKey("authors.author_id")
    )

    publisher_id = Column(
        Integer,
        ForeignKey("publishers.publisher_id")
    )

    category = relationship(
        "BookCategory",
        back_populates="books"
    )

    author = relationship(
        "Author",
        back_populates="books"
    )

    publisher = relationship(
        "Publisher",
        back_populates="books"
    )

    stall_assignments = relationship(
        "StallBook",
        back_populates="book"
    )

    inventory_records = relationship(
        "BookInventory",
        back_populates="book"
    )

    sales = relationship(
        "BookSale",
        back_populates="book"
    )

    reviews = relationship(
        "BookReview",
        back_populates="book"
    )

    __table_args__ = (
        CheckConstraint(
            "price IS NULL OR price >= 0",
            name="check_book_price"
        ),
    )


# ==========================================================
# 8. STALLS TABLE
# Stores individual stalls inside a book fair
# ==========================================================

class Stall(Base):
    __tablename__ = "stalls"

    stall_id = Column(Integer, primary_key=True, index=True)
    stall_number = Column(String(30), nullable=False)
    hall_name = Column(String(100))
    location_zone = Column(String(100))
    stall_size = Column(String(50))
    capacity = Column(Integer)
    rental_price = Column(Float, default=0.0)
    status = Column(String(50), default="available")
    description = Column(Text)

    fair_id = Column(
        Integer,
        ForeignKey("book_fairs.fair_id"),
        nullable=False
    )

    book_fair = relationship(
        "BookFair",
        back_populates="stalls"
    )

    books = relationship(
        "StallBook",
        back_populates="stall"
    )

    bookings = relationship(
        "StallBooking",
        back_populates="stall"
    )

    inventory_records = relationship(
        "BookInventory",
        back_populates="stall"
    )

    sales = relationship(
        "BookSale",
        back_populates="stall"
    )

    resources = relationship(
        "Resource",
        back_populates="stall"
    )

    __table_args__ = (
        UniqueConstraint(
            "fair_id",
            "stall_number",
            name="unique_stall_per_fair"
        ),
        CheckConstraint(
            "rental_price >= 0",
            name="check_stall_rental"
        ),
    )


# ==========================================================
# 9. STALL BOOKS TABLE
# Connects stalls with books
# One stall can contain books from multiple categories
# ==========================================================

class StallBook(Base):
    __tablename__ = "stall_books"

    stall_book_id = Column(Integer, primary_key=True, index=True)

    stall_id = Column(
        Integer,
        ForeignKey("stalls.stall_id"),
        nullable=False
    )

    book_id = Column(
        Integer,
        ForeignKey("books.book_id"),
        nullable=False
    )

    display_location = Column(String(100))
    display_date = Column(DateTime, default=datetime.utcnow)

    stall = relationship(
        "Stall",
        back_populates="books"
    )

    book = relationship(
        "Book",
        back_populates="stall_assignments"
    )

    __table_args__ = (
        UniqueConstraint(
            "stall_id",
            "book_id",
            name="unique_book_in_stall"
        ),
    )


# ==========================================================
# 10. STALL BOOKINGS TABLE
# Tracks publisher stall reservations
# ==========================================================

class StallBooking(Base):
    __tablename__ = "stall_bookings"

    booking_id = Column(Integer, primary_key=True, index=True)

    publisher_id = Column(
        Integer,
        ForeignKey("publishers.publisher_id"),
        nullable=False
    )

    stall_id = Column(
        Integer,
        ForeignKey("stalls.stall_id"),
        nullable=False
    )

    booking_date = Column(DateTime, default=datetime.utcnow)
    payment_status = Column(String(50), default="pending")
    booking_status = Column(String(50), default="pending")
    amount_paid = Column(Float, default=0.0)

    publisher = relationship(
        "Publisher",
        back_populates="stall_bookings"
    )

    stall = relationship(
        "Stall",
        back_populates="bookings"
    )

    __table_args__ = (
        UniqueConstraint(
            "stall_id",
            name="unique_stall_booking"
        ),
        CheckConstraint(
            "amount_paid >= 0",
            name="check_booking_amount"
        ),
    )


# ==========================================================
# 11. VISITORS TABLE
# Stores visitor information
# ==========================================================

class Visitor(Base):
    __tablename__ = "visitors"

    visitor_id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), index=True)
    phone = Column(String(20))
    visitor_category = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

    registrations = relationship(
        "Registration",
        back_populates="visitor"
    )

    reviews = relationship(
        "BookReview",
        back_populates="visitor"
    )

    sales = relationship(
        "BookSale",
        back_populates="visitor"
    )


# ==========================================================
# 12. REGISTRATIONS TABLE
# Connects visitors with book fairs
# ==========================================================

class Registration(Base):
    __tablename__ = "registrations"

    registration_id = Column(Integer, primary_key=True, index=True)

    visitor_id = Column(
        Integer,
        ForeignKey("visitors.visitor_id"),
        nullable=False
    )

    fair_id = Column(
        Integer,
        ForeignKey("book_fairs.fair_id"),
        nullable=False
    )

    registration_date = Column(DateTime, default=datetime.utcnow)
    registration_status = Column(
        String(50),
        default="confirmed"
    )

    visitor = relationship(
        "Visitor",
        back_populates="registrations"
    )

    book_fair = relationship(
        "BookFair",
        back_populates="registrations"
    )

    __table_args__ = (
        UniqueConstraint(
            "visitor_id",
            "fair_id",
            name="unique_visitor_fair_registration"
        ),
    )


# ==========================================================
# 13. BOOK INVENTORY TABLE
# Tracks stock at individual stalls
# ==========================================================

class BookInventory(Base):
    __tablename__ = "book_inventory"

    inventory_id = Column(Integer, primary_key=True, index=True)

    book_id = Column(
        Integer,
        ForeignKey("books.book_id"),
        nullable=False
    )

    stall_id = Column(
        Integer,
        ForeignKey("stalls.stall_id"),
        nullable=False
    )

    quantity_available = Column(Integer, default=0)
    quantity_sold = Column(Integer, default=0)
    last_updated = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    book = relationship(
        "Book",
        back_populates="inventory_records"
    )

    stall = relationship(
        "Stall",
        back_populates="inventory_records"
    )

    __table_args__ = (
        UniqueConstraint(
            "book_id",
            "stall_id",
            name="unique_book_stall_inventory"
        ),
        CheckConstraint(
            "quantity_available >= 0",
            name="check_available_stock"
        ),
        CheckConstraint(
            "quantity_sold >= 0",
            name="check_sold_stock"
        ),
    )


# ==========================================================
# 14. BOOK SALES TABLE
# Stores individual book sales
# ==========================================================

class BookSale(Base):
    __tablename__ = "book_sales"

    sale_id = Column(Integer, primary_key=True, index=True)

    book_id = Column(
        Integer,
        ForeignKey("books.book_id"),
        nullable=False
    )

    stall_id = Column(
        Integer,
        ForeignKey("stalls.stall_id"),
        nullable=False
    )

    visitor_id = Column(
        Integer,
        ForeignKey("visitors.visitor_id")
    )

    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=False)
    payment_method = Column(String(50))
    payment_status = Column(String(50), default="completed")
    sale_date = Column(DateTime, default=datetime.utcnow)

    book = relationship(
        "Book",
        back_populates="sales"
    )

    stall = relationship(
        "Stall",
        back_populates="sales"
    )

    visitor = relationship(
        "Visitor",
        back_populates="sales"
    )

    __table_args__ = (
        CheckConstraint("quantity > 0", name="check_sale_quantity"),
        CheckConstraint("unit_price >= 0", name="check_sale_price"),
        CheckConstraint("total_amount >= 0", name="check_sale_total"),
    )


# ==========================================================
# 15. BOOK REVIEWS TABLE
# Stores visitor ratings and feedback
# ==========================================================

class BookReview(Base):
    __tablename__ = "book_reviews"

    review_id = Column(Integer, primary_key=True, index=True)

    book_id = Column(
        Integer,
        ForeignKey("books.book_id"),
        nullable=False
    )

    visitor_id = Column(
        Integer,
        ForeignKey("visitors.visitor_id"),
        nullable=False
    )

    rating = Column(Integer, nullable=False)
    review_text = Column(Text)
    review_date = Column(DateTime, default=datetime.utcnow)

    book = relationship(
        "Book",
        back_populates="reviews"
    )

    visitor = relationship(
        "Visitor",
        back_populates="reviews"
    )

    __table_args__ = (
        UniqueConstraint(
            "book_id",
            "visitor_id",
            name="unique_visitor_book_review"
        ),
        CheckConstraint(
            "rating >= 1 AND rating <= 5",
            name="check_review_rating"
        ),
    )


# ==========================================================
# 16. LITERARY ACTIVITIES TABLE
# Stores book fair programmes and activities
# ==========================================================

class LiteraryActivity(Base):
    __tablename__ = "literary_activities"

    activity_id = Column(Integer, primary_key=True, index=True)
    activity_name = Column(String(200), nullable=False)
    activity_type = Column(String(100))
    speaker_name = Column(String(150))
    activity_date = Column(Date, nullable=False)
    start_time = Column(Time)
    end_time = Column(Time)
    location = Column(String(150))
    description = Column(Text)

    fair_id = Column(
        Integer,
        ForeignKey("book_fairs.fair_id"),
        nullable=False
    )

    book_fair = relationship(
        "BookFair",
        back_populates="activities"
    )


# ==========================================================
# 17. RESOURCES TABLE
# Stores equipment and resources used in the fair
# ==========================================================

class Resource(Base):
    __tablename__ = "resources"

    resource_id = Column(Integer, primary_key=True, index=True)
    resource_name = Column(String(150), nullable=False)
    resource_category = Column(String(100))
    quantity_total = Column(Integer, default=0)
    quantity_available = Column(Integer, default=0)
    description = Column(Text)

    fair_id = Column(
        Integer,
        ForeignKey("book_fairs.fair_id"),
        nullable=False
    )

    stall_id = Column(
        Integer,
        ForeignKey("stalls.stall_id")
    )

    book_fair = relationship(
        "BookFair",
        back_populates="resources"
    )

    stall = relationship(
        "Stall",
        back_populates="resources"
    )

    __table_args__ = (
        CheckConstraint(
            "quantity_total >= 0",
            name="check_resource_total"
        ),
        CheckConstraint(
            "quantity_available >= 0",
            name="check_resource_available"
        ),
        CheckConstraint(
            "quantity_available <= quantity_total",
            name="check_resource_quantity"
        ),
    )
