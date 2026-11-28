"""
Smart Canteen Food Inventory & Shelf-Life Management System
One Record Book, Three Windows: Worker Portal, Consumer Portal, Owner Portal
"""

import os
import sqlite3
import datetime
import random
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Attempt to import streamlit_autorefresh
try:
    from streamlit_autorefresh import st_autorefresh
    HAS_AUTOREFRESH = True
except ImportError:
    HAS_AUTOREFRESH = False

# ---------------------------------------------------------
# Configuration & Constants
# ---------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "canteen.db")
CSV_PATH = os.path.join(BASE_DIR, "fssai_shelf_life.csv")

WORKER_PIN_DEFAULT = "1234"
OWNER_PIN_DEFAULT = "5678"

# ---------------------------------------------------------
# Database Initialization & Helpers
# ---------------------------------------------------------
def get_db_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Create tables if they don't exist and seed sample data if fresh."""
    db_exists = os.path.exists(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    cur.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        shelf_life_days INTEGER NOT NULL,
        cost_price REAL NOT NULL,
        selling_price REAL NOT NULL,
        source_type TEXT NOT NULL
    );
    """)
    
    cur.execute("""
    CREATE TABLE IF NOT EXISTS suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL
    );
    """)
    
    cur.execute("""
    CREATE TABLE IF NOT EXISTS lots (
        lot_number TEXT PRIMARY KEY,
        product_id INTEGER NOT NULL,
        supplier_id INTEGER NOT NULL,
        quantity_received INTEGER NOT NULL,
        quantity_remaining INTEGER NOT NULL,
        manufacturing_date TEXT NOT NULL,
        received_date TEXT NOT NULL,
        expiry_date TEXT NOT NULL,
        total_price_paid REAL NOT NULL,
        FOREIGN KEY (product_id) REFERENCES products(id),
        FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
    );
    """)
    
    cur.execute("""
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lot_number TEXT NOT NULL,
        quantity_sold INTEGER NOT NULL,
        sale_timestamp DATETIME NOT NULL,
        total_sale_amount REAL NOT NULL,
        FOREIGN KEY (lot_number) REFERENCES lots(lot_number)
    );
    """)
    conn.commit()
    
    # Check if empty
    cur.execute("SELECT COUNT(*) FROM products")
    prod_count = cur.fetchone()[0]
    conn.close()
    
    if prod_count == 0:
        seed_sample_database()

def seed_sample_database():
    """Seed comprehensive sample database with ~55 items, 500 lots, ~3,150 sales."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    # Clear existing data
    cur.execute("DELETE FROM sales")
    cur.execute("DELETE FROM lots")
    cur.execute("DELETE FROM products")
    cur.execute("DELETE FROM suppliers")
    
    # 8 Suppliers
    suppliers = [
        "Daily Dairy Co-operative",
        "Halwai Heritage Sweets",
        "Royal Confectionery & Bakes",
        "Farm Fresh Produce",
        "Spice Route Canteen Supplies",
        "Anand Beverage Distributors",
        "Shree Krishna Dairy & Sweets",
        "Green Harvest Farms"
    ]
    for s in suppliers:
        cur.execute("INSERT INTO suppliers (name) VALUES (?)", (s,))
        
    # Products catalog (FSSAI official benchmarks + realistic assumptions)
    products = [
        # --- Sweets: FSSAI Table benchmarks ---
        ("Kalakand", "Sweets", 0, 18.0, 30.0, "FSSAI table"),
        ("Rasgulla", "Sweets", 2, 15.0, 25.0, "FSSAI table"),
        ("Ras Malai", "Sweets", 2, 25.0, 40.0, "FSSAI table"),
        ("Rabri", "Sweets", 2, 28.0, 45.0, "FSSAI table"),
        ("Cham Cham", "Sweets", 2, 16.0, 25.0, "FSSAI table"),
        ("Milk Cake", "Sweets", 4, 20.0, 35.0, "FSSAI table"),
        ("Mathura Peda", "Sweets", 4, 18.0, 30.0, "FSSAI table"),
        ("Boondi Ladoo", "Sweets", 4, 12.0, 20.0, "FSSAI table"),
        ("Besan Ladoo", "Sweets", 30, 14.0, 22.0, "FSSAI table"),
        ("Karachi Halwa", "Sweets", 30, 22.0, 35.0, "FSSAI table"),
        ("Gajak", "Sweets", 30, 18.0, 30.0, "FSSAI table"),
        ("Chikki", "Sweets", 30, 10.0, 18.0, "FSSAI table"),
        
        # --- Sweets: Assumptions ---
        ("Kaju Katli", "Sweets", 7, 30.0, 50.0, "Assumption"),
        ("Gulab Jamun", "Sweets", 3, 14.0, 22.0, "Assumption"),
        ("Jalebi", "Sweets", 1, 12.0, 20.0, "Assumption"),
        ("Mysore Pak", "Sweets", 15, 18.0, 30.0, "Assumption"),
        ("Soan Papdi", "Sweets", 60, 25.0, 40.0, "Assumption"),
        ("Motichoor Ladoo", "Sweets", 5, 14.0, 22.0, "Assumption"),
        ("Sandesh", "Sweets", 1, 16.0, 26.0, "Assumption"),
        ("Plain Peda", "Sweets", 5, 16.0, 28.0, "Assumption"),
        
        # --- Dairy: Assumptions ---
        ("Fresh Cow Milk 500ml", "Dairy", 2, 28.0, 33.0, "Assumption"),
        ("Full Cream Milk 500ml", "Dairy", 2, 32.0, 37.0, "Assumption"),
        ("Curd (Dahi) 200g", "Dairy", 4, 18.0, 25.0, "Assumption"),
        ("Fresh Paneer 250g", "Dairy", 3, 75.0, 95.0, "Assumption"),
        ("Salted Butter 100g", "Dairy", 45, 48.0, 56.0, "Assumption"),
        ("Flavoured Chocolate Milk", "Dairy", 15, 25.0, 35.0, "Assumption"),
        ("Masala Chaas 200ml", "Dairy", 3, 10.0, 15.0, "Assumption"),
        ("Sweet Lassi 200ml", "Dairy", 3, 18.0, 25.0, "Assumption"),
        ("Cheese Slices Pack", "Dairy", 60, 90.0, 120.0, "Assumption"),
        ("Pure Desi Ghee 200ml", "Dairy", 180, 140.0, 185.0, "Assumption"),
        
        # --- Snacks: Assumptions ---
        ("Veg Samosa", "Snacks", 1, 10.0, 18.0, "Assumption"),
        ("Paneer Patties", "Snacks", 1, 18.0, 30.0, "Assumption"),
        ("Aloo Bonda", "Snacks", 1, 8.0, 15.0, "Assumption"),
        ("Khasta Kachori", "Snacks", 2, 12.0, 20.0, "Assumption"),
        ("Pav Bhaji Buns Pack", "Snacks", 3, 22.0, 35.0, "Assumption"),
        ("Khaman Dhokla", "Snacks", 1, 20.0, 35.0, "Assumption"),
        ("Crispy Veg Cutlet", "Snacks", 1, 14.0, 25.0, "Assumption"),
        ("Veg Puff", "Snacks", 2, 15.0, 25.0, "Assumption"),
        ("Masala Roasted Peanuts", "Snacks", 45, 18.0, 30.0, "Assumption"),
        ("Sev Bhujia 150g", "Snacks", 60, 25.0, 40.0, "Assumption"),
        ("Bread Pakora", "Snacks", 1, 12.0, 20.0, "Assumption"),
        
        # --- Beverages: Assumptions ---
        ("Masala Chai", "Beverages", 0, 5.0, 12.0, "Assumption"),
        ("Filter Coffee", "Beverages", 0, 8.0, 18.0, "Assumption"),
        ("Fresh Lime Soda", "Beverages", 0, 12.0, 25.0, "Assumption"),
        ("Mango Lassi Bottle", "Beverages", 2, 22.0, 35.0, "Assumption"),
        ("Cold Badam Milk", "Beverages", 3, 25.0, 40.0, "Assumption"),
        ("Iced Lemon Tea", "Beverages", 1, 15.0, 30.0, "Assumption"),
        ("Tender Coconut Water", "Beverages", 1, 35.0, 50.0, "Assumption"),
        ("Packaged Apple Juice", "Beverages", 30, 18.0, 25.0, "Assumption"),
        
        # --- Meals: Assumptions ---
        ("Special Veg Thali", "Meals", 0, 65.0, 110.0, "Assumption"),
        ("Rajma Chawal Bowl", "Meals", 0, 45.0, 80.0, "Assumption"),
        ("Chole Bhature (2 pcs)", "Meals", 0, 40.0, 75.0, "Assumption"),
        ("Paneer Butter Masala Meal", "Meals", 0, 60.0, 100.0, "Assumption"),
        ("Dal Makhani Rice Combo", "Meals", 0, 50.0, 85.0, "Assumption"),
        ("Idli Sambar (2 pcs)", "Meals", 1, 20.0, 40.0, "Assumption"),
        
        # --- Fruit: Assumptions ---
        ("Banana Robusta (1 pc)", "Fruit", 3, 5.0, 10.0, "Assumption"),
        ("Shimla Apple (1 pc)", "Fruit", 10, 15.0, 25.0, "Assumption"),
        ("Fresh Mixed Fruit Bowl", "Fruit", 1, 25.0, 45.0, "Assumption"),
        ("Fresh Watermelon Slice", "Fruit", 1, 15.0, 25.0, "Assumption")
    ]
    
    for p in products:
        cur.execute("""
        INSERT INTO products (name, category, shelf_life_days, cost_price, selling_price, source_type)
        VALUES (?, ?, ?, ?, ?, ?)
        """, p)
        
    df_fssai = pd.DataFrame(products, columns=["name", "category", "shelf_life_days", "cost_price", "selling_price", "source_type"])
    df_fssai.to_csv(CSV_PATH, index=False)
    
    cur.execute("SELECT id, name, category, shelf_life_days, cost_price, selling_price FROM products")
    db_products = cur.fetchall()
    
    cur.execute("SELECT id FROM suppliers")
    supplier_ids = [row[0] for row in cur.fetchall()]
    
    # 500 Lots over ~75 days
    # CRITICAL: We ensure EVERY SINGLE ONE of the 59 products has an active, newly fresh lot
    # with exact manufacturing timestamp and expiry timestamp!
    now = datetime.datetime.now()
    today = now.date()
    random.seed(42)
    
    lots_data = []
    sales_list = []
    lot_counter = 1
    
    # 1. First Pass: Guaranteed newly fresh lot for ALL 59 products
    for p in db_products:
        lot_num = f"LOT-{lot_counter:04d}"
        lot_counter += 1
        p_id, p_name, p_cat, p_shelf_life, p_cost, p_sell = p
        s_id = random.choice(supplier_ids)
        
        # Fresh delivery today: mfg time between 07:00 AM and 11:45 AM
        mfg_hour = random.randint(7, 11)
        mfg_min = random.choice([0, 15, 30, 45])
        mfg_dt = datetime.datetime.combine(today, datetime.time(mfg_hour, mfg_min, 0))
        rcv_dt = mfg_dt + datetime.timedelta(minutes=random.randint(15, 45))
        
        if p_shelf_life == 0:
            # Same day items expire tonight at 10:00 PM
            exp_dt = datetime.datetime.combine(today, datetime.time(22, 0, 0))
        else:
            exp_dt = mfg_dt + datetime.timedelta(days=p_shelf_life)
            
        if p_cat in ["Meals", "Fruit"]:
            qty_rcv = random.randint(25, 45)
        elif p_cat in ["Sweets", "Dairy"]:
            qty_rcv = random.randint(30, 60)
        else:
            qty_rcv = random.randint(40, 80)
            
        total_paid = round(qty_rcv * p_cost, 2)
        
        # A small fraction sold today so far
        sold_fraction = random.uniform(0.05, 0.25)
        units_to_sell = int(qty_rcv * sold_fraction)
        qty_rem = qty_rcv - units_to_sell
        
        # Sales today
        curr_sold = 0
        while curr_sold < units_to_sell:
            remaining_to_sell = units_to_sell - curr_sold
            batch_sale = remaining_to_sell if remaining_to_sell <= 2 else random.randint(1, min(4, remaining_to_sell))
            # Sale time between rcv_dt and now
            sale_hour = random.randint(mfg_hour, max(mfg_hour, now.hour))
            sale_min = random.randint(0, 59)
            sale_dt = datetime.datetime.combine(today, datetime.time(sale_hour, sale_min, random.randint(0, 59)))
            sale_amt = round(batch_sale * p_sell, 2)
            sales_list.append((lot_num, batch_sale, sale_dt.strftime("%Y-%m-%d %H:%M:%S"), sale_amt))
            curr_sold += batch_sale
            
        lots_data.append((
            lot_num, p_id, s_id, qty_rcv, qty_rem,
            mfg_dt.strftime("%Y-%m-%d %H:%M:%S"),
            rcv_dt.strftime("%Y-%m-%d %H:%M:%S"),
            exp_dt.strftime("%Y-%m-%d %H:%M:%S"),
            total_paid
        ))

    # 2. Second Pass: Historical & Clearance lots across the ~75 days
    remaining_lots_count = 500 - len(db_products)
    day_offsets = []
    for _ in range(int(remaining_lots_count * 0.75)):
        day_offsets.append(random.randint(-74, -5))
    for _ in range(int(remaining_lots_count * 0.15)):
        day_offsets.append(random.randint(-4, -1))
    for _ in range(remaining_lots_count - len(day_offsets)):
        day_offsets.append(0)
    day_offsets.sort()
    
    for i in range(remaining_lots_count):
        lot_num = f"LOT-{lot_counter:04d}"
        lot_counter += 1
        p = random.choice(db_products)
        p_id, p_name, p_cat, p_shelf_life, p_cost, p_sell = p
        s_id = random.choice(supplier_ids)
        
        offset = day_offsets[i]
        rcv_date = today + datetime.timedelta(days=offset)
        mfg_date = rcv_date - datetime.timedelta(days=random.choice([0, 1]))
        mfg_time = datetime.time(random.randint(8, 14), random.choice([0, 30]))
        mfg_dt = datetime.datetime.combine(mfg_date, mfg_time)
        rcv_dt = datetime.datetime.combine(rcv_date, datetime.time(random.randint(9, 16), 0))
        
        if p_shelf_life == 0:
            exp_dt = datetime.datetime.combine(mfg_date, datetime.time(22, 0, 0))
        else:
            exp_dt = mfg_dt + datetime.timedelta(days=p_shelf_life)
            
        if p_cat in ["Meals", "Fruit"]:
            qty_rcv = random.randint(15, 35)
        elif p_cat in ["Sweets", "Dairy"]:
            qty_rcv = random.randint(20, 50)
        else:
            qty_rcv = random.randint(30, 75)
            
        total_paid = round(qty_rcv * p_cost, 2)
        
        is_expired = exp_dt < now
        is_expiring_soon = (exp_dt >= now) and (exp_dt <= now + datetime.timedelta(days=1))
        
        if is_expired:
            if random.random() < 0.70:
                units_to_sell = qty_rcv
            else:
                waste_ratio = random.uniform(0.12, 0.35)
                units_to_sell = int(qty_rcv * (1 - waste_ratio))
        elif is_expiring_soon:
            sell_ratio = random.uniform(0.40, 0.85)
            units_to_sell = int(qty_rcv * sell_ratio)
        else: # Fresh
            if offset == 0:
                sell_ratio = random.uniform(0.10, 0.40)
            else:
                sell_ratio = random.uniform(0.25, 0.70)
            units_to_sell = int(qty_rcv * sell_ratio)
            
        units_to_sell = min(units_to_sell, qty_rcv)
        qty_rem = qty_rcv - units_to_sell
        
        # Generate transactions calibrated to yield ~3,150 total sales records
        curr_sold = 0
        valid_sales_days = max(0, (min(exp_dt.date(), today) - rcv_date).days)
        
        while curr_sold < units_to_sell:
            remaining_to_sell = units_to_sell - curr_sold
            if remaining_to_sell <= 2:
                batch_sale = remaining_to_sell
            else:
                batch_sale = random.randint(1, min(8, remaining_to_sell))
            sale_offset = random.randint(0, valid_sales_days) if valid_sales_days > 0 else 0
            sale_date = rcv_date + datetime.timedelta(days=sale_offset)
            hour = random.randint(8, 19)
            minute = random.randint(0, 59)
            sec = random.randint(0, 59)
            sale_dt = datetime.datetime.combine(sale_date, datetime.time(hour, minute, sec))
            sale_amt = round(batch_sale * p_sell, 2)
            sales_list.append((lot_num, batch_sale, sale_dt.strftime("%Y-%m-%d %H:%M:%S"), sale_amt))
            curr_sold += batch_sale
            
        lots_data.append((
            lot_num, p_id, s_id, qty_rcv, qty_rem,
            mfg_dt.strftime("%Y-%m-%d %H:%M:%S"),
            rcv_dt.strftime("%Y-%m-%d %H:%M:%S"),
            exp_dt.strftime("%Y-%m-%d %H:%M:%S"),
            total_paid
        ))
        
    cur.executemany("""
    INSERT INTO lots (lot_number, product_id, supplier_id, quantity_received, quantity_remaining, manufacturing_date, received_date, expiry_date, total_price_paid)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, lots_data)
    
    cur.executemany("""
    INSERT INTO sales (lot_number, quantity_sold, sale_timestamp, total_sale_amount)
    VALUES (?, ?, ?, ?)
    """, sales_list)
    
    conn.commit()
    conn.close()

# ---------------------------------------------------------
# Streamlit App Setup
# ---------------------------------------------------------
st.set_page_config(
    page_title="Smart Canteen | Shelf-Life & Inventory Management",
    page_icon="🍱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database
init_database()

# Session State for PIN Logins
if "worker_auth" not in st.session_state:
    st.session_state["worker_auth"] = False
if "owner_auth" not in st.session_state:
    st.session_state["owner_auth"] = False

# Food Icons Mapping for app-like presentation
FOOD_ICONS = {
    "Kalakand": "🥛", "Rasgulla": "⚪", "Ras Malai": "🥣", "Rabri": "🍮",
    "Cham Cham": "🍥", "Milk Cake": "🧈", "Mathura Peda": "🟤", "Boondi Ladoo": "🟡",
    "Besan Ladoo": "🌕", "Karachi Halwa": "🟨", "Gajak": "🥜", "Chikki": "🥜",
    "Kaju Katli": "🔷", "Gulab Jamun": "🟤", "Jalebi": "🥨", "Mysore Pak": "🧈",
    "Soan Papdi": "🧁", "Motichoor Ladoo": "🟠", "Sandesh": "🧀", "Plain Peda": "🍪",
    "Fresh Cow Milk 500ml": "🥛", "Full Cream Milk 500ml": "🥛", "Curd (Dahi) 200g": "🥣",
    "Fresh Paneer 250g": "🧊", "Salted Butter 100g": "🧈", "Flavoured Chocolate Milk": "🍫",
    "Masala Chaas 200ml": "🥛", "Sweet Lassi 200ml": "🧋", "Cheese Slices Pack": "🧀",
    "Pure Desi Ghee 200ml": "🫙",
    "Veg Samosa": "🥟", "Paneer Patties": "🥪", "Aloo Bonda": "🥔", "Khasta Kachori": "🫓",
    "Pav Bhaji Buns Pack": "🍞", "Khaman Dhokla": "🟨", "Crispy Veg Cutlet": "🍘",
    "Veg Puff": "🥐", "Masala Roasted Peanuts": "🥜", "Sev Bhujia 150g": "🍜", "Bread Pakora": "🥪",
    "Masala Chai": "☕", "Filter Coffee": "☕", "Fresh Lime Soda": "🍋", "Mango Lassi Bottle": "🥭",
    "Cold Badam Milk": "🥛", "Iced Lemon Tea": "🍹", "Tender Coconut Water": "🥥",
    "Packaged Apple Juice": "🧃",
    "Special Veg Thali": "🍱", "Rajma Chawal Bowl": "🍛", "Chole Bhature (2 pcs)": "🍲",
    "Paneer Butter Masala Meal": "🥘", "Dal Makhani Rice Combo": "🍚", "Idli Sambar (2 pcs)": "🥟",
    "Banana Robusta (1 pc)": "🍌", "Shimla Apple (1 pc)": "🍎", "Fresh Mixed Fruit Bowl": "🥗",
    "Fresh Watermelon Slice": "🍉",
    "Veg Grilled Sandwich": "🥪", "Pav Bhaji Special": "🍛", "Fresh Fruit Salad Bowl": "🥗",
    "Cold Coffee with Ice Cream": "🥤", "Fresh Paneer Tikka Wrap": "🌯", "Fresh Kaju Peda": "🍪"
}

def get_food_icon(prod_name):
    return FOOD_ICONS.get(prod_name, "🍽️")

# Custom CSS for polished, responsive modern UI
st.markdown("""
<style>
    /* Main Layout Styling */
    .block-container {
        padding-top: 1rem;
        padding-bottom: 2rem;
    }
    
    /* App Top Header */
    .canteen-header {
        background: linear-gradient(135deg, #1e1b4b 0%, #312e81 40%, #0f172a 100%);
        padding: 1.2rem 1.6rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 1.2rem;
        box-shadow: 0 10px 25px -5px rgba(30, 27, 75, 0.4), 0 8px 10px -6px rgba(0, 0, 0, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.12);
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 1rem;
    }
    .canteen-title-box h1 {
        margin: 0;
        font-size: 1.85rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.5px;
    }
    .canteen-title-box p {
        margin: 0.3rem 0 0 0;
        font-size: 0.92rem;
        color: #cbd5e1;
    }
    .canteen-live-pill {
        background: rgba(16, 185, 129, 0.2);
        border: 1px solid #10b981;
        color: #34d399;
        font-size: 0.78rem;
        font-weight: 700;
        padding: 5px 12px;
        border-radius: 9999px;
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }
    .pulse-dot {
        width: 8px;
        height: 8px;
        background-color: #10b981;
        border-radius: 50%;
        animation: pulseAnimation 1.6s infinite ease-in-out;
    }
    @keyframes pulseAnimation {
        0% { transform: scale(0.9); opacity: 0.7; }
        50% { transform: scale(1.3); opacity: 1; }
        100% { transform: scale(0.9); opacity: 0.7; }
    }
    
    /* Stat Cards */
    .stat-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 1.1rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        text-align: center;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .stat-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 15px -3px rgba(0, 0, 0, 0.08);
    }
    .stat-card .stat-label {
        font-size: 0.8rem;
        font-weight: 700;
        text-transform: uppercase;
        color: #64748b;
        letter-spacing: 0.6px;
    }
    .stat-card .stat-value {
        font-size: 1.8rem;
        font-weight: 800;
        margin: 0.3rem 0;
        color: #0f172a;
    }
    .stat-card .stat-desc {
        font-size: 0.78rem;
        color: #94a3b8;
    }
    
    /* Freshness Badges */
    .badge-green {
        background-color: #ecfdf5;
        color: #065f46;
        padding: 4px 10px;
        border-radius: 9999px;
        font-weight: 700;
        font-size: 0.76rem;
        display: inline-block;
        border: 1px solid #a7f3d0;
    }
    .badge-orange {
        background-color: #fff7ed;
        color: #9a3412;
        padding: 4px 10px;
        border-radius: 9999px;
        font-weight: 700;
        font-size: 0.76rem;
        display: inline-block;
        border: 1px solid #fed7aa;
    }
    .badge-red {
        background-color: #fef2f2;
        color: #991b1b;
        padding: 4px 10px;
        border-radius: 9999px;
        font-weight: 700;
        font-size: 0.76rem;
        display: inline-block;
        border: 1px solid #fecaca;
    }
    .badge-fssai {
        background-color: #f0f9ff;
        color: #0369a1;
        padding: 3px 8px;
        border-radius: 6px;
        font-size: 0.72rem;
        font-weight: 700;
        display: inline-block;
        border: 1px solid #bae6fd;
    }
    
    /* App-like Food Card */
    .food-app-card {
        background: #ffffff;
        border-radius: 16px;
        border: 1px solid #e2e8f0;
        padding: 1.2rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        position: relative;
        overflow: hidden;
    }
    .food-app-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 16px 24px -6px rgba(0, 0, 0, 0.1);
        border-color: #cbd5e1;
    }
    .food-avatar {
        width: 48px;
        height: 48px;
        border-radius: 12px;
        background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.7rem;
        box-shadow: inset 0 1px 2px rgba(0,0,0,0.06);
    }
    .food-price-badge {
        font-size: 1.45rem;
        font-weight: 800;
        color: #0f172a;
    }
    
    /* Subtitle dividers */
    .section-title {
        font-size: 1.3rem;
        font-weight: 800;
        color: #1e293b;
        margin-bottom: 0.8rem;
        padding-bottom: 0.4rem;
        border-bottom: 2px solid #e2e8f0;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Sidebar Navigation & System Status
# ---------------------------------------------------------
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/3081/3081840.png", width=64)
st.sidebar.title("Smart Canteen")
st.sidebar.caption("One Record Book, Three Windows")

portal = st.sidebar.radio(
    "Navigation Window:",
    [
        "📱 Consumer Food App (Live Menu)",
        "👷 Worker Portal (Staff PIN: 1234)",
        "📊 Owner & Accounts Portal (PIN: 5678)"
    ],
    index=0
)

st.sidebar.markdown("---")
today_date = datetime.date.today()
st.sidebar.write(f"📅 **Date:** {today_date.strftime('%d %b %Y')}")
st.sidebar.write(f"⏰ **Clock:** {datetime.datetime.now().strftime('%H:%M:%S')}")

# Database summary counters in sidebar
with get_db_connection() as conn:
    c_cur = conn.cursor()
    c_cur.execute("SELECT COUNT(*) FROM products")
    total_prods = c_cur.fetchone()[0]
    c_cur.execute("SELECT COUNT(*) FROM lots")
    total_lots_count = c_cur.fetchone()[0]
    c_cur.execute("SELECT COUNT(*) FROM sales")
    total_sales_count = c_cur.fetchone()[0]

st.sidebar.markdown(f"""
<div style="background-color: #f8fafc; border: 1px solid #e2e8f0; padding: 10px; border-radius: 10px; font-size: 0.82rem;">
    <strong>Central Record Book:</strong><br>
    • Menu Items: <b>{total_prods}</b> Products<br>
    • Total Deliveries: <b>{total_lots_count}</b> Lots<br>
    • Live Sales: <b>{total_sales_count}</b> Transactions<br>
    • Database: <code>canteen.db</code>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("---")
st.sidebar.info("""
**🔐 Default PINs:**
• 👷 **Worker Portal:** `1234`
• 📊 **Owner Portal:** `5678`
""")

# Top Header
st.markdown("""
<div class="canteen-header">
    <div class="canteen-title-box">
        <h1>🍱 Smart Canteen Food Safety & Inventory System</h1>
        <p>One Record Book, Three Windows: Real-Time FEFO Inventory Control & FSSAI Shelf-Life Safety</p>
    </div>
    <div style="display: flex; align-items: center; gap: 12px;">
        <div class="canteen-live-pill">
            <span class="pulse-dot"></span>
            LIVE SYSTEM ACTIVE
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Helper functions to parse and format timestamps and expiry status
def parse_lot_datetime(val_str):
    if not val_str:
        return datetime.datetime.now()
    val_str = str(val_str).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(val_str, fmt)
        except ValueError:
            pass
    try:
        return datetime.datetime.fromisoformat(val_str)
    except Exception:
        return datetime.datetime.now()

def format_lot_dt(val_str):
    dt = parse_lot_datetime(val_str)
    return dt.strftime("%d %b %Y, %I:%M %p")

def get_lot_status(expiry_date_str, today=None):
    now = datetime.datetime.now()
    exp_dt = parse_lot_datetime(expiry_date_str)
    delta = exp_dt - now
    
    if delta.total_seconds() < 0:
        days_past = abs(delta.days)
        if days_past == 0:
            hrs_past = max(1, int(abs(delta.total_seconds()) // 3600))
            countdown_desc = f"{hrs_past}h ago"
        else:
            countdown_desc = f"{days_past}d ago"
        return "Red", f"🔴 Expired ({countdown_desc})", "Expired", countdown_desc
    elif delta.total_seconds() <= 86400: # Within 24 hours
        hrs = int(delta.total_seconds() // 3600)
        mins = int((delta.total_seconds() % 3600) // 60)
        if hrs == 0:
            countdown_desc = f"{mins}m left"
        else:
            countdown_desc = f"{hrs}h {mins}m left"
        return "Orange", f"🟠 Expiring Soon ({countdown_desc})", "Expiring Soon", countdown_desc
    else:
        days = delta.days
        hrs = int((delta.seconds) // 3600)
        countdown_desc = f"{days}d {hrs}h left"
        return "Green", f"🟢 Fresh (+{countdown_desc})", "Fresh", countdown_desc

# =========================================================
# PORTAL 2: CONSUMER PORTAL (PUBLIC BOARD - NO PIN)
# =========================================================
if "Consumer Food App" in portal:
    st.markdown('<div class="section-title"><span>📱 Live Food Menu & Freshness Board</span><span style="font-size:0.85rem; font-weight:600; color:#10b981;">● Auto-Sync 5s</span></div>', unsafe_allow_html=True)
    
    # Auto-refresh mechanism
    refresh_col1, refresh_col2, refresh_col3 = st.columns([2, 1, 1])
    with refresh_col1:
        auto_refresh = st.checkbox("🔄 Auto-refresh board every 5 seconds", value=True)
        if auto_refresh and HAS_AUTOREFRESH:
            st_autorefresh(interval=5000, limit=None, key="consumer_board_refresh")
    with refresh_col2:
        if st.button("⚡ Refresh Board Now", use_container_width=True):
            st.rerun()
    with refresh_col3:
        st.markdown(f"<div style='text-align: right; color: #64748b; font-size: 0.85rem; padding-top: 8px;'>Last Updated: <b>{datetime.datetime.now().strftime('%H:%M:%S')}</b></div>", unsafe_allow_html=True)

    # Fetch active data
    conn = get_db_connection()
    query = """
    SELECT l.lot_number, l.quantity_remaining, l.manufacturing_date, l.received_date, l.expiry_date,
           p.id as product_id, p.name as product_name, p.category, p.cost_price, p.selling_price, p.source_type,
           s.name as supplier_name
    FROM lots l
    JOIN products p ON l.product_id = p.id
    JOIN suppliers s ON l.supplier_id = s.id
    WHERE l.quantity_remaining > 0
    ORDER BY l.expiry_date ASC, p.name ASC
    """
    df_active = pd.read_sql_query(query, conn)
    conn.close()

    # Tag each lot with expiry status and exact formatted timestamps
    statuses = []
    status_labels = []
    countdown_list = []
    mfg_formatted = []
    exp_formatted = []
    is_newly_fresh = []
    
    now_dt = datetime.datetime.now()
    today_iso = today_date.isoformat()
    
    for _, row in df_active.iterrows():
        c, lbl, simple_tag, countdown = get_lot_status(row['expiry_date'])
        statuses.append(c)
        status_labels.append(lbl)
        countdown_list.append(countdown)
        mfg_formatted.append(format_lot_dt(row['manufacturing_date']))
        exp_formatted.append(format_lot_dt(row['expiry_date']))
        
        # Newly fresh = manufactured today or received today with green/orange status
        mfg_d = parse_lot_datetime(row['manufacturing_date']).date()
        is_fresh_batch = (mfg_d >= today_date - datetime.timedelta(days=1)) and (c in ['Green', 'Orange'])
        is_newly_fresh.append(is_fresh_batch)
        
    df_active['status_color'] = statuses
    df_active['status_label'] = status_labels
    df_active['countdown'] = countdown_list
    df_active['mfg_formatted'] = mfg_formatted
    df_active['exp_formatted'] = exp_formatted
    df_active['is_newly_fresh'] = is_newly_fresh

    # Summary Metrics
    green_count = (df_active['status_color'] == 'Green').sum()
    orange_count = (df_active['status_color'] == 'Orange').sum()
    red_count = (df_active['status_color'] == 'Red').sum()
    newly_fresh_count = df_active['is_newly_fresh'].sum()
    
    # Available products count (products that have at least one sellable lot: Green or Orange)
    sellable_df = df_active[df_active['status_color'].isin(['Green', 'Orange'])]
    available_products_count = sellable_df['product_name'].nunique()
    total_sellable_units = sellable_df['quantity_remaining'].sum()

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(f"""
        <div class="stat-card" style="border-top: 4px solid #3b82f6;">
            <div class="stat-label">Products Available</div>
            <div class="stat-value">{available_products_count} Items</div>
            <div class="stat-desc">{total_sellable_units} total sellable units</div>
        </div>
        """, unsafe_allow_html=True)
    with m2:
        st.markdown(f"""
        <div class="stat-card" style="border-top: 4px solid #10b981;">
            <div class="stat-label">🟢 Fresh & Safe</div>
            <div class="stat-value" style="color: #059669;">{green_count} Batches</div>
            <div class="stat-desc">&gt; 24h shelf life remaining</div>
        </div>
        """, unsafe_allow_html=True)
    with m3:
        st.markdown(f"""
        <div class="stat-card" style="border-top: 4px solid #f97316;">
            <div class="stat-label">🟠 Expiring Soon</div>
            <div class="stat-value" style="color: #ea580c;">{orange_count} Batches</div>
            <div class="stat-desc">Within 24h (Clearance priority)</div>
        </div>
        """, unsafe_allow_html=True)
    with m4:
        st.markdown(f"""
        <div class="stat-card" style="border-top: 4px solid #ef4444;">
            <div class="stat-label">🔴 Expired Stock</div>
            <div class="stat-value" style="color: #dc2626;">{red_count} Batches</div>
            <div class="stat-desc">Blocked from sale by worker</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Filtering Controls
    f_col1, f_col2, f_col3 = st.columns([1.5, 2, 1.5])
    with f_col1:
        categories = ["All Categories"] + sorted(df_active['category'].unique().tolist())
        selected_cat = st.selectbox("Filter Category:", categories)
    with f_col2:
        search_query = st.text_input("🔍 Search Food Item:", placeholder="e.g. Samosa, Chai, Rasgulla, Thali...")
    with f_col3:
        freshness_filter = st.selectbox(
            "Filter Freshness Status:",
            [
                "✨ All Newly Fresh Food (All 59 Items)",
                "Fresh & Expiring Soon (Sellable Only)",
                "🟢 Fresh Only (>24h)",
                "🟠 Expiring Soon (<24h Clearance)",
                "All Items (Including Expired Batches)",
                "🔴 Expired Only"
            ]
        )

    # Apply filters
    filtered_df = df_active.copy()
    if selected_cat != "All Categories":
        filtered_df = filtered_df[filtered_df['category'] == selected_cat]
    if search_query.strip():
        filtered_df = filtered_df[filtered_df['product_name'].str.contains(search_query.strip(), case=False, na=False)]
        
    if freshness_filter == "✨ All Newly Fresh Food (All 59 Items)":
        filtered_df = filtered_df[filtered_df['is_newly_fresh'] == True]
    elif freshness_filter == "Fresh & Expiring Soon (Sellable Only)":
        filtered_df = filtered_df[filtered_df['status_color'].isin(['Green', 'Orange'])]
    elif freshness_filter == "🟢 Fresh Only (>24h)":
        filtered_df = filtered_df[filtered_df['status_color'] == 'Green']
    elif freshness_filter == "🟠 Expiring Soon (<24h Clearance)":
        filtered_df = filtered_df[filtered_df['status_color'] == 'Orange']
    elif freshness_filter == "🔴 Expired Only":
        filtered_df = filtered_df[filtered_df['status_color'] == 'Red']

    st.caption(f"Showing **{len(filtered_df)}** batch records matching criteria. Products represented: **{filtered_df['product_name'].nunique()}** items.")

    # Render Product Cards in 3 Columns with App-Like Visual Styling
    if len(filtered_df) == 0:
        st.info("No items match the selected filter criteria.")
    else:
        cols = st.columns(3)
        for idx, row in filtered_df.reset_index(drop=True).iterrows():
            col = cols[idx % 3]
            with col:
                # Badge styling with exact time countdown
                if row['status_color'] == 'Green':
                    badge_html = f'<span class="badge-green">🟢 Fresh ({row["countdown"]})</span>'
                    action_txt = '<span style="color: #10b981; font-weight: 700;">✅ Available for Order</span>'
                    can_order = True
                elif row['status_color'] == 'Orange':
                    badge_html = f'<span class="badge-orange">🟠 Clearance ({row["countdown"]})</span>'
                    action_txt = '<span style="color: #ea580c; font-weight: 700;">⚡ Flash Clearance (Priority)</span>'
                    can_order = True
                else:
                    badge_html = f'<span class="badge-red">🔴 Expired ({row["countdown"]})</span>'
                    action_txt = '<span style="color: #dc2626; font-weight: 700;">🚫 Blocked (Food Safety Rule)</span>'
                    can_order = False
                
                source_badge = f'<span class="badge-fssai">🛡️ {row["source_type"]}</span>'
                food_icon = get_food_icon(row['product_name'])

                st.markdown(f"""
                <div class="food-app-card" style="border-left: 6px solid {'#10b981' if row['status_color']=='Green' else ('#f97316' if row['status_color']=='Orange' else '#ef4444')};">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <div style="display: flex; align-items: center; gap: 10px;">
                            <div class="food-avatar">{food_icon}</div>
                            <div>
                                <h4 style="margin: 0; font-size: 1.15rem; color: #0f172a; font-weight: 800;">{row['product_name']}</h4>
                                <span style="background: #f1f5f9; color: #475569; padding: 2px 7px; border-radius: 4px; font-size: 0.72rem; font-weight: 600;">{row['category']}</span>
                            </div>
                        </div>
                        <div class="food-price-badge">₹{row['selling_price']:.0f}</div>
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: center; margin: 10px 0 6px 0;">
                        <div>{badge_html} {source_badge}</div>
                    </div>
                    <div style="font-size: 0.82rem; color: #334155; line-height: 1.5; margin-top: 8px; background: #f8fafc; padding: 10px; border-radius: 10px; border: 1px solid #f1f5f9;">
                        <div style="display: flex; justify-content: space-between;">
                            <span>📦 <b>Units Remaining:</b> <span style="font-weight: 800; color: #0f172a;">{row['quantity_remaining']}</span> units</span>
                            <span>🏷️ <code>{row['lot_number']}</code></span>
                        </div>
                        <div style="margin-top: 6px; padding-top: 6px; border-top: 1px dashed #e2e8f0;">
                            <div>🕒 <b>Prepared:</b> <span style="color: #1e293b; font-weight: 600;">{row['mfg_formatted']}</span></div>
                            <div>⏰ <b>Expires:</b> <span style="color: {'#065f46' if row['status_color']=='Green' else ('#9a3412' if row['status_color']=='Orange' else '#991b1b')}; font-weight: 700;">{row['exp_formatted']}</span></div>
                            <div>⏳ <b>Freshness Window:</b> <span style="font-weight: 700; color: #0284c7;">{row['countdown']}</span></div>
                        </div>
                    </div>
                    <div style="margin-top: 8px; font-size: 0.8rem; text-align: right;">
                        {action_txt}
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                # Direct 1-Click Interactive Demo Order Button on Card!
                if can_order:
                    if st.button(f"🛒 Tap to Order 1x {row['product_name']} (₹{row['selling_price']:.0f})", key=f"quick_buy_{row['lot_number']}", use_container_width=True):
                        try:
                            c_conn = get_db_connection()
                            c_cur = c_conn.cursor()
                            c_now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            c_cur.execute("""
                            INSERT INTO sales (lot_number, quantity_sold, sale_timestamp, total_sale_amount)
                            VALUES (?, 1, ?, ?)
                            """, (row['lot_number'], c_now, float(row['selling_price'])))
                            c_cur.execute("""
                            UPDATE lots SET quantity_remaining = quantity_remaining - 1 WHERE lot_number = ?
                            """, (row['lot_number'],))
                            c_conn.commit()
                            c_conn.close()
                            st.toast(f"🎉 Order Confirmed! 1x {row['product_name']} (₹{row['selling_price']:.0f}) purchased. Inventory & Revenue updated live!", icon="✅")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error placing demo order: {e}")
                else:
                    st.button(f"🚫 Cannot Order (Food Past Expiry)", key=f"disabled_buy_{row['lot_number']}", disabled=True, use_container_width=True)

# =========================================================
# PORTAL 1: WORKER PORTAL (STAFF ONLY - PIN PROTECTED)
# =========================================================
elif "Worker Portal" in portal:
    st.markdown('<div class="section-title">👷 Worker Portal: Real-Time Stock & Sales Entry</div>', unsafe_allow_html=True)
    
    # PIN Authentication check
    if not st.session_state.get("worker_auth", False):
        st.info("🔒 **Worker & Operator Portal** — Restricted to canteen staff for incoming lots and sales intake.")
        pin_col1, pin_col2 = st.columns([1.6, 2])
        with pin_col1:
            with st.form("worker_login_form"):
                entered_pin = st.text_input("Enter Worker 4-Digit PIN (Default: 1234):", value="1234", type="password", key="worker_pin_input")
                w_submit = st.form_submit_button("🔓 Unlock Worker Portal", use_container_width=True)
                if w_submit:
                    if entered_pin.strip() == WORKER_PIN_DEFAULT:
                        st.session_state["worker_auth"] = True
                        st.success("Access Granted! Opening Worker Portal...")
                        st.rerun()
                    else:
                        st.error("Incorrect PIN. Please enter the valid staff PIN (Default: 1234).")
            
            # 1-Click Instant Demo Unlock
            if st.button("⚡ 1-Click Instant Demo Unlock", key="quick_worker_demo_unlock", use_container_width=True):
                st.session_state["worker_auth"] = True
                st.rerun()
        st.stop()
    else:
        # Worker Logged In Banner
        auth_col1, auth_col2 = st.columns([4, 1])
        with auth_col1:
            st.success("🔓 **Authenticated as Canteen Operator** — Changes save directly to the central record book.")
        with auth_col2:
            if st.button("🚪 Staff Log Out", use_container_width=True):
                st.session_state["worker_auth"] = False
                st.rerun()

    # 4 Sub-Tabs for Worker
    w_tab1, w_tab2, w_tab3, w_tab4 = st.tabs([
        "📥 1. New Lot (Incoming Delivery)",
        "🛒 2. Record Sale (FEFO Enforcement)",
        "➕ 3. Add New Product",
        "📋 4. Recent Entries Log"
    ])

    # --- Sub-tab 1: New Lot ---
    with w_tab1:
        st.subheader("Register Incoming Delivery Batch")
        st.caption("Enter new stock delivered to the canteen. Expiry date and batch code are calculated automatically.")
        
        conn = get_db_connection()
        df_p = pd.read_sql_query("SELECT id, name, category, shelf_life_days, cost_price, selling_price FROM products ORDER BY name ASC", conn)
        df_s = pd.read_sql_query("SELECT id, name FROM suppliers ORDER BY name ASC", conn)
        conn.close()
        
        # Product selector display formatting
        prod_options = {f"{row['name']} ({row['category']} - Shelf Life: {row['shelf_life_days']}d)": row for _, row in df_p.iterrows()}
        supp_options = {row['name']: row['id'] for _, row in df_s.iterrows()}
        
        with st.form("new_lot_form"):
            nl_c1, nl_c2 = st.columns(2)
            with nl_c1:
                selected_prod_label = st.selectbox("Select Product to Stock:", list(prod_options.keys()))
                sel_prod_row = prod_options[selected_prod_label]
                
                qty_rcv = st.number_input("Quantity Received (Units):", min_value=1, max_value=2000, value=30, step=1)
                selected_supplier_label = st.selectbox("Select Delivering Supplier:", list(supp_options.keys()))
                
            with nl_c2:
                mfg_date_input = st.date_input("Manufacturing Date:", value=today_date)
                mfg_time_input = st.time_input("Manufacturing Time:", value=datetime.datetime.now().time())
                rcv_date_input = st.date_input("Date Received in Canteen:", value=today_date)
                
                # Auto-calculate expiry timestamp with exact time
                mfg_dt_combined = datetime.datetime.combine(mfg_date_input, mfg_time_input)
                if int(sel_prod_row['shelf_life_days']) == 0:
                    computed_expiry_dt = datetime.datetime.combine(mfg_date_input, datetime.time(22, 0, 0))
                else:
                    computed_expiry_dt = mfg_dt_combined + datetime.timedelta(days=int(sel_prod_row['shelf_life_days']))
                    
                st.info(f"⏳ **Computed Expiry Timestamp:** `{computed_expiry_dt.strftime('%d %b %Y, %I:%M %p')}` (Shelf Life: {sel_prod_row['shelf_life_days']} days)")
                
                default_total_cost = round(qty_rcv * float(sel_prod_row['cost_price']), 2)
                total_paid_input = st.number_input("Total Purchase Cost (₹):", min_value=0.0, value=float(default_total_cost), step=10.0)

            # Auto Generate unique Lot ID preview
            with get_db_connection() as conn:
                cur = conn.cursor()
                cur.execute("SELECT lot_number FROM lots ORDER BY rowid DESC LIMIT 1")
                last_lot = cur.fetchone()
                if last_lot:
                    try:
                        last_num = int(last_lot[0].split("-")[1])
                        next_lot_id = f"LOT-{last_num + 1:04d}"
                    except Exception:
                        next_lot_id = f"LOT-{random.randint(1000, 9999)}"
                else:
                    next_lot_id = "LOT-0001"

            st.write(f"🏷️ **Assigned Lot Number:** `{next_lot_id}`")
            submit_lot = st.form_submit_button("💾 Save Delivery Lot to Central Database", use_container_width=True)
            
            if submit_lot:
                try:
                    conn = get_db_connection()
                    cur = conn.cursor()
                    cur.execute("""
                    INSERT INTO lots (lot_number, product_id, supplier_id, quantity_received, quantity_remaining, manufacturing_date, received_date, expiry_date, total_price_paid)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        next_lot_id,
                        int(sel_prod_row['id']),
                        int(supp_options[selected_supplier_label]),
                        int(qty_rcv),
                        int(qty_rcv),
                        mfg_dt_combined.strftime("%Y-%m-%d %H:%M:%S"),
                        datetime.datetime.combine(rcv_date_input, mfg_time_input).strftime("%Y-%m-%d %H:%M:%S"),
                        computed_expiry_dt.strftime("%Y-%m-%d %H:%M:%S"),
                        float(total_paid_input)
                    ))
                    conn.commit()
                    conn.close()
                    st.success(f"✅ Success! Lot `{next_lot_id}` for **{sel_prod_row['name']}** ({qty_rcv} units) has been recorded with exact expiry time `{computed_expiry_dt.strftime('%d %b %Y, %I:%M %p')}` and is immediately live on the consumer board.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error registering lot: {e}")

    # --- Sub-tab 2: Record Sale ---
    with w_tab2:
        st.subheader("Record Food Sale (FEFO Enforced)")
        st.caption("Sales must always be deducted from the oldest valid stock first (**First Expiry, First Out**). Expired stock cannot be sold.")
        
        conn = get_db_connection()
        df_all_prods = pd.read_sql_query("SELECT id, name, category, selling_price FROM products ORDER BY name ASC", conn)
        conn.close()
        
        sale_prod_dict = {row['name']: row for _, row in df_all_prods.iterrows()}
        selected_sale_prod_name = st.selectbox("1. Choose Food Product Sold:", list(sale_prod_dict.keys()), key="sale_prod_select")
        selected_sale_prod = sale_prod_dict[selected_sale_prod_name]
        
        # Fetch lots for this product with quantity_remaining > 0
        conn = get_db_connection()
        lots_query = """
        SELECT l.lot_number, l.quantity_remaining, l.manufacturing_date, l.expiry_date, s.name as supplier_name
        FROM lots l
        JOIN suppliers s ON l.supplier_id = s.id
        WHERE l.product_id = ? AND l.quantity_remaining > 0
        ORDER BY l.expiry_date ASC
        """
        df_product_lots = pd.read_sql_query(lots_query, conn, params=(int(selected_sale_prod['id']),))
        conn.close()
        
        if len(df_product_lots) == 0:
            st.warning(f"⚠️ No active lots in stock for **{selected_sale_prod_name}**. Please register an incoming delivery first.")
        else:
            # FEFO Lot Presentation
            st.markdown(f"**Available Batches for {selected_sale_prod_name} (FEFO Sorted):**")
            
            lot_choices = []
            fefo_recommended_lot = df_product_lots.iloc[0]['lot_number']
            
            for idx, lrow in df_product_lots.iterrows():
                c, lbl, tag, countdown = get_lot_status(lrow['expiry_date'])
                prefix = "⭐ [FEFO RECOMMENDED] " if idx == 0 and c != 'Red' else ""
                opt_str = f"{prefix}{lrow['lot_number']} | Exp: {format_lot_dt(lrow['expiry_date'])} ({lbl}) | Available: {lrow['quantity_remaining']} units"
                lot_choices.append((opt_str, lrow))
                
            selected_lot_tuple = st.selectbox(
                "2. Select Batch to Deduct Sale From:",
                lot_choices,
                format_func=lambda x: x[0],
                key="selected_sale_lot"
            )
            selected_lot_row = selected_lot_tuple[1]
            lot_color, lot_status_lbl, _, countdown_txt = get_lot_status(selected_lot_row['expiry_date'])
            
            # FEFO & Safety Validations
            is_lot_expired = (lot_color == "Red")
            if is_lot_expired:
                st.error(f"""
                🚫 **SALE BLOCKED — FOOD SAFETY VIOLATION!**
                Lot **`{selected_lot_row['lot_number']}`** expired on **{format_lot_dt(selected_lot_row['expiry_date'])}** ({countdown_txt}).
                FSSAI regulations prohibit selling expired food. This lot must be marked for disposal in the Wastage portal.
                """)
            else:
                if selected_lot_row['lot_number'] != fefo_recommended_lot:
                    st.warning(f"⚠️ **FEFO Warning:** You did not select the earliest expiring lot (`{fefo_recommended_lot}`). It is recommended to sell `{fefo_recommended_lot}` first to avoid food going to waste.")
                else:
                    st.success(f"✅ **FEFO Compliant:** You are selling from the earliest expiring fresh batch (`{selected_lot_row['lot_number']}`).")

            # Sale entry form
            with st.form("sale_entry_form"):
                sc1, sc2 = st.columns(2)
                with sc1:
                    max_available = int(selected_lot_row['quantity_remaining'])
                    qty_to_sell = st.number_input("Quantity to Sell (Units):", min_value=1, max_value=max(1, max_available), value=1, step=1)
                with sc2:
                    unit_price = float(selected_sale_prod['selling_price'])
                    total_sale_val = round(qty_to_sell * unit_price, 2)
                    st.write(f"💵 **Unit Price:** ₹{unit_price:.2f}")
                    st.write(f"🧾 **Total Bill Amount:** ₹{total_sale_val:.2f}")
                    
                confirm_sale_btn = st.form_submit_button(
                    "🛒 Complete Sale & Record Transaction",
                    disabled=is_lot_expired,
                    use_container_width=True
                )
                
                if confirm_sale_btn:
                    if is_lot_expired:
                        st.error("Cannot proceed: Selected lot is expired.")
                    elif qty_to_sell > max_available:
                        st.error(f"Cannot sell {qty_to_sell} units; only {max_available} remaining in lot `{selected_lot_row['lot_number']}`.")
                    else:
                        try:
                            conn = get_db_connection()
                            cur = conn.cursor()
                            # 1. Insert into sales
                            now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            cur.execute("""
                            INSERT INTO sales (lot_number, quantity_sold, sale_timestamp, total_sale_amount)
                            VALUES (?, ?, ?, ?)
                            """, (selected_lot_row['lot_number'], int(qty_to_sell), now_str, float(total_sale_val)))
                            
                            # 2. Deduct from lots
                            new_remaining = max_available - int(qty_to_sell)
                            cur.execute("""
                            UPDATE lots SET quantity_remaining = ? WHERE lot_number = ?
                            """, (new_remaining, selected_lot_row['lot_number']))
                            
                            conn.commit()
                            conn.close()
                            
                            st.success(f"🎉 Sale recorded! Sold **{qty_to_sell}x {selected_sale_prod_name}** for **₹{total_sale_val:.2f}**. Remaining in batch: **{new_remaining}** units.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to record sale: {e}")

    # --- Sub-tab 3: Add New Product ---
    with w_tab3:
        st.subheader("Add New Product to Canteen Catalog")
        st.caption("Register a brand-new menu item. Once saved, it will immediately be available for incoming deliveries.")
        
        with st.form("new_product_form"):
            np_c1, np_c2 = st.columns(2)
            with np_c1:
                new_prod_name = st.text_input("Product Name:", placeholder="e.g. Masala Dosa, Mango Shake...")
                new_prod_cat = st.selectbox("Category:", ["Sweets", "Dairy", "Snacks", "Beverages", "Meals", "Fruit", "Bakery", "Packaged"])
                new_shelf_life = st.number_input("Shelf Life in Days (0 = Same Day Consumption):", min_value=0, max_value=365, value=2, step=1)
            with np_c2:
                new_cost_price = st.number_input("Purchase / Cost Price (₹):", min_value=0.5, value=20.0, step=1.0)
                new_sell_price = st.number_input("Selling Price (₹):", min_value=0.5, value=35.0, step=1.0)
                new_source_type = st.selectbox("Shelf-Life Guidance Source:", ["Assumption", "FSSAI table"])
                
            submit_new_prod = st.form_submit_button("➕ Register Product in Record Book", use_container_width=True)
            if submit_new_prod:
                if not new_prod_name.strip():
                    st.error("Please enter a valid product name.")
                elif new_sell_price < new_cost_price:
                    st.warning("⚠️ Note: Selling price is less than cost price (selling at a loss).")
                else:
                    try:
                        conn = get_db_connection()
                        cur = conn.cursor()
                        cur.execute("""
                        INSERT INTO products (name, category, shelf_life_days, cost_price, selling_price, source_type)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """, (new_prod_name.strip(), new_prod_cat, int(new_shelf_life), float(new_cost_price), float(new_sell_price), new_source_type))
                        conn.commit()
                        conn.close()
                        
                        # Also update fssai_shelf_life.csv
                        try:
                            df_new_row = pd.DataFrame([{
                                "name": new_prod_name.strip(),
                                "category": new_prod_cat,
                                "shelf_life_days": int(new_shelf_life),
                                "cost_price": float(new_cost_price),
                                "selling_price": float(new_sell_price),
                                "source_type": new_source_type
                            }])
                            df_new_row.to_csv(CSV_PATH, mode='a', header=not os.path.exists(CSV_PATH), index=False)
                        except Exception:
                            pass
                            
                        st.success(f"✅ Product **{new_prod_name}** added successfully to the catalog!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error creating product: {e}")

    # --- Sub-tab 4: Recent Entries Log ---
    with w_tab4:
        st.subheader("Recent Entries & Audit Log")
        st.caption("Review recent lot entries and sales transactions to catch manual mistakes quickly.")
        
        conn = get_db_connection()
        df_recent_lots = pd.read_sql_query("""
        SELECT l.lot_number, p.name as product_name, s.name as supplier_name,
               l.quantity_received, l.quantity_remaining, l.manufacturing_date, l.expiry_date, l.total_price_paid
        FROM lots l
        JOIN products p ON l.product_id = p.id
        JOIN suppliers s ON l.supplier_id = s.id
        ORDER BY l.rowid DESC
        LIMIT 25
        """, conn)
        
        df_recent_sales = pd.read_sql_query("""
        SELECT s.id as receipt_id, s.lot_number, p.name as product_name,
               s.quantity_sold, s.total_sale_amount, s.sale_timestamp
        FROM sales s
        JOIN lots l ON s.lot_number = l.lot_number
        JOIN products p ON l.product_id = p.id
        ORDER BY s.id DESC
        LIMIT 25
        """, conn)
        conn.close()
        
        st.write("📦 **Latest 25 Incoming Delivery Lots:**")
        st.dataframe(df_recent_lots, use_container_width=True)
        
        st.write("🧾 **Latest 25 Sales Transactions:**")
        st.dataframe(df_recent_sales, use_container_width=True)


# =========================================================
# PORTAL 3: OWNER & ACCOUNTS PORTAL (PIN PROTECTED)
# =========================================================
elif "Owner" in portal:
    st.markdown('<div class="section-title">📊 Owner & Accounts Portal: Financial Intelligence & Wastage Control</div>', unsafe_allow_html=True)
    
    # PIN Authentication check
    if not st.session_state.get("owner_auth", False):
        st.info("🔒 **Canteen Owner & Auditor Suite** — Access sensitive profit margins, revenue charts, and accounting ledgers.")
        o_pin_col1, o_pin_col2 = st.columns([1.6, 2])
        with o_pin_col1:
            with st.form("owner_login_form"):
                entered_owner_pin = st.text_input("Enter Owner 4-Digit PIN (Default: 5678):", value="5678", type="password", key="owner_pin_input")
                submit_unlock = st.form_submit_button("🔓 Unlock Owner Portal", use_container_width=True)
                if submit_unlock:
                    if entered_owner_pin.strip() == OWNER_PIN_DEFAULT:
                        st.session_state["owner_auth"] = True
                        st.success("Access Granted! Opening Management Suite...")
                        st.rerun()
                    else:
                        st.error("Incorrect PIN. Please enter the valid owner PIN (Default: 5678).")
            
            # 1-Click Instant Demo Unlock
            if st.button("⚡ 1-Click Instant Demo Unlock", key="quick_owner_demo_unlock", use_container_width=True):
                st.session_state["owner_auth"] = True
                st.rerun()
        st.stop()
    else:
        # Owner Logged In Banner
        o_auth_col1, o_auth_col2 = st.columns([4, 1])
        with o_auth_col1:
            st.success("🔓 **Authenticated as Canteen Owner / Auditor**")
        with o_auth_col2:
            if st.button("🚪 Owner Log Out", use_container_width=True):
                st.session_state["owner_auth"] = False
                st.rerun()

    # Load master financial tables
    conn = get_db_connection()
    sales_df = pd.read_sql_query("""
    SELECT s.id, s.lot_number, s.quantity_sold, s.sale_timestamp, s.total_sale_amount,
           l.product_id, l.supplier_id, l.expiry_date,
           p.name as product_name, p.category, p.cost_price, p.selling_price
    FROM sales s
    JOIN lots l ON s.lot_number = l.lot_number
    JOIN products p ON l.product_id = p.id
    """, conn)
    
    lots_df = pd.read_sql_query("""
    SELECT l.lot_number, l.product_id, l.supplier_id, l.quantity_received, l.quantity_remaining,
           l.manufacturing_date, l.received_date, l.expiry_date, l.total_price_paid,
           p.name as product_name, p.category, p.cost_price, p.selling_price,
           s.name as supplier_name
    FROM lots l
    JOIN products p ON l.product_id = p.id
    JOIN suppliers s ON l.supplier_id = s.id
    """, conn)
    conn.close()

    # Calculate Top KPI Metrics
    # 1. Today's Revenue
    sales_df['sale_date'] = pd.to_datetime(sales_df['sale_timestamp']).dt.date
    today_sales_df = sales_df[sales_df['sale_date'] == today_date]
    today_revenue = today_sales_df['total_sale_amount'].sum() if len(today_sales_df) > 0 else 0.0

    # 2. Cumulative Revenue
    total_cumulative_revenue = sales_df['total_sale_amount'].sum()

    # 3. Gross Profit = Sales Revenue - Cost of Sold Items
    sales_df['cost_of_sold'] = sales_df['quantity_sold'] * sales_df['cost_price']
    total_cost_of_sold = sales_df['cost_of_sold'].sum()
    gross_profit = total_cumulative_revenue - total_cost_of_sold
    gross_margin_pct = (gross_profit / total_cumulative_revenue * 100) if total_cumulative_revenue > 0 else 0.0

    # 4. Value of Sellable Stock (at purchase cost)
    # Sellable = lots where expiry_date >= current time and quantity_remaining > 0
    now_ts = datetime.datetime.now()
    lots_df['expiry_dt'] = lots_df['expiry_date'].apply(parse_lot_datetime)
    sellable_stock_df = lots_df[(lots_df['expiry_dt'] >= now_ts) & (lots_df['quantity_remaining'] > 0)]
    value_of_sellable_stock = (sellable_stock_df['quantity_remaining'] * sellable_stock_df['cost_price']).sum()

    # 5. Money Lost to Expired Stock (Wastage Valuation)
    # Expired with unsold stock = expiry_date < current time and quantity_remaining > 0
    expired_stock_df = lots_df[(lots_df['expiry_dt'] < now_ts) & (lots_df['quantity_remaining'] > 0)]
    money_lost_to_wastage = (expired_stock_df['quantity_remaining'] * expired_stock_df['cost_price']).sum()

    # Render Top 5 KPI Metrics Bar
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        st.markdown(f"""
        <div class="stat-card" style="border-top: 4px solid #3b82f6;">
            <div class="stat-label">Today's Revenue</div>
            <div class="stat-value" style="color: #2563eb;">₹{today_revenue:,.0f}</div>
            <div class="stat-desc">{len(today_sales_df)} orders today</div>
        </div>
        """, unsafe_allow_html=True)
    with k2:
        st.markdown(f"""
        <div class="stat-card" style="border-top: 4px solid #10b981;">
            <div class="stat-label">Total Revenue</div>
            <div class="stat-value" style="color: #059669;">₹{total_cumulative_revenue:,.0f}</div>
            <div class="stat-desc">{len(sales_df):,} cumulative sales</div>
        </div>
        """, unsafe_allow_html=True)
    with k3:
        st.markdown(f"""
        <div class="stat-card" style="border-top: 4px solid #8b5cf6;">
            <div class="stat-label">Gross Profit</div>
            <div class="stat-value" style="color: #7c3aed;">₹{gross_profit:,.0f}</div>
            <div class="stat-desc">Margin: {gross_margin_pct:.1f}%</div>
        </div>
        """, unsafe_allow_html=True)
    with k4:
        st.markdown(f"""
        <div class="stat-card" style="border-top: 4px solid #06b6d4;">
            <div class="stat-label">Sellable Stock Value</div>
            <div class="stat-value" style="color: #0891b2;">₹{value_of_sellable_stock:,.0f}</div>
            <div class="stat-desc">At purchase cost</div>
        </div>
        """, unsafe_allow_html=True)
    with k5:
        st.markdown(f"""
        <div class="stat-card" style="border-top: 4px solid #ef4444;">
            <div class="stat-label">Expired Wastage Loss</div>
            <div class="stat-value" style="color: #dc2626;">₹{money_lost_to_wastage:,.0f}</div>
            <div class="stat-desc">{len(expired_stock_df)} expired lots</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Five Detailed Tabs
    o_tab1, o_tab2, o_tab3, o_tab4, o_tab5 = st.tabs([
        "📈 1. Revenue & Profit Trends",
        "🏆 2. Products & Categories",
        "📦 3. Live Inventory & Velocity",
        "⚠️ 4. Expiry & Wastage Audit",
        "🤝 5. Purchases, Suppliers & Exports"
    ])

    # --- TAB 1: REVENUE ---
    with o_tab1:
        st.subheader("Daily Revenue & Profitability Analysis")
        st.caption("Track how income, cost of goods, and gross profit evolve over the 75-day operational period.")
        
        # Aggregate daily sales
        daily_sales = sales_df.groupby('sale_date').agg(
            revenue=('total_sale_amount', 'sum'),
            cogs=('cost_of_sold', 'sum'),
            transactions=('id', 'count'),
            units_sold=('quantity_sold', 'sum')
        ).reset_index()
        daily_sales['gross_profit'] = daily_sales['revenue'] - daily_sales['cogs']
        daily_sales['sale_date_dt'] = pd.to_datetime(daily_sales['sale_date'])
        daily_sales = daily_sales.sort_values('sale_date_dt')

        # Date filter
        d_col1, d_col2 = st.columns([2, 1])
        with d_col1:
            timeframe = st.radio("Select View Horizon:", ["Last 14 Days", "Last 30 Days", "Full 75-Day History"], horizontal=True)
        if timeframe == "Last 14 Days":
            filtered_daily = daily_sales[daily_sales['sale_date_dt'] >= (pd.to_datetime(today_date) - pd.Timedelta(days=14))]
        elif timeframe == "Last 30 Days":
            filtered_daily = daily_sales[daily_sales['sale_date_dt'] >= (pd.to_datetime(today_date) - pd.Timedelta(days=30))]
        else:
            filtered_daily = daily_sales

        # Chart 1: Daily Revenue & Profit
        fig_rev = go.Figure()
        fig_rev.add_trace(go.Bar(
            x=filtered_daily['sale_date'],
            y=filtered_daily['revenue'],
            name="Daily Revenue",
            marker_color="#3b82f6"
        ))
        fig_rev.add_trace(go.Scatter(
            x=filtered_daily['sale_date'],
            y=filtered_daily['gross_profit'],
            name="Gross Profit",
            mode="lines+markers",
            line=dict(color="#10b981", width=3)
        ))
        fig_rev.update_layout(
            title="Daily Revenue vs. Gross Profit (₹)",
            xaxis_title="Date",
            yaxis_title="Amount (₹)",
            hovermode="x unified",
            template="plotly_white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_rev, use_container_width=True)

        # Chart 2: Cumulative Purchases vs Cumulative Sales
        # Aggregate purchases by received_date
        daily_purchases = lots_df.groupby('received_date')['total_price_paid'].sum().reset_index()
        daily_purchases.columns = ['date', 'purchase_amount']
        
        daily_rev_sub = daily_sales[['sale_date', 'revenue']].copy()
        daily_rev_sub.columns = ['date', 'revenue_amount']
        daily_rev_sub['date'] = daily_rev_sub['date'].astype(str)
        
        merged_cashflow = pd.merge(daily_purchases, daily_rev_sub, on='date', how='outer').fillna(0).sort_values('date')
        merged_cashflow['cum_purchases'] = merged_cashflow['purchase_amount'].cumsum()
        merged_cashflow['cum_revenue'] = merged_cashflow['revenue_amount'].cumsum()
        
        fig_cum = go.Figure()
        fig_cum.add_trace(go.Scatter(
            x=merged_cashflow['date'],
            y=merged_cashflow['cum_revenue'],
            name="Cumulative Sales Revenue",
            line=dict(color="#2563eb", width=3)
        ))
        fig_cum.add_trace(go.Scatter(
            x=merged_cashflow['date'],
            y=merged_cashflow['cum_purchases'],
            name="Cumulative Procurement Cost",
            line=dict(color="#f97316", width=2, dash="dash")
        ))
        fig_cum.update_layout(
            title="Cumulative Purchases vs. Cumulative Revenue (Break-Even & Growth)",
            xaxis_title="Timeline",
            yaxis_title="Cumulative Amount (₹)",
            template="plotly_white",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_cum, use_container_width=True)

    # --- TAB 2: PRODUCTS & CATEGORIES ---
    with o_tab2:
        st.subheader("Product Performance & Category Contributions")
        st.caption("Identify best-selling items, slow movers, and category revenue drivers.")
        
        # Product sales aggregation
        prod_perf = sales_df.groupby(['product_name', 'category']).agg(
            total_units_sold=('quantity_sold', 'sum'),
            total_revenue=('total_sale_amount', 'sum'),
            total_cost=('cost_of_sold', 'sum')
        ).reset_index()
        prod_perf['gross_profit'] = prod_perf['total_revenue'] - prod_perf['total_cost']
        prod_perf['profit_margin'] = (prod_perf['gross_profit'] / prod_perf['total_revenue'] * 100).round(1)

        p_col1, p_col2 = st.columns(2)
        with p_col1:
            # Top 10 Best Sellers
            top10 = prod_perf.sort_values('total_revenue', ascending=False).head(10)
            fig_top10 = px.bar(
                top10,
                x='total_revenue',
                y='product_name',
                orientation='h',
                color='category',
                title="Top 10 Best Performing Items by Revenue (₹)",
                labels={'total_revenue': 'Total Sales (₹)', 'product_name': 'Product'},
                template="plotly_white"
            )
            fig_top10.update_layout(yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig_top10, use_container_width=True)

        with p_col2:
            # Category Earnings Breakdown Donut
            cat_perf = prod_perf.groupby('category')['total_revenue'].sum().reset_index()
            fig_cat = px.pie(
                cat_perf,
                values='total_revenue',
                names='category',
                title="Category Share of Total Revenue",
                hole=0.45,
                template="plotly_white"
            )
            st.plotly_chart(fig_cat, use_container_width=True)

        st.markdown("---")
        b_col1, b_col2 = st.columns([1, 1.5])
        with b_col1:
            st.write("🐢 **Bottom 5 Slowest Moving Items:**")
            bottom5 = prod_perf.sort_values('total_units_sold', ascending=True).head(5)
            st.dataframe(bottom5[['product_name', 'category', 'total_units_sold', 'total_revenue']], use_container_width=True)
            
        with b_col2:
            st.write("📊 **Full Category Performance Summary:**")
            cat_summary = prod_perf.groupby('category').agg(
                total_units=('total_units_sold', 'sum'),
                revenue=('total_revenue', 'sum'),
                profit=('gross_profit', 'sum')
            ).reset_index()
            cat_summary['margin_%'] = (cat_summary['profit'] / cat_summary['revenue'] * 100).round(1)
            cat_summary = cat_summary.sort_values('revenue', ascending=False)
            st.dataframe(cat_summary, use_container_width=True)

    # --- TAB 3: INVENTORY ---
    with o_tab3:
        st.subheader("Live Shelf Valuation & Velocity")
        st.caption("Current inventory holding levels and daily depletion velocity.")
        
        # Shelf valuation by category
        holding_df = lots_df[lots_df['quantity_remaining'] > 0].copy()
        holding_df['holding_val_cost'] = holding_df['quantity_remaining'] * holding_df['cost_price']
        holding_df['holding_val_retail'] = holding_df['quantity_remaining'] * holding_df['selling_price']

        inv_col1, inv_col2 = st.columns(2)
        with inv_col1:
            cat_val = holding_df.groupby('category')['holding_val_cost'].sum().reset_index()
            fig_val = px.bar(
                cat_val,
                x='category',
                y='holding_val_cost',
                color='category',
                title="Current Holding Valuation by Category (at Cost ₹)",
                labels={'holding_val_cost': 'Valuation (₹)', 'category': 'Category'},
                template="plotly_white"
            )
            st.plotly_chart(fig_val, use_container_width=True)

        with inv_col2:
            # Daily stock depletion velocity
            fig_vel = px.line(
                daily_sales,
                x='sale_date',
                y='units_sold',
                title="Daily Stock Depletion Velocity (Units Sold per Day)",
                labels={'units_sold': 'Units Sold', 'sale_date': 'Date'},
                template="plotly_white",
                color_discrete_sequence=["#8b5cf6"]
            )
            st.plotly_chart(fig_vel, use_container_width=True)

        st.markdown("---")
        st.write("🔍 **Current Holding Stock by Product:**")
        prod_holding = holding_df.groupby(['product_name', 'category']).agg(
            remaining_units=('quantity_remaining', 'sum'),
            valuation_at_cost=('holding_val_cost', 'sum')
        ).reset_index().sort_values('remaining_units', ascending=False)
        st.dataframe(prod_holding, use_container_width=True)

    # --- TAB 4: EXPIRY & WASTAGE ---
    with o_tab4:
        st.subheader("Food Freshness, Expiry & Wastage Audit")
        st.caption("Audit expired inventory write-offs and identify batches requiring clearance discounts.")
        
        # Expiring within 24 hours (Orange lots)
        expiring_soon_lots = lots_df[
            (lots_df['expiry_dt'] >= now_ts) &
            (lots_df['expiry_dt'] <= (now_ts + datetime.timedelta(hours=24))) &
            (lots_df['quantity_remaining'] > 0)
        ].copy()
        expiring_soon_lots['potential_loss'] = expiring_soon_lots['quantity_remaining'] * expiring_soon_lots['cost_price']
        expiring_soon_lots['potential_revenue'] = expiring_soon_lots['quantity_remaining'] * expiring_soon_lots['selling_price']
        expiring_soon_lots['expiry_timestamp'] = expiring_soon_lots['expiry_date'].apply(format_lot_dt)
        
        # Expired lots with remaining stock (Red lots)
        expired_lots_df = lots_df[
            (lots_df['expiry_dt'] < now_ts) &
            (lots_df['quantity_remaining'] > 0)
        ].copy()
        expired_lots_df['monetary_loss'] = expired_lots_df['quantity_remaining'] * expired_lots_df['cost_price']
        expired_lots_df['expiry_timestamp'] = expired_lots_df['expiry_date'].apply(format_lot_dt)

        w1, w2 = st.columns(2)
        with w1:
            st.markdown(f"""
            <div style="background-color: #fff7ed; border-left: 4px solid #f97316; padding: 12px; border-radius: 8px;">
                <h4 style="margin: 0; color: #9a3412;">⚡ Clearance Action: Lots Expiring Within 24 Hours</h4>
                <p style="margin: 4px 0 0 0; font-size: 0.85rem; color: #7c2d12;">
                    <b>{len(expiring_soon_lots)}</b> lots are at risk of expiring today. 
                    Immediate flash clearance can salvage up to <b>₹{expiring_soon_lots['potential_revenue'].sum():,.2f}</b> in sales!
                </p>
            </div>
            """, unsafe_allow_html=True)
            if len(expiring_soon_lots) > 0:
                st.dataframe(
                    expiring_soon_lots[['lot_number', 'product_name', 'expiry_timestamp', 'quantity_remaining', 'potential_loss', 'potential_revenue']],
                    use_container_width=True
                )
            else:
                st.info("No lots expiring within the next 24 hours.")

        with w2:
            st.markdown(f"""
            <div style="background-color: #fef2f2; border-left: 4px solid #ef4444; padding: 12px; border-radius: 8px;">
                <h4 style="margin: 0; color: #991b1b;">🚫 Wastage Write-Off: Expired Unsold Batches</h4>
                <p style="margin: 4px 0 0 0; font-size: 0.85rem; color: #7f1d1d;">
                    <b>{len(expired_lots_df)}</b> lots passed expiry date and time with unsold stock.
                    Total financial loss from spoiled inventory: <b>₹{expired_lots_df['monetary_loss'].sum():,.2f}</b>.
                </p>
            </div>
            """, unsafe_allow_html=True)
            if len(expired_lots_df) > 0:
                st.dataframe(
                    expired_lots_df[['lot_number', 'product_name', 'expiry_timestamp', 'quantity_remaining', 'monetary_loss', 'supplier_name']],
                    use_container_width=True
                )
            else:
                st.success("Zero expired stock on shelf!")

        st.markdown("---")
        # Wastage breakdown by Category
        if len(expired_lots_df) > 0:
            c1, c2 = st.columns(2)
            with c1:
                wastage_by_cat = expired_lots_df.groupby('category')['monetary_loss'].sum().reset_index()
                fig_wcat = px.bar(
                    wastage_by_cat,
                    x='category',
                    y='monetary_loss',
                    color='category',
                    title="Money Lost to Wastage by Food Category (₹)",
                    labels={'monetary_loss': 'Loss (₹)', 'category': 'Category'},
                    template="plotly_white"
                )
                st.plotly_chart(fig_wcat, use_container_width=True)
            with c2:
                wastage_by_supp = expired_lots_df.groupby('supplier_name')['monetary_loss'].sum().reset_index()
                fig_wsupp = px.pie(
                    wastage_by_supp,
                    values='monetary_loss',
                    names='supplier_name',
                    title="Wastage Loss by Supplying Vendor",
                    hole=0.4,
                    template="plotly_white"
                )
                st.plotly_chart(fig_wsupp, use_container_width=True)

    # --- TAB 5: PURCHASES, SUPPLIERS & EXPORTS ---
    with o_tab5:
        st.subheader("Procurement, Vendor Analysis & Accounting Exports")
        st.caption("Review supplier expenditures and download complete CSV datasets for accounting.")
        
        # Supplier expenditure
        supp_perf = lots_df.groupby('supplier_name').agg(
            lots_delivered=('lot_number', 'count'),
            units_supplied=('quantity_received', 'sum'),
            total_expenditure=('total_price_paid', 'sum')
        ).reset_index().sort_values('total_expenditure', ascending=False)

        s_col1, s_col2 = st.columns([1.5, 1])
        with s_col1:
            fig_supp = px.bar(
                supp_perf,
                x='supplier_name',
                y='total_expenditure',
                color='supplier_name',
                title="Total Procurement Spend by Supplier (₹)",
                labels={'total_expenditure': 'Spend (₹)', 'supplier_name': 'Supplier'},
                template="plotly_white"
            )
            fig_supp.update_layout(showlegend=False)
            st.plotly_chart(fig_supp, use_container_width=True)
        with s_col2:
            st.write("📋 **Supplier Deliveries Table:**")
            st.dataframe(supp_perf, use_container_width=True)

        st.markdown("---")
        st.subheader("📥 Accounting Export Suite (CSV Downloads)")
        st.write("Export full canteen transaction history for external audits, spreadsheets, or accounting tools.")
        
        # Prepare CSV data
        lots_csv = lots_df.to_csv(index=False).encode('utf-8')
        sales_csv = sales_df.to_csv(index=False).encode('utf-8')
        
        conn = get_db_connection()
        prod_master_df = pd.read_sql_query("SELECT * FROM products", conn)
        conn.close()
        prod_csv = prod_master_df.to_csv(index=False).encode('utf-8')
        
        exp_col1, exp_col2, exp_col3 = st.columns(3)
        with exp_col1:
            st.download_button(
                label="📄 Download Lots Master Dataset (CSV)",
                data=lots_csv,
                file_name="canteen_lots_master.csv",
                mime="text/csv",
                use_container_width=True
            )
        with exp_col2:
            st.download_button(
                label="📊 Download Full Sales Transactions (CSV)",
                data=sales_csv,
                file_name="canteen_sales_records.csv",
                mime="text/csv",
                use_container_width=True
            )
        with exp_col3:
            st.download_button(
                label="📑 Download FSSAI Product Catalog (CSV)",
                data=prod_csv,
                file_name="fssai_products_catalog.csv",
                mime="text/csv",
                use_container_width=True
            )

        st.markdown("---")
        st.subheader("⚙️ System Management & Database Re-seeding")
        st.caption("Need a fresh clean slate for demonstration? You can re-generate the sample dataset with 55+ items, 500 lots, and ~3,150 sales.")
        
        if st.checkbox("Enable Danger Zone: Reset and Re-seed Database"):
            if st.button("⚠️ Wipe Database & Re-generate Fresh Sample Data", type="primary"):
                seed_sample_database()
                st.success("Database has been reset and newly populated with sample data!")
                st.rerun()

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #94a3b8; font-size: 0.8rem;">
    Smart Canteen Food Inventory & Shelf-Life Management System • Built with Streamlit, SQLite & Plotly • FSSAI Food Freshness Standards
</div>
""", unsafe_allow_html=True)
