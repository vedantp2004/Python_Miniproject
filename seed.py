import os
from sqlalchemy import inspect, text
from werkzeug.security import generate_password_hash
from models import db, User, Category, Product, Review

IMAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "images")

SAMPLES = {
    "Electronics": [
        (
            "MacBook Pro 14",
            164999,
            "macbook_pro_14.jpg",
            "Sleek 14-inch Space Grey aluminum laptop with a vivid Liquid Retina display, long all-day battery life, and smooth pro-grade performance for work and creativity.",
        ),
        (
            "AirPods Max",
            45999,
            "airpods_max.jpg",
            "Over-ear wireless headphones crafted with anodized aluminum ear cups, a breathable knit-mesh canopy, plush memory-foam cushions, and active noise cancellation.",
        ),
        (
            "HomePod Mini",
            9999,
            "homepod_mini.webp",
            "Compact smart speaker in Space Grey delivering rich 360-degree audio, crisp vocals, and seamless voice control for any room in your home.",
        ),
    ],
    "Home": [
        (
            "Dinner Plate",
            299,
            "dinner_plate.jpg",
            "Minimalist matte warm-white speckled stoneware dinner plate with a subtle raised rim. Durable, microwave-safe, and dishwasher-friendly for everyday dining.",
        ),
        (
            "Designer Bed",
            54999,
            "designer_bed.webp",
            "Modern upholstered platform bed wrapped in soft oatmeal linen with solid walnut legs. Built for quiet comfort, sturdy support, and timeless bedroom style.",
        ),
        (
            "Table Lamp",
            2499,
            "table_lamp.webp",
            "Warm ambient bedside and desk table lamp with a refined modern silhouette and soft diffused glow that suits contemporary living spaces.",
        ),
    ],
    "Lifestyle": [
        (
            "Golf Ball",
            249,
            "golf_ball.webp",
            "Tour-grade dimpled golf ball engineered for consistent flight trajectory, crisp greenside spin, and long-distance durability round after round.",
        ),
        (
            "Lash Mascara",
            799,
            "lash_mascara.jpg",
            "Smudge-resistant lengthening and volumizing mascara with a precision sculpted wand that coats and lifts every lash smoothly without clumping.",
        ),
        (
            "Leather Watch",
            4999,
            "leather_watch.webp",
            "Classic analog wristwatch paired with a stitched genuine brown leather strap, brushed metal bezel, and clean readable dial for everyday wear.",
        ),
    ],
    "Grocery": [
        (
            "Fresh Strawberry",
            199,
            "fresh_strawberry.jpg",
            "Farm-fresh, naturally sweet ripe red strawberries carefully handpicked for peak aroma, vibrant color, and juicy flavor. Perfect for bowls, baking, and snacking.",
        ),
        (
            "Organic Honey",
            449,
            "organic_honey.jpg",
            "Pure raw unfiltered wildflower honey bottled in glass to preserve its rich floral notes, golden color, and natural antioxidants.",
        ),
        (
            "Fresh Apples",
            179,
            "fresh_apple.webp",
            "Crisp, juicy farm-picked red apples bursting with natural sweetness and crunch. Ideal for healthy snacking, salads, and juices.",
        ),
    ],
}


def make_image(filename, text, color):
    with open(os.path.join(IMAGES, filename), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300">'
                f'<rect width="400" height="300" fill="{color}"/><text x="200" y="158" fill="white" '
                f'font-family="Arial" font-size="24" text-anchor="middle">{text}</text></svg>')


def ensure_columns():
    """Safely add newly introduced columns on existing SQLite databases."""
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()
    if "products" in tables:
        cols = {c["name"] for c in inspector.get_columns("products")}
        if "stock" not in cols:
            db.session.execute(text("ALTER TABLE products ADD COLUMN stock INTEGER NOT NULL DEFAULT 15"))
    if "orders" in tables:
        cols = {c["name"] for c in inspector.get_columns("orders")}
        if "status" not in cols:
            db.session.execute(text("ALTER TABLE orders ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'Pending'"))
    db.session.commit()


SAMPLE_STOCK = {
    "MacBook Pro 14": 6,
    "AirPods Max": 4,
    "HomePod Mini": 14,
    "Dinner Plate": 28,
    "Designer Bed": 3,
    "Table Lamp": 9,
    "Golf Ball": 40,
    "Lash Mascara": 18,
    "Leather Watch": 5,
    "Fresh Strawberry": 25,
    "Organic Honey": 16,
    "Fresh Apples": 32,
}

SAMPLE_REVIEWS = [
    ("MacBook Pro 14", 5, "Incredible display and battery life. Easily handles heavy dev work and stays silent."),
    ("AirPods Max", 5, "Noise cancellation and build quality are top notch. Very comfortable for long sessions."),
    ("Dinner Plate", 4, "Clean matte finish and sturdy stoneware feel. Looks great on the dining table."),
    ("Leather Watch", 5, "Classic timeless look and the leather strap feels genuinely soft right out of the box."),
    ("Organic Honey", 5, "Rich natural aroma and taste — way better than regular supermarket jars."),
]


def seed():
    db.create_all()
    ensure_columns()
    if not User.query.first():
        for name, email, password, admin in [("Admin", "admin@shop.com", "admin123", True),
                                             ("Test User", "user@shop.com", "user123", False)]:
            db.session.add(User(name=name, email=email, is_admin=admin,
                                password_hash=generate_password_hash(password)))
        os.makedirs(IMAGES, exist_ok=True)
        if not os.path.exists(os.path.join(IMAGES, "default.svg")):
            make_image("default.svg", "No image", "#9aa5b1")
        for category_name, products in SAMPLES.items():
            category = Category(name=category_name)
            for name, price, image, description in products:
                category.products.append(
                    Product(name=name, price=price, image=image, description=description,
                            stock=SAMPLE_STOCK.get(name, 15))
                )
            db.session.add(category)
        db.session.commit()

    # Seed sample reviews once if none exist yet
    if not Review.query.first():
        reviewer = User.query.filter_by(is_admin=False).first() or User.query.first()
        if reviewer:
            for prod_name, rating, comment in SAMPLE_REVIEWS:
                prod = Product.query.filter_by(name=prod_name).first()
                if prod:
                    db.session.add(Review(user_id=reviewer.id, product_id=prod.id,
                                          rating=rating, comment=comment))
            db.session.commit()


if __name__ == "__main__":
    from app import app
    with app.app_context():
        seed()
    print("Database is ready.")
