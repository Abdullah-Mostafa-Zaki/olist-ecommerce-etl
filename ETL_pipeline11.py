import os
import sys
import pyodbc
import json
import logging
from datetime import datetime
from typing import Optional, Dict
import pandas as pd
import requests
import numpy as np

# --------------------------------
# CONFIG
# --------------------------------
BASE_DIR =r"E:\downloads\Ecommerce Dataset\Ecommerce Dataset"
REPORT_DIR = os.path.join(BASE_DIR, "reports")
ERROR_DIR = os.path.join(REPORT_DIR, "errors")
CLEANED_DIR = os.path.join(REPORT_DIR, "cleaned")

os.makedirs(REPORT_DIR, exist_ok=True)
os.makedirs(ERROR_DIR, exist_ok=True)
os.makedirs(CLEANED_DIR, exist_ok=True)

CSV_PATHS = {
    "customers": os.path.join(BASE_DIR, "olist_customers_dataset.csv"),
    "geolocation": os.path.join(BASE_DIR, "olist_geolocation_dataset.csv"),
    "order_items": os.path.join(BASE_DIR, "olist_order_items_dataset.csv"),
    "orders": os.path.join(BASE_DIR, "olist_orders_dataset.csv"),
    "products": os.path.join(BASE_DIR, "olist_products_dataset.csv"),
    "sellers": os.path.join(BASE_DIR, "olist_sellers_dataset.csv"),
    "category_translation": os.path.join(BASE_DIR, "product_category_name_translation.csv"),
}

API_URLS = {
    "payment": "http://127.0.0.1:5000/payment",
    "reviews": "http://127.0.0.1:5000/reviews"
}

CONN_STR = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=LAPTOP-PD0BF80B;"
    "DATABASE=gp;"
    "Trusted_Connection=yes;"
)



CREATE_TABLES_SQL = [
    
    # -------------------- Main Tables --------------------
    """
    IF OBJECT_ID('Order_payments', 'U') IS NULL
    CREATE TABLE Order_payments (
        order_id VARCHAR(50),
        payment_sequential INT,
        payment_type VARCHAR(50),
        payment_installments INT,
        payment_value DECIMAL(10,2),
        PRIMARY KEY (order_id, payment_sequential)
    );
    """,
    """
    IF OBJECT_ID('Order_reviews', 'U') IS NULL
    CREATE TABLE Order_reviews (
        review_id VARCHAR(50) PRIMARY KEY,
        order_id VARCHAR(50),
        review_score INT,
        review_comment_title VARCHAR(255),
        review_comment_message VARCHAR(MAX),
        review_creation_date DATETIME,
        review_answer_timestamp DATETIME
    );
    ""","""
    IF OBJECT_ID('Products', 'U') IS NULL
CREATE TABLE Products (
    product_id VARCHAR(50),
    product_category_name VARCHAR(100),
    product_name_lenght INT,
    product_description_lenght INT,
    product_photos_qty INT,
    product_weight_g INT,
    product_length_cm INT,
    product_height_cm INT,
    product_width_cm INT,
    valid_from DATETIME DEFAULT GETDATE(),
    valid_to DATETIME NULL,
    is_current BIT DEFAULT 1,
    PRIMARY KEY (product_id, valid_from)
);
""",
    # """
    # IF OBJECT_ID('Products', 'U') IS NULL
    # CREATE TABLE Products (
    #     product_id VARCHAR(50) PRIMARY KEY,
    #     product_category_name VARCHAR(100),
    #     product_name_lenght INT,
    #     product_description_lenght INT,
    #     product_photos_qty INT,
    #     product_weight_g INT,
    #     product_length_cm INT,
    #     product_height_cm INT,
    #     product_width_cm INT
    # );
    # """,
    """
    IF OBJECT_ID('Sellers', 'U') IS NULL
    CREATE TABLE Sellers (
        seller_id VARCHAR(50) PRIMARY KEY,
        seller_zip_code_prefix VARCHAR(20),
        seller_city VARCHAR(100),
        seller_state CHAR(2)
    );
    """,
    """
    IF OBJECT_ID('Product_category_name_translation', 'U') IS NULL
    CREATE TABLE Product_category_name_translation (
        product_category_name VARCHAR(100) PRIMARY KEY,
        product_category_name_english VARCHAR(100)
    );
    """,
    """
    IF OBJECT_ID('Order_items', 'U') IS NULL
    CREATE TABLE Order_items (
        order_id VARCHAR(50),
        order_item_id INT,
        product_id VARCHAR(50),
        seller_id VARCHAR(50),
        shipping_limit_date DATETIME,
        price DECIMAL(10,2),
        freight_value DECIMAL(10,2),
        PRIMARY KEY (order_id, order_item_id)
    );
    """,
    """
    IF OBJECT_ID('Orders', 'U') IS NULL
    CREATE TABLE Orders (
        order_id VARCHAR(50) PRIMARY KEY,
        customer_id VARCHAR(50),
        order_status VARCHAR(50),
        order_purchase_timestamp DATETIME,
        order_approved_at DATETIME,
        order_delivered_carrier_date DATETIME,
        order_delivered_customer_date DATETIME,
        order_estimated_delivery_date DATETIME
    );
    """,
    """
    IF OBJECT_ID('Geolocation', 'U') IS NULL
    CREATE TABLE Geolocation (
        geolocation_zip_code_prefix INT,
        geolocation_lat DECIMAL(10,8),
        geolocation_lng DECIMAL(11,8),
        geolocation_city VARCHAR(100),
        geolocation_state CHAR(2)
    );
    """,
    """
    IF OBJECT_ID('Customers', 'U') IS NULL
    CREATE TABLE Customers (
        customer_id VARCHAR(50) PRIMARY KEY,
        customer_unique_id VARCHAR(50),
        customer_zip_code_prefix INT,
        customer_city VARCHAR(100),
        customer_state CHAR(2)
    );
    """,

    # -------------------- Error Tables --------------------
    """
    IF OBJECT_ID('Customers_Error', 'U') IS NULL
    CREATE TABLE Customers_Error (
        ErrorID INT IDENTITY(1,1) PRIMARY KEY,
        customer_id VARCHAR(50),
        customer_unique_id VARCHAR(50),
        customer_zip_code_prefix INT,
        customer_city VARCHAR(100),
        customer_state CHAR(2),
        ErrorMessage VARCHAR(MAX),
        LoadTimestamp DATETIME DEFAULT GETDATE()
    );
    """,
    """
    IF OBJECT_ID('Geolocation_Error', 'U') IS NULL
    CREATE TABLE Geolocation_Error (
        ErrorID INT IDENTITY(1,1) PRIMARY KEY,
        geolocation_zip_code_prefix INT,
        geolocation_lat DECIMAL(10,8),
        geolocation_lng DECIMAL(11,8),
        geolocation_city VARCHAR(100),
        geolocation_state CHAR(2),
        ErrorMessage VARCHAR(MAX),
        LoadTimestamp DATETIME DEFAULT GETDATE()
    );
    """,
    """
    IF OBJECT_ID('Orders_Error', 'U') IS NULL
    CREATE TABLE Orders_Error (
        ErrorID INT IDENTITY(1,1) PRIMARY KEY,
        order_id VARCHAR(50),
        customer_id VARCHAR(50),
        order_status VARCHAR(50),
        order_purchase_timestamp DATETIME,
        order_approved_at DATETIME,
        order_delivered_carrier_date DATETIME,
        order_delivered_customer_date DATETIME,
        order_estimated_delivery_date DATETIME,
        ErrorMessage VARCHAR(MAX),
        LoadTimestamp DATETIME DEFAULT GETDATE()
    );
    """,
    """
    IF OBJECT_ID('Order_items_Error', 'U') IS NULL
    CREATE TABLE Order_items_Error (
        ErrorID INT IDENTITY(1,1) PRIMARY KEY,
        order_id VARCHAR(50),
        order_item_id INT,
        product_id VARCHAR(50),
        seller_id VARCHAR(50),
        shipping_limit_date DATETIME,
        price DECIMAL(10,2),
        freight_value DECIMAL(10,2),
        ErrorMessage VARCHAR(MAX),
        LoadTimestamp DATETIME DEFAULT GETDATE()
    );
    """,
    """
    IF OBJECT_ID('Product_category_name_translation_Error', 'U') IS NULL
    CREATE TABLE Product_category_name_translation_Error (
        ErrorID INT IDENTITY(1,1) PRIMARY KEY,
        product_category_name VARCHAR(100),
        product_category_name_english VARCHAR(100),
        ErrorMessage VARCHAR(MAX),
        LoadTimestamp DATETIME DEFAULT GETDATE()
    );
    """,
    """
    IF OBJECT_ID('Sellers_Error', 'U') IS NULL
    CREATE TABLE Sellers_Error (
        ErrorID INT IDENTITY(1,1) PRIMARY KEY,
        seller_id VARCHAR(50),
        seller_zip_code_prefix VARCHAR(20),
        seller_city VARCHAR(100),
        seller_state CHAR(2),
        ErrorMessage VARCHAR(MAX),
        LoadTimestamp DATETIME DEFAULT GETDATE()
    );
    """,
    """
    IF OBJECT_ID('Products_Error', 'U') IS NULL
    CREATE TABLE Products_Error (
        ErrorID INT IDENTITY(1,1) PRIMARY KEY,
        product_id VARCHAR(50),
        product_category_name VARCHAR(100),
        product_name_lenght INT,
        product_description_lenght INT,
        product_photos_qty INT,
        product_weight_g INT,
        product_length_cm INT,
        product_height_cm INT,
        product_width_cm INT,
        valid_from DATETIME NULL,
        valid_to DATETIME NULL,
        is_current BIT NULL,
        ErrorMessage VARCHAR(MAX),
        LoadTimestamp DATETIME DEFAULT GETDATE()
    );

    """,
    # """
    # IF OBJECT_ID('Products_Error', 'U') IS NULL
    # CREATE TABLE Products_Error (
    #     ErrorID INT IDENTITY(1,1) PRIMARY KEY,
    #     product_id VARCHAR(50),
    #     product_category_name VARCHAR(100),
    #     product_name_lenght INT,
    #     product_description_lenght INT,
    #     product_photos_qty INT,
    #     product_weight_g INT,
    #     product_length_cm INT,
    #     product_height_cm INT,
    #     product_width_cm INT,
    #     ErrorMessage VARCHAR(MAX),
    #     LoadTimestamp DATETIME DEFAULT GETDATE()
    # );
    # """,
    """
    IF OBJECT_ID('Order_reviews_Error', 'U') IS NULL
    CREATE TABLE Order_reviews_Error (
        ErrorID INT IDENTITY(1,1) PRIMARY KEY,
        review_id VARCHAR(50),
        order_id VARCHAR(50),
        review_score INT,
        review_comment_title VARCHAR(255),
        review_comment_message VARCHAR(MAX),
        review_creation_date DATETIME,
        review_answer_timestamp DATETIME,
        ErrorMessage VARCHAR(MAX),
        LoadTimestamp DATETIME DEFAULT GETDATE()
    );
    """,
    """
    IF OBJECT_ID('Order_payments_Error', 'U') IS NULL
    CREATE TABLE Order_payments_Error (
        ErrorID INT IDENTITY(1,1) PRIMARY KEY,
        order_id VARCHAR(50),
        payment_sequential INT,
        payment_type VARCHAR(50),
        payment_installments INT,
        payment_value DECIMAL(10,2),
        ErrorMessage VARCHAR(MAX),
        LoadTimestamp DATETIME DEFAULT GETDATE()
    );
    """,
    """
    IF OBJECT_ID('UnlogicalLog', 'U') IS NULL
    CREATE TABLE UnlogicalLog (
    LogID INT IDENTITY(1,1) PRIMARY KEY,
    TableName VARCHAR(100),
    IssueType VARCHAR(100),
    Message VARCHAR(MAX),
    RecordCount INT,
    SampleRecord VARCHAR(MAX),
    LoadTimestamp DATETIME DEFAULT GETDATE()
    );
    """,

]

# ----------------------------
# Primary key map (Olist dataset)
# Keys must match cleaned_tables keys used in run_et_pipeline()
# ----------------------------
PK_MAP = {
    "Product_category_name_translation": "product_category_name",   
    "customers": "customer_id",
    "geolocation": "geolocation_zip_code_prefix",                   
    "sellers": "seller_id",
    "Products": ("product_id", "valid_from"),
    "orders": "order_id",
    "order_items": ("order_id", "order_item_id"),                   
    "Order_payments": ("order_id", "payment_sequential"),         
    "Order_reviews": "review_id"
}

# --------------------------------
# LOGGING (master)
# --------------------------------
logging.basicConfig(
    filename=os.path.join(REPORT_DIR, "pipeline_master.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
console = logging.StreamHandler(sys.stdout)
console.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
console.setFormatter(formatter)
logging.getLogger().addHandler(console)

logging.info("=== ET pipeline (Extract + Transform) started ===")

# --------------------------------
# UTIL helpers
# --------------------------------
def _now_iso():
    return datetime.utcnow().isoformat()
# =====================================================
# 🧩 NUMERIC SANITIZATION
# =====================================================
def sanitize_numeric_columns(df):
    """
    Clean numeric columns to avoid precision/overflow issues in SQL Server.
    - Converts all numeric-like columns to numeric dtype (coerce invalids to NaN)
    - Rounds floats to 6 decimal places
    """
    for col in df.select_dtypes(include=["float", "int"]).columns:
        df[col] = pd.to_numeric(df[col], errors="coerce").round(6)
    return df


def safe_float(value):
    """
    Safely convert values to float for SQL Server inserts, 
    avoiding overflow and precision issues.
    Returns None if value is invalid or out of reasonable range.
    """
    try:
        if pd.isna(value) or value in ["", "NaN", "nan", None]:
            return None
        val = float(value)
        if not (-1e15 < val < 1e15):  # prevent absurd large values
            return None
        return round(val, 4)
    except Exception:
        return None


# =====================================================
# 🔑 PRIMARY KEY HANDLER
# =====================================================
def _make_row_key(row, pk_cols):
    """
    Create a stable, string-based composite key for identifying rows uniquely.
    Used when the table's PK is composite (multiple columns).
    """
    if pk_cols is None:
        return None
    if isinstance(pk_cols, (tuple, list)):
        vals = []
        for c in pk_cols:
            v = row.get(c) if hasattr(row, "get") else row[c]
            if pd.isna(v):
                vals.append("NULL")
            else:
                vals.append(str(v))
        return "|".join(vals)
    else:
        v = row.get(pk_cols) if hasattr(row, "get") else row[pk_cols]
        return "NULL" if pd.isna(v) else str(v)


# =====================================================
# ⚠️ ERROR LOGGING (to SQL)
# =====================================================
def write_table_error(cursor, table, issue_type, message, row=None):
    """
    Logs ETL row-level errors into SQL Server table: {table}_Error
    Each *_Error table should contain columns for row data and ErrorMessage.
    Handles NaN/NaT values correctly for SQL Server inserts.
    """
    try:
        error_table = f"{table}_Error"
        row_data = {}

        # --- Convert row to dictionary ---
        if row is not None:
            if isinstance(row, pd.Series):
                row_data = row.to_dict()
            elif isinstance(row, dict):
                row_data = row
            else:
                try:
                    row_data = dict(row) 
                except Exception:
                    row_data = {"raw_data": str(row)} 

        cols = list(row_data.keys()) + ["ErrorMessage"]
        placeholders = ", ".join(["?"] * len(cols))
        col_names = ", ".join(f"[{c}]" for c in cols) 
        sql = f"INSERT INTO [{error_table}] ({col_names}) VALUES ({placeholders})" 
        raw_values = list(row_data.values()) + [message]
        values = []
        for v in raw_values:
            if pd.isna(v): 
                values.append(None) 
            elif isinstance(v, (float, np.floating)):
                 values.append(round(float(v), 6) if not np.isinf(v) else None)
            elif isinstance(v, (int, np.integer)):
                 values.append(int(v))
            else:
                 values.append(str(v))


        cursor.execute(sql, values)

    except Exception as err:
        logging.error(f"CRITICAL: Failed to log error into table {error_table}. Error: {err}")
        logging.error(f"Failing data: {row_data}")
        logging.error(f"Failing values sent: {values}")

# =====================================================
# 🧠 UNLOGICAL LOGGING (Data Quality Checks)
# =====================================================
def write_unlogical_record(cursor, rec: dict):
    """
    Logs data-quality issues (not SQL errors) into SQL Server table: UnlogicalLog.

    """
    try:
        timestamp = rec.get("timestamp") or datetime.now()
        table_name = rec.get("table_name", "UNKNOWN")
        issue_type = rec.get("issue_type", "UNSPECIFIED")
        message = rec.get("message", "")
        count = rec.get("count", 0)
        sample = rec.get("sample", None)

        sql = """
        INSERT INTO UnlogicalLog (TableName, IssueType, Message, RecordCount, SampleRecord, LoadTimestamp)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        cursor.execute(sql, (table_name, issue_type, message, count, sample, timestamp))
        cursor.connection.commit()
        logging.info(f"Logged unlogical record for {table_name}: {issue_type} | {message}")

    except Exception as err:
        logging.error(f"Failed to write unlogical record for {rec.get('table_name', 'UNKNOWN')}: {err}")

def coerce_column(df: pd.DataFrame, col: str, dtype: str) -> pd.DataFrame:
    """Try to coerce a column to a given dtype if exists; return df."""
    if df is None or col not in df.columns:
        return df
    try:
        if dtype == "int":
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64", copy=False)
        elif dtype == "float":
            df[col] = pd.to_numeric(df[col], errors="coerce")
        elif dtype == "datetime":
            df[col] = pd.to_datetime(df[col], errors="coerce")
        else:
            df[col] = df[col].astype(str)
    except Exception:
        logging.getLogger("coerce").exception(f"Failed coercion on {col} to {dtype}")
    return df


# def save_cleaned(df: pd.DataFrame, table: str, suffix: str = "_cleaned.csv"):
#     if df is None:
#         df = pd.DataFrame()
#     try:
#         out_path = os.path.join(CLEANED_DIR, f"{table}{suffix}")
#         df.to_csv(out_path, index=False)
#         logging.info(f"Saved cleaned table {table} to {out_path} ({len(df)} rows)")
#     except Exception:
#         logging.getLogger(table).exception("Failed to save cleaned CSV")

# --------------------------------
# EXTRACTION
# --------------------------------
def load_csvs(paths: Dict[str, str]) -> Dict[str, pd.DataFrame]:
    dfs: Dict[str, pd.DataFrame] = {}
    for name, path in paths.items():
        if not os.path.exists(path):
            logging.error(f"Missing file for table {name}: {path}")
            continue
        try:
            # prefer on_bad_lines if available (pandas >= 1.3+). fallback if not supported.
            try:
                df = pd.read_csv(path, encoding="utf-8", on_bad_lines='skip')
            except TypeError:
                df = pd.read_csv(path, encoding="utf-8")
            dfs[name] = df
            logging.info(f"Loaded CSV {name}: {df.shape}")
        except Exception:
            logging.getLogger(name).exception(f"Failed to load CSV {name}")
    return dfs

def fetch_apis(urls: Dict[str, str]) -> Dict[str, pd.DataFrame]:
    dfs = {}
    for key, url in urls.items():
        try:
            r = requests.get(url, timeout=15)
            r.raise_for_status()
            payload = r.json()
            if isinstance(payload, dict):
                df = pd.DataFrame([payload])
            else:
                df = pd.DataFrame(payload)
            if key == "payment":
                dfs["payment"] = df
            elif key == "reviews":
                dfs["reviews"] = df
            else:
                dfs[key] = df
            logging.info(f"Fetched API {key}: {df.shape}")
        except Exception:
            logging.getLogger(key).exception(f"Failed to fetch API {key} from {url}")
    return dfs

# --------------------------------
# 9 per-table transform functions
# Each function accepts its raw df and (if needed) other cleaned tables to perform referential checks.
# They return the cleaned df (and always save cleaned CSV and log errors).
# --------------------------------

def transform_category_translation(cursor, df: Optional[pd.DataFrame]) -> pd.DataFrame:
    table = "Product_category_name_translation"
    # --- Handle missing translations ---
    df["product_category_name"] = df["product_category_name"].astype(str).str.strip().replace({"nan": None, "": None})
    df["product_category_name_english"] = df["product_category_name_english"].astype(str).str.strip().replace({"nan": None, "": None})

    # --- Drop duplicates ---
    if "product_category_name" in df.columns:
        dup_mask = df.duplicated(subset=["product_category_name"], keep="first")
        if dup_mask.any():
            for _, row in df[dup_mask].iterrows():
                write_table_error(cursor=cursor,table=table,issue_type="DUPLICATE_CATEGORY",message="Duplicate product_category_name",row=row)
            df = df.drop_duplicates(subset=["product_category_name"], keep="first").copy()
    return df

def transform_customers(cursor, df: Optional[pd.DataFrame]) -> pd.DataFrame:
    table = "customers"

    # ---  Ensure DataFrame is valid ---
    if df is None or df.empty:
        write_table_error(cursor, table, "EMPTY_DATA", "No data received for customers table", row=None)
        return pd.DataFrame()

    # ---  Coerce zip to int safely ---
    if "customer_zip_code_prefix" in df.columns:
        df["customer_zip_code_prefix"] = pd.to_numeric(df["customer_zip_code_prefix"], errors="coerce").astype("Int64")
    else:
        write_table_error(cursor, table, "MISSING_COLUMN", "customer_zip_code_prefix missing", row=None)
        df["customer_zip_code_prefix"] = pd.NA

    # ---  Primary key check: customer_id ---
    if "customer_id" in df.columns:
        null_mask = df["customer_id"].isnull()
        if null_mask.any():
            for _, row in df[null_mask].iterrows():
                write_table_error(
                    cursor=cursor,
                    table=table,
                    issue_type="NULL_PK",
                    message="customer_id is null",
                    row=row
                )
            df = df.loc[~null_mask].copy()

        dup_mask = df["customer_id"].duplicated(keep=False)
        if dup_mask.any():
            for _, row in df[dup_mask].iterrows():
                write_table_error(
                    cursor=cursor,
                    table=table,
                    issue_type="DUPLICATE_PK",
                    message="Duplicate customer_id",
                    row=row
                )
            df = df.drop_duplicates(subset=["customer_id"], keep="first").copy()
    else:
        write_table_error(cursor=cursor, table=table, issue_type="MISSING_COLUMN", message="customer_id missing", row=None)
        df["customer_id"] = pd.NA

    # ---  Required column: customer_unique_id ---
    if "customer_unique_id" in df.columns:
        missing_mask = df["customer_unique_id"].isnull()
        if missing_mask.any():
            for _, row in df[missing_mask].iterrows():
                write_table_error(
                    cursor=cursor,
                    table=table,
                    issue_type="MISSING_VALUE",
                    message="customer_unique_id is null",
                    row=row
                )
            df = df.loc[~missing_mask].copy()
    else:
        write_table_error(cursor=cursor, table=table, issue_type="MISSING_COLUMN", message="customer_unique_id missing", row=None)
        df["customer_unique_id"] = pd.NA

    # ---  Clean string columns ---
    string_cols = ["customer_city", "customer_state"]
    for col in string_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().replace({"nan": None, "": None})
        else:
            write_table_error(cursor, table, "MISSING_COLUMN", f"{col} missing", row=None)
            df[col] = pd.NA
    return df

def transform_geolocation(cursor, df: Optional[pd.DataFrame]) -> pd.DataFrame:
    table = "geolocation"

    # --- Validate Input ---
    if df is None or df.empty:
        write_table_error(cursor, table, "EMPTY_DATA", "No data received for geolocation table", row=None)
        return pd.DataFrame()

    # --- Ensure essential columns exist ---
    required_cols = ["geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"]
    for col in required_cols:
        if col not in df.columns:
            write_table_error(cursor, table, "MISSING_COLUMN", f"{col} missing", row=None)
            df[col] = pd.NA

    # --- Sanitize numeric latitude/longitude ---
    df["geolocation_lat"] = df["geolocation_lat"].apply(safe_float)
    df["geolocation_lng"] = df["geolocation_lng"].apply(safe_float)

    # --- Drop invalid or missing coordinates ---
    mask = df["geolocation_lat"].isnull() | df["geolocation_lng"].isnull()
    if mask.any():
        for _, row in df[mask].iterrows():
            write_table_error(cursor=cursor, table=table, issue_type="NULL_COORDINATES", message="Missing or invalid latitude/longitude", row=row)
        df = df.loc[~mask].copy()

    # --- Validate coordinate range (geo sanity check) ---
    out_of_range = ((df["geolocation_lat"].abs() > 90) |(df["geolocation_lng"].abs() > 180))
    if out_of_range.any():
        for _, row in df[out_of_range].iterrows():
            write_unlogical_record(cursor, {"table_name": table,"issue_type": "OUT_OF_RANGE_COORDINATES","message": f"Lat/Lng out of valid range","count": 1,"sample": str(row.to_dict()) })
        df = df.loc[~out_of_range].copy()

    # --- Drop duplicates ---
    before = len(df)
    dup = df.drop_duplicates().copy()
    dropped = before - len(dup)
    if dropped > 0:
        write_unlogical_record(cursor, {"table_name": table, "issue_type": "DUPLICATE_ROWS", "message": f"Dropped {dropped} duplicate records", "count": dropped, "sample": None})

    return df

def transform_sellers(cursor, df: Optional[pd.DataFrame]) -> pd.DataFrame:
    table = "sellers"

    # --- Validate Input ---
    if df is None or df.empty:
        write_table_error(cursor, table, "EMPTY_DATA", "No data received for sellers table", row=None)
        return pd.DataFrame()

    # --- Ensure essential columns exist ---
    required_cols = ["seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"]
    for col in required_cols:
        if col not in df.columns:
            write_table_error(cursor, table, "MISSING_COLUMN", f"{col} missing", row=None)
            df[col] = pd.NA

    # --- Validate PK: seller_id ---
    if "seller_id" in df.columns:
        null_mask = df["seller_id"].isnull()
        if null_mask.any():
            for _, row in df[null_mask].iterrows():
                write_table_error(cursor, table, "NULL_PK", "seller_id is null", row=row)
            df = df.loc[~null_mask].copy()

        dup_mask = df["seller_id"].duplicated(keep=False)
        if dup_mask.any():
            for _, row in df[dup_mask].iterrows():
                write_table_error(cursor, table, "DUPLICATE_PK", "Duplicate seller_id", row=row)
            df = df.drop_duplicates(subset=["seller_id"], keep="first").copy()
    else:
        write_table_error(cursor, table, "MISSING_COLUMN", "seller_id missing", row=None)

    # --- Validate location fields ---
    if "seller_city" in df.columns and "seller_state" in df.columns:
        loc_mask = df["seller_city"].isnull() | df["seller_state"].isnull()
        if loc_mask.any():
            for _, row in df[loc_mask].iterrows():
                write_unlogical_record(cursor, {"table_name": table, "issue_type": "MISSING_LOCATION", "message": "Missing seller_city or seller_state", "count": 1, "sample": str(row.to_dict())})

    # --- Detect unlogical short/invalid state codes ---
    if "seller_state" in df.columns:
        invalid_state_mask = df["seller_state"].str.len().fillna(0) != 2
        if invalid_state_mask.any():
            for _, row in df[invalid_state_mask].iterrows():
                write_unlogical_record(cursor, {"table_name": table ,"issue_type": "INVALID_STATE_CODE",
                    "message": f"State code '{row['seller_state']}' not 2 characters",
                    "count": 1,
                    "sample": str(row.to_dict())
                })

    return df
  

import pandas as pd
from datetime import datetime
def transform_products(cursor, df: pd.DataFrame, ct_df: pd.DataFrame) -> pd.DataFrame:
    table = "products"
    now = datetime.now()

    # ---------- 1️⃣ Validate input ----------
    if df is None or df.empty:
        write_table_error(cursor, table, "EMPTY_DATA", "No data received for products table", row=None)
        return pd.DataFrame()

    # ---------- 2️⃣ Normalize and validate columns ----------
    df.columns = df.columns.str.strip().str.lower()
    if ct_df is not None and not ct_df.empty:
        ct_df.columns = ct_df.columns.str.strip().str.lower()

    required_cols = ["product_id", "product_category_name"]
    for col in required_cols:
        if col not in df.columns:
            write_table_error(cursor, table, "MISSING_COLUMN", f"{col} missing", row=None)
            df[col] = pd.NA

    if "product_id" not in df.columns:
        write_table_error(cursor, table, "MISSING_COLUMN", "product_id missing", row=None)
        return pd.DataFrame()

    null_mask = df["product_id"].isnull()
    if null_mask.any():
        for _, row in df[null_mask].iterrows():
            write_table_error(cursor, table, "NULL_PK", "product_id is null", row=row)
        df = df.loc[~null_mask].copy()


        # ---------- 2c️⃣ Drop fully duplicated rows ----------

    before = len(df)
    df = df.drop_duplicates(keep="first").copy()    
    dropped = before - len(df)
    print(f"Dropped {dropped} fully duplicated rows in products table.")

    # ---------- 3️⃣ Coerce numeric columns ----------
    numeric_cols = ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]
    for col in numeric_cols:
        if col not in df.columns:
            df[col] = pd.NA
            continue
        df[col] = df[col].apply(safe_float)

    # ---------- 4️⃣ Handle invalid category names ----------
    invalid_mask = df["product_category_name"].isnull() | (df["product_category_name"].astype(str).str.strip() == "")
    if invalid_mask.any():
        for _, row in df[invalid_mask].iterrows():
            write_unlogical_record(cursor, {
                "table_name": table,
                "issue_type": "INVALID_CATEGORY",
                "message": "Product category name missing or empty",
                "count": 1,
                "sample": str(row.to_dict())
            })
        df = df.loc[~invalid_mask].copy()

    # ---------- 5️⃣ Add SCD columns ----------
    for col in ["valid_from", "valid_to", "is_current"]:
        if col not in df.columns:
            df[col] = None

    # ---------- 6️⃣ If first load ----------
    if ct_df is None or ct_df.empty:
        df["valid_from"] = now
        df["valid_to"] = None
        df["is_current"] = True
        df = df.drop_duplicates(subset=["product_id", "valid_from"], keep="last")
        return df

    # ---------- 7️⃣ Filter only current records ----------
        # Ensure only one current record per product
    current_active = (
        ct_df[ct_df["is_current"] == True]
        .sort_values("valid_from", ascending=False)
        #.drop_duplicates(subset=["product_id"], keep="first")
        .copy()
    )

    # ---------- 8️⃣ Identify new records ----------
    new_mask = ~df["product_id"].isin(current_active["product_id"])
    new_products = df.loc[new_mask].copy()
    new_products["valid_from"] = now
    new_products["valid_to"] = None
    new_products["is_current"] = True

    # ---------- 9️⃣ Detect changed records ----------
    merged = df.merge(
        current_active,
        on="product_id",
        how="inner",
        suffixes=("_new", "_old")
    )
    print("=== NEW VALUES (mergedddddddddddd) ===")
    print(merged.head(5))
    # Define which columns are data attributes (exclude PK + SCD columns)
    exclude_cols = ["product_id", "valid_from", "valid_to", "is_current"]
    compare_cols = [c for c in df.columns if c not in exclude_cols]

    # Build change mask dynamically
    
    change_mask = pd.Series(False, index=merged.index)
    for col in compare_cols:
        new_col = f"{col}_new"
        old_col = f"{col}_old"

        if new_col in merged.columns and old_col in merged.columns:
            # Handle numeric vs string columns differently
            if pd.api.types.is_numeric_dtype(merged[new_col]) or pd.api.types.is_numeric_dtype(merged[old_col]):
                new_filled = merged[new_col].fillna(0)
                old_filled = merged[old_col].fillna(0)
            else:
                new_filled = merged[new_col].fillna("").astype(str)
                old_filled = merged[old_col].fillna("").astype(str)

            change_mask |= new_filled != old_filled

    # Select all changed rows with all _new columns
    changed_products = merged.loc[
        change_mask, ["product_id"] + [f"{c}_new" for c in compare_cols]
    ].rename(columns=lambda x: x.replace("_new", ""))


    old_products = merged.loc[
        change_mask, ["product_id"] + [f"{c}_old" for c in compare_cols]
    ].rename(columns=lambda x: x.replace("_old", ""))

# ✅ Show the first 5 rows of each, with a clear log header
    print("=== NEW VALUES (changed_products) ===")
    print(changed_products.head(5))

    print("=== OLD VALUES (old_products) ===")
    print(old_products.head(5))
    affected_rows=1
    # Add SCD2 columns
    if not changed_products.empty:
    # Close old records
        mask = ct_df["product_id"].isin(changed_products["product_id"]) & (ct_df["is_current"] == True)
        ct_df.loc[mask, "valid_to"] = now
        ct_df.loc[mask, "is_current"] = False
        affected_rows = ct_df.loc[mask]
        print("=== Records where is_current was set to False ===")
        print(affected_rows)

        # Prepare new active records
        changed_products["valid_from"] = now
        changed_products["valid_to"] = None
        changed_products["is_current"] = True

        

    print("=== New Active Changed Products (Top 5) ===")
    print(changed_products.head())
    # ---------- 🔟 Combine final dataset ----------
    final_df = pd.concat([affected_rows, new_products, changed_products], ignore_index=True)
    final_df = final_df.drop_duplicates(subset=["product_id", "valid_from"], keep="last")

    return final_df


def transform_orders(cursor, df: Optional[pd.DataFrame]) -> pd.DataFrame:
    table = "orders"

    # --- Primary Key Checks ---
    if "order_id" in df.columns:
        # Null PKs
        null_mask = df["order_id"].isnull()
        if null_mask.any():
            for _, row in df[null_mask].iterrows():
                write_table_error(cursor=cursor, table=table, issue_type="NULL_PK", message="order_id is null", row=row)
            df = df.loc[~null_mask].copy()

        # Duplicate PKs
        dup_mask = df["order_id"].duplicated(keep=False)
        if dup_mask.any():
            for _, row in df[dup_mask].iterrows():
                write_table_error(cursor=cursor, table=table, issue_type="DUPLICATE_PK", message="Duplicate order_id", row=row)
            df = df.drop_duplicates(subset=["order_id"], keep="first").copy()
    else:
        write_table_error(cursor=cursor, table=table, issue_type="MISSING_COLUMN", message="order_id missing", row=None)
        return df 

    # --- Timestamp Type Coercions ---
    datetime_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date"
    ]

    for col in datetime_cols:
        df = coerce_column(df, col, "datetime")

    # --- Logical Validations ---
    # Delivered before purchase
    if {"order_delivered_customer_date", "order_purchase_timestamp"}.issubset(df.columns):
        mask = df["order_delivered_customer_date"].notna() & (
            df["order_delivered_customer_date"] < df["order_purchase_timestamp"]
        )
        if mask.any():
            for _, row in df[mask].iterrows():
                write_table_error(cursor,{ "table_name": table, "issue_type": "LOGICAL_MISMATCH", "message": "Delivered before purchase timestamp", "row": row })


    # Estimated delivery before purchase
    if {"order_estimated_delivery_date", "order_purchase_timestamp"}.issubset(df.columns):
        mask = df["order_estimated_delivery_date"].notna() & (
            df["order_estimated_delivery_date"] < df["order_purchase_timestamp"]
        )
        if mask.any():
            for _, row in df[mask].iterrows():
                write_unlogical_record(cursor, {"table_name": table, "issue_type": "LOGICAL_MISMATCH","message": "Estimated delivery before purchase","row": row})

    return df

def transform_order_items(cursor,df: Optional[pd.DataFrame],cleaned_orders: Optional[pd.DataFrame],cleaned_products: Optional[pd.DataFrame],cleaned_sellers: Optional[pd.DataFrame]) -> pd.DataFrame:
    
    table = "order_items"

    # --- Composite Primary Key Checks (order_id + order_item_id) ---
    required_pk_cols = {"order_id", "order_item_id"}
    if required_pk_cols.issubset(df.columns):
        null_mask = df[list(required_pk_cols)].isnull().any(axis=1)
        if null_mask.any():
            for _, row in df[null_mask].iterrows():
                write_table_error(
                    cursor=cursor, table=table,
                    issue_type="NULL_PK",
                    message="order_id or order_item_id is null",
                    row=row
                )
            df = df.loc[~null_mask].copy()

        dup_mask = df.duplicated(subset=list(required_pk_cols), keep=False)
        if dup_mask.any():
            for _, row in df[dup_mask].iterrows():
                write_table_error(
                    cursor=cursor, table=table,
                    issue_type="DUPLICATE_PK",
                    message="Duplicate composite PK (order_id + order_item_id)",
                    row=row
                )
            df = df.drop_duplicates(subset=list(required_pk_cols), keep="first").copy()
    else:
        write_table_error(
            cursor=cursor, table=table,
            issue_type="MISSING_COLUMN",
            message="order_id and/or order_item_id missing",
            row=None
        )
        return df 

    # --- Foreign Key Null Checks ---
    fk_cols = ["product_id", "seller_id"]
    if all(col in df.columns for col in fk_cols):
        missing_fk_mask = df["product_id"].isnull() | df["seller_id"].isnull()
        if missing_fk_mask.any():
            for _, row in df[missing_fk_mask].iterrows():
                write_table_error(
                    cursor=cursor, table=table,
                    issue_type="MISSING_FK_VALUE",
                    message="product_id or seller_id is null",
                    row=row
                )
            df = df.loc[~missing_fk_mask].copy()

    # --- Numeric Coercion and Validation ---
    for col in ["price", "freight_value"]:
        df = coerce_column(df, col, "float")

    if {"price", "freight_value"}.issubset(df.columns):
        neg_mask = (df["price"] < 0) | (df["freight_value"] < 0)
        if neg_mask.any():
            for _, row in df[neg_mask].iterrows():
                write_unlogical_record(cursor,{"table_name": table,"issue_type": "NEGATIVE_VALUE", "message": "Negative price or freight_value found","row": row})

    # --- Referential Integrity Checks ---
    # Orders → order_id
    if cleaned_orders is not None and "order_id" in cleaned_orders.columns:
        invalid_mask = ~df["order_id"].astype(str).isin(cleaned_orders["order_id"].astype(str))
        if invalid_mask.any():
            for _, row in df[invalid_mask].iterrows():
                write_table_error(
                    cursor=cursor, table=table,
                    issue_type="FK_MISSING",
                    message="order_id not found in orders table",
                    row=row
                )
            df = df.loc[~invalid_mask].copy()

    # Products → product_id
    if cleaned_products is not None and "product_id" in cleaned_products.columns:
        invalid_mask = ~df["product_id"].astype(str).isin(cleaned_products["product_id"].astype(str))
        if invalid_mask.any():
            for _, row in df[invalid_mask].iterrows():
                write_table_error(
                    cursor=cursor, table=table,
                    issue_type="FK_MISSING",
                    message="product_id not found in products table",
                    row=row
                )
            df = df.loc[~invalid_mask].copy()

    # Sellers → seller_id
    if cleaned_sellers is not None and "seller_id" in cleaned_sellers.columns:
        invalid_mask = ~df["seller_id"].astype(str).isin(cleaned_sellers["seller_id"].astype(str))
        if invalid_mask.any():
            for _, row in df[invalid_mask].iterrows():
                write_table_error(
                    cursor=cursor, table=table,
                    issue_type="FK_MISSING",
                    message="seller_id not found in sellers table",
                    row=row
                )
            df = df.loc[~invalid_mask].copy()

    return df

def transform_payments(cursor, df: Optional[pd.DataFrame], cleaned_orders: Optional[pd.DataFrame]) -> pd.DataFrame:
    table = "payment"

    # --- Primary Key & Required Field Validation ---
    required_cols = {"order_id", "payment_sequential"}
    if required_cols.issubset(df.columns):
        null_mask = df[list(required_cols)].isnull().any(axis=1)
        if null_mask.any():
            for _, row in df[null_mask].iterrows():
                write_table_error(
                    cursor=cursor,
                    table=table,
                    issue_type="NULL_PK",
                    message="order_id or payment_sequential is null",
                    row=row
                )
            df = df.loc[~null_mask].copy()

        # Composite PK duplicates
        dup_mask = df.duplicated(subset=list(required_cols), keep=False)
        if dup_mask.any():
            for _, row in df[dup_mask].iterrows():
                write_table_error(
                    cursor=cursor,
                    table=table,
                    issue_type="DUPLICATE_PK",
                    message="Duplicate composite PK (order_id + payment_sequential)",
                    row=row
                )
            df = df.drop_duplicates(subset=list(required_cols), keep="first").copy()

    else:
        write_table_error(
            cursor=cursor,
            table=table,
            issue_type="MISSING_COLUMN",
            message="order_id and/or payment_sequential missing",
            row=None
        )
        return df 

    # --- Payment Value Validation ---
    df = coerce_column(df, "payment_value", "float")
    if "payment_value" in df.columns:
        neg_mask = df["payment_value"].lt(0)
        if neg_mask.any():
            for _, row in df[neg_mask].iterrows():
                write_unlogical_record(cursor,{"table_name": table,"issue_type": "NEGATIVE_VALUE","message": "Negative payment_value detected","row": row})

    # --- Referential Integrity Check: order_id → orders ---
    if cleaned_orders is not None and "order_id" in cleaned_orders.columns:
        fk_mask = ~df["order_id"].astype(str).isin(cleaned_orders["order_id"].astype(str))
        if fk_mask.any():
            for _, row in df[fk_mask].iterrows():
                write_table_error(
                    cursor=cursor,
                    table=table,
                    issue_type="FK_MISSING",
                    message="order_id not found in orders table",
                    row=row
                )
            df = df.loc[~fk_mask].copy()

    return df

def transform_reviews(cursor, df: Optional[pd.DataFrame], cleaned_orders: Optional[pd.DataFrame]) -> pd.DataFrame:
    table = "reviews"

    # --- Primary Key Validation ---
    required_cols = {"order_id", "review_id"}
    if required_cols.issubset(df.columns):
        null_mask = df[list(required_cols)].isnull().any(axis=1)
        if null_mask.any():
            # for _, row in df[null_mask].iterrows():
            #     write_table_error(
            #         cursor=cursor,
            #         table=table,
            #         issue_type="NULL_PK",
            #         message="review_id or order_id is null",
            #         row=row
            #     )
            df = df.loc[~null_mask].copy()

        # Detect duplicate PKs (by review_id)
        dup_mask = df.duplicated(subset=["review_id"], keep=False)
        if dup_mask.any():
            # for _, row in df[dup_mask].iterrows():
            #     write_table_error(
            #         cursor=cursor,
            #         table=table,
            #         issue_type="DUPLICATE_PK",
            #         message="Duplicate review_id",
            #         row=row
            #     )
            df = df.drop_duplicates(subset=["review_id"], keep="first").copy()

    else:
        write_table_error(
            cursor=cursor,
            table=table,
            issue_type="MISSING_COLUMN",
            message="Missing order_id and/or review_id",
            row=None
        )
        return df 

    # --- Review Score Domain Validation ---
    if "review_score" in df.columns:
        invalid_mask = ~df["review_score"].isin([1, 2, 3, 4, 5])
        if invalid_mask.any():
            for _, row in df[invalid_mask].iterrows():
                write_unlogical_record(cursor,{"table_name": table,"issue_type": "NEGATIVE_VALUE","message": "Negative payment_value detected","row": row})

    # --- Timestamps ---
    df = coerce_column(df, "review_creation_date", "datetime")
    df = coerce_column(df, "review_answer_timestamp", "datetime")

    # --- Referential Integrity: order_id → orders ---
    if cleaned_orders is not None and "order_id" in cleaned_orders.columns:
        fk_mask = ~df["order_id"].astype(str).isin(cleaned_orders["order_id"].astype(str))
        if fk_mask.any():
            # for _, row in df[fk_mask].iterrows():
            #     write_table_error(
            #         cursor=cursor,
            #         table=table,
            #         issue_type="FK_MISSING",
            #         message="order_id not found in orders table",
            #         row=row
            #     )
            df = df.loc[~fk_mask].copy()

    return df

def create_tables(cursor):
    for sql in CREATE_TABLES_SQL:
        cursor.execute(sql)

# --- Column type mapping for each table ---
column_type_map = {
    "customers": {
        "customer_id": "str",
        "customer_unique_id": "str",
        "customer_zip_code_prefix": "int",
        "customer_city": "str",
        "customer_state": "str"
    },
    "geolocation": {
        "geolocation_zip_code_prefix": "int",
        "geolocation_lat": "float",
        "geolocation_lng": "float",
        "geolocation_city": "str",
        "geolocation_state": "str"
    },
    "orders": {
        "order_id": "str",
        "customer_id": "str",
        "order_status": "str",
        "order_purchase_timestamp": "datetime",
        "order_approved_at": "datetime",
        "order_delivered_carrier_date": "datetime",
        "order_delivered_customer_date": "datetime",
        "order_estimated_delivery_date": "datetime"
    },
    "order_items": {
        "order_id": "str",
        "order_item_id": "int",
        "product_id": "str",
        "seller_id": "str",
        "shipping_limit_date": "datetime",
        "price": "float",
        "freight_value": "float"
    },
    "order_payments": {
        "order_id": "str",
        "payment_sequential": "int",
        "payment_type": "str",
        "payment_installments": "int",
        "payment_value": "float"
    },
    "order_reviews": {
        "review_id": "str",
        "order_id": "str",
        "review_score": "int",
        "review_comment_title": "str",
        "review_comment_message": "str",
        "review_creation_date": "datetime",
        "review_answer_timestamp": "datetime"
    },
    "products": {
        "product_id": "str",
        "product_category_name": "str",
        "product_name_lenght": "int",
        "product_description_lenght": "int",
        "product_photos_qty": "int",
        "product_weight_g": "float",
        "product_length_cm": "float",
        "product_height_cm": "float",
        "product_width_cm": "float"
    },
    "sellers": {
        "seller_id": "str",
        "seller_zip_code_prefix": "int",
        "seller_city": "str",
        "seller_state": "str"
    },
    "product_category_name_translation": {
        "product_category_name": "str",
        "product_category_name_english": "str"
    }
}

# --- Generic function to coerce all columns of all tables ---
def coerce_all_tables(tables: dict, column_type_map: dict) -> dict:
    """Coerce all DataFrame columns in a dictionary of tables."""
    for table_name, df in tables.items():
        if table_name in column_type_map:
            for col, dtype in column_type_map[table_name].items():
                df = coerce_column(df, col, dtype)
            tables[table_name] = df
    return tables
# =====================================================
# 💾 DATA INSERTION (Incremental + Safe)
# =====================================================
def insert_or_update_dataframe(cursor, table, df, pk_columns=None):
    """
    Upserts (insert or update) rows from DataFrame into SQL Server.
    Works with single or composite PKs.
    Logs insert/update stats and errors.
    """
    if df is None or df.empty:
        logging.info(f"{table}: No data to insert or update.")
        return 0

    df = sanitize_numeric_columns(df)
    df = df.replace([np.inf, -np.inf], np.nan)

    if pk_columns is None:
        logging.warning(f"{table}: No PK columns provided — inserting all rows.")
        pk_columns = []

    if isinstance(pk_columns, str):
        pk_columns = [pk_columns]

    # --- Step 1: Fetch existing primary key values ---
    existing_df = pd.DataFrame()
    try:
        if pk_columns:
            sql = f"SELECT {', '.join('[' + c + ']' for c in pk_columns)} FROM {table}"
            existing_df = pd.read_sql(sql, cursor.connection)
    except Exception as e:
        logging.warning(f"{table}: Could not fetch existing keys ({e}); assuming table is empty.")

    # --- Step 2: Split into new vs existing rows ---
    if not existing_df.empty:
        merged = df.merge(existing_df, on=pk_columns, how="left", indicator=True)
        new_rows = merged[merged["_merge"] == "left_only"].drop(columns=["_merge"])
        existing_rows = merged[merged["_merge"] == "both"].drop(columns=["_merge"])
        print("=== exxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx (Top 5) ===")
        print(existing_rows.head(5))
    else:
        new_rows = df.copy()
        existing_rows = pd.DataFrame()

    insert_sql = f"INSERT INTO {table} ({', '.join(f'[{c}]' for c in df.columns)}) VALUES ({', '.join(['?'] * len(df.columns))})"

    update_cols = [c for c in df.columns if c not in pk_columns]
    update_sql = f"""
        UPDATE {table}
        SET {', '.join(f'[{c}] = ?' for c in update_cols)}
        WHERE {' AND '.join(f'[{c}] = ?' for c in pk_columns)}
    """

    insert_count = update_count = error_count = 0

    # --- Step 3: Insert new rows ---
    for _, row in new_rows.iterrows():
        try:
            record = [None if pd.isna(v) else v for v in row.tolist()]
            cursor.execute(insert_sql, record)
            insert_count += 1
        except Exception as e:
            error_count += 1
            write_table_error(cursor, table, "INSERT_ERROR", str(e), row=row)

    # --- Step 4: Update existing rows ---
    for _, row in existing_rows.iterrows():
        try:
            values = [None if pd.isna(v) else v for v in row[update_cols].tolist()]
            keys = [row[c] for c in pk_columns]
            cursor.execute(update_sql, values + keys)
            update_count += 1
        except Exception as e:
            error_count += 1
            write_table_error(cursor, table, "UPDATE_ERROR", str(e), row=row)

    cursor.connection.commit()
    logging.info(f"{table}: Inserted {insert_count}, Updated {update_count}, Errors {error_count}.")
    return insert_count + update_count

def insert_dataframe(cursor, table, df, pk_columns=None):
    """
    Inserts only new rows into SQL Server table.
    Works with single or composite PKs (no string concatenation).
    Logs errors into {table}_Error if any.
    """
    if df is None or df.empty:
        logging.info(f"{table}: No data to insert.")
        return 0

    df = sanitize_numeric_columns(df)
    df = df.replace([np.inf, -np.inf], np.nan)

    # --- 1. Get existing keys from the database ---
    existing_df = pd.DataFrame()
    if pk_columns:
        if isinstance(pk_columns, str):
            pk_columns = [pk_columns]
        try:
            sql = f"SELECT {', '.join('[' + c + ']' for c in pk_columns)} FROM {table}"
            existing_df = pd.read_sql(sql, cursor.connection)
        except Exception as e:
            logging.warning(f"{table}: Could not fetch existing keys ({e}); inserting all rows.")
    else:
        logging.warning(f"{table}: No PK columns provided — inserting all rows.")
        existing_df = pd.DataFrame()

    # --- 2. Filter only new rows ---
    if not existing_df.empty:
        merge_cols = pk_columns
        merged = df.merge(existing_df, on=merge_cols, how="left", indicator=True)
        to_insert = merged[merged["_merge"] == "left_only"].drop(columns=["_merge"])
    else:
        to_insert = df.copy()

    if to_insert.empty:
        logging.info(f"{table}: No new rows to insert after filtering.")
        return 0

    # --- 3. Insert new rows ---
    cols = ", ".join(f"[{c}]" for c in to_insert.columns)
    placeholders = ", ".join(["?"] * len(to_insert.columns))
    sql = f"INSERT INTO {table} ({cols}) VALUES ({placeholders})"

    success_count = 0
    error_count = 0

    for _, row in to_insert.iterrows():
        try:
            record = [None if pd.isna(v) else v for v in row.tolist()]
            cursor.execute(sql, record)
            success_count += 1
        except Exception as e:
            error_count += 1
            write_table_error(cursor, table, "INSERT_ERROR", str(e), row=row)

    cursor.connection.commit()
    logging.info(f"{table}: Inserted {success_count} new rows, {error_count} errors logged.")
    return success_count


# --------------------------------
# MAIN ET PIPELINE RUNNER
# --------------------------------
def run_et_pipeline():
    logging.info("=== STARTING ETL (Extract + Transform) PHASE ===")

    try:
        # Connect to SQL Server
        conn = pyodbc.connect(CONN_STR)
        cursor = conn.cursor()
        logging.info("Connected to SQL Server successfully")

        # Change # Create tables if not exist
        for sql in CREATE_TABLES_SQL:
            cursor.execute(sql)
        conn.commit()
        logging.info("Verified / created all tables.")

        # LOAD DATA FROM CSVs AND APIs
        csv_dfs = load_csvs(CSV_PATHS)
        api_dfs = fetch_apis(API_URLS)
        logging.info("Loaded all CSVs and fetched all APIs.")

        # Coerce all columns to expected data types
        csv_dfs = coerce_all_tables(csv_dfs, column_type_map)
        api_dfs = coerce_all_tables(api_dfs, column_type_map)
        logging.info("Coerced all columns to expected data types.")



        # TRANSFORM EACH DATAFRAME
        ct_df = transform_category_translation(cursor, csv_dfs.get("category_translation"))
        customers_df = transform_customers(cursor, csv_dfs.get("customers"))
        geo_df = transform_geolocation(cursor, csv_dfs.get("geolocation"))
        sellers_df = transform_sellers(cursor, csv_dfs.get("sellers"))

        try:
            existing_products_df = pd.read_sql("SELECT * FROM Products", conn)
        except Exception:
            existing_products_df = pd.DataFrame()  # if table empty on first run

# 🔹 Transform products using SCD2
        products_df = transform_products(cursor, csv_dfs.get("products"), existing_products_df)
        orders_df = transform_orders(cursor, csv_dfs.get("orders"))
        payments_df = transform_payments(cursor, api_dfs.get("payment"), orders_df)
        reviews_df = transform_reviews(cursor, api_dfs.get("reviews"), orders_df)
         # order_items needs clean versions of orders/products/sellers
        order_items_df = transform_order_items(cursor, csv_dfs.get("order_items"), orders_df, products_df, sellers_df)
        logging.info("All transformation steps completed successfully.")

        # Load tables in an order that respects potential dependencies (though insert_dataframe handles this okay)
        insert_dataframe(cursor, "Product_category_name_translation", ct_df, PK_MAP.get("Product_category_name_translation"))
        insert_dataframe(cursor, "Customers", customers_df, PK_MAP.get("customers"))
        #insert_dataframe(cursor, "Geolocation", geo_df, None) # Geolocation has no reliable PK here
        insert_dataframe(cursor, "Sellers", sellers_df, PK_MAP.get("sellers"))


        # now = _now_iso()

        # # Get all product_ids that are being updated (from your changed_products_df logic)
        # changed_ids = products_df.loc[
        #     products_df["is_current"] == True, "product_id"
        # ].unique().tolist()

        # if changed_ids:
        #     placeholders = ", ".join(["?"] * len(changed_ids))
        #     expire_sql = f"""
        #         UPDATE Products
        #         SET is_current = 0, valid_to = ?
        #         WHERE product_id IN ({placeholders}) AND is_current = 1
        #     """
        #     cursor.execute(expire_sql, [now] + changed_ids)
        #     conn.commit()
        #     logging.info(f"Products: expired {len(changed_ids)} old records")

        insert_or_update_dataframe(cursor, "Products", products_df, PK_MAP.get("Products"))
        insert_dataframe(cursor, "Orders", orders_df, PK_MAP.get("orders"))
        insert_dataframe(cursor, "Order_items", order_items_df, PK_MAP.get("order_items"))
        insert_dataframe(cursor, "Order_payments", payments_df, PK_MAP.get("Order_payments"))
        insert_dataframe(cursor, "Order_reviews", reviews_df, PK_MAP.get("Order_reviews"))

        logging.info("--- Load Phase Completed ---")

        # SAVE SUMMARY REPORT
        summary = {
            "timestamp": _now_iso(),
            "rows": {
                "customers": len(customers_df),
                "geolocation": len(geo_df),
                "sellers": len(sellers_df),
                "products": len(products_df),
                "orders": len(orders_df),
                "order_items": len(order_items_df),
                "payments": len(payments_df),
                "reviews": len(reviews_df),
            }
        }

        report_path = os.path.join(REPORT_DIR, "summary_et_report.json")
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=4)
        logging.info(f"ETL summary written to {report_path}")

    except Exception as err:
        logging.exception(f"ETL Pipeline failed: {err}")

    finally:
        try:
            conn.close()
            logging.info("SQL Server connection closed.")
        except:
            pass

    logging.info("=== ETL PHASE COMPLETED ===")


# --------------------------------
# ENTRY POINT
# --------------------------------
if __name__ == "__main__":
    logging.info(">>> Running ETL Pipeline Script <<<")
    run_et_pipeline()
