from pathlib import Path
from datetime import datetime, date, time

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.connection import Base
from database import models


# ============================================================
# EVENTSPHERE - BOOK FAIR SAMPLE DATA
# This script writes ONLY to eventsphere_bookfair.db.
# It does not modify the original eventsphere.db database.
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = f"sqlite:///{BASE_DIR / 'eventsphere_bookfair.db'}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# ------------------------------------------------------------
# MASTER SAMPLE DATA
# ------------------------------------------------------------

CATEGORIES = [
    ("Comics & Graphic Novels", "Comics, manga and graphic storytelling"),
    ("Fiction", "Novels and fictional stories"),
    ("Non-Fiction", "Real-world knowledge and informational books"),
    ("Academic & Educational", "Academic and educational publications"),
    ("Children's Books", "Books for young readers"),
    ("Poetry & Literature", "Poetry, drama and literary works"),
    ("Technology & Computing", "Programming, computers and technology"),
    ("Religious & Spiritual", "Spiritual and religious literature"),
    ("History & Biography", "Historical books and biographies"),
    ("Business & Finance", "Business, management and finance"),
    ("Health & Wellness", "Health, fitness and wellness"),
    ("Competitive Exam Preparation", "Books for competitive examinations"),
    ("Art & Photography", "Art, drawing and photography"),
    ("Cookbooks", "Cooking and food-related books"),
    ("Regional Language Books", "Books in Indian regional languages")
]

AUTHOR_NAMES = [
    "Ananya Rao", "Arjun Mehta", "Meera Sharma", "Kiran Varma",
    "Sanjay Reddy", "Priya Nair", "Rahul Desai", "Divya Krishnan",
    "Vikram Joshi", "Sneha Iyer", "Rohit Kulkarni", "Kavya Menon",
    "Aditya Rao", "Neha Kapoor", "Manoj Kumar"
]

PUBLISHER_NAMES = [
    "Bright Pages Publications",
    "Knowledge Tree Publishers",
    "Silver Leaf Books",
    "Horizon Academic Press",
    "Readers World Publications",
    "Blue Ink Publishing",
    "Sunrise Books",
    "Classic Literature House"
]

BOOK_DATA = [
    ("Adventures of Robo Kid", "Comics & Graphic Novels"),
    ("The Mystery Squad", "Comics & Graphic Novels"),
    ("Galaxy Warriors", "Comics & Graphic Novels"),

    ("The Hidden Kingdom", "Fiction"),
    ("Whispers of Tomorrow", "Fiction"),
    ("The Last Summer Journey", "Fiction"),

    ("Understanding Our World", "Non-Fiction"),
    ("The Power of Everyday Habits", "Non-Fiction"),
    ("A Guide to Modern Living", "Non-Fiction"),

    ("Fundamentals of Mathematics", "Academic & Educational"),
    ("Introduction to Physics", "Academic & Educational"),
    ("Advanced Chemistry Concepts", "Academic & Educational"),

    ("Little Explorers", "Children's Books"),
    ("The Magical Forest", "Children's Books"),
    ("Stories Before Bedtime", "Children's Books"),

    ("Echoes of the Heart", "Poetry & Literature"),
    ("Verses of Life", "Poetry & Literature"),
    ("The Poetry Collection", "Poetry & Literature"),

    ("Python Programming Essentials", "Technology & Computing"),
    ("Learning Artificial Intelligence", "Technology & Computing"),
    ("Web Development Made Simple", "Technology & Computing"),

    ("The Path of Wisdom", "Religious & Spiritual"),
    ("Peace Within", "Religious & Spiritual"),
    ("Lessons for Life", "Religious & Spiritual"),

    ("Stories from the Past", "History & Biography"),
    ("The Journey of Great Leaders", "History & Biography"),
    ("History of Ancient India", "History & Biography"),

    ("The Smart Entrepreneur", "Business & Finance"),
    ("Personal Finance Basics", "Business & Finance"),
    ("Building Successful Businesses", "Business & Finance"),

    ("Healthy Living Handbook", "Health & Wellness"),
    ("Mind and Body Wellness", "Health & Wellness"),
    ("Everyday Fitness Guide", "Health & Wellness"),

    ("Competitive Aptitude Practice", "Competitive Exam Preparation"),
    ("General Knowledge Handbook", "Competitive Exam Preparation"),
    ("Reasoning Skills Workbook", "Competitive Exam Preparation"),

    ("Introduction to Drawing", "Art & Photography"),
    ("Creative Photography", "Art & Photography"),
    ("The Art of Colours", "Art & Photography"),

    ("Traditional Indian Recipes", "Cookbooks"),
    ("Healthy Cooking at Home", "Cookbooks"),
    ("The Family Kitchen", "Cookbooks"),

    ("Telugu Kathala Prapancham", "Regional Language Books"),
    ("Kannada Sahitya Sangraha", "Regional Language Books"),
    ("Tamil Short Stories", "Regional Language Books")
]

VISITOR_NAMES = [
    "Aarav Reddy", "Ananya Sharma", "Rahul Kumar", "Sneha Rao",
    "Karthik Varma", "Priya Nair", "Arjun Mehta", "Divya Reddy",
    "Manoj Sharma", "Kavya Iyer", "Rohit Das", "Meera Rao",
    "Aditya Kumar", "Neha Menon", "Vikram Singh", "Pooja Reddy",
    "Sanjay Rao", "Ishita Patel", "Varun Joshi", "Nisha Kapoor"
]


def seed_all():
    print("\n======================================")
    print("EVENTSPHERE BOOK FAIR DATABASE SEEDING")
    print("======================================")

    # Make sure all 17 tables exist before inserting records.
    Base.metadata.create_all(bind=engine)

    try:
        with SessionLocal.begin() as session:

            # This script is intentionally a one-time seed operation.
            # If book fairs already exist, do not insert duplicate data.
            if session.query(models.BookFair).first() is not None:
                print("\nSample data already exists in eventsphere_bookfair.db.")
                print("Seeding skipped to prevent duplicate records.")
                return

            # ------------------------------------------------
            # 1. USERS
            # Actual model fields: user_id, full_name, email,
            # password_hash, role, phone, is_active, created_at
            # ------------------------------------------------
            users = [
                models.User(
                    full_name="Admin User",
                    email="admin@eventsphere.com",
                    password_hash="demo_admin_hash",
                    role="admin",
                    phone="9876500001",
                    is_active=True
                ),
                models.User(
                    full_name="Organizer One",
                    email="organizer1@eventsphere.com",
                    password_hash="demo_organizer_hash",
                    role="organizer",
                    phone="9876500002",
                    is_active=True
                ),
                models.User(
                    full_name="Organizer Two",
                    email="organizer2@eventsphere.com",
                    password_hash="demo_organizer_hash",
                    role="organizer",
                    phone="9876500003",
                    is_active=True
                ),
                models.User(
                    full_name="Staff Member",
                    email="staff@eventsphere.com",
                    password_hash="demo_staff_hash",
                    role="staff",
                    phone="9876500004",
                    is_active=True
                )
            ]
            session.add_all(users)
            session.flush()

            # ------------------------------------------------
            # 2. VENUES
            # ------------------------------------------------
            venues = [
                models.Venue(
                    venue_name="Hyderabad Book Fair Grounds",
                    address="Nampally Exhibition Grounds",
                    city="Hyderabad",
                    state="Telangana",
                    pincode="500001",
                    capacity=10000,
                    number_of_halls=5,
                    contact_number="9000000001"
                ),
                models.Venue(
                    venue_name="Warangal Literature Centre",
                    address="Hanamkonda Main Road",
                    city="Warangal",
                    state="Telangana",
                    pincode="506001",
                    capacity=5000,
                    number_of_halls=3,
                    contact_number="9000000002"
                )
            ]
            session.add_all(venues)
            session.flush()

            # ------------------------------------------------
            # 3. BOOK FAIRS
            # Actual primary key is fair_id, not id.
            # ------------------------------------------------
            fairs = [
                models.BookFair(
                    fair_name="Hyderabad National Book Fair 2027",
                    description=(
                        "A book fair featuring publishers, authors, "
                        "readers and literary activities."
                    ),
                    start_date=date(2027, 1, 10),
                    end_date=date(2027, 1, 20),
                    expected_visitors=10000,
                    status="upcoming",
                    venue_id=venues[0].venue_id,
                    organizer_id=users[1].user_id
                ),
                models.BookFair(
                    fair_name="Telangana Regional Book Fair 2027",
                    description=(
                        "A regional book fair celebrating literature "
                        "and Indian regional-language books."
                    ),
                    start_date=date(2027, 2, 5),
                    end_date=date(2027, 2, 12),
                    expected_visitors=5000,
                    status="upcoming",
                    venue_id=venues[1].venue_id,
                    organizer_id=users[2].user_id
                )
            ]
            session.add_all(fairs)
            session.flush()

            # ------------------------------------------------
            # 4. PUBLISHERS
            # ------------------------------------------------
            publishers = []
            for i, name in enumerate(PUBLISHER_NAMES, start=1):
                publishers.append(
                    models.Publisher(
                        publisher_name=name,
                        contact_person=f"Publisher Contact {i}",
                        email=f"publisher{i}@example.com",
                        phone=f"91000000{i:02d}",
                        address=f"Publishing Street, Building {i}",
                        city="Hyderabad",
                        website=f"https://publisher{i}.example.com",
                        registration_status="approved"
                    )
                )

            session.add_all(publishers)
            session.flush()

            # ------------------------------------------------
            # 5. AUTHORS
            # ------------------------------------------------
            authors = [
                models.Author(
                    author_name=name,
                    biography=f"Sample author biography for {name}.",
                    nationality="Indian",
                    email=None,
                    website=None
                )
                for name in AUTHOR_NAMES
            ]
            session.add_all(authors)
            session.flush()

            # ------------------------------------------------
            # 6. BOOK CATEGORIES
            # Actual primary key is category_id.
            # ------------------------------------------------
            categories = [
                models.BookCategory(
                    category_name=name,
                    description=description
                )
                for name, description in CATEGORIES
            ]
            session.add_all(categories)
            session.flush()

            category_id_by_name = {
                category.category_name: category.category_id
                for category in categories
            }

            # ------------------------------------------------
            # 7. BOOKS
            # Actual primary key is book_id.
            # ------------------------------------------------
            books = []
            for i, (title, category_name) in enumerate(BOOK_DATA):
                books.append(
                    models.Book(
                        title=title,
                        isbn=f"978000000{i + 1:04d}",
                        description=f"Sample description for {title}.",
                        language=(
                            "Telugu" if category_name == "Regional Language Books"
                            and i == 42 else
                            "Kannada" if category_name == "Regional Language Books"
                            and i == 43 else
                            "Tamil" if category_name == "Regional Language Books"
                            and i == 44 else
                            "English"
                        ),
                        publication_year=2025,
                        price=150.0 + (i * 10),
                        book_format="Paperback",
                        cover_image=None,
                        category_id=category_id_by_name[category_name],
                        author_id=authors[i % len(authors)].author_id,
                        publisher_id=publishers[i % len(publishers)].publisher_id
                    )
                )

            session.add_all(books)
            session.flush()

            # ------------------------------------------------
            # 8. STALLS
            # Five stalls for each book fair.
            # ------------------------------------------------
            stalls = []
            for i in range(10):
                fair = fairs[0] if i < 5 else fairs[1]
                stall_number = f"A{i + 1:02d}" if i < 5 else f"B{i - 4:02d}"

                stalls.append(
                    models.Stall(
                        stall_number=stall_number,
                        hall_name="Hall 1" if i < 5 else "Hall 2",
                        location_zone="Central Zone",
                        stall_size="10x10",
                        capacity=100,
                        rental_price=5000.0,
                        status="booked",
                        description="Multi-category book stall",
                        fair_id=fair.fair_id
                    )
                )

            session.add_all(stalls)
            session.flush()

            # ------------------------------------------------
            # 9. STALL_BOOKS
            # Each stall receives five books.
            # The assignments deliberately mix book categories.
            # ------------------------------------------------
            stall_book_records = []

            for stall_index, stall in enumerate(stalls):
                for offset in range(5):
                    book_index = (
                        stall_index * 4 + offset * 7
                    ) % len(books)

                    book = books[book_index]

                    stall_book_records.append(
                        models.StallBook(
                            stall_id=stall.stall_id,
                            book_id=book.book_id,
                            display_location=f"Shelf {offset + 1}",
                            display_date=datetime.now()
                        )
                    )

            session.add_all(stall_book_records)
            session.flush()

            # ------------------------------------------------
            # 10. STALL BOOKINGS
            # One booking for each stall.
            # booking_date is a DateTime column in the model.
            # ------------------------------------------------
            bookings = []
            for i, stall in enumerate(stalls):
                bookings.append(
                    models.StallBooking(
                        publisher_id=publishers[i % len(publishers)].publisher_id,
                        stall_id=stall.stall_id,
                        booking_date=datetime.now(),
                        payment_status="paid",
                        booking_status="confirmed",
                        amount_paid=5000.0
                    )
                )

            session.add_all(bookings)

            # ------------------------------------------------
            # 11. VISITORS
            # ------------------------------------------------
            visitors = []
            for i, name in enumerate(VISITOR_NAMES, start=1):
                visitors.append(
                    models.Visitor(
                        full_name=name,
                        email=f"visitor{i}@example.com",
                        phone=f"92000000{i:02d}",
                        visitor_category="general"
                    )
                )

            session.add_all(visitors)
            session.flush()

            # ------------------------------------------------
            # 12. REGISTRATIONS
            # registration_date is DateTime, not Date.
            # ------------------------------------------------
            registrations = []
            for i, visitor in enumerate(visitors):
                fair = fairs[i % len(fairs)]
                registrations.append(
                    models.Registration(
                        visitor_id=visitor.visitor_id,
                        fair_id=fair.fair_id,
                        registration_date=datetime.now(),
                        registration_status="confirmed"
                    )
                )

            session.add_all(registrations)

            # ------------------------------------------------
            # 13. BOOK INVENTORY
            # One inventory row for every stall-book assignment.
            # ------------------------------------------------
            inventory_records = []
            inventory_by_stall_and_book = {}

            for assignment in stall_book_records:
                inventory = models.BookInventory(
                    book_id=assignment.book_id,
                    stall_id=assignment.stall_id,
                    quantity_available=20,
                    quantity_sold=0,
                    last_updated=datetime.now()
                )
                inventory_records.append(inventory)
                inventory_by_stall_and_book[
                    (assignment.stall_id, assignment.book_id)
                ] = inventory

            session.add_all(inventory_records)
            session.flush()

            # ------------------------------------------------
            # 14. BOOK SALES
            # Ten sample transactions.
            # Inventory is updated to match each sale.
            # ------------------------------------------------
            sales = []
            for i in range(10):
                assignment = stall_book_records[i]
                book = next(
                    item for item in books
                    if item.book_id == assignment.book_id
                )
                inventory = inventory_by_stall_and_book[
                    (assignment.stall_id, assignment.book_id)
                ]

                quantity = 2
                unit_price = float(book.price or 0)

                inventory.quantity_available -= quantity
                inventory.quantity_sold += quantity
                inventory.last_updated = datetime.now()

                sales.append(
                    models.BookSale(
                        book_id=book.book_id,
                        stall_id=assignment.stall_id,
                        visitor_id=visitors[i].visitor_id,
                        quantity=quantity,
                        unit_price=unit_price,
                        total_amount=quantity * unit_price,
                        payment_method="UPI",
                        payment_status="completed",
                        sale_date=datetime.now()
                    )
                )

            session.add_all(sales)

            # ------------------------------------------------
            # 15. BOOK REVIEWS
            # Each visitor reviews a different book.
            # ------------------------------------------------
            reviews = []
            for i in range(10):
                reviews.append(
                    models.BookReview(
                        book_id=books[i].book_id,
                        visitor_id=visitors[i].visitor_id,
                        rating=(i % 5) + 1,
                        review_text="An interesting and informative book.",
                        review_date=datetime.now()
                    )
                )

            session.add_all(reviews)

            # ------------------------------------------------
            # 16. LITERARY ACTIVITIES
            # Activities are placed within the relevant fair dates.
            # ------------------------------------------------
            activity_data = [
                ("Author Interaction", "Author Meet", "Ananya Rao",
                 date(2027, 1, 12), fairs[0]),
                ("Storytelling Session", "Storytelling", "Meera Sharma",
                 date(2027, 1, 13), fairs[0]),
                ("Poetry Competition", "Competition", "Kiran Varma",
                 date(2027, 1, 14), fairs[0]),
                ("Children's Reading Hour", "Reading", "Priya Nair",
                 date(2027, 2, 6), fairs[1]),
                ("Book Launch Event", "Book Launch", "Arjun Mehta",
                 date(2027, 2, 7), fairs[1]),
                ("Writing Workshop", "Workshop", "Sneha Iyer",
                 date(2027, 2, 8), fairs[1])
            ]

            activities = []
            for name, activity_type, speaker, activity_date, fair in activity_data:
                activities.append(
                    models.LiteraryActivity(
                        activity_name=name,
                        activity_type=activity_type,
                        speaker_name=speaker,
                        activity_date=activity_date,
                        start_time=time(10, 0),
                        end_time=time(11, 30),
                        location="Main Activity Hall",
                        description=f"{name} organized for book fair visitors.",
                        fair_id=fair.fair_id
                    )
                )

            session.add_all(activities)

            # ------------------------------------------------
            # 17. RESOURCES
            # Each resource is assigned to a stall and to the
            # same fair as that stall.
            # ------------------------------------------------
            resource_data = [
                ("Chairs", "Furniture"),
                ("Tables", "Furniture"),
                ("Display Shelves", "Furniture"),
                ("Computers", "Electronics"),
                ("Projectors", "Electronics"),
                ("Microphones", "Audio Equipment"),
                ("Speakers", "Audio Equipment"),
                ("Lighting Units", "Electrical"),
                ("Extension Boards", "Electrical"),
                ("Registration Desks", "Furniture"),
                ("Barcode Scanners", "Electronics"),
                ("Printers", "Electronics"),
                ("Water Dispensers", "Utilities"),
                ("Dustbins", "Cleaning"),
                ("First Aid Kits", "Safety")
            ]

            resources = []
            for i, (resource_name, resource_category) in enumerate(resource_data):
                assigned_stall = stalls[i % len(stalls)]

                resources.append(
                    models.Resource(
                        resource_name=resource_name,
                        resource_category=resource_category,
                        quantity_total=20,
                        quantity_available=15,
                        description=f"{resource_name} for book fair operations.",
                        fair_id=assigned_stall.fair_id,
                        stall_id=assigned_stall.stall_id
                    )
                )

            session.add_all(resources)

        # The transaction has committed successfully at this point.
        print("\n======================================")
        print("BOOK FAIR SAMPLE DATA INSERTED!")
        print("======================================")
        print("Users                  : 4")
        print("Venues                 : 2")
        print("Book Fairs             : 2")
        print("Publishers             : 8")
        print("Authors                : 15")
        print("Book Categories        : 15")
        print("Books                  : 45")
        print("Stalls                 : 10")
        print("Stall Book Assignments : 50")
        print("Stall Bookings         : 10")
        print("Visitors               : 20")
        print("Registrations          : 20")
        print("Inventory Records      : 50")
        print("Book Sales             : 10")
        print("Book Reviews           : 10")
        print("Literary Activities    : 6")
        print("Resources              : 15")
        print("\nDatabase seeding completed successfully!")

    except Exception as error:
        print("\nDATABASE SEEDING FAILED!")
        print("Error:", error)
        raise


if __name__ == "__main__":
    seed_database()
