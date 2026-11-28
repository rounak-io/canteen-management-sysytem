# 🍱 Smart Canteen Food Inventory & Shelf-Life Management System

A production-ready, single-file Python web application built using **Streamlit**, backed by a local **SQLite** database (`canteen.db`), for intelligent canteen inventory control, automated shelf-life computation, First Expiry First Out (FEFO) sales tracking, and financial intelligence.

---

## 🏛️ Architectural Core: "One Record Book, Three Windows"

Data is recorded **once** by canteen workers into a single central SQLite database (`canteen.db`). All consumer public displays and owner financial dashboards synchronize instantly in real-time.

```
                  ┌───────────────────────────────┐
                  │   Central SQLite Database     │
                  │        (canteen.db)           │
                  └──────────────┬────────────────┘
                                 │
     ┌───────────────────────────┼───────────────────────────┐
     ▼                           ▼                           ▼
┌──────────────┐          ┌──────────────┐          ┌────────────────┐
│ Worker Window│          │Consumer Board│          │  Owner Window  │
│(Staff Entry) │          │(Live Notice) │          │  (Audit Suite) │
│  PIN: 1234   │          │   Public     │          │   PIN: 5678    │
└──────────────┘          └──────────────┘          └────────────────┘
```

---

## 🚀 Portals & Features

### 1. 👷 Worker Portal (PIN Protected: `1234`)
* **Incoming Lot Registration:** Select product, enter quantity, choose supplier, and set manufacturing date. The system automatically calculates the expiry date from official shelf-life data and creates a unique lot identifier (`LOT-XXXX`).
* **Sale Recording with FEFO Enforcement:** Batches are listed strictly sorted by earliest expiry date (**First Expiry, First Out**).
  * **Food Safety Block:** Sales of expired lots (🔴 Red) are blocked with a clear warning alert.
  * **Stock Verification:** Blocks orders exceeding the batch's remaining stock.
* **Add New Product:** Register new items into the canteen menu with category, shelf life (days), purchase cost, and selling price.
* **Audit & Entries Log:** Recent 25 delivery lots and recent 25 sales transactions for rapid mistake detection.

### 2. 📢 Consumer Portal (Public Notice Board, No PIN)
* **Auto-Refreshing Live Board:** Automatically updates every 5 seconds or via the manual refresh button.
* **Top Counters:** Active products available, 🟢 Fresh batches, 🟠 Expiring soon batches, and 🔴 Expired batches.
* **Interactive Filtering:** Filter by Category (Sweets, Dairy, Snacks, Beverages, Meals, Fruit), Name search, or Freshness status.
* **Dynamic Color-Coded Product Cards:**
  * 🟢 **Green (Fresh):** Greater than 1 day of shelf life remaining.
  * 🟠 **Orange (Expiring Soon):** Expires today or tomorrow (flagged for clearance).
  * 🔴 **Red (Expired):** Past expiry date (marked unavailable, worker sales blocked).

### 3. 📊 Owner & Accounts Portal (PIN Protected: `5678`)
* **Top Summary KPI Cards:**
  1. Today's Revenue (₹)
  2. Total Cumulative Revenue (₹)
  3. Gross Profit (₹) & Margin %
  4. Value of Sellable Stock (₹ at purchase cost)
  5. Money Lost to Expired Stock (₹ Wastage valuation)
* **Five Deep-Dive Analytical Tabs:**
  1. **Revenue:** Daily revenue vs. gross profit interactive Plotly charts, cumulative procurement vs. sales cash flow.
  2. **Products & Categories:** Top 10 best sellers, bottom 5 slow movers, and category revenue share donut chart.
  3. **Inventory:** Shelf valuation by category and daily stock depletion rate.
  4. **Expiry & Wastage:** Lots expiring within 24–48 hours (clearance alerts) and total financial loss from expired stock.
  5. **Purchases & Suppliers:** Supplier spend breakdown, delivery volume, and full CSV dataset download buttons.

---

## 🧪 Built-In Sample Data Generator

On first launch, if `canteen.db` is empty or absent, the app automatically generates:
* **59 Products** across 6 categories incorporating official FSSAI standards:
  * *Very Short (0 Days):* Kalakand, Masala Chai, Thali, Chole Bhature, etc.
  * *Short (2 Days):* Rasgulla, Ras Malai, Rabri, Cham Cham, Fresh Milk, etc.
  * *Medium Short (4 Days):* Milk Cake, Mathura Peda, Boondi Ladoo, Curd, etc.
  * *Very Long (30–60 Days):* Besan Ladoo, Karachi Halwa, Gajak, Chikki, Butter, etc.
* **8 Suppliers:** Daily Dairy Co-operative, Halwai Heritage Sweets, Royal Confectionery & Bakes, etc.
* **500 Delivery Lots** spanning ~75 days to create a rich mix of Green, Orange, and Red batches.
* **~3,150 Sales Records** with realistic transaction timings and amounts.
* **`fssai_shelf_life.csv`** export catalog.

---

## 💻 Running the Application

### Command Line:
```bash
streamlit run app.py
```
Or double-click `run.bat` on Windows.
The application will launch on `http://localhost:8501`.
