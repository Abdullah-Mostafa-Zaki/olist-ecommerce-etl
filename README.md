# 🛒 E-Commerce Data Integration & Visualization Project

## 📘 Project Overview
This project implements a complete data engineering and analytics pipeline for an **E-Commerce system** using the **Olist dataset**.  
It covers all stages of the data lifecycle — from data ingestion, cleaning, and database integration to **API development** and **visualization in Power BI**.  
The goal is to create a reliable and automated data pipeline that ensures **data consistency**, enables smooth reporting, and provides valuable business insights.

---

## 🏗️ Project Architecture

### Main Components
1. **SQL Server Database** – Stores all cleaned and transformed Olist data.  
2. **Python ETL Pipelines** – Automate extraction, transformation, and loading.  
3. **REST API** – Provides access to raw Payment and Review data in JSON format.  
4. **Power BI Dashboard** – Visualizes KPIs, trends, and insights.  
5. **Error Handling & Logging** – Monitors and reports data quality issues.

---

## 📦 Dataset Description

The project uses the **Olist E-Commerce Dataset**, which contains information about customer orders, payments, reviews, sellers, and products.

| CSV File | Description |
|-----------|-------------|
| olist_customers_dataset.csv | Customer information (IDs, locations) |
| olist_geolocation_dataset.csv | ZIP code geolocation data (latitude/longitude) |
| olist_order_items_dataset.csv | Items included in each order |
| olist_order_payments_dataset.csv | Payment details per order |
| olist_order_reviews_dataset.csv | Customer reviews and ratings |
| olist_orders_dataset.csv | Main order information (timestamps, status) |
| olist_products_dataset.csv | Product details (category, weight, dimensions) |
| olist_sellers_dataset.csv | Seller information (location, ID) |
| product_category_name_translation.csv | Translation of Portuguese category names to English |

---

## ⚙️ Tech Stack

| Component | Technology |
|------------|-------------|
| Database | Microsoft SQL Server |
| Programming | Python 3 (pandas, pyodbc, schedule, requests, logging) |
| API Framework | Flask |
| Data Visualization | Power BI |
| Version Control | Git & GitHub |

---

## 🗄️ Database Design & Setup

- **Database:** `gp`
- **Main Tables:** Customers, Orders, Products, Sellers, Order_Items, Order_Payments, Order_Reviews, Geolocation, Product_Category_Translation  
- **Error & Log Tables:** Track invalid data and logical inconsistencies  
- **Soft Deletion:** Implemented via `isDeleted` column  
- **SCD Type 2:** Used in Products table to preserve historical changes  

### Connection String
```python
CONN_STR = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=gp;"
    "Trusted_Connection=yes;"
)
```
### 🧰 Setup

## 1. Open SQL Server Management Studio (SSMS)

Create the database:

```sql
CREATE DATABASE gp;
```

## 2. Run the ETL Script

```bash
python ETL.py
```

This script will:

- Automatically create tables  
- Load CSV data  
- Insert valid records and log errors  

---

# 🧹 Data Cleaning & Quality Assurance

Each dataset is validated and cleaned during the **Transform** phase:

| Table | Main Checks |
|-------|--------------|
| Product Category Translation | Remove duplicates, handle nulls, ensure valid category names |
| Customers | Validate IDs, check required fields, standardize text, verify state codes |
| Geolocation | Validate lat/lng ranges, remove invalid coordinates |
| Sellers | Ensure unique seller IDs, log missing or null fields |
| Products | Apply SCD2 logic, validate translations |
| Orders | Ensure valid timestamps, check delivery and purchase logic |
| Order Items | Validate FKs, numeric ranges, remove invalid entries |

✅ **Outcome:**  
All inconsistencies (duplicates, nulls, invalid logic) are logged into **ErrorTables** or **UnlogicalLog** for transparency.

---

# ⚙️ ETL Pipeline

The `run_et_pipeline()` function is **idempotent**, meaning it can run multiple times safely.

## Workflow

1. **Connect & Create Tables** – Verifies SQL structure.  
2. **Extract** – Reads CSVs and fetches data from `/payment` and `/reviews` endpoints.  
3. **Transform** – Cleans, validates, applies referential integrity, SCD2, and soft deletions.  
4. **Load** – Inserts/updates SQL Server tables.  
5. **Logging** – Writes progress and errors to log files.  
6. **Cleanup** – Closes all connections safely.  

---

# 🌐 REST API (`api.py`)

Provides endpoints to serve data for ETL and testing.

## Frameworks

- Flask  
- Flask-Caching  
- Pandas  
- Logging  

## Endpoints

### `/payment`

Returns payment records.

**GET**

```
http://127.0.0.1:5000/payment
```

**Sample Response:**

```json
[
  {
    "order_id": "e481f51cbdc54678b7cc49136f2d6af7",
    "payment_type": "credit_card",
    "payment_value": 99.9
  }
]
```

### `/reviews`

Returns customer reviews, with optional filtering by score.

**GET**

```
http://127.0.0.1:5000/reviews?score=5
```

**Sample Response:**

```json
[
  {
    "review_id": "7bc2406110b926393aa56f80a40eba40",
    "order_id": "e481f51cbdc54678b7cc49136f2d6af7",
    "review_score": 5
  }
]
```

---

# 🚀 How to Run the Project

## 1. Install Dependencies

```bash
pip install -r requirements.txt
```

## 2. Run the API

```bash
python api.py
```

Server runs on:  
`http://127.0.0.1:5000`

## 3. Run the ETL Script

```bash
python ETL.py
```

## 4. Monitor Logs

Progress and data quality reports appear in the console or log file.

✅ Once complete, all cleaned and transformed data will be available in **SQL Server**, ready for analysis in **Power BI**.

---

# 📊 Power BI Dashboard

## Steps

1. Open `dashboard/report.pbix` in Power BI Desktop.  
2. Connect to SQL Server using your credentials.  
3. Refresh data to ensure synchronization.  
4. View and interact with visual insights.  

## Sample KPIs

- Total Transactions & Revenue  
- Average Review Score per Seller  
- Product Performance Over Time  
- Seller Activity & Soft Deletion Trends
---

# 📈 Key Insights

## 1. **Steady Growth**
Revenue showed consistent growth over three years, peaking in **November 2017**. However, a decline in **August–September 2018** suggests potential seasonal or operational factors worth deeper analysis.

## 2. **Customer Engagement**
The platform demonstrates strong customer satisfaction, with **96K unique customers** and an **average review score of 4.09** across all categories.

## 3. **Seller Network**
A broad and diverse base of **3,095 sellers** across Brazil supports a wide range of product offerings and market resilience.

## 4. **Category & Regional Insights**
- *“Bed Bath and Table”* dominates total orders, while *“Health Beauty”* and *“Watches Gift”* lead in overall revenue.  
- **São Paulo**, **Minas Gerais**, and **Paraná** are top-performing states in both orders and revenue generation.

## 5. **Operational Performance**
- **93.23%** of orders are delivered on time, contributing to high customer satisfaction.  
- **97.34%** of all orders are successfully completed, leaving room for optimization of canceled or delayed orders.
"""
# 💡 Strategic Suggestions

## 1. **Uncover the Dips**
Let's dive into the reasons behind the noticeable revenue drop in **August and September 2018**.  
By understanding the triggers, we can steer clear of such dips in the future and ensure steady growth.

## 2. **Nurture Categories**
Give extra attention to categories that might not be performing as well.  
Through focused marketing efforts and engaging campaigns, we can bring them back into the spotlight and boost their performance.

## 3. **Empower Reviews**
Encourage customers to share their experiences through reviews.  
This will enhance credibility across categories and build a stronger sense of trust with our customer base.

## 4. **Expand Horizons**
Explore new regions where we’re not yet prominent.  
By reaching untapped markets, we can broaden our reach and build a fresh, loyal customer base.

## 5. **Weekend Adventure**
Leverage the different rhythm of weekend purchasing behavior.  
Create weekend-specific promotions to capitalize on this trend and maximize engagement during peak leisure times.
"""
