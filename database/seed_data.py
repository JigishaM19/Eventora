
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session

from database.connection import SessionLocal
from database.models import (
    User, Venue, Event, Exhibitor, Visitor,
    Registration, Stall, StallBooking, Resource,
    Catalogue, Schedule
)


def seed_database():
    db: Session = SessionLocal()

    try:
        # Prevent duplicate sample data
        if db.query(User).first():
            print("Sample data already exists!")
            print("No duplicate records inserted.")
            return

        # ==========================================
        # 1. USERS
        # ==========================================

        users = [
            User(
                full_name="Admin User",
                email="admin@eventsphere.com",
                password="demo_password_not_for_login",
                role="admin"
            ),
            User(
                full_name="Book Fair Organizer",
                email="bookfair@eventsphere.com",
                password="demo_password_not_for_login",
                role="organizer"
            ),
            User(
                full_name="Science Exhibition Organizer",
                email="science@eventsphere.com",
                password="demo_password_not_for_login",
                role="organizer"
            ),
            User(
                full_name="Event Coordinator",
                email="coordinator@eventsphere.com",
                password="demo_password_not_for_login",
                role="organizer"
            )
        ]

        db.add_all(users)
        db.flush()

        # ==========================================
        # 2. VENUES
        # ==========================================

        venues = [
            Venue(
                venue_name="Hitex Exhibition Centre",
                address="Izzatnagar, Hyderabad",
                city="Hyderabad",
                capacity=10000,
                number_of_halls=5
            ),
            Venue(
                venue_name="NTR Stadium",
                address="Domalguda, Hyderabad",
                city="Hyderabad",
                capacity=5000,
                number_of_halls=3
            )
        ]

        db.add_all(venues)
        db.flush()

        # ==========================================
        # 3. EVENTS
        # ==========================================

        book_fair = Event(
            event_name="Hyderabad National Book Fair 2027",
            event_type="Book Fair",
            description="A large book fair featuring publishers, "
                        "authors, book launches and reading activities.",
            start_date=date(2027, 1, 10),
            end_date=date(2027, 1, 15),
            expected_visitors=5000,
            status="upcoming",
            venue_id=venues[1].venue_id,
            organizer_id=users[1].user_id
        )

        science_exhibition = Event(
            event_name="National Science Exhibition 2027",
            event_type="Science Exhibition",
            description="An exhibition showcasing science projects, "
                        "technology innovations and demonstrations.",
            start_date=date(2027, 2, 5),
            end_date=date(2027, 2, 8),
            expected_visitors=3000,
            status="upcoming",
            venue_id=venues[0].venue_id,
            organizer_id=users[2].user_id
        )

        db.add_all([book_fair, science_exhibition])
        db.flush()

        # ==========================================
        # 4. EXHIBITORS
        # ==========================================

        exhibitors = []

        publishers = [
            "Sunrise Publications",
            "Knowledge Books",
            "Saraswati Publishers",
            "Telugu Literature House",
            "Bright Future Publications"
        ]

        companies = [
            "Tech Innovators",
            "Future Robotics",
            "Green Energy Solutions",
            "Smart Science Labs",
            "Digital Learning Systems"
        ]

        for i, name in enumerate(publishers, start=1):
            exhibitors.append(
                Exhibitor(
                    organization_name=name,
                    exhibitor_type="Publisher",
                    contact_person=f"Publisher Contact {i}",
                    email=f"publisher{i}@example.com",
                    phone=f"98765000{i:02d}",
                    address="Hyderabad, Telangana",
                    registration_status="approved",
                    event_id=book_fair.event_id
                )
            )

        for i, name in enumerate(companies, start=1):
            exhibitors.append(
                Exhibitor(
                    organization_name=name,
                    exhibitor_type="Company",
                    contact_person=f"Company Contact {i}",
                    email=f"company{i}@example.com",
                    phone=f"98766000{i:02d}",
                    address="Hyderabad, Telangana",
                    registration_status="approved",
                    event_id=science_exhibition.event_id
                )
            )

        db.add_all(exhibitors)
        db.flush()

        # ==========================================
        # 5. VISITORS
        # ==========================================

        visitors = []

        for i in range(1, 21):
            visitors.append(
                Visitor(
                    full_name=f"Visitor {i}",
                    email=f"visitor{i}@example.com",
                    phone=f"90000000{i:02d}",
                    visitor_category=(
                        "Student" if i % 2 == 0 else "General"
                    )
                )
            )

        db.add_all(visitors)
        db.flush()

        # ==========================================
        # 6. REGISTRATIONS
        # ==========================================

        registrations = []

        for i, visitor in enumerate(visitors):
            event = book_fair if i < 10 else science_exhibition

            registrations.append(
                Registration(
                    visitor_id=visitor.visitor_id,
                    event_id=event.event_id,
                    registration_status="confirmed"
                )
            )

        db.add_all(registrations)

        # ==========================================
        # 7. STALLS AND BOOTHS
        # ==========================================

        stalls = []

        for i in range(1, 16):
            stalls.append(
                Stall(
                    stall_number=f"BF-{i:02d}",
                    stall_type="Book Stall",
                    stall_size="3x3 metres",
                    location_zone="Book Hall A",
                    rental_price=5000,
                    status="booked" if i <= 5 else "available",
                    event_id=book_fair.event_id
                )
            )

        for i in range(1, 16):
            stalls.append(
                Stall(
                    stall_number=f"EX-{i:02d}",
                    stall_type="Exhibition Booth",
                    stall_size="3x3 metres",
                    location_zone="Science Hall A",
                    rental_price=7000,
                    status="booked" if i <= 5 else "available",
                    event_id=science_exhibition.event_id
                )
            )

        db.add_all(stalls)
        db.flush()

        # ==========================================
        # 8. STALL BOOKINGS
        # ==========================================

        stall_bookings = []

        for i in range(5):
            stall_bookings.append(
                StallBooking(
                    exhibitor_id=exhibitors[i].exhibitor_id,
                    stall_id=stalls[i].stall_id,
                    payment_status="paid",
                    booking_status="confirmed"
                )
            )

        for i in range(5):
            stall_bookings.append(
                StallBooking(
                    exhibitor_id=exhibitors[i + 5].exhibitor_id,
                    stall_id=stalls[i + 15].stall_id,
                    payment_status="pending",
                    booking_status="confirmed"
                )
            )

        db.add_all(stall_bookings)

        # ==========================================
        # 9. RESOURCES
        # ==========================================

        resource_items = [
            ("Tables", "Furniture", 30, 40, book_fair),
            ("Chairs", "Furniture", 100, 120, book_fair),
            ("Bookshelves", "Display", 20, 25, book_fair),
            ("Display Racks", "Display", 15, 20, book_fair),
            ("Lighting Units", "Electrical", 20, 25, book_fair),
            ("Projectors", "Electronics", 5, 8, book_fair),
            ("Reading Tables", "Furniture", 10, 15, book_fair),
            ("Storage Boxes", "Storage", 20, 25, book_fair),

            ("Tables", "Furniture", 30, 40, science_exhibition),
            ("Chairs", "Furniture", 100, 120, science_exhibition),
            ("Projectors", "Electronics", 10, 15, science_exhibition),
            ("Display Screens", "Electronics", 8, 12, science_exhibition),
            ("Display Stands", "Display", 20, 25, science_exhibition),
            ("Microphones", "Audio", 5, 8, science_exhibition),
            ("Extension Boards", "Electrical", 15, 20, science_exhibition)
        ]

        resources = []

        for name, category, available, total, event in resource_items:
            resources.append(
                Resource(
                    resource_name=name,
                    resource_category=category,
                    quantity_available=available,
                    quantity_total=total,
                    description=f"{name} available for {event.event_name}",
                    event_id=event.event_id
                )
            )

        db.add_all(resources)

        # ==========================================
        # 10. BOOK AND PRODUCT CATALOGUE
        # ==========================================

        catalogue_items = []

        book_titles = [
            "Introduction to Python",
            "Data Structures and Algorithms",
            "Artificial Intelligence",
            "Database Management Systems",
            "Computer Networks",
            "Learning Java",
            "Operating Systems",
            "Machine Learning Basics",
            "Telugu Literature",
            "Science for Everyone"
        ]

        for i, title in enumerate(book_titles, start=1):
            catalogue_items.append(
                Catalogue(
                    item_name=title,
                    item_type="Book",
                    author_or_brand=f"Author {i}",
                    publisher=publishers[(i - 1) % len(publishers)],
                    category="Education",
                    price=300 + (i * 20),
                    description=f"Educational book: {title}",
                    event_id=book_fair.event_id
                )
            )

        products = [
            "Smart Robot",
            "Solar Energy Model",
            "Automatic Irrigation System",
            "Smart Dustbin",
            "Water Purification Model",
            "Electric Vehicle Model",
            "Weather Monitoring System",
            "IoT Home Automation",
            "AI Vision System",
            "Renewable Energy Model"
        ]

        for i, product in enumerate(products, start=1):
            catalogue_items.append(
                Catalogue(
                    item_name=product,
                    item_type="Product",
                    author_or_brand=f"Exhibitor {i}",
                    publisher=companies[(i - 1) % len(companies)],
                    category="Science and Technology",
                    price=1000 + (i * 100),
                    description=f"Exhibition product: {product}",
                    event_id=science_exhibition.event_id
                )
            )

        db.add_all(catalogue_items)

        # ==========================================
        # 11. SCHEDULES
        # ==========================================

        schedules = []

        book_activities = [
            ("Opening Ceremony", "Inauguration", "Main Hall", 10, 1),
            ("Children's Storytelling", "Storytelling", "Hall A", 11, 1),
            ("Book Launch", "Book Launch", "Hall B", 14, 2),
            ("Author Interaction", "Author Talk", "Main Hall", 15, 3),
            ("Literary Discussion", "Discussion", "Hall A", 16, 4)
        ]

        for name, activity_type, location, hour, day in book_activities:
            schedules.append(
                Schedule(
                    activity_name=name,
                    activity_type=activity_type,
                    speaker_name="Book Fair Guest",
                    activity_date=date(2027, 1, day + 9),
                    start_time=f"{hour}:00",
                    end_time=f"{hour + 1}:00",
                    location=location,
                    description=f"{name} at the National Book Fair",
                    event_id=book_fair.event_id
                )
            )

        science_activities = [
            ("Exhibition Inauguration", "Inauguration", "Main Hall", 10, 1),
            ("Robotics Demonstration", "Demonstration", "Hall A", 11, 1),
            ("Science Project Showcase", "Project Display", "Hall B", 12, 2),
            ("Technology Workshop", "Workshop", "Hall A", 14, 2),
            ("Innovation Presentation", "Presentation", "Main Hall", 15, 3)
        ]

        for name, activity_type, location, hour, day in science_activities:
            schedules.append(
                Schedule(
                    activity_name=name,
                    activity_type=activity_type,
                    speaker_name="Science Exhibition Guest",
                    activity_date=date(2027, 2, day + 4),
                    start_time=f"{hour}:00",
                    end_time=f"{hour + 1}:00",
                    location=location,
                    description=f"{name} at the Science Exhibition",
                    event_id=science_exhibition.event_id
                )
            )

        db.add_all(schedules)

        # ==========================================
        # SAVE ALL DATA
        # ==========================================

        db.commit()

        print("\n===================================")
        print("EventSphere Sample Data Inserted!")
        print("===================================")
        print("Users: 4")
        print("Venues: 2")
        print("Events: 2")
        print("Exhibitors: 10")
        print("Visitors: 20")
        print("Registrations: 20")
        print("Stalls: 30")
        print("Stall Bookings: 10")
        print("Resources: 15")
        print("Catalogue Items: 20")
        print("Schedules: 10")
        print("\nAll sample records saved successfully!")

    except Exception as error:
        db.rollback()
        print("Error inserting sample data:", error)

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
