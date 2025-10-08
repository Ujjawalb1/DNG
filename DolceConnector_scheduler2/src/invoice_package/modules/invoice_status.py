import os
import pyodbc
import requests
from logger import logger
from modules.db_connector import get_connection as db_connector
from modules.fetch_invoices import fetch_invoices

def einvoice_status(document_id):
    headers = {
        "x-cleartax-auth-token": os.getenv("CLEAR_DOLCE_TOKEN"),
        "x-clear-tin": os.getenv("CLEAR_DOLCE_TIN"),
        "Content-Type": "application/json"
    }
    host = os.getenv("HOST")
    url = f"{host}/einvoice/v1/documents/{document_id}/status?einvoice-type=SALES_B2C"

    logger.info(f" Making request to: {url}")
    try:
        response = requests.get(url, headers=headers)
        logger.info(f" Status for document {document_id}: {response.json()}")
        return response.json()
    except Exception as e:
        logger.error(f" Error fetching status for {document_id}: {e}")
        return None


# def update_invoice_metadata(document_id):
#     status_response = einvoice_status(document_id)
#     if not status_response:
#         return

#     document_status = status_response.get("Status")
#     document_unique_id = status_response.get("LongId") or status_response.get("Uuid") or None
#     update_data = {
#         "LHDN_Unique_Id": status_response.get("DocumentId", ""),
#         "LHDN_Status": document_status or "UNKNOWN",
#     }

#     # Extract invoice number by comparing LHDN_Unique_Id with Ids from fetched invoices
#     invoices = fetch_invoices()
#     invoice_number = None

#     for invoice in invoices:
#         if not update_data.get("UniqueId"):
#             continue
#         parts = update_data["UniqueId"].split("_")
#         if len(parts) > 1 and invoice.get("Id") == parts[1]:
#             invoice_number = invoice.get("Id")
#             break

#     logger.info(f" Starting DB update for invoice number: {invoice_number}")

#     if not invoice_number:
#         logger.warning(" Could not determine invoice number from document_id mapping")
#         return

#     try:
#         conn = db_connector()
#         cursor = conn.cursor()
#         update_query = """
#             UPDATE Invoices
#             SET LHDN_Unique_Id = ?, LHDN_Inv_Status = ?
#             WHERE Id = ?
#         """
#         cursor.execute(update_query, (update_data["LHDN_Unique_Id"], update_data["LHDN_Status"], invoice_number))
#         conn.commit()
#         logger.info(f" Database updated successfully for invoice: {invoice_number}")
#     except pyodbc.Error as e:
#         logger.error(f" Database error for invoice {invoice_number}: {e}")
#     finally:
#         try:
#             cursor.close()
#             conn.close()
#         except Exception as e:
#             logger.warning(f" Error while closing DB connection for invoice {invoice_number}: {e}")
