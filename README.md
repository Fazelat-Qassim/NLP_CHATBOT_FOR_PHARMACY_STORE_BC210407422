# NLP Chatbot for Pharmacy Store

A full-stack academic project that combines **Google Dialogflow ES**, **FastAPI**, and **MySQL** to provide a conversational interface for common pharmacy-store queries and order-related tasks.

Customers can interact with the chatbot through a browser-based interface. Dialogflow ES identifies the user's intent, the FastAPI backend processes the request, and MySQL stores and retrieves customer, medicine, inventory, and order information.

> **Project type:** Final Year Project (FYP)  
> **Backend:** Python / FastAPI  
> **Frontend:** HTML, CSS, JavaScript  
> **Database:** MySQL  
> **Conversational platform:** Google Dialogflow ES

---

## Table of Contents

- [Overview](#overview)
- [Implemented Features](#implemented-features)
- [How the System Works](#how-the-system-works)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Database Overview](#database-overview)
- [API Endpoints](#api-endpoints)
- [Installation and Setup](#installation-and-setup)
- [Running the Application](#running-the-application)
- [Dialogflow ES Configuration](#dialogflow-es-configuration)
- [API Documentation](#api-documentation)
- [Testing Status](#testing-status)
- [Documentation and Diagrams](#documentation-and-diagrams)
- [Current Limitations and Security Notes](#current-limitations-and-security-notes)
- [Future Improvements](#future-improvements)
- [Acknowledgements](#acknowledgements)

---

## Overview

The NLP Chatbot for Pharmacy Store is a web-based conversational application developed to simplify common interactions between customers and a pharmacy store.

The project uses **Dialogflow ES** to detect intents from customer messages. For requests that require application data or an operation, Dialogflow sends a webhook request to the **FastAPI** backend. The backend communicates with the **MySQL** database and returns a response to Dialogflow, which presents the reply through Dialogflow Messenger.

The application also includes browser-based pages for the home screen, customer registration, and customer profile management. JavaScript communicates directly with the backend APIs for registration, login, and profile-related operations.

The chatbot provides general product information and order assistance. It is not a medical diagnosis or treatment system and should not be used as a substitute for advice from a qualified healthcare professional.

## Implemented Features

### Conversational pharmacy assistance

- **Medicine uses:** Retrieve the stored uses of a medicine from the products table.
- **Side-effects information:** Retrieve the stored side-effects information for a medicine.
- **Medicine availability:** Check a medicine by brand name and dosage.
- **Alternative brand suggestion:** When the requested brand is out of stock, search for an in-stock brand associated with the same product and dosage and return an available alternative when one is found.
- **Frequently asked questions:** Retrieve all stored FAQs or search for a question using a supplied topic.

### Order management

- **Place an order:** Create an order containing one or more medicine items.
- **Stock validation:** Check requested quantities against the available stock before creating the order.
- **Inventory update:** Reduce stock when an order is placed.
- **Delivery details:** Use the customer's saved delivery details or provide different delivery information for an order.
- **Delivery charge:** Apply the fixed delivery charge defined in the backend (currently Rs. 150 per order).
- **Order tracking:** Retrieve an order's status, total price, and delivery information using its order ID.
- **Update delivery details:** Change the receiver name, delivery address, and phone number for an existing order.
- **Cancel an order:** Mark an order as cancelled and restore the ordered quantities to inventory.

### Customer account and profile

- **Registration API:** Create a user account and its associated customer record.
- **Password hashing:** Hash passwords with Passlib's bcrypt context before storing them.
- **Login API:** Verify credentials and issue a JWT access token.
- **Profile viewing:** Retrieve the authenticated customer's profile information.
- **Profile updates:** Update the customer's name, email, and delivery address.
- **Password change:** Verify the current password before saving a newly hashed password.
- **Order history:** Retrieve the authenticated customer's orders and their line items.

The profile endpoints use JWT bearer-token validation. See [Current Limitations and Security Notes](#current-limitations-and-security-notes) for important details about the protection of the other API routes.

## How the System Works

The main chatbot request flow is:

```text
Customer
   |
   v
Browser Interface (HTML, CSS, JavaScript)
   |
   v
Dialogflow Messenger
   |
   v
Google Dialogflow ES
(Intent detection and parameter extraction)
   |
   v
FastAPI Webhook (/webhook)
   |
   v
Application Modules
(Authentication / Orders / Availability / Product Info / FAQs / Profile)
   |
   v
MySQL Database
   |
   v
FastAPI Webhook Response
   |
   v
Dialogflow Messenger
   |
   v
Customer
```

For account and profile operations, the frontend JavaScript also sends HTTP requests directly to FastAPI endpoints. The backend uses MySQL Connector/Python to execute database queries.

## Technology Stack

| Area | Technologies |
|---|---|
| Programming language | Python |
| Backend framework | FastAPI |
| ASGI server | Uvicorn |
| Data validation | Pydantic |
| Database | MySQL |
| Database connectivity | MySQL Connector/Python |
| Password hashing | Passlib with bcrypt |
| Authentication tokens | PyJWT (JWT, HS256) |
| Configuration | python-dotenv |
| Frontend | HTML5, CSS3, JavaScript |
| Chatbot and intent detection | Google Dialogflow ES |
| Chat interface | Dialogflow Messenger |
| API testing interface | FastAPI Swagger UI (`/docs`) |

**Node.js and npm are not required by the current frontend implementation.** The frontend consists of static HTML, CSS, and JavaScript files and does not use a JavaScript build system or package manifest.

## Project Structure

```text
NLP_CHATBOT_FOR_PHARMACY_STORE_BC210407422/
│
├── database/
│   ├── al_shifa db.sql
│   └── al_shifa db.zip
│
├── docs/
│   ├── Design Document.docx
│   ├── Final Report.docx
│   ├── Presentation.pptx
│   ├── SRS.docx
│   └── diagrams/
│
├── src/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── availability.py
│   │   ├── config.py
│   │   ├── dependencies.py
│   │   ├── dialogflow.py
│   │   ├── faqs.py
│   │   ├── main.py
│   │   ├── orders.py
│   │   ├── product_info.py
│   │   └── profile.py
│   │
│   └── static/
│       ├── index.html
│       ├── login.html
│       ├── signup.html
│       ├── profile.html
│       ├── css/
│       │   ├── home.css
│       │   └── style.css
│       ├── js/
│       │   ├── auth.js
│       │   ├── login.js
│       │   ├── profile.js
│       │   ├── script.js
│       │   └── signup.js
│       └── pic/
│
├── requirements.txt
└── README.md
```

### Backend modules

| File | Responsibility |
|---|---|
| `main.py` | Creates the FastAPI application, configures CORS, and registers the routers. |
| `auth.py` | Handles customer registration, password verification, and JWT creation. |
| `dependencies.py` | Decodes and validates JWT bearer tokens for protected routes. |
| `config.py` | Loads database settings and JWT configuration; creates the MySQL connection and password-hashing context. |
| `dialogflow.py` | Receives Dialogflow ES webhook requests and routes supported intents to backend functions. |
| `orders.py` | Handles order creation, stock reduction/restoration, order tracking, delivery updates, and cancellation. |
| `availability.py` | Checks medicine stock and searches for an alternative brand when appropriate. |
| `product_info.py` | Retrieves stored medicine uses and side-effects information. |
| `faqs.py` | Retrieves FAQs from the database. |
| `profile.py` | Handles protected profile, password, and order-history operations. |

## Database Overview

The SQL script defines the following tables:

| Table | Purpose in the database design |
|---|---|
| `users` | Login identity, username, email, password hash, and role. |
| `customers` | Customer name, contact information, and delivery address. |
| `products` | Generic product information, including uses and side effects. |
| `brands` | Brand names and dosage information linked to products. |
| `inventory` | Brand-level price, stock quantity, and availability. |
| `orders` | Order details, delivery information, total price, and status. |
| `order_items` | Medicines and quantities associated with each order. |
| `faqs` | Frequently asked questions and their answers. |
| `notifications` | Notification-related table defined in the schema. |
| `notification_logs` | Log table related to notification records. |
| `audit_logs` | Audit-record table defined in the schema. |

The current backend code uses the users, customers, products, brands, inventory, orders, order_items, and faqs data for its implemented API operations. Although notification and audit tables exist in the SQL schema, automated notification delivery and a complete audit-logging workflow are not implemented in the current backend.

## API Endpoints

The following routes are registered by the FastAPI application.

### General and chatbot endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Returns a basic API welcome message. |
| `POST` | `/webhook` | Receives Dialogflow ES webhook requests and returns `fulfillmentText`. |
| `GET` | `/availability?brand_name=...&dosage=...` | Checks the stock of a specific brand and dosage. |
| `GET` | `/product-uses/{product_name}` | Retrieves stored product uses. |
| `GET` | `/product-side-effects/{product_name}` | Retrieves stored product side effects. |
| `GET` | `/faqs` | Retrieves all FAQs. An optional `topic` query parameter filters the results. |

### Authentication endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/register` | Registers a user and creates a related customer record. |
| `POST` | `/login` | Verifies username and password and returns a JWT bearer token. |

The registration endpoint accepts a JSON body with `username`, `email`, `phone`, and `password`. The login endpoint uses form data (`username` and `password`) through FastAPI's `OAuth2PasswordRequestForm`; it does not accept the same JSON structure as registration.

### Order endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/order` | Creates an order, checks stock, stores its items, and reduces inventory. |
| `GET` | `/order/{order_id}` | Retrieves order status, total price, and delivery details. |
| `PATCH` | `/order/{order_id}/delivery` | Updates delivery details for an order. |
| `DELETE` | `/order/{order_id}` | Cancels an order and restores inventory quantities. |

### Profile endpoints

All profile endpoints below require an `Authorization: Bearer <token>` header containing a valid JWT.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/profile/view` | Retrieves the current user's profile. |
| `PATCH` | `/profile/update` | Updates the current user's name, email, and/or delivery address. |
| `PATCH` | `/profile/password` | Changes the current user's password after verifying the existing password. |
| `GET` | `/profile/view_orders` | Retrieves the current user's order history and order items. |

## Installation and Setup

### Prerequisites

- Python 3.10 or later recommended.
- MySQL Server.
- `pip` for Python package installation.
- A Google Dialogflow ES agent for chatbot functionality.
- A modern web browser.

Node.js and npm are not needed for the current static frontend.

### 1. Clone the repository

```bash
git clone https://github.com/Fazelat-Qassim/NLP_CHATBOT_FOR_PHARMACY_STORE_BC210407422.git
cd NLP_CHATBOT_FOR_PHARMACY_STORE_BC210407422
```

If you downloaded the project ZIP instead, extract it and open a terminal in the extracted project root (the folder containing `README.md`).

### 2. Create and activate a Python virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Prepare the requirements file and install dependencies

The `requirements.txt` file in the supplied project archive is saved as UTF-16. Convert it to UTF-8 before installing the pinned packages:

```bash
python -c "from pathlib import Path; p=Path('requirements.txt'); p.write_text(p.read_text(encoding='utf-16'), encoding='utf-8')"
```

Then install the dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure MySQL

Create a MySQL database. The backend configuration currently uses `al_shifa_db` as its default database name. The database credentials should be supplied through environment variables.

**Important — review the supplied SQL file before importing it:** `database/al_shifa db.sql` contains two alternative table-definition sections and uses `sql12806492` in its `USE` statements, while the backend's default database name is `al_shifa_db`. Do not execute both duplicate schema sections as one script. Select one schema definition, make its `USE` statement match the database you created, and execute that schema once. The first schema section defines `inventory.availability` from the stock quantity, which matches the backend's availability lookup logic.

After the schema has been created, confirm that the database name in your environment configuration matches the database selected in MySQL.

### 5. Create the environment configuration

Create a file named `.env` in the **project root**, alongside `README.md`. The application loads `.env` relative to the current working directory when it starts.

Add your own values:

```dotenv
DB_HOST=localhost
DB_USER=your_mysql_username
DB_PASS=your_mysql_password
DB_NAME=al_shifa_db
SECRET_KEY=replace_with_a_new_random_secret_key
```

Generate a new secret key rather than reusing a value from a previous copy of the project. Do not commit `.env` or share it publicly. The configuration module uses the `HS256` algorithm for JWTs.

## Running the Application

### 1. Start the FastAPI backend

Run this command from the project root, where the `src` directory is located:

```bash
python -m uvicorn src.app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend will be available at:

- API root: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

Keep the backend terminal running while using the frontend.

### 2. Open the frontend

The frontend files are located in `src/static/`. The FastAPI application does not currently mount this directory as a static-files route, so serve the folder separately using an IDE's built-in static server or another local HTTP server.

The current CORS configuration allows the origin `http://localhost:63342` (commonly used by the PyCharm built-in preview server). If you use a different frontend host or port, update the `allow_origins` setting in `src/app/main.py` to include that exact origin.

Open `index.html` through the static server. The frontend JavaScript currently sends API requests to `http://127.0.0.1:8000`, so the backend must be running at that address for the existing local setup to work.

### 3. Connect Dialogflow ES

In the Dialogflow ES console, configure the agent's fulfillment webhook to point to the `/webhook` route of a backend URL that Dialogflow can reach. A local `127.0.0.1` address is not reachable by Google's servers; webhook testing from Dialogflow requires a publicly reachable HTTPS endpoint or an appropriate secure development tunnel.

The Dialogflow agent must contain intents and parameters that match the names and fields expected by `src/app/dialogflow.py`. See [Dialogflow ES Configuration](#dialogflow-es-configuration).

## Dialogflow ES Configuration

The webhook in `src/app/dialogflow.py` checks the intent display name and routes these implemented intent names:

| Dialogflow intent display name | Backend operation |
|---|---|
| `ProvideDeliveryDetails` | Builds an order from the conversation parameters and creates it. |
| `TrackOrder` | Retrieves order status by order ID. |
| `CancelOrder` | Cancels an order and restores inventory. |
| `UpdateDeliveryDetails` | Updates order delivery information. |
| `ProductUses` | Retrieves product uses. |
| `ProductSideEffects` | Retrieves product side effects. |
| `CheckAvailability` | Checks medicine availability by brand and dosage. |
| `GetFAQ` | Searches the FAQ table using the supplied topic. |

The intent names and parameter names in the Dialogflow ES agent must match the webhook implementation. The chatbot frontend embeds Dialogflow Messenger, and the page markup specifies English (`en`) as the widget language.

## API Documentation

FastAPI automatically exposes interactive API documentation while the backend is running:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

Use Swagger UI to inspect request models, submit API requests, and review responses during development.

## Testing Status

The repository includes `pytest` in `requirements.txt`, but no dedicated automated test files or test suite were present in the supplied project archive. Therefore, this README does not claim that unit, integration, or system tests are implemented.

For manual development checks, use the FastAPI Swagger UI to exercise the endpoints and verify the corresponding MySQL records and inventory values.

## Documentation and Diagrams

The `docs/` directory contains the project's supporting academic documentation:

- `SRS.docx` — Software Requirements Specification.
- `Design Document.docx` — system design and technical documentation.
- `Final Report.docx` — final academic project report.
- `Presentation.pptx` — project presentation.
- `diagrams/` — project diagrams and supporting images.

## Screenshots / Project Preview
### 1. Home Page
![Pharmacy Chatbot Home Page](docs/screenshots/home.png)

### 2. Chatbot Interface
![Pharmacy Chatbot Interface](docs/screenshots/chatbot.png)
![Pharmacy Chatbot Interface](docs/screenshots/order.png)

### 3. User Registration
![User Registration Page](docs/screenshots/login.png)

### 4. User Profile
![User Profile Page](docs/screenshots/profile.png)


## Current Limitations and Security Notes

The following points reflect the supplied source code and should be addressed before public or production deployment:

1. **Order API authorization:** The profile routes validate JWT tokens, but the order routes and Dialogflow webhook do not currently apply the `get_current_user` dependency. Do not assume that every order operation is protected by customer authentication.
2. **Local API URL:** Frontend JavaScript uses the fixed base URL `http://127.0.0.1:8000`. This is suitable only for the current local setup. A deployed frontend needs a configurable API base URL and matching CORS settings.
3. **Login page:** `src/static/login.html` is currently identical to `index.html`, and it does not load `js/login.js`. The backend login endpoint exists, but the supplied frontend login page needs to be completed and connected to that script.
4. **Database script:** The SQL file contains duplicate schema definitions and database-name references that must be reconciled before a clean database setup. See [MySQL setup](#4-configure-mysql).
5. **Notifications and audit logging:** Related tables exist in the database script, but complete notification delivery and audit-log workflows are not present in the current backend.
6. **Automated tests:** No automated test files were included in the supplied archive.
7. **Secrets and configuration:** Do not use hard-coded fallback credentials or a previously shared JWT secret in a public deployment. Keep database passwords and signing keys outside source control, rotate any credentials that have been exposed, and use a new secret key.
8. **Payment processing:** The application calculates order totals and delivery charges, but it does not implement online payment processing.

## Future Improvements

Potential next steps for the project include:

- Add JWT-based authorization and ownership checks to order-related API operations.
- Complete the frontend login page and centralize the backend API base URL.
- Clean and consolidate the SQL schema script so a new database can be created consistently.
- Implement and test notification delivery for medicines that become available again.
- Add automated unit and integration tests for authentication, stock validation, and order workflows.
- Add deployment configuration, HTTPS, and production-specific CORS settings.

## Acknowledgements

I would like to thank the project supervisor, **Abdullah Qamar**, for his guidance, along with the academic peers and open-source communities whose resources supported the development of this project.
