from modules.fetch_invoices import fetch_invoices
# from modules.new_processor import group_db_rows_to_invoices  
import pyodbc
import os
from dotenv import load_dotenv
from logger import logger

load_dotenv()
def update_invoice_metadata(invoice_db_id: str, update_data: dict):
    if not invoice_db_id:
        logger.warning("No invoice DB ID provided to update_invoice_metadata.")
        return
    
    if not update_data:
        logger.warning("Empty update_data provided to update_invoice_metadata.")
        return

    conn = None
    cursor = None

    logger.info(f"Starting DB update for invoice ID: {invoice_db_id}")

    try:
        conn_str = (
            f"DRIVER={os.getenv('MSSQL_DRIVER')};"
            f"SERVER={os.getenv('MSSQL_SERVER')};"
            f"DATABASE={os.getenv('MSSQL_DATABASE')};"
            f"UID={os.getenv('MSSQL_USERNAME')};"
            f"PWD={os.getenv('MSSQL_PASSWORD')}"
        )
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()

        query = """
        UPDATE StagingSales_CT
        SET 
            LHDN_Document_Id = ?, 
            LHDN_Unique_Id = ?, 
            LHDN_Uuid = ?, 
            LHDN_Error_Details = ?, 
            LHDN_Warning_Details = ?, 
            LHDN_Inv_Status = ?, 
            LHDN_Cancelation_Reason = ?, 
            LHDN_Qr_Code = ?, 
            LHDN_Govt_Url = ?
        WHERE Id = ?
        """

        params = (
            update_data.get("LHDN_Document_Id"),
            update_data.get("LHDN_Unique_Id"),
            update_data.get("LHDN_Uuid"),
            update_data.get("LHDN_Error_Details"),
            update_data.get("LHDN_Warning_Details"),
            update_data.get("LHDN_Inv_Status"),
            update_data.get("LHDN_Cancelation_Reason"),
            update_data.get("LHDN_Qr_Code"),
            update_data.get("LHDN_Govt_Url"),
            invoice_db_id  # Use the function parameter here
        )

        cursor.execute(query, params)
        conn.commit()

        logger.info(f"Invoice {invoice_db_id} metadata updated successfully.")

    except pyodbc.Error as e:
        logger.error(f"Database error for invoice {invoice_db_id}: {str(e)}")
    except Exception as ex:
        logger.error(f"Unexpected error for invoice {invoice_db_id}: {str(ex)}")
    finally:
        try:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
        except Exception as e:
            logger.warning(f"Error while closing DB connection for invoice {invoice_db_id}: {str(e)}")
