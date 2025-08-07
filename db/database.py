import sqlite3

def connect_db(db_name=':memory:'):
    """Connect to the SQLite database."""
    conn = sqlite3.connect("bank.db")
    return conn

def create_table(conn):
    """create an account table if it does not exist."""
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            balance REAL NOT NULL DEFAULT 0.0,
            password TEXT NOT NULL,
            atm_pin TEXT DEFAULT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    """create a transaction table if it does not exist."""
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_account_id INTEGER,
            to_account_id INTEGER,
            amount REAL NOT NULL,
            transaction_type TEXT NOT NULL,
            description TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (from_account_id) REFERENCES accounts(id),
            FOREIGN KEY (to_account_id) REFERENCES accounts(id)
        )
    ''')

    """create a fixed deposit account table if it does not exist."""
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fixed_deposits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER,
            amount REAL NOT NULL,
            maturity_date DATE NOT NULL,
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER,
            amount REAL NOT NULL,
            interest_rate REAL NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        )
    ''')

    # --- One-time sequence update logic ---
    cursor.execute("SELECT COUNT(*) FROM accounts")
    count = cursor.fetchone()[0]

    if count == 0:
        # Insert dummy row to initialize sqlite_sequence
        cursor.execute('''
            INSERT INTO accounts (name, balance, password) 
            VALUES (?, ?, ?)
        ''', ("dummy", 0.0, "dummy_password"))

        # Delete the dummy row
        cursor.execute("DELETE FROM accounts WHERE name = 'dummy'")

        # Set sequence so that next account ID will be 10000
        cursor.execute("UPDATE sqlite_sequence SET seq = 9999 WHERE name = 'accounts'")

    conn.commit()
    #conn.close()



