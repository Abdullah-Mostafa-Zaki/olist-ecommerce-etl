# --- 1.Import necessary libraries
import pandas as pd
from flask import Flask, jsonify, abort

# --- 2.Initialize the Flask application
app = Flask(__name__)

# --- 3.Define file paths
PAYMENT_FILE = r'C:\Users\TINKPAD\OneDrive\Desktop\Atos\Final Project\Ecommerce Dataset\Ecommerce Dataset\olist_order_payments_dataset.csv'
REVIEWS_FILE = r'C:\Users\TINKPAD\OneDrive\Desktop\Atos\Final Project\Ecommerce Dataset\Ecommerce Dataset\olist_order_reviews_dataset.csv'

## --- 4. API Endpoint for Payment Data ---
# This is a 'decorator' that registers the function below it as an API endpoint.
@app.route('/payment', methods=['GET'])
def get_payment_data():
    """
    API endpoint to read and return data from the Payment file.

    """
    try:
        # Read the CSV file using pandas
        df = pd.read_csv(PAYMENT_FILE)
        
        # Convert the DataFrame to a list of JSON objects (records)
        data_json = df.to_dict(orient='records')
        
        return jsonify(data_json)
        
    except FileNotFoundError:
        # Handle case where the file doesn't exist
        abort(404, description=f"Resource not found: {PAYMENT_FILE}")
    except Exception as e:
        # Handle other potential errors (e.g., bad CSV format)
        abort(500, description=f"An error occurred: {str(e)}")

## --- 5. API Endpoint for Order Reviews Data ---
# This is a 'decorator' that registers the function below it as an API endpoint.
@app.route('/reviews', methods=['GET'])
def get_order_reviews_data():
    """
    API endpoint to read and return data from the Order Reviews file.
    """
    try:
        # Read the CSV file using pandas
        df = pd.read_csv(REVIEWS_FILE)
        
        # Convert the DataFrame to a list of JSON objects (records)
        data_json = df.to_dict(orient='records')
        
        return jsonify(data_json)
        
    except FileNotFoundError:
        abort(404, description=f"Resource not found: {REVIEWS_FILE}")
    except Exception as e:
        abort(500, description=f"An error occurred: {str(e)}")

if __name__ == '__main__':
    # Run the app on host 0.0.0.0 (accessible on your network)
    # and port 5000. Debug=True gives helpful errors.
    app.run(host='0.0.0.0', port=5000, debug=True)