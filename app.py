import math
import os
import secrets
from functools import wraps

from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from markupsafe import Markup
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from config import Config
from models import db, User, Category, Product, Cart, CartItem, Order, OrderItem, WishlistItem, Review, ORDER_STATUSES
from seed import seed

ALLOWED_IMAGE_EXTS = {"png", "jpg", "jpeg", "webp", "gif"}

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
with app.app_context():
    seed()


# ---------- Helpers ----------
def csrf_field():
    """Hidden token so other websites cannot submit our forms."""
    token = session.setdefault("csrf", secrets.token_hex(16))
    return Markup(f'<input type="hidden" name="csrf" value="{token}">')


def format_inr(value):
    """Format a number in Indian numbering style (e.g. 1,64,999 or 1,649.50)."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    is_whole = abs(num - round(num)) < 0.005
    rounded = round(num, 2)
    integer_part = int(abs(rounded))
    s = str(integer_part)
    if len(s) > 3:
        last_three = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted_int = ",".join(groups) + "," + last_three
    else:
        formatted_int = s
    sign = "-" if rounded < 0 else ""
    if is_whole:
        return f"{sign}₹{formatted_int}"
    dec = f"{abs(rounded):.2f}".split(".")[1]
    return f"{sign}₹{formatted_int}.{dec}"


def product_img(image):
    if not image:
        return url_for("static", filename="images/default.svg")
    if image.startswith(("http://", "https://")):
        return image
    return url_for("static", filename="images/" + image)


def save_uploaded_image(file_storage):
    """Save a validated uploaded image to static/images and return its filename."""
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    if "." not in filename:
        return None
    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        return False
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    stem = filename.rsplit(".", 1)[0][:40] or "product"
    unique_name = f"{stem}_{secrets.token_hex(4)}.{ext}"
    file_storage.save(os.path.join(app.config["UPLOAD_FOLDER"], unique_name))
    return unique_name


app.jinja_env.globals["csrf_field"] = csrf_field
app.jinja_env.globals["product_img"] = product_img
app.jinja_env.globals["ORDER_STATUSES"] = ORDER_STATUSES
app.jinja_env.filters["inr"] = format_inr


@app.before_request
def before_request():
    user_id = session.get("user_id")
    g.user = db.session.get(User, user_id) if user_id else None
    if request.method == "POST" and request.form.get("csrf") != session.get("csrf"):
        abort(400)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not g.user:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if not g.user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapper


def get_cart():
    if not g.user.cart:
        g.user.cart = Cart()
        db.session.commit()
    return g.user.cart


def read_quantity():
    quantity = request.form.get("quantity", 1, type=int)
    return max(1, min(quantity, 10))


@app.context_processor
def global_counts():
    user = g.get("user")
    cart = user.cart if user else None
    wishlist_ids = {w.product_id for w in user.wishlist_items} if user else set()
    return {
        "cart_count": sum(i.quantity for i in cart.items) if cart else 0,
        "wishlist_count": len(wishlist_ids),
        "wishlist_ids": wishlist_ids,
    }


# ---------- Products ----------
@app.route("/")
def home():
    products = Product.query.order_by(Product.id.desc()).limit(12).all()
    featured = Product.query.order_by(Product.price.desc()).limit(3).all()
    categories = Category.query.order_by(Category.name).all()
    return render_template("index.html", products=products, featured=featured,
                           categories=categories)


@app.route("/products")
def products():
    search = request.args.get("q", "").strip()
    category_id = request.args.get("category", type=int)
    query = Product.query
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))
    if category_id:
        query = query.filter_by(category_id=category_id)
    return render_template("products.html", products=query.order_by(Product.id.desc()).all(),
                           search=search, category_id=category_id,
                           categories=Category.query.order_by(Category.name).all())


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = db.get_or_404(Product, product_id)
    related = (Product.query
               .filter(Product.id != product.id)
               .order_by((Product.category_id == product.category_id).desc(), Product.id.desc())
               .limit(4).all())
    user_review = (Review.query.filter_by(user_id=g.user.id, product_id=product.id).first()
                   if g.user else None)
    return render_template("product.html", p=product, related=related, user_review=user_review)


# ---------- Reviews ----------
@app.route("/product/<int:product_id>/review", methods=["POST"])
@login_required
def save_review(product_id):
    product = db.get_or_404(Product, product_id)
    rating = request.form.get("rating", type=int)
    comment = request.form.get("comment", "").strip()
    if not rating or rating < 1 or rating > 5:
        flash("Please choose a rating between 1 and 5 stars.", "danger")
    elif len(comment) < 4 or len(comment) > 600:
        flash("Please write a short review (4 to 600 characters).", "danger")
    else:
        review = Review.query.filter_by(user_id=g.user.id, product_id=product.id).first()
        if review:
            review.rating = rating
            review.comment = comment
            flash("Your review was updated.", "success")
        else:
            db.session.add(Review(user_id=g.user.id, product_id=product.id,
                                  rating=rating, comment=comment))
            flash("Thanks for your review!", "success")
        db.session.commit()
    return redirect(url_for("product_detail", product_id=product.id) + "#reviews")


@app.route("/review/delete/<int:review_id>", methods=["POST"])
@login_required
def delete_review(review_id):
    review = db.get_or_404(Review, review_id)
    if review.user_id != g.user.id and not g.user.is_admin:
        abort(403)
    product_id = review.product_id
    db.session.delete(review)
    db.session.commit()
    flash("Review removed.", "success")
    return redirect(url_for("product_detail", product_id=product_id) + "#reviews")


# ---------- Wishlist ----------
@app.route("/wishlist")
@login_required
def wishlist():
    items = (WishlistItem.query
             .filter_by(user_id=g.user.id)
             .order_by(WishlistItem.created_at.desc()).all())
    return render_template("wishlist.html", items=items)


@app.route("/wishlist/toggle/<int:product_id>", methods=["POST"])
@login_required
def toggle_wishlist(product_id):
    product = db.get_or_404(Product, product_id)
    existing = WishlistItem.query.filter_by(user_id=g.user.id, product_id=product.id).first()
    if existing:
        db.session.delete(existing)
        saved = False
        msg = "Removed from wishlist"
    else:
        db.session.add(WishlistItem(user_id=g.user.id, product_id=product.id))
        saved = True
        msg = "Saved to wishlist"
    db.session.commit()
    if request.headers.get("X-Requested-With") == "fetch":
        count = WishlistItem.query.filter_by(user_id=g.user.id).count()
        return jsonify(saved=saved, count=count, message=msg)
    flash(msg + ".", "success")
    return redirect(request.referrer or url_for("wishlist"))


# ---------- Users ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or "@" not in email or len(password) < 6:
            flash("Enter a name, a valid email and a password of 6+ characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("That email is already registered.", "danger")
        else:
            db.session.add(User(name=name, email=email,
                                password_hash=generate_password_hash(password)))
            db.session.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
    return render_template("auth.html", register=True)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, request.form.get("password", "")):
            session.clear()
            session["user_id"] = user.id
            return redirect(url_for("admin" if user.is_admin else "dashboard"))
        flash("Wrong email or password.", "danger")
    return render_template("auth.html", register=False)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


# ---------- Cart ----------
@app.route("/cart")
@login_required
def cart():
    return render_template("cart.html", cart=get_cart())


@app.route("/cart/add/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id):
    product = db.get_or_404(Product, product_id)
    if product.stock <= 0:
        if request.headers.get("X-Requested-With") == "fetch":
            return jsonify(error="Out of stock"), 400
        flash(f"{product.name} is currently out of stock.", "warning")
        return redirect(url_for("product_detail", product_id=product.id))

    my_cart = get_cart()
    item = CartItem.query.filter_by(cart_id=my_cart.id, product_id=product_id).first()
    max_qty = min(10, product.stock)
    qty_to_add = read_quantity()
    if item:
        item.quantity = min(item.quantity + qty_to_add, max_qty)
    else:
        db.session.add(CartItem(cart_id=my_cart.id, product_id=product_id,
                                quantity=min(qty_to_add, max_qty)))
    db.session.commit()
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(count=sum(i.quantity for i in my_cart.items))
    flash("Added to cart.", "success")
    return redirect(url_for("cart"))


@app.route("/cart/item/<int:item_id>", methods=["POST"])
@login_required
def change_item(item_id):
    item = db.get_or_404(CartItem, item_id)
    if item.cart.user_id != g.user.id:
        abort(403)
    if request.form.get("action") == "remove":
        db.session.delete(item)
    else:
        max_qty = min(10, item.product.stock)
        if max_qty <= 0:
            db.session.delete(item)
            flash(f"{item.product.name} went out of stock and was removed.", "warning")
        else:
            item.quantity = min(read_quantity(), max_qty)
    db.session.commit()
    return redirect(url_for("cart"))


# ---------- Orders ----------
@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    my_cart = get_cart()
    if not my_cart.items:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("products"))
    if request.method == "POST":
        address = request.form.get("address", "").strip()
        if len(address) < 10 or len(address) > 300:
            flash("Enter a delivery address of 10 to 300 characters.", "danger")
        else:
            # Verify sufficient stock before placing the order
            short = [i for i in my_cart.items if i.product.stock < i.quantity]
            if short:
                names = ", ".join(f"{i.product.name} ({i.product.stock} left)" for i in short)
                flash(f"Not enough stock for: {names}. Please update your cart.", "danger")
                return redirect(url_for("cart"))

            order = Order(user_id=g.user.id, address=address, total=my_cart.total(), status="Pending")
            for i in my_cart.items:
                order.items.append(OrderItem(product_id=i.product_id, name=i.product.name,
                                             price=i.product.price, quantity=i.quantity))
                i.product.stock -= i.quantity
            db.session.add(order)
            my_cart.items.clear()
            db.session.commit()
            flash(f"Order #{order.id} placed successfully!", "success")
            return redirect(url_for("order_detail", order_id=order.id))
    return render_template("checkout.html", cart=my_cart)


@app.route("/orders")
@login_required
def orders():
    my_orders = Order.query.filter_by(user_id=g.user.id).order_by(Order.id.desc()).all()
    return render_template("orders.html", orders=my_orders, title="My Orders", is_admin_view=False)


@app.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    order = db.get_or_404(Order, order_id)
    if order.user_id != g.user.id and not g.user.is_admin:
        abort(403)
    return render_template("orders.html", orders=[order], title=f"Order #{order.id}",
                           is_admin_view=g.user.is_admin, is_single=True)


@app.route("/orders/<int:order_id>/cancel", methods=["POST"])
@login_required
def cancel_order(order_id):
    order = db.get_or_404(Order, order_id)
    if order.user_id != g.user.id and not g.user.is_admin:
        abort(403)
    if order.status != "Pending":
        flash("Only pending orders can be cancelled.", "warning")
    else:
        order.status = "Cancelled"
        for item in order.items:
            if item.product:
                item.product.stock += item.quantity
        db.session.commit()
        flash(f"Order #{order.id} has been cancelled and stock restored.", "success")
    return redirect(request.referrer or url_for("order_detail", order_id=order.id))


# ---------- Admin ----------
@app.route("/admin")
@admin_required
def admin():
    all_products = Product.query.order_by(Product.id.desc()).all()
    all_orders = Order.query.all()
    revenue = sum(o.total for o in all_orders if o.status != "Cancelled")
    category_count = Category.query.count()
    low_stock_count = sum(1 for p in all_products if p.stock <= 5)
    return render_template("admin.html", products=all_products,
                           order_count=len(all_orders), revenue=revenue,
                           category_count=category_count, low_stock_count=low_stock_count)


@app.route("/admin/orders")
@admin_required
def admin_orders():
    all_orders = Order.query.order_by(Order.id.desc()).all()
    return render_template("orders.html", orders=all_orders, title="Customer Orders", is_admin_view=True)


@app.route("/admin/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def update_order_status(order_id):
    order = db.get_or_404(Order, order_id)
    new_status = request.form.get("status", "")
    if new_status not in ORDER_STATUSES:
        flash("Invalid order status.", "danger")
    else:
        prev_status = order.status
        if prev_status != "Cancelled" and new_status == "Cancelled":
            for item in order.items:
                if item.product:
                    item.product.stock += item.quantity
        elif prev_status == "Cancelled" and new_status != "Cancelled":
            for item in order.items:
                if item.product:
                    item.product.stock = max(0, item.product.stock - item.quantity)
        order.status = new_status
        db.session.commit()
        flash(f"Order #{order.id} updated to {new_status}.", "success")
    return redirect(request.referrer or url_for("admin_orders"))


@app.route("/admin/product", methods=["GET", "POST"])
@app.route("/admin/product/<int:product_id>", methods=["GET", "POST"])
@admin_required
def product_form(product_id=None):
    product = db.get_or_404(Product, product_id) if product_id else None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        category_name = request.form.get("category", "").strip().title()
        image = request.form.get("image", "").strip() or (product.image if product else "default.svg")
        price = request.form.get("price", type=float)
        stock = request.form.get("stock", 15, type=int)

        uploaded = save_uploaded_image(request.files.get("image_file"))
        if uploaded is False:
            flash("Invalid image format. Upload PNG, JPG, JPEG, WEBP, or GIF.", "danger")
        elif not (name and description and category_name) or not price or not math.isfinite(price) or price <= 0:
            flash("Fill in all fields. Price must be more than 0.", "danger")
        elif stock is None or stock < 0 or stock > 10000:
            flash("Stock must be between 0 and 10,000.", "danger")
        else:
            if uploaded:
                image = uploaded
            category = Category.query.filter_by(name=category_name).first() or Category(name=category_name)
            product = product or Product()
            product.name, product.description, product.price = name, description, price
            product.image, product.category, product.stock = image, category, stock
            db.session.add(product)
            db.session.commit()
            flash("Product saved.", "success")
            return redirect(url_for("admin"))
    return render_template("product_form.html", p=product, categories=Category.query.all())


@app.route("/admin/delete/<int:product_id>", methods=["POST"])
@admin_required
def delete_product(product_id):
    product = db.get_or_404(Product, product_id)
    CartItem.query.filter_by(product_id=product.id).delete()
    WishlistItem.query.filter_by(product_id=product.id).delete()
    OrderItem.query.filter_by(product_id=product.id).update({"product_id": None})
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted.", "success")
    return redirect(url_for("admin"))


# ---------- Errors ----------
@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(413)
@app.errorhandler(500)
def show_error(error):
    if error.code == 500:
        db.session.rollback()
    return render_template("error.html", error=error), error.code


if __name__ == "__main__":
    app.run(debug=True)
