import streamlit as st
import sqlite3

DB_FILE = "bank.db"

# ---------- DB Setup ----------
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS accounts (
        account_no INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        pin TEXT NOT NULL,
        mobile TEXT NOT NULL UNIQUE,
        balance REAL DEFAULT 0.0
    )
    """)
    conn.commit()
    conn.close()

# ---------- Banking Functions ----------
def is_mobile_unique(mobile):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT count(*) FROM accounts WHERE mobile = ?", (mobile,))
    result = c.fetchone()[0]
    conn.close()
    return result == 0  # True if mobile not exists

def account_create(name, pin, mobile):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO accounts (name, pin, mobile) VALUES (?, ?, ?)", (name, pin, mobile))
    conn.commit()
    account_no = c.lastrowid
    conn.close()
    return account_no

def login(acc_no, pin):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM accounts WHERE account_no=? AND pin=?", (acc_no, pin))
    user = c.fetchone()
    conn.close()
    return user

def deposit(acc_no, amt):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE accounts SET balance = balance + ? WHERE account_no=?", (amt, acc_no))
    conn.commit()
    conn.close()

def withdraw(acc_no, amt):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT balance FROM accounts WHERE account_no=?", (acc_no,))
    bal = c.fetchone()[0]
    if amt > bal:
        conn.close()
        return False
    c.execute("UPDATE accounts SET balance = balance - ? WHERE account_no=?", (amt, acc_no))
    conn.commit()
    conn.close()
    return True

def check_balance(acc_no):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT balance FROM accounts WHERE account_no=?", (acc_no,))
    bal = c.fetchone()[0]
    conn.close()
    return bal

def transfer(acc_no, to_acc, amt):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # Sender balance
    c.execute("SELECT balance FROM accounts WHERE account_no=?", (acc_no,))
    sender_bal = c.fetchone()[0]
    # Recipient account
    c.execute("SELECT * FROM accounts WHERE account_no=?", (to_acc,))
    recipient = c.fetchone()
    if sender_bal < amt or not recipient:
        conn.close()
        return False
    # Perform transfer
    c.execute("UPDATE accounts SET balance = balance - ? WHERE account_no=?", (amt, acc_no))
    c.execute("UPDATE accounts SET balance = balance + ? WHERE account_no=?", (amt, to_acc))
    conn.commit()
    conn.close()
    return True

# ---------- Streamlit App ----------
init_db()
st.title("🏦 Virtual Banking App")

# Session state for logged-in user
if "user" not in st.session_state:
    st.session_state.user = None

menu = ["Home", "Register", "Login"]
choice = st.sidebar.selectbox("Menu", menu)

# ---------- Home ----------
if choice == "Home":
    st.write("Welcome to the Virtual Banking App!")

# ---------- Register ----------
elif choice == "Register":
    st.subheader("Create a New Account")
    name = st.text_input("Enter your name")
    pin = st.text_input("Set a 4-digit PIN", type="password")
    mobile = st.text_input("Enter Mobile Number")
    if st.button("Register"):
        if not pin.isdigit() or len(pin) != 4:
            st.error("PIN must be exactly 4 digits.")
        elif not name:
            st.error("Name cannot be empty.")
        elif not mobile.isdigit() or len(mobile) < 10:
            st.error("Enter a valid mobile number.")
        else:
            if is_mobile_unique(mobile):
                acc_no = account_create(name, pin, mobile)
                st.success(f"Account created successfully! Your account number is {acc_no}")
            else:
                st.error("User with this mobile number already exists.")

# ---------- Login ----------
elif choice == "Login":
    st.subheader("Login to Your Account")
    acc_no_input = st.text_input("Account Number")
    pin = st.text_input("PIN", type="password")

    if st.button("Login"):
        if acc_no_input.isdigit():
            acc_no = int(acc_no_input)
            user = login(acc_no, pin)
            if user:
                st.session_state.user = user
                st.success(f"Welcome, {user[1]}! Your balance is ₹{user[4]:.2f}")
            else:
                st.error("Invalid account number or PIN.")
        else:
            st.error("Account number must be digits only.")

# ---------- Banking Actions ----------
if st.session_state.user:
    acc_no = st.session_state.user[0]
    banking_choice = st.selectbox("Choose an action", ["Deposit", "Withdraw", "Check Balance", "Transfer", "Logout"])

    if banking_choice == "Deposit":
        amt = st.number_input("Amount to Deposit", min_value=0.0, step=1.0)
        if st.button("Deposit"):
            deposit(acc_no, amt)
            st.session_state.user = login(acc_no, st.session_state.user[2])  # refresh user
            st.success(f"Deposited ₹{amt:.2f} successfully!")

    elif banking_choice == "Withdraw":
        amt = st.number_input("Amount to Withdraw", min_value=0.0, step=1.0)
        if st.button("Withdraw"):
            if withdraw(acc_no, amt):
                st.session_state.user = login(acc_no, st.session_state.user[2])  # refresh user
                st.success(f"Withdrawn ₹{amt:.2f} successfully!")
            else:
                st.error("Insufficient balance!")

    elif banking_choice == "Check Balance":
        bal = check_balance(acc_no)
        st.info(f"💰 Current Balance: ₹{bal:.2f}")

    elif banking_choice == "Transfer":
        to_acc_input = st.text_input("Recipient Account Number")
        amt = st.number_input("Amount to Transfer", min_value=0.0, step=1.0)
        if st.button("Transfer"):
            if to_acc_input.isdigit():
                to_acc = int(to_acc_input)
                if transfer(acc_no, to_acc, amt):
                    st.session_state.user = login(acc_no, st.session_state.user[2])  # refresh user
                    st.success(f"Transferred ₹{amt:.2f} to Account {to_acc}")
                else:
                    st.error("Transfer failed! Check account number or balance.")
            else:
                st.error("Recipient account number must be digits only.")

    elif banking_choice == "Logout":
        st.session_state.user = None
        st.warning("You have logged out.")
