from flask import Flask, request, jsonify
from flask_cors import CORS
from waitress import serve
import pandas as pd
import os
import logging
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
SERVER_PORT = os.getenv("SERVER_PORT", "5050")
AUTH_TOKEN = os.getenv("AUTH_TOKEN", "")

app = Flask(__name__)
CORS(app)

# Logging setup
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
log_file = os.path.join(ROOT_DIR, 'writeback.log')

logger = logging.getLogger()
logger.setLevel(logging.INFO)

try:
    file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
    file_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s: %(message)s'))
    logger.addHandler(file_handler)
except PermissionError:
    print("WARNING: Cannot write to writeback.log")

console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s: %(message)s'))
logger.addHandler(console_handler)

# Data file setup
# DATA_FILE = os.path.join(ROOT_DIR, 'calculatekpi.csv')
DATA_FILE = r"\\fiatqlikuatconsumer2.vpc.verizon.com\Finance\Core Finance Facts\Gold Layer\Definitions\calculatekpi.csv"

if not os.path.exists(DATA_FILE):
    pd.DataFrame(columns=['kpi_name', 'kpi_desc', 'kpi_func', 'created_at', 'created_by']).to_csv(DATA_FILE, index=False)

# Middleware: Token-only check
def is_authorized(req):
    token = req.headers.get("Authorization", "").replace("Bearer ", "").strip()
    if token != AUTH_TOKEN:
        logger.warning(f"Unauthorized token attempt from IP {request.remote_addr}")
        return False
    return True

# Routes
@app.route('/write', methods=['POST'])
def write_data():
    logger.info(f"Write request received from IP: {request.remote_addr}")

    if not is_authorized(request):
        return jsonify({"error": "Unauthorized"}), 401

    try:
        incoming = request.json
        if not incoming:
            logger.warning("No JSON received")
            return jsonify({"error": "No JSON received"}), 400

        incoming.setdefault("created_at", datetime.utcnow().isoformat())
        df = pd.read_csv(DATA_FILE)
        df = pd.concat([df, pd.DataFrame([incoming])], ignore_index=True)
        df.to_csv(DATA_FILE, index=False)
        logger.info(f"Write success: {incoming}")
        return jsonify({"message": "Data written successfully."})
    except Exception as e:
        logger.exception("Write failed")
        return jsonify({"error": str(e)}), 500
    
@app.route('/define/write', methods=['POST'])
def write_define_kpi():
    logger.info(f"DefineKPI write request received from IP: {request.remote_addr}")

    if not is_authorized(request):
        return jsonify({"error": "Unauthorized"}), 401

    try:
        incoming = request.json
        if not incoming:
            logger.warning("No JSON received")
            return jsonify({"error": "No JSON received"}), 400

        # Add a created_at timestamp if not provided
        incoming.setdefault("created_at", datetime.utcnow().isoformat())

        # define_file = "definekpi.csv"
        # define_file = os.path.join(ROOT_DIR, "definekpi.csv")
        define_file = r"\\fiatqlikuatconsumer2.vpc.verizon.com\Finance\Core Finance Facts\Gold Layer\Definitions\definekpi.csv"

        

        # If file doesn't exist, create it with headers
        if not os.path.exists(define_file):
            pd.DataFrame([incoming]).to_csv(define_file, index=False)
        else:
            df = pd.read_csv(define_file)
            df = pd.concat([df, pd.DataFrame([incoming])], ignore_index=True)
            df.to_csv(define_file, index=False)

        logger.info(f"DefineKPI write success: {incoming}")
        return jsonify({"message": "DefineKPI data written successfully."})
    except Exception as e:
        logger.exception("DefineKPI write failed")
        return jsonify({"error": str(e)}), 500
    


@app.route('/read', methods=['GET'])
def read_data():
    try:
        df = pd.read_csv(DATA_FILE)
        return jsonify(df.to_dict(orient='records'))
    except Exception as e:
        logger.exception("Read failed")
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "ok"})

if __name__ == '__main__':
    logger.info("Starting Waitress server on port %s", SERVER_PORT)

    # === PRODUCTION (use with NGINX reverse proxy)
    serve(app, host='0.0.0.0', port=int(SERVER_PORT), _quiet=False)

    # === DEVELOPMENT (uncomment below to run directly with HTTPS certs)
    # import ssl, glob
    # cert_files = glob.glob("certs/*.pem")
    # cert_file = next((f for f in cert_files if "crt" in f or "chain" in f), None)
    # key_file = next((f for f in cert_files if "key" in f), None)
    #
    # if not cert_file or not key_file:
    #     raise FileNotFoundError("Required certificate or key file not found in 'certs/' folder.")
    #
    # ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    # ssl_context.load_cert_chain(certfile=cert_file, keyfile=key_file)
    # serve(app, host='0.0.0.0', port=int(SERVER_PORT), _quiet=False, ssl_context=ssl_context)
