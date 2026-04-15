import sys, os
sys.path.insert(0, "backend")
from dotenv import load_dotenv
load_dotenv("config/.env")
from app import app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)