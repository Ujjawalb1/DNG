from operator import inv
import os
import sys
# import json
from modules.post_2_dolce import update_invoice_metadata
from modules.final_payload import cleartax
import logger
from modules.utils import get_state_codes
from modules.fetch_invoices import fetch_invoices
from modules.db_connector import get_connection
from modules.POST_cleartax import post_2_cleartax
# from modules.final_payload import final_payload
import logging
import re
from collections import  defaultdict
import datetime
import requests
import time
from modules.my_base64 import json2base64
from collections import defaultdict


invoices = fetch_invoices()
logger = logging.getLogger(__name__)

def to_2_decimal(value):
    try:
        return round(float(value),2)
    except (ValueError, TypeError):
        return 0.00
    


Send_To_Cleartax = False # set it false to check the payloads without sending to cleartax.


def extract_invoice_number(raw_id):
    # Extract the last numeric part from the ID
    match = re.search(r'(\d{4})(\d{8})$', str(raw_id))
    if match:
        year = match.group(1)
        number = match.group(2)
        return f"{year}{number}"
    return str(raw_id)

def group_db_rows_to_invoices(db_rows):
    invoices = defaultdict(lambda: {"items": []})

    for row in db_rows:
        inv_id = row['Id']  # DB column for Document Number
        invoice = invoices[inv_id]

        if not invoice.get("invoiceNumber"):
            # ===== HEADER LEVEL FIELDS =====
            invoice_number = extract_invoice_number(row["Id"])
            invoice.update({
                "invoiceNumber": invoice_number,
                "dbId": inv_id,
                "invoiceDate": row["IssueDate"],
                "invoiceTime": row.get("IssueTime"),
                "documentType": row.get("InvoiceTypeCode_Value", "INVOICE"),
                "invoiceCurrency": row.get("DocumentCurrencyCode", "MYR"),
                "homeExchangeRate": 1,  # placeholder for now

                # ---- Totals / Monetary ----
                "preTaxAmount": row.get("LegalMonetaryTotal_TaxExclusiveAmount_Value", 0),
                "taxAmount": row.get("TaxTotal_TaxAmount_Value", 0),
                "totalAmount": row.get("LegalMonetaryTotal_TaxInclusiveAmount_Value", 0),
                "totalPayable": row.get("LegalMonetaryTotal_PayableAmount_Value", 0),

                # ===== SUPPLIER FIELDS =====
                "supplier.partyName": row.get("Supplier_RegistrationName"),
                "supplier.tin": row.get("Supplier_0_Id_Value", "").replace(" ", ""),
                "supplier.registrationType": row.get("Supplier_1_Id_SchemeID"),
                "supplier.registrationNumber": str(row.get("Supplier_1_Id_Value", "")).split('.')[0],
                "supplier.contactEmail": row.get("Supplier_Contact_ElectronicMail"),
                "supplier.msicCode": row.get("Supplier_IndustryClassificationCode_Value"),
                "supplier.addressLine1": row.get("Supplier_PostalAddress_Line1", ""),
                "supplier.addressLine2": row.get("Supplier_PostalAddress_Line2", ""),
                "supplier.addressLine3": row.get("Supplier_PostalAddress_Line3", ""),
                "supplier.cityName": row.get("Supplier_PostalAddress_CityName", ""),
                "supplier.state": row.get("Supplier_PostalAddress_State", ""),
                "supplier.country": row.get("Supplier_PostalAddress_Country", "MYS"),
                "supplier.contactNumber": row.get("Supplier_Contact_Telephone"),

                # ===== PLACEHOLDER BUYER FIELDS (add when DB has them) =====
                "billTo.partyName": "NULL",  # Replace
                "Buyer_Registration_Number": "NULL",
                "Buyer_Registration_Type": "NULL",
                "billTo.address.streetAddress": "NULL",
                "billTo.address.city": "NULL",
                "billTo.address.postalCode": "00000",
                "billTo.address.state": "",
                "billTo.address.country": "MYS",
                "E_invoicing_Notification_Email_Address": "NULL",
                "Telephone_Number_Please_include_country_code_area_code_and_telephone": "NULL",
                "Tax_registration_No_TIN_Number": "NULL",
                "VAT_Registration_No_SST_Number": "NULL",
            })

        # ===== LINE ITEM =====
        item = {
            "sInvItemId": row.get("InvoiceLine_Id"),
            "classificationCode": row.get("InvoiceLine_Item_ClassificationCode", "00000"),
            "invoiceItems": {
                "description": row.get("InvoiceLine_Item_Description", ""),
                "unitPrice": row.get("InvoiceLine_Price_Value", 0),
                "serviceQuantity": row.get("InvoiceLine_Line_Quantity", 1),

                "preTaxAmount": row.get("InvoiceLine_Line_TaxTotal_TaxSubTotal_TaxableAmount_Value", 0),
                "lineExtensionAmount": row.get("InvoiceLine_LineExtensionAmount_Value", 0),
                "costShare": {"percent": 100},  # normally assumed 100 if not split

                # Discount/charges placeholders (not in DB yet)
                "discount": {
                    "percent": 0,
                    "reason": "NA"
                },
                "AllowanceCharge": {
                    "amount": row.get("InvoiceLine_Line_AllowanceCharge_Amount_Value", 0),
                    "reason": "NA"
                },

                "tax": {
                    "amount": row.get("InvoiceLine_Line_TaxTotal_TaxAmount_Value", 0),
                    "name": row.get("InvoiceLine_Line_TaxTotal_TaxSubTotal_TaxCategory_Id", ""),  # SST or blank = use for tax type
                    "percent": row.get("InvoiceLine_Line_TaxTotal_TaxSubTotal_Percent", 0)
                }
            }

        }

        invoice["items"].append(item)

    return list(invoices.values())

def process_line_item(item, invoice_currency):
    inv = item["invoiceItems"]
    qty= to_2_decimal(inv["serviceQuantity"])
    unit_price = to_2_decimal(inv["unitPrice"])
    # discount_percent = to_2_decimal(inv.get("discount",{}).get("percent",0))
    discount_amount = to_2_decimal(inv.get("AllowanceCharge", {}).get("amount", 0) or 0)
    item_price_extension = unit_price * qty
    line_extension_amount = item_price_extension - discount_amount

    item["line_extension_amount"] = line_extension_amount

    return {
        "Id": item.get("sInvItemId"),
        "InvoicedQuantity": {
            "Quantity": qty,
            "UnitCode": "H87"  # Unit of measure
        },
        "Item": {
            "CommodityClassification": [{
                "ItemClassificationCode": {
                    "ListID": "CLASS",
                    "Value": item.get("classificationCode")
                }
            }],
            "ProductTariffCode": {
                "ItemClassificationCode": {
                    "Value": item.get("classificationCode")
                }
            },
            "Description": inv.get("description"),
            "OriginCountry": {"IdentificationCode": {"CountryCode": "MYS"}}
        },
        "ItemPriceExtension": {
            "Amount": {
                "CurrencyID": invoice_currency,
                "Value": to_2_decimal(item_price_extension)
            }
        },
        "AllowanceCharge": [{
            "ChargeIndicator": "false" if discount_amount else "true",
            "MultiplierFactorNumeric": "0",
            "AllowanceChargeReason": "NA", # inv.get("discount", {}).get("reason", "Standard Discount"),
            "Amount": {
                "CurrencyID": invoice_currency,
                "Value": to_2_decimal(discount_amount)
            }
        }],
        "Price": {
            "PriceAmount": {
                "CurrencyID": invoice_currency,
                "Value": unit_price
            }
        },
        "LineExtensionAmount": {
            "CurrencyID": invoice_currency,
            "Value": to_2_decimal(line_extension_amount)
        },
        "TaxTotal": {
            "TaxAmount": {
                "CurrencyID": invoice_currency,
                "Value": to_2_decimal(inv["tax"].get("amount", 0))
            },
            "TaxSubtotal": [{
                "TaxAmount": {
                    "CurrencyID": invoice_currency,
                    "Value": to_2_decimal(inv["tax"].get("amount", 0))
                },
                "TaxableAmount": {
                    "CurrencyID": invoice_currency,
                    "Value": to_2_decimal(line_extension_amount)
                },
                "TaxCategory": {
                    "Id": "06" if inv["tax"].get("name") else "E",
                    "TaxExemptionReason": "NA" if inv["tax"].get("name") else "Exempted Transaction"
                },
                "Percent": to_2_decimal(inv["tax"].get("percent", 0) )
            }]
        }
    }  


# ➤ Builds full header + totals ClearTax JSON
def build_cleartax_payload(inv):
    currency = inv.get("invoiceCurrency", "MYR")
    processed_lines = [process_line_item(item, currency) for item in inv["items"]]
    total_line_extension_amount = sum(to_2_decimal(item.get("line_extension_amount", 0)) for item in inv["items"])
    discount_amount = to_2_decimal(inv.get("AllowanceCharge", {}).get("amount", 0) or 0)
    # Calculate header-level tax from line items
    tax_amount = sum(to_2_decimal(item["invoiceItems"]["tax"].get("amount", 0)) for item in inv["items"])
    tax_percent = inv["items"][0]["invoiceItems"]["tax"].get("percent", 0) if inv["items"] else 0
    tax_category_id = inv["items"][0]["invoiceItems"]["tax"].get("name", "") if inv["items"] else ""

    return {
        "InvoiceTypeCode": {"Value": "01"},
        "IssueDate": str(datetime.date.today()),
        "IssueTime": "00:00:00",
        "DocumentCurrencyCode": currency,
        "Id": inv.get("invoiceNumber"),

        # "AccountingCustomerParty": {
        #     "Party": {
        #         "Contact": {
        #             # "ElectronicMail": inv.get("Customer_Contact_ElectronicMail", "NULL"),
        #             "Telephone": "9522616166"
        #         },
        #         "PartyIdentification": [
        #             {"Id": {"SchemeID": "TIN", "Value": inv.get("Tax_registration_No_TIN_Number")}},
        #             {"Id": {"SchemeID": "BRN", "Value": inv.get("Buyer_Registration_Number")}},
        #             {"Id": {"SchemeID": "SST", "Value": "NA"}}
        #         ],
        #         "PartyLegalEntity": {
        #             "RegistrationName": inv.get("billTo.partyName")
        #         },
        #         "PostalAddress": {
        #             "AddressLine": [{"Line": inv.get("billTo.address.streetAddress")}],
        #             "CityName": inv.get("billTo.address.city"),
        #             "CountrySubentityCode":"14",
        #             "PostalZone": inv.get("billTo.address.postalCode"),
        #             "Country": {"IdentificationCode": {"CountryCode": inv.get("billTo.address.country", "MYS")}}
        #         }
        #     }
        # },

        "AccountingSupplierParty": {
            "Party": {
                "Contact": {
                    "ElectronicMail": inv.get("supplier.contactEmail", ""),
                    "Telephone":"+85235111309"
                },
                "IndustryClassificationCode": {
                    "Value": inv.get("supplier.msicCode", ""),
                    "Name": "NOT APPLICABLE"
                },
                "PartyIdentification": [
                    {"Id": {"SchemeID": "TIN", "Value": inv.get("supplier.tin")}},
                    {"Id": {"SchemeID": "BRN", "Value": inv.get("supplier.registrationNumber")}},
                    {"Id": {"SchemeID": "SST", "Value": "NA"}},
                    {"Id": {"SchemeID": "TTX", "Value": "NA"}},

                    # {"Id": {"SchemeID": "SST", "Value": "B10-2407-32000032"}}
                ],
                "PartyLegalEntity": {
                    "RegistrationName": inv.get("supplier.partyName", ""),
                },
                "PostalAddress": {
                    "AddressLine": [{"Line": inv.get("supplier.addressLine1", "")}],
                    "CityName": inv.get("supplier.cityName", ""),
                    "PostalZone": "55188",
                    "CountrySubentityCode": "14",
                    "Country": {"IdentificationCode": {"CountryCode": inv.get("supplier.country", "MYS")}}
                }
            }
        },

        "InvoiceLine": processed_lines,  # Will be attached later

        "AllowanceCharge": [
            {
                "ChargeIndicator": "false" if discount_amount else "true",
                "MultiplierFactorNumeric": discount_amount / 100,
                "AllowanceChargeReason": "Standard Discount",
                "Amount": {"CurrencyID": currency, "Value": discount_amount}
            }
        ],

        "TaxTotal": [
        {
            "TaxAmount": {"CurrencyID": currency, "Value": to_2_decimal(tax_amount)},
            "TaxableAmount": {"CurrencyID": currency, "Value": to_2_decimal(total_line_extension_amount)},
            "TaxSubtotal": [{
                "TaxAmount": {"CurrencyID": currency, "Value": to_2_decimal(tax_amount)},
                "TaxableAmount": {"CurrencyID": currency, "Value": to_2_decimal(total_line_extension_amount)},
                "TaxCategory": {
                    "Id": "06" if tax_category_id else "E",
                    "TaxExemptionReason": "" if tax_category_id else "Exempted Transaction"
                    },
                    # "Percent": to_2_decimal(tax_percent)
                }]
            }
        ],

        "LegalMonetaryTotal": {
            "TaxExclusiveAmount": {"CurrencyID": currency, "Value": to_2_decimal(inv.get("preTaxAmount"))},
            "LineExtensionAmount": {"CurrencyID": currency, "Value": to_2_decimal(total_line_extension_amount)},
            "TaxInclusiveAmount": {"CurrencyID": currency, "Value": to_2_decimal(inv.get("totalAmount"))},
            "PayableAmount": {"CurrencyID": currency, "Value": to_2_decimal(inv.get("totalPayable", inv.get("totalAmount")))}
        }
    }


def process():
    invoice_number_to_test = sys.argv[1] if len(sys.argv) > 1 else None
    # to test with a specific invoice number, run: python new_processor.py <invoice_number> 
    db_rows = fetch_invoices(invoice_number_to_test)
    grouped = group_db_rows_to_invoices(db_rows)

    for inv in grouped:
        # Only process the invoice if it matches the test number (or process all if not specified)
        if invoice_number_to_test and inv.get("invoiceNumber") != invoice_number_to_test:
            continue
        try:
            logger.info(f" Processing invoice: {inv.get('invoiceNumber')}")
            logger.info(f"Invoice Item Count:{len(inv['items'])}")

            # Build header
            try:
                payload = build_cleartax_payload(inv)
            except Exception as build_err:
                logger.error(f"Failed to build payload for invoice {inv.get('invoiceNumber')}: {str(build_err)}")
                continue
            logger.info(f"Payload for invoice number:{inv['invoiceNumber']}")
            # Process and attach lines
            try:
                payload["InvoiceLine"] = [
                    process_line_item(item, payload["DocumentCurrencyCode"])
                    for item in inv["items"]
            ]
            except Exception as line_err:
                logger.error(f"Failed to process line items for invoice {inv.get('invoiceNumber')}: {str(line_err)}")
                continue   

            # Encode
            base64_payload = json2base64(payload)
            cleartax_final_payload = cleartax(base64_payload)
            if Send_To_Cleartax == True or Send_To_Cleartax == False:
                response = post_2_cleartax(cleartax_final_payload, inv['invoiceNumber'], inv['dbId'])
                logger.info(f" Invoice {inv['invoiceNumber']} sent. Response: {response}")
            else:
                print(f" Skipped sending invoice {inv['invoiceNumber']} (Send_To_Cleartax = False)")

        except Exception as e:
            logger.error(f" Failed to process invoice {inv.get('invoiceNumber')}: {str(e)}")

