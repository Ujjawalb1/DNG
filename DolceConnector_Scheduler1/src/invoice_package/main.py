# from logger import logger
# from exceptions import InvoiceExceptions
from modules.fetch_invoices import fetch_invoices
import sys
import os
from modules.new_processor import process
# from config import load_config

# from invoice_package.modules.auth import get_token
# from test.tax_exemption import exemption_test
# from datetime import date, datetime

def main():
    # Log the timestamp when the script starts
    # logger.info(f"Script started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    #data = fetch_invoices()
    # logger.info(data)
    process()

if __name__ == "__main__":
    main()
