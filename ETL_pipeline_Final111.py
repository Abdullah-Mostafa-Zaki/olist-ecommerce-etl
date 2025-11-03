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
from datetime import timedelta
from sqlalchemy.sql.functions import now
import warnings
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")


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
    "Customers": os.path.join(BASE_DIR, "olist_customers_dataset.csv"),
    "Geolocation": os.path.join(BASE_DIR, "olist_geolocation_dataset.csv"),
    "Order_items": os.path.join(BASE_DIR, "olist_order_items_dataset.csv"),
    "Orders": os.path.join(BASE_DIR, "olist_orders_dataset.csv"),
    "Products": os.path.join(BASE_DIR, "olist_products_dataset.csv"),
    "Sellers": os.path.join(BASE_DIR, "olist_sellers_dataset.csv"),
    "Category_translation": os.path.join(BASE_DIR, "product_category_name_translation.csv"),
}

API_URLS = {
    "Payment": "http://127.0.0.1:5000/payment",
    "Reviews": "http://127.0.0.1:5000/reviews"
}

CONN_STR = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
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
    """,
    """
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
    isDeleted BIT DEFAULT 0,
    PRIMARY KEY (product_id, valid_from)
    );
    """,
    """
    IF OBJECT_ID('Sellers', 'U') IS NULL
    CREATE TABLE Sellers (
        seller_id VARCHAR(50) PRIMARY KEY,
        seller_zip_code_prefix VARCHAR(20),
        seller_city VARCHAR(100),
        seller_state CHAR(2),
        isDeleted BIT DEFAULT 0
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
        isDeleted BIT DEFAULT 0,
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
        isDeleted BIT DEFAULT 0,
        ErrorMessage VARCHAR(MAX),
        LoadTimestamp DATETIME DEFAULT GETDATE()
    );

    """,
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

# ----------------------------
# Primary key map (Olist dataset)
# Keys must match cleaned_tables keys used in run_et_pipeline()
# ----------------------------
PK_MAP = {
    "Product_category_name_translation": "product_category_name",   
    "Customers": "customer_id",
    "Geolocation": "geolocation_zip_code_prefix",                   
    "Sellers": "seller_id",
    "Products": ("product_id", "valid_from"),
    "Orders": "order_id",
    "Order_items": ("order_id", "order_item_id"),                   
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

logging.info("=== ETL pipeline (Extract + Transform + Load) started ===")

# --------------------------------
# UTIL helpers
# --------------------------------
def sanitize_numeric_columns(df):
  
    for col in df.select_dtypes(include=["float", "int"]).columns:
        df[col] = pd.to_numeric(df[col], errors="coerce").round(6)
    return df


def write_table_error(cursor, table, issue_type, message, row=None):
   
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
        
        try:
            cursor.execute(f"SELECT TOP 0 * FROM [{error_table}]")
            target_cols = {desc[0] for desc in cursor.description}
            valid_cols = [c for c in cols if c in target_cols]
            col_names = ", ".join(f"[{c}]" for c in valid_cols)
            placeholders = ", ".join(["?"] * len(valid_cols))
            
            raw_values = []
            for c in valid_cols:
                if c == "ErrorMessage":
                    raw_values.append(message)
                else:
                    raw_values.append(row_data.get(c))

        except Exception as e:
            logging.error(f"Could not get columns for {error_table}: {e}. Falling back to original column list.")
            col_names = ", ".join(f"[{c}]" for c in cols)
            raw_values = list(row_data.values()) + [message]
        # --- END FIX ---
        
        sql = f"INSERT INTO [{error_table}] ({col_names}) VALUES ({placeholders})" 
        
        values = []
        for v in raw_values:
            if pd.isna(v):
                values.append(None)
            
            elif isinstance(v, (datetime, pd.Timestamp)):
                values.append(v.to_pydatetime() if isinstance(v, pd.Timestamp) else v)

            elif isinstance(v, (float, np.floating)):
                values.append(round(float(v), 6) if not np.isinf(v) else None)
            elif isinstance(v, (int, np.integer)):
                values.append(int(v))
            elif isinstance(v, (bool, np.bool_)):
                 values.append(1 if v else 0)
            else:
                values.append(str(v)) 

        cursor.execute(sql, values)

    except Exception as err:
        logging.error(f"CRITICAL: Failed to log error into table {error_table}. Error: {err}")
        logging.error(f"Failing data (limited): table={table}, issue={issue_type}")
# =====================================================
# 🧠 UNLOGICAL LOGGING (Data Quality Checks)
# =====================================================
def write_unlogical_record(cursor, table_name: str = "UNKNOWN", issue_type: str = "UNSPECIFIED", message: str = "", row=None):
 
    try:

        row_data = {}
        log_timestamp = datetime.now()
        sample_str = None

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
            sample_str = json.dumps(row_data, default=str, ensure_ascii=False) 
            if len(sample_str) > 3500:
                sample_str = sample_str[:3500] + "... (truncated)"
        sql = """
        INSERT INTO UnlogicalLog (TableName, IssueType, Message, RecordCount, SampleRecord, LoadTimestamp)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        record_count = 1 if row is not None else 0 
        if pd.isna(sample_str):
            final_sample = None
        else:
            final_sample = str(sample_str) # Ensure it's a string
        values = (table_name, issue_type, message, record_count, final_sample, log_timestamp)
        cursor.execute(sql, values)

    except Exception as err:
        logging.error(f"Failed to write unlogical record for {table_name}: {err}")
        logging.error(f"Failing details: table={table_name}, issue={issue_type}, msg={message}")
        try:
            logging.error(f"Failing row sample (first 100 chars): {str(row)[:100] if row is not None else 'None'}")
        except:
            logging.error("Could not stringify failing row for log.")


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
    table = "Customers" 

    # --- 1️⃣ Validate Input ---
    if df is None or df.empty:
        logging.error(f"{table}: No data received, returning empty DataFrame.")
        return pd.DataFrame()

    null_pk_mask = df["customer_id"].isnull()
    if null_pk_mask.any():
        logging.warning(f"{table}: Found {null_pk_mask.sum()} rows with NULL customer_id.")
        for _, row in df[null_pk_mask].iterrows():
            write_table_error(cursor, table, "NULL_PK", "customer_id is null", row=row)
        df = df.loc[~null_pk_mask].copy() # Drop rows with NULL PK

    # Log Duplicate PKs to error table and drop duplicates (keeping first)
    dup_pk_mask = df["customer_id"].duplicated(keep=False)
    if dup_pk_mask.any():
        logging.warning(f"{table}: Found {df[dup_pk_mask]['customer_id'].nunique()} customer_ids with duplicates.")
        # Log all occurrences of duplicates before dropping
        for _, row in df[dup_pk_mask].iterrows():
            write_table_error(cursor, table, "DUPLICATE_PK", f"Duplicate customer_id found: {row['customer_id']}", row=row)
        df = df.drop_duplicates(subset=["customer_id"], keep="first").copy() # Keep first occurrence

    # Log NULL unique IDs as critical error and drop the row
    if "customer_unique_id" in df.columns:
        missing_unique_mask = df["customer_unique_id"].isnull()
        if missing_unique_mask.any():
            logging.warning(f"{table}: Found {missing_unique_mask.sum()} rows with NULL customer_unique_id.")
            for _, row in df[missing_unique_mask].iterrows():
                write_table_error(cursor, table, "MISSING_REQUIRED_VALUE", "customer_unique_id is null", row=row)
            df = df.loc[~missing_unique_mask].copy() 

    # Zip Code
   
    df["customer_zip_code_prefix"] = pd.to_numeric(df["customer_zip_code_prefix"], errors="coerce").astype("Int64")
    

    # City/State
    string_cols = ["customer_city", "customer_state"]
    for col in string_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().replace(['nan', 'NaN', 'None', '<NA>', ''], pd.NA)
        else:
            write_table_error(cursor, table, "MISSING_COLUMN", f"{col} missing", row=None)
            df[col] = pd.NA

    # --- 6️⃣ Data Quality Checks (Log to UnlogicalLog, Keep Rows) ---
    invalid_state_mask = df["customer_state"].notna() & (df["customer_state"].str.len() != 2)
    if invalid_state_mask.any():
            logging.info(f"{table}: Found {invalid_state_mask.sum()} rows with invalid state code length.")
            for _, row in df[invalid_state_mask].iterrows():
                write_unlogical_record(cursor=cursor,
                                        table_name=table,
                                        issue_type="INVALID_STATE_CODE",
                                        message=f"State code '{row['customer_state']}' not 2 chars",
                                        row=row)
    # Missing city/state
    if "customer_city" in df.columns and "customer_state" in df.columns:
        loc_mask = df["customer_city"].isnull() | df["customer_state"].isnull()
        if loc_mask.any():
            for _, row in df[loc_mask].iterrows():
                write_unlogical_record(cursor, {
                    "table_name": table,
                    "issue_type": "MISSING_LOCATION",
                    "message": "Missing customer_city or customer_state",
                    "count": 1,
                    "sample": str(row.to_dict())
                })



    return df

def transform_geolocation(cursor, df: Optional[pd.DataFrame]) -> pd.DataFrame:
    table = "Geolocation"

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
            write_unlogical_record(cursor=cursor,
                                    table_name=table,
                                    issue_type="OUT_OF_RANGE_COORDINATES",
                                    message=f"Lat/Lng out of valid range",
                                    row=row) 
    # --- Drop duplicates ---
    before = len(df)
    df = df.drop_duplicates().copy()
    dropped = before - len(df)
    if dropped > 0:
        write_unlogical_record(cursor=cursor,
                                table_name=table, 
                                issue_type="DUPLICATE_ROWS",
                                message=f"Dropped {dropped} duplicate records")
    return df
  
def transform_sellers(cursor, df: Optional[pd.DataFrame], existing_sellers_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    table = "sellers"

    # --- Validate Input ---
    if df is None or df.empty:
        write_table_error(cursor, table, "EMPTY_DATA", "No data received for sellers table", row=None)
        return pd.DataFrame()
    # --- Validate PK: seller_id ---
    
    null_mask = df["seller_id"].isnull()
    if null_mask.any():
        for _, row in df[null_mask].iterrows():
            write_table_error(cursor, table, "NULL_PK", "seller_id is null", row=row)
        df = df.loc[~null_mask].copy()

    dup_mask = df["seller_id"].duplicated(keep="first")
    if dup_mask.any():
        for _, row in df[dup_mask].iterrows():
            write_table_error(cursor, table, "DUPLICATE_PK", "Duplicate seller_id", row=row)
        df = df.drop_duplicates(subset=["seller_id"], keep="first").copy()
    
    #--- Validate location fields ---
    if "seller_city" in df.columns and "seller_state" in df.columns:
        loc_mask = df["seller_city"].isnull() | df["seller_state"].isnull()
        if loc_mask.any():
            for _, row in df[loc_mask].iterrows():
                write_unlogical_record(cursor, {
                    "table_name": table,
                    "issue_type": "MISSING_LOCATION",
                    "message": "Missing seller_city or seller_state",
                    "count": 1,
                    "sample": str(row.to_dict())
                })

    # --- Add isDeleted column ---
    df["isDeleted"] = 0

    # --- Compare with existing sellers ---
    if existing_sellers_df is not None and not existing_sellers_df.empty:
        existing_ids = set(existing_sellers_df["seller_id"].unique())
        new_ids = set(df["seller_id"].unique())

        # Sellers missing in the new file (i.e., deleted)
        deleted_ids = existing_ids - new_ids

        if deleted_ids:
            deleted_rows = existing_sellers_df.loc[
                existing_sellers_df["seller_id"].isin(deleted_ids)
            ].copy()

            deleted_rows["isDeleted"] = 1
            

    
            # Append deleted rows back to df
            df = pd.concat([df, deleted_rows], ignore_index=True)

    return df

def transform_products(cursor,existing_df: pd.DataFrame, new_df: pd.DataFrame,ct_df: Optional[pd.DataFrame]):
    """
    Apply SCD Type 2 logic on Products table.
    Detects real changes, new records, and deletions accurately.
    """
    now = datetime.now()
    table="Products"
    # --- Handle empty cases ---
    required_pk_cols = {"product_id", "valid_from"}
    if new_df is None or new_df.empty:
        logging.warning("No new Products data found.")
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    if ct_df is not None and "product_category_name" in ct_df.columns:
        invalid_mask = ~new_df["product_category_name"].astype(str).isin(ct_df["product_category_name"].astype(str))
        if invalid_mask.any():
            for _, row in new_df[invalid_mask].iterrows():
                write_table_error(
                    cursor=cursor, table=table,
                    issue_type="FK_MISSING",
                    message="product_category_name not found in products category table",
                    row=row
                )
            new_df = new_df.loc[~invalid_mask].copy()


    new_df = new_df.copy()
    new_df["valid_from"] = now
    new_df["valid_to"] = pd.NaT
    new_df["is_current"] = 1
    new_df["isDeleted"] = 0
    dup_mask = new_df.duplicated(subset=list(required_pk_cols), keep=False)
    if dup_mask.any():
        for _, row in new_df[dup_mask].iterrows():
            write_table_error(
                cursor=cursor, table=table,
                issue_type="DUPLICATE_PK",
                message="Duplicate composite PK (order_id + order_item_id)",
                row=row
            )
        new_df = new_df.drop_duplicates(subset=list(required_pk_cols), keep="first").copy()


    if existing_df is None or existing_df.empty:
        logging.info("Existing Products table empty — full initial load.")

        return new_df, pd.DataFrame(), pd.DataFrame()

    # --- Normalize IDs to string ---
    existing_df["product_id"] = existing_df["product_id"].astype(str)
    new_df["product_id"] = new_df["product_id"].astype(str)

    # --- Define columns to compare (ignore metadata columns) ---
    cols_to_compare = [
        c for c in new_df.columns
        if c in existing_df.columns and c not in ["valid_from", "valid_to", "is_current", "isDeleted"]
    ]

    # --- Fill nulls to ensure equality works ---
    existing_df[cols_to_compare] = existing_df[cols_to_compare].fillna("##NULL##")
    new_df[cols_to_compare] = new_df[cols_to_compare].fillna("##NULL##")
    existing_df = existing_df[existing_df["is_current"] == 1].copy()

    # --- Merge new and existing data on product_id ---
    merged = pd.merge(
        new_df,
        existing_df,
        on="product_id",
        how="outer",
        suffixes=("_new", "_old"),
        indicator=True
    )

    # --- Identify changed records (value differences in shared columns) ---
    changed_mask = pd.Series(False, index=merged.index)
    for col in cols_to_compare:
        new_col = f"{col}_new" if f"{col}_new" in merged.columns else col
        old_col = f"{col}_old" if f"{col}_old" in merged.columns else col
        if new_col in merged.columns and old_col in merged.columns:
            changed_mask |= merged[new_col] != merged[old_col]

    changed_df = merged[changed_mask & (merged["_merge"] == "both")].copy()
    new_only_df = merged[merged["_merge"] == "left_only"].copy()
    deleted_df = merged[merged["_merge"] == "right_only"].copy()

    # --- Prepare new/changed inserts ---
    products_to_insert = new_df[
        new_df["product_id"].isin(changed_df["product_id"].tolist() + new_only_df["product_id"].tolist())
    ].drop_duplicates(subset=["product_id"], keep="last").copy()

    if not products_to_insert.empty:
        products_to_insert["valid_from"] = now
        products_to_insert["valid_to"] = pd.NaT
        products_to_insert["is_current"] = 1
        products_to_insert["isDeleted"] = 0

    # --- Expire old versions ---
    products_to_update = existing_df[
        existing_df["product_id"].isin(changed_df["product_id"].tolist())
    ].copy()
    print("Products to Update:")
    print(products_to_update)
    if not products_to_update.empty:
        products_to_update["valid_to"] = now
        products_to_update["is_current"] = 0

    # --- Handle deletions ---
    products_deleted = pd.DataFrame()
    if not deleted_df.empty:
        deleted_products = existing_df[
            existing_df["product_id"].isin(deleted_df["product_id"].tolist())
        ].copy()
        deleted_products["valid_to"] = now
        deleted_products["is_current"] = 0
        deleted_products["isDeleted"] = 1
        products_deleted = deleted_products
        products_to_update = pd.concat([products_to_update, deleted_products], ignore_index=True)

    logging.info(
        f"Products transform summary → Changed: {len(changed_df)}, New: {len(new_only_df)}, Deleted: {len(deleted_df)}"
    )

    return products_to_insert, products_to_update, products_deleted

def transform_orders(cursor, df: Optional[pd.DataFrame]) -> pd.DataFrame:
    table = "Orders"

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


# --- NEW: Log NULL timestamps
    cols_to_check_for_null = [
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date"
    ]
    
    for col in cols_to_check_for_null:
        if col in df.columns:
            # Find all rows where the column is NULL
            null_mask = df[col].isnull()
            if null_mask.any():
                # Loop through each bad row and log it
                for _, row in df[null_mask].iterrows():
                    write_unlogical_record(
                        cursor=cursor,
                        table_name=table,
                        issue_type="MISSING_TIMESTAMP",
                        message=f"Column {col} is NULL",
                        row=row  # Pass the individual row
                    )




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
                write_unlogical_record(cursor=cursor,
                                       table_name=table,
                                       issue_type="LOGICAL_MISMATCH",
                                       message="Estimated delivery before purchase",
                                       row=row)

    return df

def transform_order_items(cursor,df: Optional[pd.DataFrame],cleaned_orders: Optional[pd.DataFrame],cleaned_products: Optional[pd.DataFrame],cleaned_sellers: Optional[pd.DataFrame]) -> pd.DataFrame:
    
    table = "Order_items"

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
                write_unlogical_record(cursor=cursor,
                                        table_name=table,
                                        issue_type="NEGATIVE_VALUE",
                                        message="Negative price or freight_value found",
                                        row=row)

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
    table = "Order_payments"
    # --- Primary Key & Required Field Validation ---
    required_cols = {"order_id", "payment_sequential"}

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

        return df 

    # --- Payment Value Validation ---
    df = coerce_column(df, "payment_value", "float")
    if "payment_value" in df.columns:
        neg_mask = df["payment_value"] <= 0
        if neg_mask.any():
            for _, row in df[neg_mask].iterrows():
                write_unlogical_record(cursor=cursor,
                                        table_name=table,
                                        issue_type="NEGATIVE_VALUE",
                                        message="invalid payment_value detected",
                                        row=row)


    # --- NEW: Check for 'not_defined' payment type ---
 
    not_defined_mask = (df["payment_type"] == 'not_defined')
    if not_defined_mask.any():
        for _, row in df[not_defined_mask].iterrows():
            write_unlogical_record(cursor=cursor,
                                    table_name=table,
                                    issue_type="INVALID_PAYMENT_TYPE",
                                    message="Payment type is 'not_defined'",
                                    row=row)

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
    table = "Order_reviews"

    required_cols = {"order_id", "review_id"}
    if required_cols.issubset(df.columns):
        null_mask = df[list(required_cols)].isnull().any(axis=1)
        if null_mask.any():
            for _, row in df[null_mask].iterrows():
                write_table_error(
                    cursor=cursor,
                    table=table,
                    issue_type="NULL_PK",
                    message="review_id or order_id is null",
                    row=row
                )
            df = df.loc[~null_mask].copy()

        # Detect duplicate PKs (by review_id)
        dup_mask = df.duplicated(subset=["review_id"], keep=False)
        if dup_mask.any():
            for _, row in df[dup_mask].iterrows():
                write_table_error(
                    cursor=cursor,
                    table=table,
                    issue_type="DUPLICATE_PK",
                    message="Duplicate review_id",
                    row=row
                )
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
    
    invalid_mask = ~df["review_score"].isin([1, 2, 3, 4, 5])
    if invalid_mask.any():
        for _, row in df[invalid_mask].iterrows():
            write_unlogical_record(cursor=cursor,
                                    table_name=table,
                                    issue_type="INVALID_REVIEW_SCORE",
                                    message="Invalid review_score detected",
                                    row=row)

    # --- Timestamps ---
    df = coerce_column(df, "review_creation_date", "datetime")
    df = coerce_column(df, "review_answer_timestamp", "datetime")

    # --- Referential Integrity: order_id → orders ---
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

def create_tables(cursor):
    for sql in CREATE_TABLES_SQL:
        cursor.execute(sql)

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
# 💾 DATA INSERTION (SCD2 Inserts)
# # =====================================================
def insert_Products(cursor, table, df_to_insert):
    """
    Safe, optimized insert for Products with schema validation.
    """
    if df_to_insert is None or df_to_insert.empty:
        logging.info(f"{table}: No new records to insert.")
        return 0

    # Clean invalid numeric values
    df_to_insert = df_to_insert.replace([np.inf, -np.inf], np.nan)

    # Validate columns against DB schema
    try:
        cursor.execute(f"SELECT TOP 0 * FROM {table}")
        table_cols = {desc[0] for desc in cursor.description}
    except Exception as e:
        logging.error(f"{table}: Failed to get table columns: {e}")
        return 0

    insert_cols = [col for col in df_to_insert.columns if col in table_cols]
    if not insert_cols:
        logging.error(f"{table}: No valid insertable columns found.")
        return 0

    placeholders = ", ".join(["?"] * len(insert_cols))
    sql = f"INSERT INTO {table} ({', '.join(insert_cols)}) VALUES ({placeholders})"

    insert_count = error_count = 0
    for _, row in df_to_insert.iterrows():
        try:
            record = [None if pd.isna(row[c]) else row[c] for c in insert_cols]
            record = [v.to_pydatetime() if isinstance(v, pd.Timestamp) else v for v in record]
            cursor.execute(sql, record)
            insert_count += 1
        except Exception as e:
            error_count += 1
            write_table_error(cursor, table, "INSERT_ERROR", str(e), row=row.to_dict())

    logging.info(f"{table}: Inserted {insert_count} records, {error_count} errors.")
    return insert_count


# =====================================================
# 💾 DATA UPDATE (SCD2 Expiration / Soft Delete)
# # =====================================================
def update_Products_scd_records(cursor, table, df_to_update):
    """
    Update Products table following SCD Type 2 logic.
    - Expires the current active record for each product (is_current = 1)
    - Sets valid_to = current timestamp
    - Updates isDeleted flag if provided
    """

    if df_to_update is None or df_to_update.empty:
        logging.info(f"{table}: No records to update (SCD2).")
        return 0

    update_count = error_count = 0
    now = datetime.now()

    # Make sure needed columns exist
    if "product_id" not in df_to_update.columns:
        raise ValueError(f"{table}: 'product_id' column is required in df_to_update")

    df_to_update = df_to_update.drop_duplicates(subset=["product_id"])

    sql = f"""
        UPDATE {table}
        SET valid_to = ?, is_current = 0, isDeleted = ?
        WHERE product_id = ? AND is_current = 1
    """

    for _, row in df_to_update.iterrows():
        try:
            is_deleted = int(row.get("isDeleted", 0))
            product_id = row["product_id"]
            cursor.execute(sql, (now, is_deleted, product_id))
            update_count += 1
        except Exception as e:
            error_count += 1
            write_table_error(cursor, table, "UPDATE_ERROR", str(e), row=row.to_dict())

    logging.info(f"{table}: Updated {update_count} records, {error_count} errors.")
    return update_count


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

# =====================================================
# 💾 DATA INSERTION for Remaining Tables (Incremental + Safe)
# =====================================================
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

    conn = None
    try:
        # ------------------------------------------------------------
        # Connect to SQL Server
        # ------------------------------------------------------------
        conn = pyodbc.connect(CONN_STR)
        cursor = conn.cursor()
        logging.info("Connected to SQL Server successfully")

        # ------------------------------------------------------------
        # Create tables if not exist
        # ------------------------------------------------------------
        for sql in CREATE_TABLES_SQL:
            cursor.execute(sql)
        conn.commit()
        logging.info("Verified / created all tables.")

        # ------------------------------------------------------------
        # LOAD DATA FROM CSVs AND APIs
        # ------------------------------------------------------------
        csv_dfs = load_csvs(CSV_PATHS)
        api_dfs = fetch_apis(API_URLS)
        logging.info("Loaded all CSVs and fetched all APIs.")

        # Coerce data types for consistency
        csv_dfs = coerce_all_tables(csv_dfs, column_type_map)
        api_dfs = coerce_all_tables(api_dfs, column_type_map)
        logging.info("Coerced all columns to expected data types.")

        # ------------------------------------------------------------
        # TRANSFORM PHASE
        # ------------------------------------------------------------
        cleaned_tables = {}

        # --- Level 0 ---
        cleaned_tables["Product_category_name_translation"] = transform_category_translation(
            cursor, csv_dfs.get("Category_translation")
        )
        cleaned_tables["Customers"] = transform_customers(cursor, csv_dfs.get("Customers"))
        cleaned_tables["Geolocation"] = transform_geolocation(cursor, csv_dfs.get("Geolocation"))

        # --- Level 1: Sellers ---
        try:
            existing_sellers_df = pd.read_sql("SELECT * FROM Sellers", conn)
        except Exception:
            existing_sellers_df = pd.DataFrame()
        sellers_df = transform_sellers(cursor, csv_dfs.get("Sellers"), existing_sellers_df)
        cleaned_tables["Sellers"] = sellers_df

        # ------------------------------------------------------------
        # PRODUCTS (SCD Type 2)
        # ------------------------------------------------------------
        now = datetime.now()
        logging.info("Loading product data from database...")
        existing_products_df = pd.read_sql("SELECT * FROM Products", conn)
        new_products_df = csv_dfs.get("Products")

        
        logging.info("Transforming Products with SCD2 logic...")
        #products_to_insert, products_to_update, products_deleted = transform_products(existing_products_df, new_products_df)
        products_to_insert, products_to_update, products_deleted = transform_products(
           cursor, # <-- PASS THE CURSOR
           existing_products_df, 
           new_products_df,
        cleaned_tables.get("Product_category_name_translation") # <-- PASS THE TRANSLATION TABLE
        )
        # --- Combine updated + deleted records for one SCD2 update pass
        updates_combined = pd.concat([products_to_update, products_deleted], ignore_index=True)

        if not updates_combined.empty:
            logging.info(f"Applying SCD2 updates (including deletions): {len(updates_combined)} records total.")
            update_Products_scd_records(cursor, "Products", updates_combined)
        else:
            logging.info("No Products to update or delete (SCD2).")
                        # --- Insert New / Changed Products
        if not products_to_insert.empty:
            logging.info(f"Inserting {len(products_to_insert)} new/changed Products records...")
            insert_Products(cursor, "Products", products_to_insert)
        else:
            logging.info("No new Products to insert (SCD2).")

        logging.info("Products transformation and loading completed.")

        # ------------------------------------------------------------
        # ORDERS (depends on Customers)
        # ------------------------------------------------------------
        cleaned_tables["Orders"] = transform_orders(cursor, csv_dfs.get("Orders"))
        cleaned_products_df = pd.read_sql("SELECT * FROM Products", conn)
        cleaned_tables["prducts"] = cleaned_products_df
        # ------------------------------------------------------------
        # PAYMENTS & REVIEWS (depend on Orders)
        # ------------------------------------------------------------
        cleaned_tables["Order_payments"] = transform_payments(
            cursor, api_dfs.get("Payment"), cleaned_tables.get("Orders")
        )
        cleaned_tables["Order_reviews"] = transform_reviews(
            cursor, api_dfs.get("Reviews"), cleaned_tables.get("Orders")
        )

        cleaned_tables["Order_items"] = transform_order_items(cursor,csv_dfs.get("Order_items"),cleaned_tables.get("Orders"),
            cleaned_tables.get("products"),
            cleaned_tables.get("Sellers"),
        )

        # Commit logs from transform phase
        conn.commit()
        logging.info("Committed all transformation logs successfully.")

        # ------------------------------------------------------------
        # LOAD PHASE (final inserts)
        # ------------------------------------------------------------
        logging.info("--- Starting Load Phase ---")

        insert_dataframe(
            cursor,
            "Product_category_name_translation",
            cleaned_tables.get("Product_category_name_translation"),
            PK_MAP.get("Product_category_name_translation"),
        )
        insert_dataframe(cursor, "Customers", cleaned_tables.get("Customers"), PK_MAP.get("Customers"))
        existing_df = pd.read_sql("SELECT TOP 10 * FROM geolocation", conn)
        if existing_df.empty:
            insert_dataframe(cursor, "Geolocation", cleaned_tables.get("Geolocation"), None)
    


        insert_dataframe(cursor, "Orders", cleaned_tables.get("Orders"), PK_MAP.get("Orders"))
        insert_or_update_dataframe(cursor, "Sellers", sellers_df, PK_MAP.get("Sellers"))
        insert_dataframe(cursor, "Order_items", cleaned_tables.get("Order_items"), PK_MAP.get("Order_items"))
        insert_dataframe(cursor, "Order_payments", cleaned_tables.get("Order_payments"), PK_MAP.get("Order_payments"))
        insert_dataframe(cursor, "Order_reviews", cleaned_tables.get("Order_reviews"), PK_MAP.get("Order_reviews"))

        conn.commit()
        logging.info("All data successfully loaded to SQL Server.")

    except Exception as err:
        if conn:
            conn.rollback()
        logging.exception(f"ETL Pipeline failed: {err}")

    finally:
        if conn:
            conn.close()
            logging.info("SQL Server connection closed.")

    logging.info("=== ETL PHASE COMPLETED ===")


# --------------------------------
# ENTRY POINT
# --------------------------------
if __name__ == "__main__":
    logging.info(">>> Running ETL Pipeline Script <<<")
    run_et_pipeline()
