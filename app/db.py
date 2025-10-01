import sqlite3
from typing import List, Dict, Any
from pathlib import Path
DB_FILE = Path(__file__).parent.parent / "crypto_dashboard.db" 
DB_FILE_PATH = "crypto_dashboard_data/crypto_dashboard.db"
def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row 
    return conn

def initialize_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS historical_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            timestamp INTEGER NOT NULL,
            price_usd REAL NOT NULL,
            UNIQUE(symbol, timestamp)
        );
    """)
    conn.commit()
    conn.close()

def save_historical_prices(symbol: str, prices: List[Dict[str, Any]]):
    conn = get_db_connection()
    cursor = conn.cursor()
    sql = """
        INSERT OR REPLACE INTO historical_prices (symbol, timestamp, price_usd)
        VALUES (?, ?, ?);
    """
    
    data_to_save = [(symbol.upper(), p['timestamp'], p['price_usd']) for p in prices]
    
    try:
        cursor.executemany(sql, data_to_save)
        conn.commit()
    except Exception as e:
        print(f"Database error while saving prices: {e}")
    finally:
        conn.close()

def get_historical_prices_from_db(symbol: str) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    sql = """
        SELECT timestamp, price_usd 
        FROM historical_prices 
        WHERE symbol = ? 
        ORDER BY timestamp ASC;
    """
    cursor.execute(sql, (symbol.upper(),))
    
    results = [
        {"timestamp": row['timestamp'], "price_usd": row['price_usd']}
        for row in cursor.fetchall()
    ]
    conn.close()
    return results