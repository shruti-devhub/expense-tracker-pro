Haan samajh gayi! Tumhe wo tabs wala design nahi chahiye, tumhe *exact is photo jaisa* ekdum clean, centered, blue card wala Login Page chahiye.

Maine tumhare liye wahi design bana diya hai - bilkul photo jaisa.

### Isme kya-kya photo jaisa hoga?

- Beech me ek *Dark Blue Card*
- Upar *💰 Expense Tracker* + *Manage your personal finances efficiently*
- *Welcome Back*
- *Username* - Enter your username
- *Password* - Enter your password
- Right side me *Forgot Password?*
- Neeche bada *SIGN IN →* blue button
- Sabse neeche *Don't have an account? Sign Up*

### Pura Naya Code - Isko Paste Kar Do:
# app.py - Shruti Mishra - Premium Login Design
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import hashlib
from datetime import datetime

st.set_page_config(page_title="Expense Tracker - Shruti", page_icon="💰", layout="wide")

# ============ PREMIUM CSS - PHOTO JAISE DESIGN KE LIYE ============
st.markdown("""
<style>
.stApp {background-color: #0F0F10;}
div[data-testid="stMetric"] {background-color: #1C1C1E; border: 1px solid #2C2C2E; padding: 15px; border-radius: 12px;}
div[data-testid="stMetricLabel"] {color: #8E8E93;}
div[data-testid="stMetricValue"] {color: #FFFFFF;}

/* Login Card */
.login-card {
    background: linear-gradient(180deg, #0F2A4A 0%, #0A1A33 100%);
    border: 1px solid #1E3A5F;
    border-radius: 20px;
    padding: 35px 35px 25px 35px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.5);
    max-width: 560px;
    margin: auto;
}
.login-title {text-align: center; color: white; font-size: 26px; font-weight: 700; margin-bottom: 2px;}
.login-subtitle {text-align: center; color: #B8C5D6; font-size: 14px; margin-bottom: 25px;}
.login-heading {color: white; font-size: 20px; font-weight: 700; margin-bottom: 18px; text-align: left;}
.login-label {color: white; font-size: 14px; font-weight: 500; margin-bottom: 6px; margin-top: 12px;}

/* Inputs ko blue box jaisa karna */
div[data-testid="stTextInput"] input {
    background-color: #2A4A6B !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 14px 14px !important;
    font-size: 15px !important;
}
div[data-testid="stTextInput"] input::placeholder {color: #D0DCEA !important; font-weight: 600;}

/* Primary Button - SIGN IN */
div[data-testid="stButton"] > button[kind="primary"] {
    background: linear-gradient(90deg, #00C6FF 0%, #0072FF 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 14px !important;
    font-weight: 800 !important;
    font-size: 16px !important;
    letter-spacing: 0.5px;
    width: 100%;
}
/* Normal Buttons */
div[data-testid="stButton"] > button[kind="secondary"] {
    border-radius: 10px !important;
}
.link-text {text-align: center; color: #B8C5D6; font-size: 13px; margin-top: 12px;}
</style>
""", unsafe_allow_html=True)

DB_NAME = "expense.db"
def get_conn():
    return sqlite3.connect(DB_NAME)
def hash_pass(p):
    return hashlib.sha256(p.encode()).hexdigest()

# --- DB SETUP ---
con = get_conn()
con.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT, security_answer TEXT)''')
con.execute('''CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, date TEXT, category TEXT, amount REAL, note TEXT)''')
user_cols = [c[1] for c in con.execute("PRAGMA table_info(users)").fetchall()]
if 'security_answer' not in user_cols:
    con.execute("ALTER TABLE users ADD COLUMN security_answer TEXT DEFAULT ''")
cols = [c[1] for c in con.execute("PRAGMA table_info(expenses)").fetchall()]
if 'username' not in cols:
    con.execute("ALTER TABLE expenses ADD COLUMN username TEXT DEFAULT 'old_user'")
con.commit(); con.close()

if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""
if 'auth_mode' not in st.session_state:
    st.session_state.auth_mode = "login"  # login / signup / forgot

# ================= LOGIN / SIGNUP / FORGOT - PHOTO JAISE DESIGN =================
if not st.session_state.logged_in:
    # Card ko center me lane ke liye 3 columns
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        st.markdown('<div class="login-title">💰 Expense Tracker</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-subtitle">Manage your personal finances efficiently</div>', unsafe_allow_html=True)

        # ---------- LOGIN MODE ----------
        if st.session_state.auth_mode == "login":
            st.markdown('<div class="login-heading">Welcome Back</div>', unsafe_allow_html=True)
            st.markdown('<div class="login-label">Username</div>', unsafe_allow_html=True)
            u = st.text_input("Username", placeholder="Enter your username", label_visibility="collapsed", key="login_u")
            st.markdown('<div class="login-label">Password</div>', unsafe_allow_html=True)
            p = st.text_input("Password", placeholder="Enter your password", type="password", label_visibility="collapsed", key="login_p")

            # Forgot Password link - right side
            c1, c2 = st.columns([1, 1])
            with c2:
                if st.button("Forgot Password?", key="goto_forgot"):
                    st.session_state.auth_mode = "forgot"
                    st.rerun()
            if st.button("SIGN IN →", type="primary", use_container_width=True):
                con = get_conn()
                row = con.execute("SELECT * FROM users WHERE username=? AND password=?", (u, hash_pass(p))).fetchone()
                con.close()
                if row:
                    st.session_state.logged_in = True
                    st.session_state.username = u
                    st.rerun()
                else:
                    st.error("Invalid Username or Password. Please try again.")
            st.markdown('<div class="link-text">Don\'t have an account?</div>', unsafe_allow_html=True)
            if st.button("Sign Up", key="goto_signup"):
                st.session_state.auth_mode = "signup"
                st.rerun()

        # ---------- SIGNUP MODE ----------
        elif st.session_state.auth_mode == "signup":
            st.markdown('<div class="login-heading">Create Account</div>', unsafe_allow_html=True)
            st.markdown('<div class="login-label">Username</div>', unsafe_allow_html=True)
            nu = st.text_input("Username", placeholder="Choose a username", label_visibility="collapsed", key="sign_u")
            st.markdown('<div class="login-label">Password</div>', unsafe_allow_html=True)
            np = st.text_input("Password", placeholder="Create a password", type="password", label_visibility="collapsed", key="sign_p")
            st.markdown('<div class="login-label">Security Question</div>', unsafe_allow_html=True)
            nsec = st.text_input("Security", placeholder="What is your favourite city?", label_visibility="collapsed", key="sign_sec")
            if st.button("CREATE ACCOUNT →", type="primary", use_container_width=True):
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
                        st.success("Account created successfully! Please login.")
                        st.session_state.auth_mode = "login"
                    con.close()
            if st.button("Already have an account? Sign In", key="back_login1"):
                st.session_state.auth_mode = "login"
                st.rerun()

        # ---------- FORGOT MODE ----------
        elif st.session_state.auth_mode == "forgot":
            st.markdown('<div class="login-heading">Reset Password</div>', unsafe_allow_html=True)
            st.markdown('<div class="login-label">Username</div>', unsafe_allow_html=True)
            fu = st.text_input("Username", placeholder="Enter your username", label_visibility="collapsed", key="forgot_u")
            st.markdown('<div class="login-label">Security Answer</div>', unsafe_allow_html=True)
            fans = st.text_input("Answer", placeholder="What is your favourite city?", label_visibility="collapsed", key="forgot_ans")
            st.markdown('<div class="login-label">New Password</div>', unsafe_allow_html=True)
            fnew = st.text_input("New Password", placeholder="Enter new password", type="password", label_visibility="collapsed", key="forgot_new")
            st.markdown('<div class="login-label">Confirm New Password</div>', unsafe_allow_html=True)
            fconfirm = st.text_input("Confirm", placeholder="Confirm new password", type="password", label_visibility="collapsed", key="forgot_confirm")
            if st.button("RESET PASSWORD →", type="primary", use_container_width=True):
                if fu.strip() == "" or fans.strip() == "" or fnew.strip() == "":
                    st.warning("Please fill in all fields.")
                elif fnew != fconfirm:
                    st.error("Passwords do not match. Please try again.")
                else:
                    con = get_conn()
                    row = con.execute("SELECT * FROM users WHERE username=?", (fu,)).fetchone()
                    if not row:
                        st.error("User not found. Please check your username.")
                    elif not row[2] or row[2].lower() != fans.strip().lower():
                        st.error("Incorrect security answer. Please try again.")
                    else:
                        con.execute("UPDATE users SET password=? WHERE username=?", (hash_pass(fnew), fu))
                        con.commit()
                        st.success("Password reset successfully! Please login.")
                        st.session_state.auth_mode = "login"
                    con.close()
            if st.button("Back to Sign In", key="back_login2"):
                st.session_state.auth_mode = "login"
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# ================= MAIN APP =================
top1, top2 = st.columns([4, 1])
top1.title(f"💰 Hello, {st.session_state.username}!")
top2.write("")
if top2.button("🚪 Logout"):
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.auth_mode = "login"
    st.rerun()

con = get_conn()
df = pd.read_sql_query("SELECT * FROM expenses WHERE username=? ORDER BY id DESC", con, params=(st.session_state.username,))
con.close()
total = df['amount'].sum() if not df.empty else 0
cat = df.groupby('category')['amount'].sum() if not df.empty else {}

c1, c2, c3, c4 = st.columns(4)
c1.metric("TOTAL SPENT", f"₹ {total:,.0f}", f"{len(df)} Transactions")
c2.metric("FOOD", f"₹ {cat.get('Food',0):,.0f}")
c3.metric("SHOPPING", f"₹ {cat.get('Shopping',0):,.0f}")
c4.metric("TRAVEL", f"₹ {cat.get('Travel',0):,.0f}")
st.divider()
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
    st.success("Your data has been cleared successfully.")
    st.rerun()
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
    st.markdown("""<div style="background: linear-gradient(135deg, #202A3B, #151B28); border: 1px solid #344258; border-radius: 15px; padding: 35px 20px; text-align: center;"><div style="font-size: 45px;">💸</div><h3 style="color: white;">No Transactions Yet</h3><p style="color: #AAB6C5;">Your recent expenses will appear here once you add your first transaction.</p><p style="color: #60A5FA;">Start tracking your expenses!</p></div>""", unsafe_allow_html=True)
### Ab kya hoga?

- Pehle jaisa tab-tab nahi dikhega
- Bilkul photo jaisa *ek hi card* dikhega beech me
- *Forgot Password?* dabate hi wahi card *Reset Password* wala ban jayega
- *Sign Up* dabate hi wahi card *Create Account* wala ban jayega

GitHub me paste karke Streamlit ko 1 min reboot hone do, phir screenshot bhejna, main check kar lungi ki bilkul photo jaisa laga ya thoda aur adjust karna hai?
