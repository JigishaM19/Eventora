
from sqlalchemy import create_engine, inspect, text
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATABASE_URL = f"sqlite:///{BASE_DIR / 'eventsphere_bookfair.db'}"

engine = create_engine(DATABASE_URL)


def verify_database():
    inspector = inspect(engine)
    tables = inspector.get_table_names()

    print("\n======================================")
    print("EVENTSPHERE BOOK FAIR DATABASE REPORT")
    print("======================================")

    for table in tables:
        with engine.connect() as connection:
            count = connection.execute(
                text(f'SELECT COUNT(*) FROM "{table}"')
            ).scalar()

        print(f"{table:<25}: {count} records")

    print("\nTotal Tables:", len(tables))
    print("Database verification completed!")


if __name__ == "__main__":
    verify_database()
