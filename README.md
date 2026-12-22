# Simple E-Commerce Shopping Website Using Python Flask

## Run (Python 3.10+)
    python -m venv venv
    venv\Scripts\activate          (Windows)
    source venv/bin/activate       (macOS/Linux)
    pip install -r requirements.txt
    python app.py
Open http://127.0.0.1:5000

The database `ecommerce.db` and sample data are created on first run (or run `python seed.py`).
To reset, stop the app, delete `ecommerce.db` and run again.

## Sample logins
| Role | Email | Password |
|---|---|---|
| Admin | admin@shop.com | admin123 |
| User | user@shop.com | user123 |

## Structure
    app.py      routes and logic        config.py   settings
    models.py   7 database tables       seed.py     sample data
    templates/  HTML pages              static/     CSS and images

## Database
Users 1-1 Cart 1-many CartItems many-1 Products; Categories 1-many Products;
Users 1-many Orders 1-many OrderItems many-1 Products.

## Testing each module
1. Register: create an account; repeat the email to see the error.
2. Login/Logout: log in as the user; try a wrong password.
3. Products: search "mac", filter by Home, open a product.
4. Cart: add, change quantity (check total), remove.
5. Orders: checkout with an address, check confirmation and Orders page.
6. Admin: add, edit, delete a product; view Customer orders. A normal user opening /admin gets 403.

## Abstract
Simple Shop is a web-based shopping application built with Flask and SQLite. Customers can register,
search and filter products, manage a cart and place orders. An administrator manages products and views
orders. It demonstrates authentication, CRUD operations and relational database design.

## Problem statement
Small shops often record products and orders by hand, which is slow and error-prone. A simple website is
needed so customers can browse and order online and the owner can manage everything in one place.

## Presentation explanation
1. The browser sends a request to a Flask route.
2. The route reads or changes data through SQLAlchemy.
3. A Jinja template turns the data into a Bootstrap page.
4. The session remembers who is logged in; passwords are stored only as hashes.
Demo order: register, search, cart, checkout, then admin.

## Limitations
No online payment, stock tracking, order status, email, image upload or pagination. Development server only.
Change the secret key and sample passwords before any real use.

## Future scope
Payment gateway, stock management, order tracking, reviews, image upload, email receipts, deployment.

