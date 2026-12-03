
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

# Main project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Existing Smart Book Fair database
DB_PATH = BASE_DIR / "eventsphere_bookfair.db"

# Database URL
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

# Create SQLAlchemy engine
engine = create_engine(
    DATABASE_URL,
    connect_args={
        "check_same_thread": False,
        "timeout": 15
    },
    pool_pre_ping=True,
    echo=False
)


# Enable SQLite foreign key constraints
@event.listens_for(engine, "connect")
def enable_fk(dbapi_connection, connection_record):
    dbapi_connection.execute("PRAGMA foreign_keys=ON")


# Create database session
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


# Base class for all database models
Base = declarative_base()


# Database session generator
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Test database connection
if __name__ == "__main__":
    try:
        if not DB_PATH.is_file():
            raise FileNotFoundError(
                f"Existing database not found: {DB_PATH}"
            )

        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")

        print("Database connection successful!")
        print("Database location:", DB_PATH)

    except Exception as error:
        print("Database connection failed:", error)
