## code to create a table from a CSV file and enter the data into docker



import pandas as pd
import numpy as np
import os
import sys
from db_connector import get_connection
def create_table_csv(csv_file, table_name):
    # Read CSV file with headers, keep data as is
    df = pd.read_csv(csv_file, dtype=str, keep_default_na=False, na_values=[''])  # everything as string, blanks as ''

    # Clean: Replace empty strings and inf/nan with None for SQL NULL
    df = df.replace({'': None, np.nan: None, np.inf: None, -np.inf: None})
    
    # Explicitly treat all columns as object dtype for SQL NVARCHAR compatibility
    df = df.astype(object)
    
    # Dynamic CREATE TABLE: all columns as NVARCHAR(MAX)
    col_defs = [f'[{col}] NVARCHAR(MAX)' for col in df.columns]
    create_stmt = f"CREATE TABLE [{table_name}] ({', '.join(col_defs)})"

    conn = get_connection()
    cursor = conn.cursor()

    # Optional: drop if exists
    cursor.execute(f"IF OBJECT_ID('{table_name}', 'U') IS NOT NULL DROP TABLE [{table_name}]")
    cursor.execute(create_stmt)
    conn.commit()

    # Prepare and do batch insert
    placeholders = ', '.join(['?' for _ in df.columns])
    columns = ', '.join([f'[{c}]' for c in df.columns])
    insert_stmt = f"INSERT INTO [{table_name}] ({columns}) VALUES ({placeholders})"
    data = df.values.tolist()
    cursor.executemany(insert_stmt, data)
    conn.commit()

    cursor.close()
    conn.close()
    print(f"✅ Table '{table_name}' created, {len(df)} rows inserted from '{csv_file}'.")

if __name__ == '__main__':
    # Optional: take csv and tablename as command line args
    current_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(current_dir, 'DnGDUMMYDATAnew.csv')

    if len(sys.argv) == 3:
        create_table_csv(sys.argv[1], sys.argv[2])
    else:
        # Default/For direct run, set filenames here
        create_table_csv(csv_path, 'Invoices')
