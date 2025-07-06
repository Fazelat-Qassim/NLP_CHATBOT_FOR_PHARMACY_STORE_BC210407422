# File: app/main.py

from fastapi import FastAPI
from fastapi.security import OAuth2PasswordBearer
from dotenv import load_dotenv
load_dotenv(dotenv_path=".env")
from fastapi.middleware.cors import CORSMiddleware

# Create FastAPI instance
app = FastAPI()

# Add CORS middleware to allow cross-origin requests.
# In production, replace "*" with the list of allowed origins (e.g. ["https://yourdomain.com"])
app.add_middleware(
    CORSMiddleware,  # type: ignore
    allow_origins=["http://localhost:63342"],  # allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup OAuth2 for token extraction (used for login)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


# Import and include routers for authentication, orders, availability, and Dialogflow endpoints.
from src.app.auth import router as auth_router
from src.app.orders import router as orders_router
from src.app.availability import router as availability_router
from src.app.product_info import router as product_info_router
from src.app.faqs import router as faqs_router
from src.app.profile import router as profile_router
#from src.app import dialogflow

app.include_router(auth_router)
app.include_router(orders_router)
#app.include_router(dialogflow.router)
app.include_router(availability_router)
app.include_router(product_info_router)
app.include_router(faqs_router)
app.include_router(profile_router)


# A simple test endpoint to verify the API is running.
@app.get("/")
async def read_root():
    return {"message": "Welcome to the Al Shifa Pharmacy Chatbot API"}

# Run the application when executed directly.
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
