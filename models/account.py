"""this file holds the account logic"""
import csv
from datetime import datetime
import math
from db.database import connect_db, create_table

def create_account(name, initial_balance=0.0, password=None):
    """
    Creates a new account with a unique account number.
    """
    if password is None:
        raise ValueError("Password is required to create a new account.")

    conn = connect_db()
    create_table(conn)
    cursor = conn.cursor()

    # Insert new account
    cursor.execute('''
        INSERT INTO accounts (name, balance, password)
        VALUES (?, ?, ?)
    ''', (name, initial_balance, password))

    account_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return account_id

def login_account(account_id, password):
    """
    Authenticates a user and returns the account ID if login is successful.
    """
    conn = connect_db()
    cursor = conn.cursor()
    create_table(conn)  # Ensure the necessary tables exist
    cursor.execute('SELECT id, password FROM accounts WHERE id = ?', (account_id,))
    record = cursor.fetchone()
    conn.close()

    if not record:
        raise ValueError("Account does not exist.")
    
    account_id, stored_password = record
    if stored_password != password:
        raise ValueError("Incorrect password.")
    
    return account_id

def deposit(account_id, amount):
    """Deposit an amount into the specified account."""
    if amount <= 0:
        raise ValueError("Deposit amount must be positive.")
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT balance FROM accounts WHERE id = ?', (account_id,))
    balance = cursor.fetchone()
    
    if balance is None:
        raise ValueError("Account ID is invalid.")
    
    new_balance = balance[0] + amount
    cursor.execute('UPDATE accounts SET balance = ? WHERE id = ?', (new_balance, account_id))
    # Log transaction (from_account_id is NULL for deposits)
    cursor.execute('''
        INSERT INTO transactions (from_account_id, to_account_id, amount, transaction_type, description)
        VALUES (?, ?, ?, ?, ?)
    ''', (None, account_id, amount, 'deposit', 'Deposit transaction'))
    
    conn.commit()
    conn.close()
    return new_balance

def withdraw(account_id, amount):
    """Withdraw an amount from the specified account."""
    if amount <= 0:
        raise ValueError("Withdrawal amount must be positive.")
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT balance FROM accounts WHERE id = ?', (account_id,))
    balance = cursor.fetchone()
    
    if balance is None:
        raise ValueError("Account ID is invalid.")
    
    if balance[0] < amount:
        raise ValueError("Insufficient funds in the account.")
    
    new_balance = balance[0] - amount
    cursor.execute('UPDATE accounts SET balance = ? WHERE id = ?', (new_balance, account_id))
    # Log transaction (to_account_id is NULL for withdrawals)
    cursor.execute('''
        INSERT INTO transactions (from_account_id, to_account_id, amount, transaction_type, description)
        VALUES (?, ?, ?, ?, ?)
    ''', (account_id, None, amount, 'withdrawal', 'Withdrawal transaction'))
    
    conn.commit()
    conn.close()
    return new_balance

def fund_transfer(from_account_id, to_account_id, amount):
    """Transfer funds from one account number to another."""
    conn = connect_db()
    cursor = conn.cursor()
    #print(f"Transferring ₹{amount} from {from_account_id} to {to_account_id}")
    # Get balances using account IDs
    cursor.execute('SELECT id, balance FROM accounts WHERE id = ?', (from_account_id,))
    from_data = cursor.fetchone()
    #print(f"From Data: {from_data}")  # Debugging line
    cursor.execute('SELECT id, balance FROM accounts WHERE id = ?', (to_account_id,))
    to_data = cursor.fetchone()
    #print(f"To Data: {to_data}")  # Debugging line
    
    if from_data is None or to_data is None:
        raise ValueError("One or both account IDs are invalid.")
    
    from_id, from_balance = from_data
    to_id, _ = to_data
    
    if from_balance < amount:
        raise ValueError("Insufficient funds in the source account.")
    
    # Perform the transfer using account IDs
    cursor.execute('UPDATE accounts SET balance = balance - ? WHERE id = ?', (amount, from_id))
    cursor.execute('UPDATE accounts SET balance = balance + ? WHERE id = ?', (amount, to_id))
    # Log the transaction
    cursor.execute('''
        INSERT INTO transactions (from_account_id, to_account_id, amount, transaction_type, description)
        VALUES (?, ?, ?, ?, ?)
    ''', (from_id, to_id, amount, 'transfer', 'Fund transfer transaction'))
    
    conn.commit()
    conn.close()
    return True

def get_account_statement(account_id, start_date=None, end_date=None):
    """retrieve the account statement for a given account for the given period and save it as a csv"""
    conn = connect_db()
    cursor = conn.cursor()
    
    query = '''
        SELECT * FROM transactions
        WHERE from_account_id = ? OR to_account_id = ?
        AND date(timestamp) BETWEEN date(?) AND date(?)
    '''
    params = (account_id, account_id, start_date, end_date)
    
    cursor.execute(query, params)
    statements = cursor.fetchall()

    if not statements:
        conn.close()
        return "No transactions found for the specified period."
    
    # Save the results to a CSV file
    with open(f'account_statement_{account_id}.csv', 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['ID', 'From Account ID', 'To Account ID', 'Amount', 'Timestamp'])
        writer.writerows(statements)
    
    
    conn.close()
    return statements

def apply_interest():
    """Apply interest to all accounts and fixed deposits. A chron job or scheduled task should call this function periodically."""
    conn = connect_db()
    create_table(conn)  # Ensure the necessary tables exist
    cursor = conn.cursor()

    # 1. Apply 3% interest to all normal accounts (not fixed deposit holders only)
    cursor.execute("UPDATE accounts SET balance = balance * 1.03")
    
    # 2. Apply 8% interest to all fixed deposits
    cursor.execute("UPDATE fixed_deposits SET amount = amount * 1.08")

    conn.commit()
    conn.close()
    print("Interest applied successfully.")

def create_fixed_deposit(account_id, amount, maturity_date):
    """Create a fixed deposit and notify the customer of maturity amount (compound interest)."""
    conn = connect_db()
    cursor = conn.cursor()
    
    # Fetch current balance
    cursor.execute('SELECT balance FROM accounts WHERE id = ?', (account_id,))
    balance = cursor.fetchone()
    
    if balance is None or balance[0] < amount:
        conn.close()
        raise ValueError("Insufficient funds or invalid account ID.")
    
    # Insert fixed deposit record
    cursor.execute('''
        INSERT INTO fixed_deposits (account_id, amount, maturity_date) 
        VALUES (?, ?, ?)
    ''', (account_id, amount, maturity_date))
    
    # Deduct FD amount from balance
    cursor.execute('UPDATE accounts SET balance = balance - ? WHERE id = ?', (amount, account_id))
    
    conn.commit()

    # Calculate compound interest
    r = 0.08  # 8% annual interest
    n = 1     # Compounded annually
    today = datetime.today().date()
    maturity = datetime.strptime(maturity_date, "%Y-%m-%d").date()

    t = (maturity - today).days / 365.0
    maturity_amount = amount * (1 + r/n) ** (n * t)
    
    # Notify the customer
    print(f"Fixed Deposit created successfully.")
    print(f"Maturity Date: {maturity_date}")
    print(f"Maturity Amount (8% compound interest): ₹{maturity_amount:.2f}")
    
    conn.close()
    return cursor.lastrowid

def get_fixed_deposits(account_id):
    """Retrieve all fixed deposits for the given account."""
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM fixed_deposits WHERE account_id = ?', (account_id,))
    deposits = cursor.fetchall()
    
    conn.close()
    return deposits if deposits else "No fixed deposits found for this account."

def atm_pin_change(account_id, new_pin):
    """Change the ATM PIN for the account."""
    # Note: This is a placeholder function. Actual implementation would depend on how PINs are stored.
    conn = connect_db()
    cursor = conn.cursor()
    
    # Assuming there's a 'atm_pin' column in the accounts table
    cursor.execute('UPDATE accounts SET atm_pin = ? WHERE id = ?', (new_pin, account_id))
    
    conn.commit()
    conn.close()
    return "PIN changed successfully."

def check_balance(account_id):
    """Check the current balance of the account."""
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT balance FROM accounts WHERE id = ?', (account_id,))
    balance = cursor.fetchone()
    
    if balance is None:
        raise ValueError("Account ID is invalid.")
    
    conn.close()
    return balance[0]

def create_loan(account_id, amount, start_date, end_date, interest_rate=10.85):
    """Create a loan for the account."""
    conn = connect_db()
    cursor = conn.cursor()

    create_table(conn)  # Ensure the necessary tables exist
    
    # Insert loan record
    cursor.execute('''
        INSERT INTO loans (account_id, amount, interest_rate, start_date, end_date) 
        VALUES (?, ?, ?, ?, ?)
    ''', (account_id, amount, interest_rate, start_date, end_date))

    # add the loan amount to the account balance
    cursor.execute('UPDATE accounts SET balance = balance + ? WHERE id = ?', (amount, account_id))

    # Log the loan transaction
    cursor.execute('''
        INSERT INTO transactions (from_account_id, to_account_id, amount, transaction_type, description)
        VALUES (?, ?, ?, ?, ?)
    ''', (account_id, None, amount, 'loan', 'Loan creation transaction'))
    
    print(f"Loan created successfully. Amount: ₹{amount}, Start Date: {start_date}, End Date: {end_date}")

    conn.commit()
    conn.close()
    return cursor.lastrowid