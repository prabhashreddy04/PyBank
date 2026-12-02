"""
main.py  -  PyBank entry point.   Run:  python main.py

Menu-driven console application. All business logic lives in the
banking package; this file only talks to the user and calls those modules.
"""

import getpass

from banking import account, balance, deposit, display, history, validators, withdraw
from banking.db_setup import setup_database
from banking.exceptions import BankingError


def read_pin(prompt: str = "Enter 4-digit PIN: ") -> str:
    """Hide the PIN while typing (falls back to input() in some IDE consoles)."""
    try:
        return getpass.getpass(prompt)
    except Exception:
        return input(prompt)


# ----------------------------------------------------------------------
# Main-menu actions
# ----------------------------------------------------------------------
def open_account() -> None:
    display.banner("OPEN NEW ACCOUNT")
    name = input("Holder name        : ")
    pin = read_pin("Choose 4-digit PIN : ")
    confirm = read_pin("Confirm PIN        : ")
    if pin != confirm:
        display.error("PINs do not match.")
        return
    acc_type = input("Account type (1=SAVINGS, 2=CURRENT): ")
    opening = input("Opening deposit (Rs.): ")

    result = account.create_account(name, pin, acc_type, opening)
    display.print_new_account(result)


def login() -> dict:
    display.banner("LOGIN")
    acc_no = input("Account number: ")
    pin = read_pin()
    return account.authenticate(acc_no, pin)


# ----------------------------------------------------------------------
# Account-menu actions
# ----------------------------------------------------------------------
def do_deposit(acc_no: str) -> None:
    amount = input("Deposit amount (Rs.): ")
    display.print_receipt(deposit.deposit(acc_no, amount))


def do_withdraw(acc_no: str) -> None:
    amount = input("Withdrawal amount (Rs.): ")
    display.print_receipt(withdraw.withdraw(acc_no, amount))


def do_balance(acc_no: str) -> None:
    display.print_balance(balance.check_balance(acc_no))


def do_history(acc_no: str) -> None:
    txn_type = input("Filter by type (DEPOSIT/WITHDRAWAL/BALANCE_CHECK, Enter = all): ").strip() or None
    start = input("From date YYYY-MM-DD (Enter = any): ").strip()
    end = input("To date   YYYY-MM-DD (Enter = any): ").strip()
    start_date = validators.validate_date(start) if start else None
    end_date = validators.validate_date(end) if end else None

    page, page_size = 1, 5
    while True:
        try:
            rows, total = history.get_history(
                acc_no, page, page_size, txn_type, start_date, end_date)
        except ValueError as e:          # bad type filter
            display.error(str(e))
            return
        display.print_history(rows, page, total, page_size)
        last_page = max((total + page_size - 1) // page_size, 1)
        choice = input("[N]ext  [P]revious  [Q]uit : ").strip().upper()
        if choice == "N" and page < last_page:
            page += 1
        elif choice == "P" and page > 1:
            page -= 1
        elif choice == "Q":
            return


def do_summary(acc_no: str) -> None:
    display.print_summary(history.get_summary(acc_no))


def account_session(user: dict) -> None:
    actions = {
        "1": do_deposit,
        "2": do_withdraw,
        "3": do_balance,
        "4": do_history,
        "5": do_summary,
    }
    while True:
        display.account_menu(user["holder_name"], user["account_no"])
        choice = input("Choose an option (1-6): ").strip()
        if choice == "6":
            display.info("Logged out. Thank you for banking with PyBank.")
            return
        action = actions.get(choice)
        if action is None:
            display.error("Invalid choice. Please enter 1-6.")
            continue
        try:
            action(user["account_no"])
        except BankingError as e:
            display.error(str(e))


def main() -> None:
    try:
        setup_database()      # creates banking_db + tables on first run
    except BankingError as e:
        display.error(str(e))
        display.info("Check your MySQL username/password in banking/config.py")
        return

    while True:
        display.main_menu()
        choice = input("Choose an option (1-3): ").strip()
        try:
            if choice == "1":
                open_account()
            elif choice == "2":
                account_session(login())
            elif choice == "3":
                display.info("Goodbye!")
                break
            else:
                display.error("Invalid choice. Please enter 1, 2 or 3.")
        except BankingError as e:
            display.error(str(e))
        except (KeyboardInterrupt, EOFError):
            print()
            display.info("Goodbye!")
            break


if __name__ == "__main__":
    main()
