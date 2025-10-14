import requests
import json
import os
import time
from dotenv import load_dotenv  # type: ignore
from logger import logger
from modules.fetch_invoices import fetch_invoices
from tenacity import retry, stop_after_attempt, wait_exponential  # type: ignore
# from ratelimit import limits, sleep_and_retry  # type: ignore
from modules.post_2_dolce import update_invoice_metadata  # type: ignore
from modules.invoice_status import einvoice_status

load_dotenv()

# CALLS_PER_MINUTE = 3
# PERIOD_IN_SECONDS = 60

# @sleep_and_retry
# @limits(calls=CALLS_PER_MINUTE, period=PERIOD_IN_SECONDS)
@retry(stop=stop_after_attempt(3), reraise=True, wait=wait_exponential(multiplier=1, min=2, max=10))
def post_2_cleartax(final_payload, invoice_number, db_id):
    try:
        HOST = os.getenv("HOST")
        if not HOST:
            raise ValueError("Environment variable 'HOST' is not set or is None")
        E_URL = "/einvoice/v1/documents/upload?einvoice-type=SALES_B2C"
        URL = HOST + E_URL

        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            "x-clear-tin": os.getenv("CLEAR_DOLCE_TIN"),
            "x-cleartax-auth-token": os.getenv("CLEAR_DOLCE_TOKEN")
        }

        logger.info(f"Making request to: {URL}")
        logger.info(f"Request Payload: {json.dumps(final_payload)}")

        try:
            response = requests.post(URL, json=final_payload, headers=headers, timeout=15)

            logger.info(f"Response Status Code: {response.status_code}")
            logger.info(f"Response Headers: {dict(response.headers)}")
            logger.info(f"Response Text: {response.text}")
        except Exception as e:
            logger.error(f"Request failed for invoice number {invoice_number}: {str(e)}")
            raise
        invoices = fetch_invoices()
        invoice_number = invoices[0].get("invoice_number") if isinstance(invoices, list) and invoices else None
        logger.info(f"Fetched Invoice Number: {invoice_number}")

        if response.status_code == 429:
            logger.warning("Rate limit exceeded, will retry...")
            raise requests.exceptions.RequestException("Rate limit exceeded")

        response.raise_for_status()

        if response.text.strip():
            try:
                json_response = response.json()
                logger.info(f"Response JSON: {json.dumps(json_response, indent=2)}")

                document_responses = json_response.get("DocumentResponses", [])
                document_id = document_responses[0].get("DocumentId") if document_responses else None

                if document_id:
                    logger.info(f"Document uploaded successfully. documentId: {document_id}")

                    time.sleep(30)  # Optional wait before checking status
                    status = einvoice_status(document_id)
                    logger.info(f"Status for document {document_id}: {status}")

                    # Prepare update payload for DB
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

                    update_invoice_metadata(db_id, update_data)

                else:
                    logger.warning("No documentId found in upload response")
                    return {"upload_response": json_response}

            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON: {str(e)}")
                return None
        else:
            logger.error("Empty response from ClearTax upload API")
            return None

    except requests.exceptions.RequestException as e:
        logger.error(f"Request failed: {str(e)}")
        raise
    except Exception as e:
        logger.exception("Unexpected error")
        return None
