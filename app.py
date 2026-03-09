from flask import Flask, render_template, request, redirect
import sqlite3
import pandas as pd
from datetime import datetime

app = Flask(__name__)

@app.route('/')
def home():
    return render_template("index.html")

# ------------------------------
# DATABASE CONNECTION
# ------------------------------

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


# ------------------------------
# LOAD DATASET FOR PRICE PREDICTION
# ------------------------------
def get_prediction(crop):

    try:
        crop_data = data[data["Commodity"].str.lower() == crop.lower()]
    except:
        return "No Data", "Sell normally"

    if crop_data.empty:
        return "No Data", "Sell normally"

    price = crop_data.iloc[0]["Prediction"]
    suggestion = crop_data.iloc[0]["Smart Suggestion"]

    return price, suggestion

# ------------------------------
# HOME PAGE
# ------------------------------


# ------------------------------
# FARMER REGISTRATION
# ------------------------------

@app.route("/register")
def register():
    return render_template("register.html")


@app.route("/register_farmer", methods=["POST"])
def register_farmer():

    name = request.form["name"]
    land = request.form["land_size"]
    crop = request.form["crop_type"]

    conn = get_db()
    conn.execute(
        "INSERT INTO farmers (name, land_size, crop, verified) VALUES (?, ?, ?, ?)",
        (name, land, crop, 0),
    )
    conn.commit()
    conn.close()

    return "Farmer Registered. Waiting for Admin Verification."


# ------------------------------
# ADMIN PANEL
# ------------------------------

@app.route("/admin")
def admin():

    conn = get_db()
    farmers = conn.execute("SELECT * FROM farmers").fetchall()
    conn.close()

    return render_template("admin.html", farmers=farmers)


# ------------------------------
# ADMIN VERIFY FARMER
# ------------------------------

@app.route("/verify/<int:id>")
def verify(id):

    conn = get_db()
    conn.execute("UPDATE farmers SET verified = 1 WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin")


# ------------------------------
# ADD PRODUCT (FARMER)
# ------------------------------

@app.route('/add_product', methods=['GET','POST'])
def add_product():

    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        quantity = request.form['quantity']

        print("Product Added:", name, price, quantity)

        return redirect('/dashboard')

    return render_template('add_product.html')

@app.route("/save_product", methods=["POST"])
@app.route("/save_product", methods=["POST"])
def save_product():

    name = request.form["name"]
    crop = request.form["crop"]
    phone = request.form["phone"]
    location = request.form["location"]
    quantity = request.form["quantity"]

    predicted_price, suggestion = get_prediction(crop)

    conn = get_db()

    conn.execute(
        """
        INSERT INTO products
        (farmer_name, crop, quantity, price, suggestion, phone, location)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (name, crop, quantity, predicted_price, suggestion, phone, location)
    )

    conn.commit()
    conn.close()

    return redirect("/products")
# ------------------------------
# VIEW PRODUCTS (BUYER)
# ------------------------------

@app.route("/products")
def products():

    conn = get_db()
    products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()

    return render_template("products.html", products=products)


# ------------------------------
# PLACE ORDER
# ------------------------------

@app.route("/order/<int:id>")
def order(id):

    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id=?", (id,)).fetchone()
    conn.close()

    return render_template("order.html", product=product)
@app.route("/place_order", methods=["POST"])
def place_order():

    buyer = request.form["buyer"]
    product_id = request.form["product_id"]

    conn = get_db()
    conn.execute(
        "INSERT INTO orders (buyer, product_id, status) VALUES (?, ?, ?)",
        (buyer, product_id, "Payment Held"),
    )

    conn.commit()
    conn.close()

    return redirect("/pay")


# ------------------------------
# PAYMENT PAGE
# ------------------------------

@app.route("/pay")
def pay():
    return render_template("pay.html")


# ------------------------------
# ADMIN ORDERS
# ------------------------------

@app.route("/admin_orders")
def admin_orders():

    conn = get_db()
    orders = conn.execute("SELECT * FROM orders").fetchall()
    conn.close()

    return render_template("admin_orders.html", orders=orders)


# ------------------------------
# RELEASE PAYMENT
# ------------------------------

@app.route("/release/<int:id>")
def release(id):

    conn = get_db()

    conn.execute(
        "UPDATE orders SET status='Payment Released' WHERE id=?",
        (id,),
    )

    # Blockchain transaction
    conn.execute(
        "INSERT INTO blockchain (order_id, timestamp) VALUES (?, ?)",
        (id, datetime.now()),
    )

    conn.commit()
    conn.close()

    return redirect("/admin_orders")


# ------------------------------
# BLOCKCHAIN PAGE
# ------------------------------

@app.route("/blockchain")
def blockchain():

    conn = get_db()
    blocks = conn.execute("SELECT * FROM blockchain").fetchall()
    conn.close()

    return render_template("blockchain.html", blocks=blocks)

@app.route("/farmer_login")
def farmer_login():
    return render_template("farmer_login.html")


@app.route("/farmer_login_check", methods=["POST"])
def farmer_login_check():

    name = request.form["name"]

    conn = get_db()
    farmer = conn.execute(
        "SELECT * FROM farmers WHERE name=? AND verified=1",
        (name,)
    ).fetchone()
    conn.close()

    if farmer:
        return redirect("/add_product")
    else:
        return "Farmer not verified by admin"

# ------------------------------
# RUN SERVER
# ------------------------------

if __name__ == "__main__":
    app.run(debug=True)