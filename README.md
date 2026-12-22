# Simple E-Commerce Shopping Website Using Python Flask

## Project Overview
Simple Shop is a web-based E-Commerce application developed using Python Flask and SQLite. It allows customers to browse products, search and filter items, add products to their shopping cart, and place orders. An admin panel provides product and order management functionality.

## Tech Stack
- **Backend:** Python, Flask
- **Frontend:** HTML, CSS, Bootstrap, Jinja2
- **Database:** SQLite
- **ORM:** SQLAlchemy
- **Authentication:** Flask Sessions and Password Hashing

## Features
- User Registration and Login
- Product Listing and Search
- Product Category Filtering
- Shopping Cart Management
- Order Placement and Checkout
- Order History
- Admin Dashboard
- Product Add, Update and Delete
- Customer Order Management

## Project Structure
```text
ecommerce/
│
├── app.py
├── config.py
├── models.py
├── seed.py
├── requirements.txt
├── README.md
│
├── templates/
│   └── HTML templates
│
├── static/
│   └── CSS and images
│
└── ecommerce.db
```


## Sample Login Credentials

| Role | Email | Password |
|---|---|---|
| Admin | admin@shop.com | admin123 |
| User | user@shop.com | user123 |

## Database Design

The application uses SQLite with SQLAlchemy to manage the following entities:

- Users
- Products
- Categories
- Cart
- Cart Items
- Orders
- Order Items

## Application Workflow

1. Users register and log in.
2. Browse, search and filter available products.
3. Add products to the shopping cart.
4. Update quantities or remove items.
5. Place orders through checkout.
6. Admin manages products and customer orders.

## Future Enhancements
- Online Payment Gateway Integration
- Inventory and Stock Management
- Order Tracking
- Product Reviews and Ratings
- Email Notifications
- Product Image Upload
- Cloud Deployment

