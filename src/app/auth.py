# File: app/auth.py

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
import mysql.connector
import jwt
import datetime
from src.app.config import get_db_connection, pwd_context, SECRET_KEY, ALGORITHM

router = APIRouter()

# Pydantic model for user registration
class RegisterModel(BaseModel):
    username: str
    email: str
    phone: str
    password: str


# Utility: Hash the given password using the configured CryptContext.
def hash_password(password: str) -> str:
    return pwd_context.hash(password)


# Utility: Verify a plain password against a hashed password.
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


# Function to create a JWT token with an expiration time.
def create_access_token(data: dict, expires_minutes: int = 90):
    to_encode = data.copy()
    # Create an expiration datetime that is timezone-aware
    expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=expires_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


@router.post("/register", tags=["Authentication"])
async def register(user: RegisterModel):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        hashed = hash_password(user.password)
        # Insert into the users table with the hashed password and a default role 'customer'
        query = "INSERT INTO users (username, email, hashed_password, role) VALUES (%s, %s, %s, %s)"
        cursor.execute(query, (user.username, user.email, hashed, 'customer'))
        conn.commit()
        user_id = cursor.lastrowid

        # Insert into the customers table using the provided details.
        query_customer = (
            "INSERT INTO customers (user_id, name, phone, email, address) "
            "VALUES (%s, %s, %s, %s, %s)"
        )
        cursor.execute(query_customer, (user_id, user.username, user.phone, user.email, "Unknown"))
        conn.commit()
        customer_id = cursor.lastrowid

        return {"message": "User registered successfully", "customer_id": customer_id}
    except mysql.connector.Error as e:
        if e.errno == 1062:
            raise HTTPException(status_code=400, detail="Username, email, or phone already exists")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


@router.post("/login", tags=["Authentication"])
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # Fetch user from database
        query = "SELECT * FROM users WHERE username = %s"
        cursor.execute(query, (form_data.username,))
        user = cursor.fetchone()

        # Verify credentials
        if not user or not verify_password(form_data.password, user["hashed_password"]):
            raise HTTPException(status_code=400, detail="Invalid username or password")

        # Get customer_id from customers table
        cursor.execute("SELECT id FROM customers WHERE user_id = %s", (user['id'],))
        customer = cursor.fetchone()
        customer_id = customer['id'] if customer else None

        # Create JWT token
        access_token = create_access_token({
            "id": user["id"],
            "sub": user["username"],
            "email": user["email"]
        })

        # Return token + customer_id
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "customer_id": customer_id  # Now included in response
        }
    finally:
        cursor.close()
        conn.close()


