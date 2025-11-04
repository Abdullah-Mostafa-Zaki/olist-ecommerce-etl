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

| CSV File                              | Description                                         |
| ------------------------------------- | --------------------------------------------------- |
| olist_customers_dataset.csv           | Customer information (IDs, locations)               |
| olist_geolocation_dataset.csv         | ZIP code geolocation data (latitude/longitude)      |
| olist_order_items_dataset.csv         | Items included in each order                        |
| olist_order_payments_dataset.csv      | Payment details per order                           |
| olist_order_reviews_dataset.csv       | Customer reviews and ratings                        |
| olist_orders_dataset.csv              | Main order information (timestamps, status)         |
| olist_products_dataset.csv            | Product details (category, weight, dimensions)      |
| olist_sellers_dataset.csv             | Seller information (location, ID)                   |
| product_category_name_translation.csv | Translation of Portuguese category names to English |

---

## ⚙️ Tech Stack

| Component          | Technology                                             |
| ------------------ | ------------------------------------------------------ |
| Database           | Microsoft SQL Server                                   |
| Programming        | Python 3 (pandas, pyodbc, schedule, requests, logging) |
| API Framework      | Flask                                                  |
| Data Visualization | Power BI                                               |
| Version Control    | Git & GitHub                                           |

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

| Table                        | Main Checks                                                               |
| ---------------------------- | ------------------------------------------------------------------------- |
| Product Category Translation | Remove duplicates, handle nulls, ensure valid category names              |
| Customers                    | Validate IDs, check required fields, standardize text, verify state codes |
| Geolocation                  | Validate lat/lng ranges, remove invalid coordinates                       |
| Sellers                      | Ensure unique seller IDs, log missing or null fields                      |
| Products                     | Apply SCD2 logic, validate translations                                   |
| Orders                       | Ensure valid timestamps, check delivery and purchase logic                |
| Order Items                  | Validate FKs, numeric ranges, remove invalid entries                      |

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

Before running the API, make sure to **update your dataset path** inside the file:

- **In `api.py` → Lines 9 & 10:**  
  Replace the file paths with the correct local path to your dataset folder.

Then start the API:

```bash
python api.py
```

Server runs on:  
`http://127.0.0.1:5000`

## 3. Run the ETL Script

Before running, also **update your dataset path**:

- **In `ETL_pipeline_Final.py` → Line 23:**  
  Change it to your local dataset directory path.

Then execute:

```bash
python ETL_pipeline_Final.py
```

## 4. Monitor Logs

Progress and data quality reports will appear in the console or log file.

✅ Once complete, all cleaned and transformed data will be available in **SQL Server**, ready for analysis in **Power BI**.

---

# 📊 Power BI Dashboard

## Steps

1. Open `dashboard.pbix` in Power BI Desktop.
2. Connect to SQL Server using your credentials.
3. Refresh data to ensure synchronization.
4. View and interact with visual insights.

## Sample KPIs

- Total Revenue
- Total Customers

---

# 📈 Key Insights

Below are three of the most insightful visuals from the Power BI dashboard, highlighting customer behavior, seller performance, and delivery efficiency across the Olist marketplace.

---

### 🟩 **1. Revenue per Month (Sales Trend)**

![Revenue per Month](./images/image1.png)

**Insight:**  
This line chart shows a clear **seasonal sales pattern**, with noticeable peaks around **mid-year (June–August)**.  
The upward movement during these months reflects higher customer activity — likely tied to seasonal promotions or holidays — followed by a dip toward year-end.  
It provides a quick snapshot of **revenue stability and growth trends** over time.

---

### 🟦 **2. Sellers Revenue vs Number of Orders (Performance Distribution)**

![Sellers Revenue vs Number of Orders](./images/image2.png)

**Insight:**  
Each bubble represents a seller.  
The chart reveals a **long-tail distribution** typical of marketplaces — a few sellers generate very high revenue (top-right), while most maintain smaller, consistent sales (bottom-left).  
This visualization emphasizes the **diversity in seller performance** and identifies potential top performers.

---

### 🟨 **3. Payment Types (Customer Behavior)**

![Payment Types](./images/image3.png)

**Insight:**  
The majority of Olist’s transactions — about **74%** — are paid via **credit card**, followed by **boleto (19%)** and **vouchers (5%)**.  
This highlights customers’ strong reliance on digital payments and provides insight into Olist’s **trusted payment infrastructure**.

---

# 💡 Strategic Suggestions

- **Marketing:** Focus campaigns around mid-year sales spikes.
- **Seller Growth:** Identify top-performing sellers for best-practice sharing.
- **Finance:** Strengthen card partnerships; maintain boleto for inclusivity.
- **Operations:** Continue investing in reliable delivery and after-sale processes.
