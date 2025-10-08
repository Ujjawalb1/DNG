# DolceConnectorScheduler

A connector/scheduler utility to fetch invoice data from your ERP system, process/group/format it, and send it to external systems like ClearTax via API.  
This module is designed to be deployed as a CLI/executable or reusable script and fits into larger automation or integration pipelines.

## Table of Contents

- [Overview](#overview)
- [Folder Structure](#folder-structure)
- [Setup](#setup)
- [Configuration](#configuration)
- [Usage](#usage)
- [Building as an Executable](#building-as-an-executable)
- [Logging](#logging)
- [Contributing](#contributing)
- [Contact](#contact)

## Overview

This project:

- Connects to Microsoft SQL Server using pyodbc
- Fetches and processes invoices from an ERP staging table
- Handles grouping and transformation for invoices and line items
- Safely manages `None`/null fields and logs errors
- Prepares/encodes a JSON payload to external APIs (e.g., ClearTax)
- Can be run as a Python script or bundled as a Windows executable

## Folder Structure

DolceConnectorScheduler/
│ README.md
│ requirements.txt
│ main.py
│
├── modules/
│ db_connector.py
│ fetch_invoices.py
│ final_payload.py
│ my_base64.py
│ post_2_dolce.py
│ POST_cleartax.py
│ utils.py
│ config.ini
│
├── logger.py



## Setup

1. **Clone the repo:**
    ```
    git clone <your-org-repo-url>
    cd DolceConnectorScheduler
    ```

2. **Install dependencies:**  
   If using a virtual environment (recommended):
    ```
    python -m venv .venv
    # On Windows:
    .venv\Scripts\activate
    # On macOS/Linux:
    source .venv/bin/activate
    pip install -r requirements.txt
    ```

## Configuration

Edit the `modules/config.ini` and `.env` file to specify your database connection:

[mssql]
server = your-mssql-host
database = your-database
username = your-username
password = your-password


## Usage

**As a Python script:**
python main.py [<optional-invoice-number>]

If you specify an invoice number, it will process only that invoice.

**As an executable (main.exe):**
If you have bundled the application (see below), double-click or run from the command line.

## Building as an Executable

To build a Windows executable using PyInstaller:

pyinstaller --onefile --paths=. --add-data "modules/config.ini;modules" main.py

The output will be in the `dist/` directory.

## Logging

- Log output goes to the console and a log file (see `logger.py` for setup).
- Logs include important events (invoice counts, processing status) and error tracebacks for troubleshooting.

## Contributing

1. Create a feature branch or fork from `develop`.
2. Make your changes and test.
3. Push and create a Pull Request to `develop`.


## Contact

For questions, contact EngiNeo Team open an issue.

