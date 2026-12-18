# -*- coding: utf-8 -*-
"""
Aarogyam Medical Billing & POS System
Web Full-Stack Edition (React.js Frontend + Python FastAPI Backend)
"""
import os
import sys
import threading
import time
import webbrowser
import uvicorn
#demo

# Ensure project root is in sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env"))
except ImportError:
    pass

from python_app.core.database import JSONDatabase
from python_app.core.services import BackupService

def open_browser(url: str, delay: float = 1.5):
    time.sleep(delay)
    try:
        webbrowser.open(url)
    except Exception as e:
        print(f"[Warning] Could not auto-launch browser: {e}")

def main():
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "127.0.0.1")
    url = f"http://{host}:{port}"

    print("=" * 70)
    print("   🏥  AAROGYAM MEDICAL BILLING & POS SYSTEM")
    print("   🚀  Full-Stack: React.js Frontend + Python FastAPI Backend")
    print("=" * 70)
    print(f"   📡 Server URL:         {url}")
    print(f"   📖 API Documentation:  {url}/docs")
    print(f"   💾 Database:           MongoDB Atlas ({os.environ.get('MONGODB_DATABASE', 'aarogyam_medical_billing')})")
    print(f"   ⚡ POS Engine:         Active (FEFO batch selector & Barcode scanner)")
    print("=" * 70)

    # Initialize database & run daily catch-up backup
    db = JSONDatabase()
    BackupService.check_and_perform_auto_backup_if_needed("backups")

    # Launch browser automatically if not in headless/container mode
    if os.environ.get("NO_BROWSER", "0") != "1":
        browser_thread = threading.Thread(target=open_browser, args=(url, 1.2), daemon=True)
        browser_thread.start()

    # Start Uvicorn ASGI Server
    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        log_level="info",
        reload=False
    )

if __name__ == "__main__":
    main()
