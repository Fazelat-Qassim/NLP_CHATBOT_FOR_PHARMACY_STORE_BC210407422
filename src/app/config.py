# File: app/config.py

import os
from dotenv import load_dotenv
import mysql.connector
from passlib.context import CryptContext

# Load environment variables from the .env file
load_dotenv(dotenv_path=".env")

# Secret key and algorithm for JWT token creation and verification.
SECRET_KEY = os.getenv("SECRET_KEY", "4de0abe5ffc8c52536c35a55a40106a4f3b68d2240911d0e09bfbc5a912e8f03")
ALGORITHM = "HS256"

# Create a password hashing context using bcrypt.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_db_connection():
    """
    Establish and return a connection to the MySQL database.

    Database configuration (host, user, password, database name) is loaded
    from environment variables. Adjust these values via your .env file.
    """
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASS", "Qasim@7573213"),
        database=os.getenv("DB_NAME", "al_shifa_db")
    )
