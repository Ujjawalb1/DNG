import pyodbc
import configparser
import os 
def get_connection():
    config = configparser.ConfigParser()
    config_path = os.path.join(os.path.dirname(__file__), 'config.ini')

    config.read(config_path)

    server = config['mssql']['server']
    database= config['mssql']['database']
    username = config['mssql']['username']
    password = config['mssql']['password']

    conn_str = (
        'DRIVER={ODBC Driver 17 for SQL Server};'
        f'SERVER={server};'
        f'DATABASE={database};'
        f'UID={username};'
        f'PWD={password}'
    )

    try:
        conn = pyodbc.connect(conn_str)
        print("Connection successful!")
        conn.close()
    except Exception as e:
        print(f"Connection Failed: {e}")

    return pyodbc.connect(conn_str)