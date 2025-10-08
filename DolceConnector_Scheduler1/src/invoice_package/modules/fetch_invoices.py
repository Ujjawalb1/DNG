import sys
import os
from logger import logger
from modules.db_connector import get_connection as db_connector


def fetch_invoices(invoice_number=None):
    conn = db_connector()
    cursor = conn.cursor()

    query = """
SELECT

    Supplier_RegistrationName,
    Supplier_0_Id_Value,
    Supplier_1_Id_SchemeID,
    Supplier_1_Id_Value,
    Supplier_Contact_ElectronicMail,
    Supplier_IndustryClassificationCode_Value,
    Supplier_PostalAddress_Line1,
    Supplier_PostalAddress_Line2,
    Supplier_PostalAddress_Line3,
    Supplier_PostalAddress_CityName,
    Supplier_PostalAddress_State,
    InvoiceLine_Item_OriginCountry_CountryCode,
    Supplier_Contact_Telephone,
    InvoiceTypeCode_Value,
    Id,
    IssueDate,
    IssueTime,
    DocumentCurrencyCode,
    InvoiceLine_Item_ClassificationCode,
    InvoiceLine_Id,
    InvoiceLine_Item_Description,
    InvoiceLine_Price_Value,
    InvoiceLine_Line_Quantity,
    InvoiceLine_PriceExtension_Value,
    InvoiceLine_LineExtensionAmount_Value,
    InvoiceLine_Line_TaxTotal_TaxSubTotal_TaxCategory_Id,
    InvoiceLine_Line_TaxTotal_TaxSubTotal_Percent,
    InvoiceLine_Line_TaxTotal_TaxAmount_Value,
    InvoiceLine_Line_TaxTotal_TaxSubTotal_TaxableAmount_Value,
    InvoiceLine_Line_AllowanceCharge_Amount_Value,
    LegalMonetaryTotal_TaxExclusiveAmount_Value,
    TaxTotal_TaxAmount_Value,
    LegalMonetaryTotal_TaxInclusiveAmount_Value,
    LegalMonetaryTotal_PayableAmount_Value
FROM
    StagingSales_CT_VIEW
WHERE
    LHDN_Inv_Status != 'VALID'
    OR LHDN_Inv_Status IN ('FAILED', 'INVALID')
    OR LHDN_Inv_Status IS NULL
    OR LHDN_Inv_Status = ''
"""
    if invoice_number:
        query += " AND Id = ?"
        print(f"Filtering for invoice_number: '{invoice_number}'")
        cursor.execute(query, (invoice_number,))
    else:
        cursor.execute(query)

    columns = [column[0] for column in cursor.description]
    invoices = [dict(zip(columns, row)) for row in cursor.fetchall()]

    cursor.close()
    conn.close()

    logger.info(f"Fetched {len(invoices)} invoices from DB")
    return invoices
