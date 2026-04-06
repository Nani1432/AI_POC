import os
import random
from datetime import datetime, timedelta
from faker import Faker
import psycopg2
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

fake = Faker()

# Database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
    "database": os.getenv("DB_NAME", "ai_sql_poc"),
    "port": int(os.getenv("DB_PORT", "5432"))
}

def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)

def populate_categories(conn):
    categories = [
        ('Electronics', 'Gadgets, devices, and electronic appliances'),
        ('Clothing', 'Apparel, footwear, and accessories'),
        ('Home & Garden', 'Furniture, decor, and gardening tools'),
        ('Books', 'Physical and electronic books across all genres'),
        ('Sports', 'Sports equipment, clothing, and gear'),
        ('Beauty', 'Skincare, makeup, and personal care products'),
        ('Toys & Games', 'Playthings for children and adults')
    ]
    with conn.cursor() as cur:
        for name, desc in categories:
            cur.execute(
                "INSERT INTO categories (category_name, description) VALUES (%s, %s)",
                (name, desc)
            )
    conn.commit()
    print(f"Inserted {len(categories)} categories.")

def populate_products(conn, count_per_category=15):
    with conn.cursor() as cur:
        cur.execute("SELECT category_id, category_name FROM categories")
        categories = cur.fetchall()
        
        for cat_id, cat_name in categories:
            for _ in range(count_per_category):
                product_name = f"{cat_name} {fake.word().capitalize()} {fake.word().capitalize()}"
                price = round(random.uniform(10.0, 500.0), 2)
                stock = random.randint(0, 100)
                cur.execute(
                    "INSERT INTO products (category_id, product_name, description, price, stock_quantity) VALUES (%s, %s, %s, %s, %s)",
                    (cat_id, product_name, fake.sentence(), price, stock)
                )
    conn.commit()
    print(f"Inserted products for {len(categories)} categories.")

def populate_customers(conn, count=100):
    with conn.cursor() as cur:
        for _ in range(count):
            first_name = fake.first_name()
            last_name = fake.last_name()
            cur.execute(
                "INSERT INTO customers (first_name, last_name, email, phone, address, city, state, zip_code) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (first_name, last_name, fake.unique.email(), fake.phone_number()[:20], fake.address(), 
                 fake.city(), fake.state(), fake.zipcode())
            )
    conn.commit()
    print(f"Inserted {count} customers.")

def populate_orders(conn, count=300):
    with conn.cursor() as cur:
        cur.execute("SELECT customer_id FROM customers")
        customer_ids = [row[0] for row in cur.fetchall()]
        cur.execute("SELECT product_id, price FROM products")
        products = cur.fetchall()

        statuses = ['Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled']
        
        for _ in range(count):
            customer_id = random.choice(customer_ids)
            order_date = fake.date_time_between(start_date='-1y', end_date='now')
            status = random.choices(statuses, weights=[10, 10, 20, 50, 10], k=1)[0]
            
            # Create order first with 0 total, we'll update it later
            cur.execute(
                "INSERT INTO orders (customer_id, order_date, status, total_amount, shipping_address) VALUES (%s, %s, %s, %s, %s) RETURNING order_id",
                (customer_id, order_date, status, 0, fake.address())
            )
            order_id = cur.fetchone()[0]
            
            # Add 1 to 5 items to the order
            num_items = random.randint(1, 5)
            total_order_amount = 0
            
            selected_products = random.sample(products, num_items)
            for prod_id, price in selected_products:
                qty = random.randint(1, 3)
                subtotal = float(price) * qty
                cur.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, unit_price, subtotal) VALUES (%s, %s, %s, %s, %s)",
                    (order_id, prod_id, qty, price, subtotal)
                )
                total_order_amount += subtotal
            
            # Update order total
            cur.execute("UPDATE orders SET total_amount = %s WHERE order_id = %s", (total_order_amount, order_id))
            
    conn.commit()
    print(f"Inserted {count} orders with items.")

def populate_reviews(conn, count=150):
    with conn.cursor() as cur:
        cur.execute("SELECT product_id FROM products")
        product_ids = [row[0] for row in cur.fetchall()]
        cur.execute("SELECT customer_id FROM customers")
        customer_ids = [row[0] for row in cur.fetchall()]

        for _ in range(count):
            cur.execute(
                "INSERT INTO reviews (product_id, customer_id, rating, comment) VALUES (%s, %s, %s, %s)",
                (random.choice(product_ids), random.choice(customer_ids), random.randint(1, 5), fake.paragraph(nb_sentences=2))
            )
    conn.commit()
    print(f"Inserted {count} reviews.")

def populate_users(conn, count=10):
    with conn.cursor() as cur:
        roles = ['Admin', 'Staff', 'Manager', 'Support']
        for _ in range(count):
            cur.execute(
                "INSERT INTO users (name, email, role, registration_date) VALUES (%s, %s, %s, %s)",
                (fake.name(), fake.unique.email(), random.choice(roles), fake.date_between(start_date='-2y', end_date='today'))
            )
    conn.commit()
    print(f"Inserted {count} system users.")

if __name__ == "__main__":
    try:
        connection = get_db_connection()
        print("Connected to database for population.")
        
        populate_categories(connection)
        populate_products(connection, 20)
        populate_customers(connection, 150)
        populate_orders(connection, 500)
        populate_reviews(connection, 200)
        populate_users(connection, 15)
        
        connection.close()
        print("✅ E-commerce data population complete.")
    except Exception as e:
        print(f"❌ Error during data population: {e}")
