import random
from models.account import (
    create_account,
    deposit,
    withdraw,
    get_account_statement,
    fund_transfer,
    create_fixed_deposit,
    get_fixed_deposits,
    atm_pin_change,
    check_balance,
    login_account,
    create_loan
)

def main():
    print("Welcome to the Banking System")

    print("\n1. Create New Account")
    print("2. Access Existing Account")

    choice = input("Enter your choice (1 or 2): ").strip()

    if choice == "1":
        # New Account Creation
        name = input("Enter account holder name: ")
        password = input("Set your account password: ")
        initial_balance = float(input("Enter initial balance: "))

        try:
            account_id = create_account(name, initial_balance, password)
            print("Account created successfully.")
            print(f"Your account number is: {account_id}")
        except ValueError as ve:
            print(f"Error: {ve}")
            return

    elif choice == "2":
        # Existing Account Login
        account_number = input("Enter your account number: ").strip()
        password = input("Enter your password: ")

        try:
            # Pass 0 balance and name='' just for login; will not be used if account exists
            account_id = login_account(account_number, password=password)
            print("Login successful.")
        except ValueError as ve:
            print(f"Error: {ve}")
            return

    else:
        print("Invalid choice.")
        return

    # Logged in — Main Banking Menu
    while True:
        print("\nChoose an action:")
        print("1. Deposit")
        print("2. Withdraw")
        print("3. Check balance")
        print("4. Display transaction history")
        print("5. Fund transfer")
        print("6. Create fixed deposit")
        print("7. View fixed deposits")
        print("8. Change ATM PIN")
        print("9. Create Loan")
        print("10. Exit")

        action = input("Enter your choice: ")

        try:
            if action == "1":
                amount = float(input("Enter amount to deposit: "))
                new_balance = deposit(account_id, amount)
                print(f"Deposited ₹{amount}. New balance: ₹{new_balance}")

            elif action == "2":
                amount = float(input("Enter amount to withdraw: "))
                new_balance = withdraw(account_id, amount)
                print(f"Withdrew ₹{amount}. New balance: ₹{new_balance}")

            elif action == "3":
                current_balance = check_balance(account_id)
                print(f"Current balance: ₹{current_balance}")

            elif action == "4":
                print("Transaction History (Saved as CSV too):")
                history = get_account_statement(account_id, '2000-01-01', '2100-01-01')
                if isinstance(history, str):
                    print(history)
                else:
                    for record in history:
                        print(record)

            elif action == "5":
                to_account_id = str(input("Enter recipient account ID: "))
                amount = float(input("Enter amount to transfer: "))
                fund_transfer(account_id, to_account_id, amount)
                print(f"₹{amount} transferred successfully to Account ID {to_account_id}.")

            elif action == "6":
                amount = float(input("Enter amount for fixed deposit: "))
                maturity_date = input("Enter maturity date (YYYY-MM-DD): ")
                fd_id = create_fixed_deposit(account_id, amount, maturity_date)
                #print(f"Fixed deposit created successfully. FD ID: {fd_id}")

            elif action == "7":
                print("Fixed Deposits:")
                fDeposits = get_fixed_deposits(account_id)
                if isinstance(fDeposits, str):
                    print(fDeposits)
                else:
                    for fd in fDeposits:
                        print(fd)

            elif action == "8":
                new_pin = input("Enter new ATM PIN: ")
                msg = atm_pin_change(account_id, new_pin)
                print(msg)
            
            elif action == "9":
                amount = float(input("Enter loan amount: "))
                start_date = input("Enter loan start date (YYYY-MM-DD): ")
                end_date = input("Enter loan end date (YYYY-MM-DD): ")
                loan_id = create_loan(account_id, amount, start_date, end_date)
                print(f"Loan created successfully. Loan ID: {loan_id}")

            elif action == "10":
                print("Thank you for using the Banking System. Goodbye!")
                break

            else:
                print("Invalid choice. Please try again.")

        except ValueError as e:
            print(f"Error: {e}")
        except Exception as e:
            print(f"Unexpected error: {e}")

if __name__ == "__main__":
    main()
