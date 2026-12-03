
from database.connection import Base, engine, DB_PATH
from database import models


def init_db():
    try:
        print("Initializing Smart Book Fair Database...")

        # Prevent accidental creation of a new empty database
        if not DB_PATH.is_file():
            raise FileNotFoundError(
                f"Existing database not found: {DB_PATH}"
            )

        # Create only missing tables
        Base.metadata.create_all(bind=engine)

        print("\n======================================")
        print("BOOK FAIR DATABASE INITIALIZED!")
        print("======================================")

        print("\nAvailable Model Tables:")

        for table_name in Base.metadata.tables:
            print(" -", table_name)

        print("\nTotal Model Tables:", len(Base.metadata.tables))

        print("\nDatabase Location:")
        print(DB_PATH)

    except Exception as error:
        print("\nDatabase initialization failed!")
        print("Error:", error)
        raise


if __name__ == "__main__":
    init_db()
