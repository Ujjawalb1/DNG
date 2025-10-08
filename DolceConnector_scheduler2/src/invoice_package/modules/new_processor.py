import json
from modules.invoice_status import einvoice_status
from modules.post_2_dolce import update_invoice_metadata
from modules.status_check import fetch_invoices_for_status_check
from logger import logger

def process():
    invoices = fetch_invoices_for_status_check()
    logger.info(f"Found {len(invoices)} invoice(s) to check status.")

    for inv in invoices:
        try:
            document_id = inv['documentId']
            db_id = inv['dbId']
            logger.info(f"Checking status for document ID: {document_id}")

            # status = einvoice_status(document_id)  # Call ClearTax status API
            
            # logger.info(f"Status received for document {document_id}: {status.get('Status')}")


            status = einvoice_status(document_id)

            if status is None:
                logger.warning(f"No response for document {document_id}, skipping update.")
                continue

            # Check if response contains an error
            if status.get("ErrorDetails") or "Status" not in status or status.get("Status") is None:
                logger.warning(f"ClearTax returned error or no status for doc {document_id}: {status.get('ErrorDetails')}")
                # Optionally update only error details, or skip DB update to keep old status
                continue  # Skip update or handle accordingly


            update_data = {
                "LHDN_Document_Id": status.get("DocumentId"),
                "LHDN_Unique_Id": status.get("UniqueIdentifier"),
                "LHDN_Uuid": status.get("Uuid"),
                "LHDN_Error_Details": json.dumps(status.get("Errors")),
                "LHDN_Warning_Details": json.dumps(status.get("Warnings")),
                "LHDN_Inv_Status": status.get("Status"),
                "LHDN_Cancelation_Reason": status.get("CancelReason"),
                "LHDN_Qr_Code": status.get("QrCode"),
                "LHDN_Govt_Url": status.get("GovtUrl")
            }

            update_invoice_metadata(db_id, update_data)  # Update DB
            
            logger.info(f"Updated invoice metadata for DB Id {db_id} with latest status.")
        except Exception as e:
            logger.error(f"Failed status check or update for DB Id {inv['dbId']} DocumentId {inv['documentId']}: {str(e)}")
