import pyodbc
import os
from dotenv import load_dotenv
from logger import logger

load_dotenv()

def fetch_invoices_for_status_check():
    """
    Returns all invoices that:
     - have status in ('NOT_GENERATED', 'CONSOLIDATED', 'SUBMITTED')
     - have a non-null LHDN_Document_Id (uploaded)
    """
    invoices = []
    conn = None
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
            SELECT Id, LHDN_Document_Id
            FROM StagingSales_CT_VIEW
            WHERE LHDN_Inv_Status IN ('NOT_GENERATED', 'null', 'NULL', 'CONSOLIDATED', 'SUBMITTED')
              AND LHDN_Document_Id IS NOT NULL
        """
        cursor.execute(query)
        for row in cursor.fetchall():
            invoices.append({"dbId": row.Id, "documentId": row.LHDN_Document_Id})
    except Exception as e:
        logger.error(f"Error fetching invoices for status check: {str(e)}")
    finally:
        if conn:
            conn.close()
    return invoices
