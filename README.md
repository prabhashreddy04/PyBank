# PyBank - Banking Management System (Python + MySQL)

A menu-driven console banking application. Customers can open an account,
log in with a PIN, deposit, withdraw, check balance and view reports.

## 1. How to run (step by step)

1. Install Python 3.8+ and MySQL Server 5.7+/8.x.
2. Install the connector:
   `pip install -r requirements.txt`
3. Open `banking/config.py` and set your MySQL `user` and `password`.
4. Run: `python main.py`
   The database `banking_db` and all four tables are created automatically
   on the first run. (`schema.sql` is the same schema if you prefer Workbench.)

## 2. Project structure

```
banking_system/
|-- main.py              entry point, menus
|-- requirements.txt
|-- schema.sql           optional SQL script
`-- banking/
    |-- config.py        DB connection + business-rule constants
    |-- db_setup.py      creates database and tables
    |-- exceptions.py    custom exception classes
    |-- validators.py    input validation
    |-- account.py       create account, login, PIN hashing, locking
    |-- deposit.py       deposit module
    |-- withdraw.py      withdrawal module
    |-- balance.py       balance enquiry
    |-- history.py       history + summary reports
    `-- display.py       console printing / receipts
```

Design idea (explain this first to your mentor): **separation of concerns**.
`main.py` talks to the user, `validators.py` checks input, the business
modules talk to MySQL, and `display.py` prints. Changing one layer does not
break the others.

## 3. Database design

| Table | Purpose |
|---|---|
| accounts | one row per customer (balance, PIN hash, status, failed_attempts) |
| transactions | every deposit, withdrawal and balance check |
| audit_log | security events: login success/fail, lock, create |
| daily_withdrawal_limits | how much each account withdrew on each date |

`transactions` and `daily_withdrawal_limits` have a FOREIGN KEY to
`accounts(account_no)`. `UNIQUE (account_no, limit_date)` guarantees one
row per account per day.

## 4. Business rules (all in `config.py`)

| Rule | Value |
|---|---|
| Minimum deposit | Rs.500 |
| Maximum deposit | Rs.1,00,000 |
| Minimum withdrawal | Rs.100 |
| Minimum balance to maintain | Rs.1,000 |
| Daily withdrawal limit | Rs.50,000 |
| PIN length | exactly 4 digits |
| Wrong PINs before LOCK | 3 |
| Opening deposit | >= Rs.1,000 |

## 5. How each feature works

* **Open account** - validate input, generate `ACC<year><6 random digits>`
  (checked for uniqueness), INSERT account + opening-deposit transaction +
  audit entry in one transaction.
* **Login** - SELECT the row, compare `SHA-256(entered PIN)` with the stored
  hash. Wrong PIN: `failed_attempts + 1`; at 3 the status becomes LOCKED.
  Correct PIN: counter resets to 0.
* **Deposit** - validate amount -> `SELECT ... FOR UPDATE` -> UPDATE balance
  -> INSERT transaction -> COMMIT (any error -> ROLLBACK) -> print receipt.
* **Withdraw** - lock row, read today's total, check minimum amount,
  minimum balance and daily limit, then UPDATE balance, UPSERT the daily
  tracker and INSERT the transaction in one atomic transaction.
* **Balance** - only for ACTIVE accounts; logged as `BALANCE_CHECK`.
* **History** - paginated (5 per page), filter by type and date range.
* **Summary** - totals and counts using `SUM(CASE WHEN ...)`.

## 6. Test checklist (take screenshots of these for submission)

1. Open an account with PIN `1234` and Rs.5000.
2. Try opening with Rs.500 -> error (below minimum opening deposit).
3. Login with a wrong PIN twice -> "attempts left" message.
4. Wrong PIN a third time -> account LOCKED; even the right PIN is refused.
5. Deposit Rs.400 -> error; deposit Rs.2000 -> receipt.
6. Withdraw Rs.50 -> error; withdraw Rs.4000 from Rs.5000 -> minimum balance error.
7. Withdraw in several steps past Rs.50,000 in one day -> daily limit error.
8. Check balance, then view history filtered by `BALANCE_CHECK`.
9. Account summary.
10. In MySQL: `SELECT * FROM audit_log;` and show `pin_hash` is not the PIN.

To unlock a test account: `UPDATE accounts SET status='ACTIVE', failed_attempts=0 WHERE account_no='...';`

## 7. Viva questions and short answers

1. **CRUD** - Create, Read, Update, Delete. Create: INSERT a new account.
   Read: SELECT balance. Update: UPDATE balance after a deposit.
   Delete: the `ON DELETE CASCADE` rule removes an account's transactions.
2. **Why hash the PIN?** If the database leaks, attackers see only hashes,
   not PINs. SHA-256 is one-way: we hash the entered PIN and compare hashes.
3. **SELECT ... FOR UPDATE** - locks that row until commit/rollback, so two
   simultaneous withdrawals cannot both read the same old balance
   (prevents lost updates / overdrawing).
4. **commit() vs rollback()** - commit() saves all changes of the
   transaction permanently; rollback() cancels them all, so money is never
   half-moved.
5. **Why a separate daily_withdrawal_limits table?** To keep one running
   total per account per date without summing all transactions every time
   (faster), and it resets naturally each new date.
6. **Account locking** - each wrong PIN increments `failed_attempts`; at 3
   the status becomes LOCKED and login is refused. A correct PIN before
   that resets the counter.
7. **Custom exceptions** - each rule violation raises its own class
   (e.g. `InsufficientFundsError`), so `main.py` shows a clear message and
   the code stays clean.
8. **Foreign key** - a column that must match a primary key in another
   table. `transactions.account_no -> accounts.account_no`: a transaction
   cannot exist for a non-existent account.
9. **Account number** - `ACC` + current year + 6 random digits, regenerated
   until no existing row has that number.
10. **Withdrawal flow** - validate amount -> open connection -> lock row ->
    check status -> read today's total -> check min balance and daily limit
    -> UPDATE balance -> UPSERT daily total -> INSERT transaction ->
    COMMIT -> print receipt. Any failure -> ROLLBACK.

## 8. Extra points to mention

* Parameterised queries (`%s`) prevent SQL injection.
* `DECIMAL` (not FLOAT) is used for money to avoid rounding errors.
* `getpass` hides the PIN while typing.
* Every DB function uses `try / except / finally` and always closes the connection.
