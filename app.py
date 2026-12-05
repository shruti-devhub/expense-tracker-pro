# app.py - Shruti Mishra - Profile + PIN Personal Tracker# app.py - Shruti Mishra - Profile + PIN Personal Tracker
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import hashlib
from datetime import datetime

st.set_page_config(page_title="Expense Tracker - Shruti", page_icon="💰", layout="wide")

st.markdown("""
<style>
.stApp {background-color: #0F0F10;}
div[data-testid="stMetric"] {background-color: #1C1C1E; border: 1px solid #2C2C2E; padding: 15px; border-radius: 12px;}
div[data-testid="stMetricLabel"] {color: #8E8E93;}
div[data-testid="stMetricValue"] {color: #FFFFFF;}
.login-card {
    background: linear-gradient(180deg, #0F2A4A 0%, #0A1A33 100%);
    border: 1px solid #1E3A5F;
    border-radius: 20px;
    padding: 35px 35px 25px 35px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.5);
    max-width: 560px; margin: auto;
}
.login-title {text-align: center; color: white; font-size: 26px; font-weight: 700; margin-bottom: 2px;}
.login-subtitle {text-align: center; color: #B8C5D6; font-size: 14px; margin-bottom: 25px;}
.login-heading {color: white; font-size: 20px; font-weight: 700; margin-bottom: 18px; text-align: left;}
.login-label {color: white; font-size: 14px; font-weight: 500; margin-bottom: 6px; margin-top: 12px;}
div[data-testid="stTextInput"] input {
    background-color: #2A4A6B !important; color: white !important; border: none !important;
    border-radius: 10px !important; padding: 14px 14px !important; font-size: 15px !important;
}
div[data-testid="stTextInput"] input::placeholder {color: #D0DCEA !important; font-weight: 600;}
div[data-testid="stButton"] > button[kind="primary"] {
    background: linear-gradient(90deg, #00C6FF 0%, #0072FF 100%) !important;
    color: white !important; border: none !important; border-radius: 10px !important;
    padding: 14px !important; font-weight: 800 !important; font-size: 16px !important; width: 100%;
}
</style>
""", unsafe_allow_html=True)

DB_NAME = "expense.db"
def get_conn():
    return sqlite3.connect(DB_NAME)
def hash_pin(p):
    return hashlib.sha256(p.encode()).hexdigest()

con = get_conn()
con.execute('''CREATE TABLE IF NOT EXISTS profiles (username TEXT PRIMARY KEY, pin TEXT, security_answer TEXT)''')
con.execute('''CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, date TEXT, category TEXT, amount REAL, note TEXT)''')
# Purane data ko handle karne ke liye
cols = [c[1] for c in con.execute("PRAGMA table_info(expenses)").fetchall()]
if 'username' not in cols:
    con.execute("ALTER TABLE expenses ADD COLUMN username TEXT DEFAULT 'old_user'")
con.commit(); con.close()

if 'unlocked' not in st.session_state:
    st.session_state.unlocked = False
    st.session_state.username = ""
if 'screen' not in st.session_state:
    st.session_state.screen = "select"  # select / create / forgot

# Profiles list lao
con = get_conn()
profiles = [r[0] for r in con.execute("SELECT username FROM profiles ORDER BY username").fetchall()]
con.close()

# ================= PROFILE + PIN SCREEN =================
if not st.session_state.unlocked:
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        st.markdown('<div class="login-title">💰 Expense Tracker</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-subtitle">Manage your personal finances efficiently</div>', unsafe_allow_html=True)

        # --- SCREEN 1: PROFILE SELECT + PIN ---
        if st.session_state.screen == "select":
            if not profiles:
                st.markdown('<div class="login-heading">Welcome! Create Your Profile</div>', unsafe_allow_html=True)
                st.info("No profile found. Create your first profile to start.")
                if st.button("CREATE MY PROFILE →", type="primary", use_container_width=True):
                    st.session_state.screen = "create"
                    st.rerun()
            else:
                st.markdown('<div class="login-heading">Who is using?</div>', unsafe_allow_html=True)
                st.markdown('<div class="login-label">Select Profile</div>', unsafe_allow_html=True)
                selected = st.selectbox("Profile", profiles, label_visibility="collapsed", key="sel_profile")
                st.markdown('<div class="login-label">Enter PIN</div>', unsafe_allow_html=True)
                pin = st.text_input("PIN", placeholder="Enter your 4-digit PIN", type="password", max_chars=4, label_visibility="collapsed", key="enter_pin")
                c1, c2 = st.columns([1, 1])
                with c2:
                    if st.button("Forgot PIN?", key="goto_forgot"):
                        st.session_state.forgot_user = selected
                        st.session_state.screen = "forgot"
                        st.rerun()
                if st.button("UNLOCK →", type="primary", use_container_width=True):
                    con = get_conn()
                    row = con.execute("SELECT * FROM profiles WHERE username=?", (selected,)).fetchone()
                    con.close()
                    if row and hash_pin(pin) == row[1]:
                        st.session_state.unlocked = True
                        st.session_state.username = selected
                        st.rerun()
                    else:
                        st.error("Incorrect PIN. Please try again.")
                st.markdown('<div style="text-align:center; color:#B8C5D6; font-size:13px; margin-top:14px;">New here?</div>', unsafe_allow_html=True)
                if st.button("+ Create New Profile", key="goto_create"):
                    st.session_state.screen = "create"
                    st.rerun()

        # --- SCREEN 2: NEW PROFILE BANAO ---
        elif st.session_state.screen == "create":
            st.markdown('<div class="login-heading">Create New Profile</div>', unsafe_allow_html=True)
            st.markdown('<div class="login-label">Your Name</div>', unsafe_allow_html=True)
            new_name = st.text_input("Name", placeholder="e.g. Shruti", label_visibility="collapsed", key="new_name")
            st.markdown('<div class="login-label">Create 4-Digit PIN</div>', unsafe_allow_html=True)
            new_pin = st.text_input("PIN", placeholder="Enter 4-digit PIN", type="password", max_chars=4, label_visibility="collapsed", key="new_pin")
            st.markdown('<div class="login-label">Security Question</div>', unsafe_allow_html=True)
            new_sec = st.text_input("Security", placeholder="What is your favourite city?", label_visibility="collapsed", key="new_sec")
            if st.button("CREATE PROFILE & START →", type="primary", use_container_width=True):
                if new_name.strip() == "" or len(new_pin) < 4 or new_sec.strip() == "":
                    st.warning("Please fill all fields. PIN must be 4 digits.")
                else:
                    con = get_conn()
                    exists = con.execute("SELECT * FROM profiles WHERE username=?", (new_name.strip(),)).fetchone()
                    if exists:
                        st.error("This profile name already exists. Please choose another name.")
                    else:
                        con.execute("INSERT INTO profiles VALUES (?,?,?)", (new_name.strip(), hash_pin(new_pin), new_sec.strip().lower()))
                        con.commit()
                        st.success(f"Profile '{new_name}' created! Now please unlock with your PIN.")
                        st.session_state.screen = "select"
                    con.close()
                    st.rerun()
            if st.button("← Back to Profiles", key="back_select1"):
                st.session_state.screen = "select"
                st.rerun()

        # --- SCREEN 3: FORGOT PIN ---
        elif st.session_state.screen == "forgot":
            user = st.session_state.get("forgot_user", profiles[0] if profiles else "")
            st.markdown(f'<div class="login-heading">Reset PIN - {user}</div>', unsafe_allow_html=True)
            st.markdown('<div class="login-label">Security Answer</div>', unsafe_allow_html=True)
            ans = st.text_input("Answer", placeholder="What is your favourite city?", label_visibility="collapsed", key="forgot_ans")
            st.markdown('<div class="login-label">New PIN</div>', unsafe_allow_html=True)
            new_pin2 = st.text_input("New PIN", placeholder="Enter new 4-digit PIN", type="password", max_chars=4, label_visibility="collapsed", key="forgot_new_pin")
            if st.button("RESET PIN →", type="primary", use_container_width=True):
                con = get_conn()
                row = con.execute("SELECT * FROM profiles WHERE username=?", (user,)).fetchone()
                if row and row[2] and row[2].lower() == ans.strip().lower() and len(new_pin2) >= 4:
                    con.execute("UPDATE profiles SET pin=? WHERE username=?", (hash_pin(new_pin2), user))
                    con.commit()
                    st.success("PIN reset successfully! Please login with new PIN.")
                    st.session_state.screen = "select"
                else:
                    st.error("Incorrect security answer or PIN too short.")
                con.close()
                st.rerun()
            if st.button("← Back", key="back_select2"):
                st.session_state.screen = "select"
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# ================= MAIN APP =================
top1, top2 = st.columns([4, 1])
top1.title(f"💰 Hello, {st.session_state.username}!")
if top2.button("🔒 Lock / Switch Profile"):
    st.session_state.unlocked = False
    st.session_state.username = ""
    st.session_state.screen = "select"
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
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import hashlib
from datetime import datetime

st.set_page_config(page_title="Expense Tracker - Shruti", page_icon="💰", layout="wide")

st.markdown("""
<style>
.stApp {background-color: #0F0F10;}
div[data-testid="stMetric"] {background-color: #1C1C1E; border: 1px solid #2C2C2E; padding: 15px; border-radius: 12px;}
div[data-testid="stMetricLabel"] {color: #8E8E93;}
div[data-testid="stMetricValue"] {color: #FFFFFF;}
.login-card {
    background: linear-gradient(180deg, #0F2A4A 0%, #0A1A33 100%);
    border: 1px solid #1E3A5F;
    border-radius: 20px;
    padding: 35px 35px 25px 35px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.5);
    max-width: 560px; margin: auto;
}
.login-title {text-align: center; color: white; font-size: 26px; font-weight: 700; margin-bottom: 2px;}
.login-subtitle {text-align: center; color: #B8C5D6; font-size: 14px; margin-bottom: 25px;}
.login-heading {color: white; font-size: 20px; font-weight: 700; margin-bottom: 18px; text-align: left;}
.login-label {color: white; font-size: 14px; font-weight: 500; margin-bottom: 6px; margin-top: 12px;}
div[data-testid="stTextInput"] input {
    background-color: #2A4A6B !important; color: white !important; border: none !important;
    border-radius: 10px !important; padding: 14px 14px !important; font-size: 15px !important;
}
div[data-testid="stTextInput"] input::placeholder {color: #D0DCEA !important; font-weight: 600;}
div[data-testid="stButton"] > button[kind="primary"] {
    background: linear-gradient(90deg, #00C6FF 0%, #0072FF 100%) !important;
    color: white !important; border: none !important; border-radius: 10px !important;
    padding: 14px !important; font-weight: 800 !important; font-size: 16px !important; width: 100%;
}
</style>
""", unsafe_allow_html=True)

DB_NAME = "expense.db"
def get_conn():
    return sqlite3.connect(DB_NAME)
def hash_pin(p):
    return hashlib.sha256(p.encode()).hexdigest()

con = get_conn()
con.execute('''CREATE TABLE IF NOT EXISTS profiles (username TEXT PRIMARY KEY, pin TEXT, security_answer TEXT)''')
con.execute('''CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, date TEXT, category TEXT, amount REAL, note TEXT)''')
# Purane data ko handle karne ke liye
cols = [c[1] for c in con.execute("PRAGMA table_info(expenses)").fetchall()]
if 'username' not in cols:
    con.execute("ALTER TABLE expenses ADD COLUMN username TEXT DEFAULT 'old_user'")
con.commit(); con.close()

if 'unlocked' not in st.session_state:
    st.session_state.unlocked = False
    st.session_state.username = ""
if 'screen' not in st.session_state:
    st.session_state.screen = "select"  # select / create / forgot

# Profiles list lao
con = get_conn()
profiles = [r[0] for r in con.execute("SELECT username FROM profiles ORDER BY username").fetchall()]
con.close()

# ================= PROFILE + PIN SCREEN =================
if not st.session_state.unlocked:
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        st.markdown('<div class="login-title">💰 Expense Tracker</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-subtitle">Manage your personal finances efficiently</div>', unsafe_allow_html=True)

        # --- SCREEN 1: PROFILE SELECT + PIN ---
        if st.session_state.screen == "select":
            if not profiles:
                st.markdown('<div class="login-heading">Welcome! Create Your Profile</div>', unsafe_allow_html=True)
                st.info("No profile found. Create your first profile to start.")
                if st.button("CREATE MY PROFILE →", type="primary", use_container_width=True):
                    st.session_state.screen = "create"
                    st.rerun()
            else:
                st.markdown('<div class="login-heading">Who is using?</div>', unsafe_allow_html=True)
                st.markdown('<div class="login-label">Select Profile</div>', unsafe_allow_html=True)
                selected = st.selectbox("Profile", profiles, label_visibility="collapsed", key="sel_profile")
                st.markdown('<div class="login-label">Enter PIN</div>', unsafe_allow_html=True)
                pin = st.text_input("PIN", placeholder="Enter your 4-digit PIN", type="password", max_chars=4, label_visibility="collapsed", key="enter_pin")
                c1, c2 = st.columns([1, 1])
                with c2:
                    if st.button("Forgot PIN?", key="goto_forgot"):
                        st.session_state.forgot_user = selected
                        st.session_state.screen = "forgot"
                        st.rerun()
                if st.button("UNLOCK →", type="primary", use_container_width=True):
                    con = get_conn()
                    row = con.execute("SELECT * FROM profiles WHERE username=?", (selected,)).fetchone()
                    con.close()
                    if row and hash_pin(pin) == row[1]:
                        st.session_state.unlocked = True
                        st.session_state.username = selected
                        st.rerun()
                    else:
                        st.error("Incorrect PIN. Please try again.")
                st.markdown('<div style="text-align:center; color:#B8C5D6; font-size:13px; margin-top:14px;">New here?</div>', unsafe_allow_html=True)
                if st.button("+ Create New Profile", key="goto_create"):
                    st.session_state.screen = "create"
                    st.rerun()

        # --- SCREEN 2: NEW PROFILE BANAO ---
        elif st.session_state.screen == "create":
            st.markdown('<div class="login-heading">Create New Profile</div>', unsafe_allow_html=True)
            st.markdown('<div class="login-label">Your Name</div>', unsafe_allow_html=True)
            new_name = st.text_input("Name", placeholder="e.g. Shruti", label_visibility="collapsed", key="new_name")
            st.markdown('<div class="login-label">Create 4-Digit PIN</div>', unsafe_allow_html=True)
            new_pin = st.text_input("PIN", placeholder="Enter 4-digit PIN", type="password", max_chars=4, label_visibility="collapsed", key="new_pin")
            st.markdown('<div class="login-label">Security Question</div>', unsafe_allow_html=True)
            new_sec = st.text_input("Security", placeholder="What is your favourite city?", label_visibility="collapsed", key="new_sec")
            if st.button("CREATE PROFILE & START →", type="primary", use_container_width=True):
                if new_name.strip() == "" or len(new_pin) < 4 or new_sec.strip() == "":
                    st.warning("Please fill all fields. PIN must be 4 digits.")
                else:
                    con = get_conn()
                    exists = con.execute("SELECT * FROM profiles WHERE username=?", (new_name.strip(),)).fetchone()
                    if exists:
                        st.error("This profile name already exists. Please choose another name.")
                    else:
                        con.execute("INSERT INTO profiles VALUES (?,?,?)", (new_name.strip(), hash_pin(new_pin), new_sec.strip().lower()))
                        con.commit()
                        st.success(f"Profile '{new_name}' created! Now please unlock with your PIN.")
                        st.session_state.screen = "select"
                    con.close()
                    st.rerun()
            if st.button("← Back to Profiles", key="back_select1"):
                st.session_state.screen = "select"
                st.rerun()

        # --- SCREEN 3: FORGOT PIN ---
        elif st.session_state.screen == "forgot":
            user = st.session_state.get("forgot_user", profiles[0] if profiles else "")
            st.markdown(f'<div class="login-heading">Reset PIN - {user}</div>', unsafe_allow_html=True)
            st.markdown('<div class="login-label">Security Answer</div>', unsafe_allow_html=True)
            ans = st.text_input("Answer", placeholder="What is your favourite city?", label_visibility="collapsed", key="forgot_ans")
            st.markdown('<div class="login-label">New PIN</div>', unsafe_allow_html=True)
            new_pin2 = st.text_input("New PIN", placeholder="Enter new 4-digit PIN", type="password", max_chars=4, label_visibility="collapsed", key="forgot_new_pin")
            if st.button("RESET PIN →", type="primary", use_container_width=True):
                con = get_conn()
                row = con.execute("SELECT * FROM profiles WHERE username=?", (user,)).fetchone()
                if row and row[2] and row[2].lower() == ans.strip().lower() and len(new_pin2) >= 4:
                    con.execute("UPDATE profiles SET pin=? WHERE username=?", (hash_pin(new_pin2), user))
                    con.commit()
                    st.success("PIN reset successfully! Please login with new PIN.")
                    st.session_state.screen = "select"
                else:
                    st.error("Incorrect security answer or PIN too short.")
                con.close()
                st.rerun()
            if st.button("← Back", key="back_select2"):
                st.session_state.screen = "select"
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# ================= MAIN APP =================
top1, top2 = st.columns([4, 1])
top1.title(f"💰 Hello, {st.session_state.username}!")
if top2.button("🔒 Lock / Switch Profile"):
    st.session_state.unlocked = False
    st.session_state.username = ""
    st.session_state.screen = "select"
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
