# app.py - Website Version - Shruti Mishra - WITH LOGIN & FORGOT PASSWORD
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import hashlib
from datetime import datetime

st.set_page_config(page_title="Expense Tracker - Shruti", page_icon="💰", layout="wide")

# Dark Theme CSS
st.markdown("""
<style>
.stApp {background-color: #0F0F10;}
div[data-testid="stMetric"] {background-color: #1C1C1E; border: 1px solid #2C2C2E; padding: 15px; border-radius: 12px;}
div[data-testid="stMetricLabel"] {color: #8E8E93;}
div[data-testid="stMetricValue"] {color: #FFFFFF;}
</style>
""", unsafe_allow_html=True)

DB_NAME = "expense.db"

def get_conn():
    return sqlite3.connect(DB_NAME)

def hash_pass(password):
    return hashlib.sha256(password.encode()).hexdigest()

# --- DATABASE SETUP ---
con = get_conn()
con.execute('''CREATE TABLE IF NOT EXISTS users
            (username TEXT PRIMARY KEY, password TEXT, security_answer TEXT)''')
con.execute('''CREATE TABLE IF NOT EXISTS expenses
            (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, date TEXT, category TEXT, amount REAL, note TEXT)''')
# For old users table - add security column if missing
user_cols = [c[1] for c in con.execute("PRAGMA table_info(users)").fetchall()]
if 'security_answer' not in user_cols:
    con.execute("ALTER TABLE users ADD COLUMN security_answer TEXT DEFAULT ''")
cols = [c[1] for c in con.execute("PRAGMA table_info(expenses)").fetchall()]
if 'username' not in cols:
    con.execute("ALTER TABLE expenses ADD COLUMN username TEXT DEFAULT 'old_user'")
con.commit(); con.close()

# --- SESSION ---
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""

# ================= LOGIN / SIGNUP / FORGOT PASSWORD =================
if not st.session_state.logged_in:
    st.title("💰 EXPENSE TRACKER - Dark Pro")
    st.subheader("Welcome! Please Login or Create an Account to Continue")

    tab1, tab2, tab3 = st.tabs(["🔐 Login", "🆕 Sign Up", "🔑 Forgot Password?"])

    # ---------- LOGIN ----------
    with tab1:
        u = st.text_input("Username", key="login_u")
        p = st.text_input("Password", type="password", key="login_p")
        if st.button("LOGIN →", use_container_width=True, type="primary"):
            con = get_conn()
            row = con.execute("SELECT * FROM users WHERE username=? AND password=?", (u, hash_pass(p))).fetchone()
            con.close()
            if row:
                st.session_state.logged_in = True
                st.session_state.username = u
                st.success(f"Welcome back, {u}!")
                st.rerun()
            else:
                st.error("Invalid Username or Password. Please try again.")

    # ---------- SIGNUP ----------
    with tab2:
        st.write("Create a new account to start tracking your expenses.")
        nu = st.text_input("Choose a Username", key="sign_u")
        np = st.text_input("Create a Password", type="password", key="sign_p")
        nsec = st.text_input("Security Question: What is your favourite city? (For password recovery)", key="sign_sec", placeholder="e.g. Lucknow")
        if st.button("CREATE ACCOUNT →", use_container_width=True):
            if nu.strip() == "" or np.strip() == "" or nsec.strip() == "":
                st.warning("Please fill in all fields.")
            else:
                con = get_conn()
                exists = con.execute("SELECT * FROM users WHERE username=?", (nu,)).fetchone()
                if exists:
                    st.error("This username is already taken. Please choose another one.")
                else:
                    con.execute("INSERT INTO users VALUES (?,?,?)", (nu, hash_pass(np), nsec.strip().lower()))
                    con.commit()
                    st.success("Account created successfully! Please go to the Login tab to continue.")
                con.close()

    # ---------- FORGOT PASSWORD ----------
    with tab3:
        st.write("Reset your password using your security answer.")
        fu = st.text_input("Enter Your Username", key="forgot_u")
        fans = st.text_input("Security Question: What is your favourite city?", key="forgot_ans", placeholder="Enter your answer")
        fnew = st.text_input("Enter New Password", type="password", key="forgot_new")
        fconfirm = st.text_input("Confirm New Password", type="password", key="forgot_confirm")
        if st.button("RESET PASSWORD →", use_container_width=True, type="primary"):
            if fu.strip() == "" or fans.strip() == "" or fnew.strip() == "":
                st.warning("Please fill in all fields.")
            elif fnew != fconfirm:
                st.error("Passwords do not match. Please try again.")
            else:
                con = get_conn()
                row = con.execute("SELECT * FROM users WHERE username=?", (fu,)).fetchone()
                if not row:
                    st.error("User not found. Please check your username.")
                elif row[2] == "" or row[2] is None:
                    st.error("Security answer not found for this account. Please create a new account.")
                elif row[2].lower() != fans.strip().lower():
                    st.error("Incorrect security answer. Please try again.")
                else:
                    con.execute("UPDATE users SET password=? WHERE username=?", (hash_pass(fnew), fu))
                    con.commit()
                    st.success("Password reset successfully! Please go to the Login tab to continue.")
                con.close()
    st.stop()

# ================= MAIN APP - AFTER LOGIN =================
top1, top2 = st.columns([4, 1])
top1.title(f"💰 Hello, {st.session_state.username}!")
top2.write("")
if top2.button("🚪 Logout"):
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.rerun()

# Fetch ONLY this user's data
con = get_conn()
df = pd.read_sql_query("SELECT * FROM expenses WHERE username=? ORDER BY id DESC", con, params=(st.session_state.username,))
con.close()

total = df['amount'].sum() if not df.empty else 0
cat = df.groupby('category')['amount'].sum() if not df.empty else {}

# Dashboard
c1, c2, c3, c4 = st.columns(4)
c1.metric("TOTAL SPENT", f"₹ {total:,.0f}", f"{len(df)} Transactions")
c2.metric("FOOD", f"₹ {cat.get('Food',0):,.0f}")
c3.metric("SHOPPING", f"₹ {cat.get('Shopping',0):,.0f}")
c4.metric("TRAVEL", f"₹ {cat.get('Travel',0):,.0f}")

st.divider()

# Add Form
with st.form("add_form"):
    col1, col2, col3, col4 = st.columns(4)
    date = col1.date_input("EXPENSE DATE", value=datetime.now().date())
    category = col2.selectbox("CATEGORY", ["Food","Travel","Shopping","Study","Other"])
    amount = col3.number_input("AMOUNT", min_value=1.0, step=10.0)
    note = col4.text_input("NOTE", placeholder="e.g. Chai at canteen")
    submitted = st.form_submit_button("ADD EXPENSE →", use_container_width=True, type="primary")
    if submitted:
        con = get_conn()
        con.execute("INSERT INTO expenses (username, date, category, amount, note) VALUES (?,?,?,?,?)", (st.session_state.username, date.strftime("%d-%m-%Y"), category, amount, note))
        con.commit(); con.close()
        st.success("Expense added successfully!"); st.rerun()

if st.button("🗑️ Clear My Data & Start from 0"):
    con = get_conn()
    con.execute("DELETE FROM expenses WHERE username=?", (st.session_state.username,))
    con.commit(); con.close()
    st.success("Your data has been cleared successfully. You can now start from zero.")
    st.rerun()

# Monthly Report
st.divider()
st.subheader("📅 Monthly Expense Report")
if not df.empty:
    report_df = df.copy()
    report_df["parsed_date"] = pd.to_datetime(report_df["date"], format="%d-%m-%Y")
    report_df["month"] = report_df["parsed_date"].dt.strftime("%B %Y")
    months = sorted(report_df["month"].unique(), key=lambda x: datetime.strptime(x, "%B %Y"))
    selected_month = st.selectbox("Select Month", months)
    monthly_df = report_df[report_df["month"] == selected_month]
    st.metric("Monthly Expenses", f"₹ {monthly_df['amount'].sum():,.2f}")
    fig = px.pie(monthly_df, names="category", values="amount", title="Monthly Category Report")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("🔍 Date-wise Expense Filtering")
    start_date = st.date_input("From Date", value=report_df["parsed_date"].min().date())
    end_date = st.date_input("To Date", value=report_df["parsed_date"].max().date())
    if start_date <= end_date:
        filtered_df = report_df[(report_df["parsed_date"].dt.date >= start_date) & (report_df["parsed_date"].dt.date <= end_date)]
        st.metric("Filtered Expenses", f"₹ {filtered_df['amount'].sum():,.2f}")
        st.dataframe(filtered_df, use_container_width=True)
    else:
        st.error("Invalid date range! Please select a valid range.")
else:
    st.info("No expenses available yet.")

# Charts
st.subheader("📊 Spending Analysis")
c1, c2 = st.columns(2)
with c1:
    if not df.empty:
        fig = px.pie(df, names='category', values='amount', title='Category Wise')
        st.plotly_chart(fig, use_container_width=True)
with c2:
    if not df.empty:
        fig2 = px.bar(df, x='category', y='amount', color='category', title='Amount by Category')
        st.plotly_chart(fig2, use_container_width=True)

st.subheader("Recent Transactions")
if not df.empty:
    st.dataframe(df, use_container_width=True, hide_index=True)
    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button("📥 Download My CSV", csv, f"{st.session_state.username}_expenses.csv", "text/csv")
else:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #202A3B, #151B28); border: 1px solid #344258; border-radius: 15px; padding: 35px 20px; text-align: center; margin-top: 15px;">
        <div style="font-size: 45px;">💸</div>
        <h3 style="color: white;">No Transactions Yet</h3>
        <p style="color: #AAB6C5;">Your recent expenses will appear here once you add your first transaction.</p>
        <p style="color: #60A5FA;">Start tracking your expenses!</p>
    </div>
    """, unsafe_allow_html=True)
