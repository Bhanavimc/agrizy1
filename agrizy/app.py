from flask import Flask, render_template,request, redirect, url_for, flash, session, jsonify
import mysql.connector
import os
from werkzeug.utils import secure_filename
import requests
#from bs4 import BeautifulSoup
app = Flask(__name__)
app.secret_key = "secret123"

# MySQL connection
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root",
    database="agrizy"
)
cursor = conn.cursor()

UPLOAD_FOLDER = "static/qrcodes"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# create folder if not exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
    

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register_farmer")
def register_farmer():
    return render_template("farmer_register.html")

@app.route("/save_farmer", methods=["POST"])
def save_farmer():
    name = request.form["name"]
    email = request.form["email"]
    phone = request.form["phone"]
    aadhar = request.form["aadhar"]
    state = request.form["state"]
    city = request.form["city"]
    pincode = request.form["pincode"]
    password = request.form["password"]
    file = request.files["qr_image"]

    filename = ""
    if file and file.filename != "":
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(filepath)

    try:
        query = """INSERT INTO farmers 
        (name, email, phone, aadhar, state, city, pincode, password, qr_image)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)"""

        cursor.execute(query, (name, email, phone, aadhar, state, city, pincode, password, filename))
        conn.commit()

        flash("Registration Successful!", "success")

    except Exception as e:
        print(e)
        flash("Error or Email already exists!", "danger")

    return redirect("/register_farmer")


# Consumer Register Page

@app.route("/register_consumer")
def register_consumer():
    return render_template("consumer_register.html")


@app.route("/save_consumer", methods=["POST"])
def save_consumer():
    data = (
        request.form["name"],
        request.form["email"],
        request.form["phone"],
        request.form["state"],
        request.form["city"],
        request.form["pincode"],
        request.form["password"]
    )

    try:
        cursor.execute("""
            INSERT INTO consumers 
            (name,email,phone,state,city,pincode,password)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
        """, data)
        conn.commit()
        flash("Consumer Registered Successfully!", "success")
    except:
        flash("Email already exists!", "danger")

    return redirect("/register_consumer")



# Retailer Register Page

@app.route("/register_retailer")
def register_retailer():
    return render_template("retailer_register.html")


@app.route("/save_retailer", methods=["POST"])
def save_retailer():
    data = (
        request.form["name"],
        request.form["email"],
        request.form["phone"],
        request.form["shop_name"],
        request.form["state"],
        request.form["city"],
        request.form["pincode"],
        request.form["password"]
    )

    try:
        cursor.execute("""
            INSERT INTO retailers 
            (name,email,phone,shop_name,state,city,pincode,password)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, data)
        conn.commit()
        flash("Retailer Registered Successfully!", "success")
    except:
        flash("Email already exists!", "danger")

    return redirect("/register_retailer")
# Show login page
@app.route("/login", methods=["GET"])
def login_page():
    return render_template("login.html")

from flask import session


# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    role = request.form["role"]
    email = request.form["email"]
    password = request.form["password"]

    # ================= FARMER =================
    if role == "farmer":
        cursor.execute("SELECT * FROM farmers WHERE email=%s AND password=%s", (email, password))
        user = cursor.fetchone()

        if user:
            session["user_id"] = user[0]
            session["role"] = "farmer"
            flash("Farmer login successful 👨‍🌾", "success")
            return redirect("/farmer_dashboard")

    # ================= CONSUMER =================
    elif role == "consumer":
        cursor.execute("SELECT * FROM consumers WHERE email=%s AND password=%s", (email, password))
        user = cursor.fetchone()

        if user:
            session["user_id"] = user[0]
            session["role"] = "consumer"
            flash("Login successful 🛒", "success")
            return redirect("/consumer_dashboard")

    # ================= RETAILER =================
    elif role == "retailer":
        cursor.execute("SELECT * FROM retailers WHERE email=%s AND password=%s", (email, password))
        user = cursor.fetchone()

        if user:
            session["user_id"] = user[0]
            session["role"] = "retailer"
            flash("Retailer login successful", "success")
            return redirect("/retailer_dashboard")   # same UI as consumer

    # ================= ADMIN =================
    elif role == "admin":
        cursor.execute("SELECT * FROM admin WHERE email=%s AND password=%s", (email, password))
        user = cursor.fetchone()

        if user:
            session["role"] = "admin"
            flash("Admin login successful", "success")
            return redirect("/admin_dashboard")

    # ================= INVALID =================
    flash("Invalid credentials ❌", "danger")
    return redirect("/login")

@app.route("/farmer_dashboard")
def farmer_dashboard():
    if "user_id" in session and session["role"] == "farmer":
        return render_template("farmer_dashboard.html")
    else:
        return redirect("/login")
    
@app.route("/add_product")
def add_product():
    if "user_id" in session and session["role"] == "farmer":
        return render_template("add_product.html")
    else:
        return redirect("/login")
    
@app.route("/save_product", methods=["POST"])
def save_product():
    if "user_id" not in session:
        return redirect("/login")

    farmer_id = session["user_id"]

    name = request.form["name"]
    weight = request.form["weight"]
    price = request.form["price"]
    description = request.form["description"]

    file = request.files["image"]

    filename = ""
    if file and file.filename != "":
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

    query = """INSERT INTO products 
    (farmer_id, name, weight, price, description, image)
    VALUES (%s,%s,%s,%s,%s,%s)"""

    cursor.execute(query, (farmer_id, name, weight, price, description, filename))
    conn.commit()

    flash("Product added successfully! Waiting for admin approval.", "success")
    return redirect("/add_product")

@app.route("/view_products")
def view_products():
    if "user_id" not in session:
        return redirect("/login")

    farmer_id = session["user_id"]

    cursor.execute("SELECT * FROM products WHERE farmer_id=%s and availability=%s ORDER BY id DESC", (farmer_id,'available'))
    products = cursor.fetchall()

    return render_template("view_products.html", products=products)

@app.route("/delete_product/<int:id>")
def delete_product(id):
    cursor.execute("DELETE FROM products WHERE id=%s", (id,))
    conn.commit()
    flash("Product deleted successfully!", "success")
    return redirect("/view_products")


@app.route("/admin_dashboard")
def admin_dashboard():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    cursor.execute("""
        SELECT products.*, farmers.name 
        FROM products 
        JOIN farmers ON products.farmer_id = farmers.id
        ORDER BY products.id DESC
    """)
    
    products = cursor.fetchall()

    return render_template("admin_dashboard.html", products=products)

@app.route("/approve_product/<int:id>")
def approve_product(id):
    cursor.execute("UPDATE products SET status='approved' WHERE id=%s", (id,))
    conn.commit()
    flash("Product Approved ✅", "success")
    return redirect("/admin_dashboard")

@app.route("/reject_product/<int:id>")
def reject_product(id):
    cursor.execute("UPDATE products SET status='rejected' WHERE id=%s", (id,))
    conn.commit()
    flash("Product Rejected ❌", "danger")
    return redirect("/admin_dashboard")


@app.route("/consumer_dashboard")
def consumer_dashboard():

    # 🔐 Auth check
    if "user_id" not in session or session["role"] not in ["consumer", "retailer"]:
        return redirect("/login")

    user_id = session["user_id"]

    # 🔍 Get filters
    search = request.args.get("search")
    state = request.args.get("state")
    pincode = request.args.get("pincode")

    # 🧠 Base query (IMPORTANT FIX)
    query = """
        SELECT products.*, farmers.state, farmers.pincode
        FROM products
        JOIN farmers ON products.farmer_id = farmers.id
        WHERE products.status='approved'
        AND products.availability='available'
    """

    filters = []
    values = []

    # 🔍 Apply filters
    if search:
        filters.append("products.name LIKE %s")
        values.append(f"%{search}%")

    if state:
        filters.append("farmers.state = %s")
        values.append(state)

    if pincode:
        filters.append("farmers.pincode = %s")
        values.append(pincode)

    # ➕ Add filters to query
    if filters:
        query += " AND " + " AND ".join(filters)

    # 🛒 Cart count
    cursor.execute("SELECT COUNT(*) FROM cart WHERE user_id=%s", (user_id,))
    cart_count = cursor.fetchone()[0]

    # 🛒 Cart product IDs (for UI)
    cursor.execute("SELECT product_id FROM cart WHERE user_id=%s", (user_id,))
    cart_items = cursor.fetchall()
    cart_product_ids = [i[0] for i in cart_items]

    # 📦 Fetch products
    cursor.execute(query, tuple(values))
    products = cursor.fetchall()

    return render_template(
        "consumer_dashboard.html",
        products=products,
        cart_count=cart_count,
        cart_product_ids=cart_product_ids
    )

@app.route("/retailer_dashboard")
def retailer_dashboard():

    if "user_id" not in session or session["role"] not in ["retailer"]:
        return redirect("/login")

    user_id = session["user_id"]

    # 🔍 Get filters
    search = request.args.get("search")
    state = request.args.get("state")
    pincode = request.args.get("pincode")

    # 🧠 Base query (IMPORTANT FIX)
    query = """
        SELECT products.*, farmers.state, farmers.pincode
        FROM products
        JOIN farmers ON products.farmer_id = farmers.id
        WHERE products.status='approved'
        AND products.availability='available'
    """

    filters = []
    values = []

    # 🔍 Apply filters
    if search:
        filters.append("products.name LIKE %s")
        values.append(f"%{search}%")

    if state:
        filters.append("farmers.state = %s")
        values.append(state)

    if pincode:
        filters.append("farmers.pincode = %s")
        values.append(pincode)

    # ➕ Add filters to query
    if filters:
        query += " AND " + " AND ".join(filters)

    # 🛒 Cart count
    cursor.execute("SELECT COUNT(*) FROM recart WHERE user_id=%s", (user_id,))
    cart_count = cursor.fetchone()[0]

    # 🛒 Cart product IDs (for UI)
    cursor.execute("SELECT product_id FROM recart WHERE user_id=%s", (user_id,))
    cart_items = cursor.fetchall()
    cart_product_ids = [i[0] for i in cart_items]

    # 📦 Fetch products
    cursor.execute(query, tuple(values))
    products = cursor.fetchall()

    return render_template(
        "retailer_dashboard.html",
        products=products,
        cart_count=cart_count,
        cart_product_ids=cart_product_ids
    )
@app.route("/add_to_cart/<int:product_id>")
def add_to_cart(product_id):

    user_id = session["user_id"]
    role = session["role"]
    if role=="retailer":
        # Check if product is sold
        cursor.execute("SELECT status FROM products WHERE id=%s", (product_id,))
        status = cursor.fetchone()

        if status[0] == "sold":
            flash("Product already sold ❌", "danger")
            return redirect("/retailer_dashboard")

        # Check if already in cart
        cursor.execute("SELECT * FROM recart WHERE user_id=%s AND product_id=%s",
                    (user_id, product_id))
        existing = cursor.fetchone()

        if existing:
            flash("Already in cart ⚠️", "warning")
            return redirect("/consumer_dashboard")

        # Add to cart
        cursor.execute("""
            INSERT INTO recart (user_id, product_id, quantity)
            VALUES (%s, %s, 1)
        """, (user_id, product_id))

        conn.commit()

        return redirect("/retailer_dashboard")
    else:
        # Check if product is sold
        cursor.execute("SELECT status FROM products WHERE id=%s", (product_id,))
        status = cursor.fetchone()

        if status[0] == "sold":
            flash("Product already sold ❌", "danger")
            return redirect("/consumer_dashboard")

        # Check if already in cart
        cursor.execute("SELECT * FROM cart WHERE user_id=%s AND product_id=%s",
                    (user_id, product_id))
        existing = cursor.fetchone()

        if existing:
            flash("Already in cart ⚠️", "warning")
            return redirect("/consumer_dashboard")

        # Add to cart
        cursor.execute("""
            INSERT INTO cart (user_id, product_id, quantity)
            VALUES (%s, %s, 1)
        """, (user_id, product_id))

        conn.commit()

        return redirect("/consumer_dashboard")

@app.route("/cart")
def view_cart():
    user_id = session["user_id"]
    role = session["role"]
    if role=="consumer":
        cursor.execute("""
            SELECT cart.id, products.name, products.price, products.image, cart.quantity
            FROM cart
            JOIN products ON cart.product_id = products.id
            WHERE cart.user_id=%s
        """, (user_id,))

        items = cursor.fetchall()

        return render_template("cart.html", items=items)
    else:
        cursor.execute("""
            SELECT recart.id, products.name, products.price, products.image, recart.quantity
            FROM recart
            JOIN products ON recart.product_id = products.id
            WHERE recart.user_id=%s
        """, (user_id,))

        items = cursor.fetchall()

        return render_template("recart.html", items=items)

@app.route("/remove_item/<int:id>")
def remove_item(id):
    role = session['role']
    if role=="consumer":
        cursor.execute("DELETE FROM cart WHERE id=%s", (id,))
        conn.commit()
        return redirect("/cart")
    else:
        cursor.execute("DELETE FROM recart WHERE id=%s", (id,))
        conn.commit()
        return redirect("/cart")

@app.route("/checkout")
def checkout():
    user_id = session["user_id"]
    role = session["role"]
    if role=="consumer":
        cursor.execute("""
            SELECT cart.product_id, cart.quantity,
                products.name, products.price,
                farmers.id, farmers.qr_image
            FROM cart
            JOIN products ON cart.product_id = products.id
            JOIN farmers ON products.farmer_id = farmers.id
            WHERE cart.user_id=%s
        """, (user_id,))

        items = cursor.fetchall()

        return render_template("checkout.html", items=items)
    else:
        cursor.execute("""
            SELECT recart.product_id, recart.quantity,
                products.name, products.price,
                farmers.id, farmers.qr_image
            FROM recart
            JOIN products ON recart.product_id = products.id
            JOIN farmers ON products.farmer_id = farmers.id
            WHERE recart.user_id=%s
        """, (user_id,))

        items = cursor.fetchall()

        return render_template("checkout.html", items=items)

@app.route("/confirm_payment", methods=["POST"])
def confirm_payment():

    user_id = session["user_id"]
    role = session["role"]

    try:
        if role == "consumer":

            cursor.execute("""
                SELECT product_id, quantity 
                FROM cart 
                WHERE user_id=%s
            """, (user_id,))
            
            cart_items = cursor.fetchall()

            for item in cart_items:
                product_id = item[0]
                qty = item[1]

                # ✅ get price + farmer_id
                cursor.execute("""
                    SELECT price, farmer_id 
                    FROM products 
                    WHERE id=%s
                """, (product_id,))
                
                product = cursor.fetchone()
                if not product:
                    continue

                price, farmer_id = product
                total_price = price * qty

                # orders
                cursor.execute("""
                    INSERT INTO orders (user_id, product_id, quantity, total_price)
                    VALUES (%s, %s, %s, %s)
                """, (user_id, product_id, qty, total_price))

                # transactions
                cursor.execute("""
                    INSERT INTO transactions 
                    (user_id, farmer_id, product_id, quantity, total_price, status)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (user_id, farmer_id, product_id, qty, total_price, 'paid'))

                # update product
                cursor.execute("""
                    UPDATE products 
                    SET availability='sold'
                    WHERE id=%s
                """, (product_id,))

            # ✅ clear full cart
            cursor.execute("DELETE FROM cart WHERE user_id=%s", (user_id,))

        else:
            cursor.execute("""
                SELECT product_id, quantity 
                FROM recart 
                WHERE user_id=%s
            """, (user_id,))
            
            cart_items = cursor.fetchall()

            for item in cart_items:
                product_id = item[0]
                qty = item[1]

                # ✅ FIX: fetch farmer_id also
                cursor.execute("""
                    SELECT price, farmer_id 
                    FROM products 
                    WHERE id=%s
                """, (product_id,))
                
                product = cursor.fetchone()
                if not product:
                    continue

                price, farmer_id = product
                total_price = price * qty

                cursor.execute("""
                    INSERT INTO reorders (user_id, product_id, quantity, total_price)
                    VALUES (%s, %s, %s, %s)
                """, (user_id, product_id, qty, total_price))

                cursor.execute("""
                    INSERT INTO REtransactions 
                    (user_id, farmer_id, product_id, quantity, total_price, status)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (user_id, farmer_id, product_id, qty, total_price, 'paid'))

                cursor.execute("""
                    UPDATE products 
                    SET availability='sold'
                    WHERE id=%s
                """, (product_id,))

            # ✅ clear full cart
            cursor.execute("DELETE FROM recart WHERE user_id=%s", (user_id,))

        conn.commit()
        return redirect("/my_orders")

    except Exception as e:
        conn.rollback()
        return str(e)
        

@app.route("/my_orders")
def my_orders():
    user_id = session["user_id"]
    role = session["role"]
    if role=="consumer":

        cursor.execute("""
            SELECT products.name, transactions.quantity, transactions.total_price, transactions.created_at
            FROM transactions
            JOIN products ON transactions.product_id = products.id
            WHERE transactions.user_id=%s
            ORDER BY transactions.id DESC
        """, (user_id,))

        orders = cursor.fetchall()

        return render_template("orders.html", orders=orders)
    else:
        cursor.execute("""
            SELECT products.name, retransactions.quantity, retransactions.total_price, retransactions.created_at
            FROM retransactions
            JOIN products ON retransactions.product_id = products.id
            WHERE retransactions.user_id=%s
            ORDER BY retransactions.id DESC
        """, (user_id,))

        orders = cursor.fetchall()

        return render_template("reorders.html", orders=orders)


@app.route("/sold_products")
def sold_products():

    if "user_id" not in session or session["role"] != "farmer":
        return redirect("/login")

    farmer_id = session["user_id"]

    # Get sold products with buyer details
    '''cursor.execute("""
        SELECT 
            products.name,
            orders.quantity,
            orders.total_price,
            orders.order_date,
            consumers.name,
            consumers.phone
        FROM orders
        JOIN products ON orders.product_id = products.id
        JOIN consumers ON orders.user_id = consumers.id
        WHERE products.farmer_id = %s
        ORDER BY orders.order_date DESC
    """, (farmer_id,))'''
    cursor.execute("""
    SELECT 
        products.name AS product_name,
        orders.quantity,
        orders.total_price,
        orders.order_date,
        consumers.name AS customer_name,
        consumers.phone,
        'Consumer' AS order_type
    FROM orders
    JOIN products ON orders.product_id = products.id
    JOIN consumers ON orders.user_id = consumers.id
    WHERE products.farmer_id = %s

    UNION ALL

    SELECT 
        products.name AS product_name,
        reorders.quantity,
        reorders.total_price,
        reorders.order_date,
        retailers.name AS customer_name,
        retailers.phone,
        'Retailer' AS order_type
    FROM reorders
    JOIN products ON reorders.product_id = products.id
    JOIN retailers ON reorders.user_id = retailers.id
    WHERE products.farmer_id = %s

    ORDER BY order_date DESC
    """, (farmer_id, farmer_id))

    sold_products = cursor.fetchall()

    return render_template("farmer_sold_products.html", sold_products=sold_products)

@app.route("/profile")
def profile():

    if "user_id" not in session or session["role"] != "farmer":
        return redirect("/login")

    farmer_id = session["user_id"]

    cursor.execute("SELECT name, email, phone, aadhar, state, city, pincode, qr_image FROM farmers WHERE id=%s", (farmer_id,))
    farmer = cursor.fetchone()

    return render_template("farmer_profile.html", farmer=farmer)

@app.route("/update_profile", methods=["POST"])
def update_profile():

    farmer_id = session["user_id"]

    phone = request.form["phone"]
    password = request.form["password"]
    qr_image = request.files["qr_image"]

    # Update basic details
    if password:
        cursor.execute("""
            UPDATE farmers SET phone=%s, password=%s WHERE id=%s
        """, (phone, password, farmer_id))
    else:
        cursor.execute("""
            UPDATE farmers SET phone=%s WHERE id=%s
        """, (phone, farmer_id))

    # Update QR if uploaded
    if qr_image and qr_image.filename != "":
        filename = secure_filename(qr_image.filename)
        path = os.path.join("static/uploads", filename)
        qr_image.save(path)

        cursor.execute("""
            UPDATE farmers SET qr_image=%s WHERE id=%s
        """, (filename, farmer_id))

    conn.commit()

    return redirect("/profile")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully", "success")
    return redirect("/login")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.route('/get_crop_prices')
def get_crop_prices():
    import requests

    url = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"

    params = {
        "format": "json",
        "limit": 20,
        "filters[state.keyword]": "Karnataka"
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        data = response.json()

        crops = []
        target = ["Rice", "Wheat", "Maize", "Cotton"]

        for item in data.get('records', []):
            if item.get('commodity') in target:
                crops.append({
                    "name": item.get('commodity'),
                    "price": item.get('modal_price'),
                    "market": item.get('market'),
                    "state": item.get('state')
                })

        # fallback if empty
        if not crops:
            raise Exception("No data")

        return jsonify(crops[:4])

    except:
        # 🔥 fallback data (VERY IMPORTANT)
        return jsonify([
            {"name": "Rice", "price": 2200, "market": "Bangalore", "state": "Karnataka"},
            {"name": "Wheat", "price": 2100, "market": "Mysore", "state": "Karnataka"},
            {"name": "Maize", "price": 1800, "market": "Hubli", "state": "Karnataka"},
            {"name": "Cotton", "price": 6200, "market": "Belgaum", "state": "Karnataka"}
        ])

if __name__ == "__main__":
    app.run(debug=True)