
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import hashlib
import secrets
import smtplib
import time
from email.message import EmailMessage
from datetime import datetime, timedelta, date

# ================= PAGE CONFIGURATION =================

st.set_page_config(
    page_title="Expense Tracker - Dark Pro",
    page_icon="💰",
    layout="wide"
)

DB_NAME = "expense.db"

# ================= CUSTOM CSS =================

st.markdown("""
<style>
.stApp {
    background-color: #0F0F10;
}

div[data-testid="stMetric"] {
    background-color: #1C1C1E;
    border: 1px solid #2C2C2E;
    padding: 18px;
    border-radius: 12px;
}

div[data-testid="stMetricLabel"] {
    color: #A0A0A0;
}

div[data-testid="stMetricValue"] {
    color: white;
}

h1, h2, h3 {
    color: white;
}

</style>
""", unsafe_allow_html=True)


# ================= DATABASE =================

def get_conn():
    return sqlite3.connect(DB_NAME)


def setup_database():

    con = get_conn()

    con.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            date TEXT,
            category TEXT,
            amount REAL,
            note TEXT
        )
    """)

    # Safely add new columns without deleting existing accounts.

    user_cols = [
        c[1] for c in
        con.execute("PRAGMA table_info(users)").fetchall()
    ]

    if "email" not in user_cols:
        con.execute(
            "ALTER TABLE users ADD COLUMN email TEXT DEFAULT ''"
        )

    if "email_verified" not in user_cols:
        con.execute(
            "ALTER TABLE users ADD COLUMN email_verified INTEGER DEFAULT 0"
        )

    expense_cols = [
        c[1] for c in
        con.execute("PRAGMA table_info(expenses)").fetchall()
    ]

    if "username" not in expense_cols:
        con.execute(
            "ALTER TABLE expenses ADD COLUMN username TEXT DEFAULT 'old_user'"
        )

    con.commit()
    con.close()


setup_database()


# ================= PASSWORD SECURITY =================

def hash_password(password):

    salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        200000
    ).hex()

    return f"pbkdf2${salt}${hashed}"


def verify_password(password, stored_hash):

    # Support old SHA-256 passwords.

    if stored_hash.startswith("pbkdf2$"):

        try:
            _, salt, saved_hash = stored_hash.split("$")

            new_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode(),
                bytes.fromhex(salt),
                200000
            ).hex()

            return secrets.compare_digest(
                new_hash, saved_hash
            )

        except ValueError:
            return False

    # Legacy password verification.

    old_hash = hashlib.sha256(
        password.encode()
    ).hexdigest()

    return secrets.compare_digest(
        old_hash, stored_hash
    )


def upgrade_password(username, password):

    new_hash = hash_password(password)

    con = get_conn()

    con.execute(
        "UPDATE users SET password=? WHERE username=?",
        (new_hash, username)
    )

    con.commit()
    con.close()


# ================= EMAIL CONFIGURATION =================

def send_email(receiver, subject, body):

    try:

        email_config = st.secrets["email"]

        msg = EmailMessage()

        msg["Subject"] = subject
        msg["From"] = email_config["sender_email"]
        msg["To"] = receiver

        msg.set_content(body)

        with smtplib.SMTP(
            email_config["smtp_server"],
            int(email_config["smtp_port"])
        ) as server:

            server.starttls()

            server.login(
                email_config["smtp_username"],
                email_config["smtp_password"]
            )

            server.send_message(msg)

        return True

    except Exception:
        return False


# ================= OTP SYSTEM =================

def start_otp(purpose, username, email, payload=None):

    now = time.time()

    previous = st.session_state.get("otp_data")

    if previous:
        if now - previous.get("sent_at", 0) < 60:
            st.warning(
                "Please wait 60 seconds before requesting another OTP."
            )
            return False

    otp = str(secrets.randbelow(900000) + 100000)

    email_body = f"""
Dear User,

Your verification code is:

{otp}

This code is valid for 5 minutes.

Do not share this code with anyone.

Regards,
Expense Tracker Team
"""

    success = send_email(
        email,
        "Expense Tracker - Email Verification",
        email_body
    )

    if not success:

        st.error(
            "Unable to send verification email. "
            "Please check the email configuration."
        )

        return False

    st.session_state.otp_data = {
        "purpose": purpose,
        "username": username,
        "email": email,
        "payload": payload or {},
        "otp_hash": hashlib.sha256(
            otp.encode()
        ).hexdigest(),
        "expires": now + 300,
        "sent_at": now,
        "attempts": 0
    }

    return True


def check_otp(entered_otp):

    data = st.session_state.get("otp_data")

    if not data:
        return False

    if time.time() > data["expires"]:
        st.error("Verification code expired. Request a new code.")
        return False

    if data["attempts"] >= 5:
        st.error("Maximum verification attempts reached. Request a new code.")
        return False

    entered_hash = hashlib.sha256(
        entered_otp.encode()
    ).hexdigest()

    if not secrets.compare_digest(
        entered_hash, data["otp_hash"]
    ):

        data["attempts"] += 1

        st.error("Invalid verification code.")
        return False

    return True


# ================= SESSION MANAGEMENT =================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "otp_data" not in st.session_state:
    st.session_state.otp_data = None


# ================= LOGIN / SIGNUP / RECOVERY =================

if not st.session_state.logged_in:

    st.title("💰 EXPENSE TRACKER - DARK PRO")

    st.caption(
        "A secure and simple platform to manage your personal expenses."
    )

    login_tab, signup_tab, forgot_tab = st.tabs([
        "Login",
        "Create Account",
        "Forgot Password?"
    ])

    # ---------------- LOGIN ----------------

    with login_tab:

        st.subheader("Welcome Back")

        with st.form("login_form"):

            username = st.text_input("Username")

            password = st.text_input(
                "Password",
                type="password"
            )

            login_btn = st.form_submit_button(
                "LOGIN",
                use_container_width=True
            )

        if login_btn:

            con = get_conn()

            user = con.execute(
                "SELECT username, password FROM users WHERE username=?",
                (username.strip(),)
            ).fetchone()

            con.close()

            if user and verify_password(password, user[1]):

                # Upgrade legacy passwords after successful login.

                if not user[1].startswith("pbkdf2$"):
                    upgrade_password(username.strip(), password)

                st.session_state.logged_in = True
                st.session_state.username = username.strip()

                st.success("Login successful!")

                st.rerun()

            else:

                st.error(
                    "Incorrect username or password."
                )

    # ---------------- SIGNUP ----------------

    with signup_tab:

        st.subheader("Create a New Account")

        with st.form("signup_form"):

            new_username = st.text_input(
                "Choose a Username"
            )

            new_email = st.text_input(
                "Email Address"
            )

            new_password = st.text_input(
                "Create Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            signup_btn = st.form_submit_button(
                "VERIFY EMAIL & CREATE ACCOUNT",
                use_container_width=True
            )

        if signup_btn:

            if not new_username.strip() or not new_email.strip():
                st.warning("Please complete all required fields.")

            elif len(new_password) < 8:
                st.warning(
                    "Password must contain at least 8 characters."
                )

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            else:

                con = get_conn()

                exists = con.execute(
                    "SELECT username FROM users WHERE username=?",
                    (new_username.strip(),)
                ).fetchone()

                con.close()

                if exists:

                    st.error(
                        "This username is already registered."
                    )

                else:

                    if "@" not in new_email or "." not in new_email:
                        st.error("Please enter a valid email address.")

                    else:

                        if start_otp(
                            "signup",
                            new_username.strip(),
                            new_email.strip(),
                            {"password": hash_password(new_password)}
                        ):

                            st.success(
                                "Verification code sent to your email."
                            )

                            st.rerun()

    # ---------------- FORGOT PASSWORD ----------------

    with forgot_tab:

        st.subheader("Reset Your Password")

        st.write(
            "Enter your registered username to receive "
            "a password recovery code."
        )

        with st.form("forgot_form"):

            recovery_username = st.text_input(
                "Registered Username"
            )

            send_btn = st.form_submit_button(
                "SEND EMAIL OTP",
                use_container_width=True
            )

        if send_btn:

            con = get_conn()

            user = con.execute(
                """
                SELECT email, email_verified
                FROM users
                WHERE username=?
                """,
                (recovery_username.strip(),)
            ).fetchone()

            con.close()

            if not user:

                st.error(
                    "Account not found."
                )

            elif not user[0] or not user[1]:

                st.warning(
                    "No verified recovery email is registered. "
                    "Please log in and add a verified recovery email "
                    "through Account Settings."
                )

            else:

                if start_otp(
                    "reset",
                    recovery_username.strip(),
                    user[0]
                ):

                    st.success(
                        "A verification code has been sent to "
                        "your registered email address."
                    )

                    st.rerun()

    # ================= OTP VERIFICATION =================

    otp_data = st.session_state.get("otp_data")

    if otp_data:

        st.divider()

        st.subheader("Email Verification")

        st.write(
            f"A verification code has been sent to "
            f"{otp_data['email']}."
        )

        with st.form("otp_verification_form"):

            entered_otp = st.text_input(
                "Enter 6-Digit OTP"
            )

            if otp_data["purpose"] == "reset":

                new_reset_password = st.text_input(
                    "New Password",
                    type="password"
                )

                confirm_reset_password = st.text_input(
                    "Confirm New Password",
                    type="password"
                )

            else:
                new_reset_password = ""
                confirm_reset_password = ""

            verify_btn = st.form_submit_button(
                "VERIFY & CONTINUE",
                use_container_width=True
            )

        if verify_btn:

            if not check_otp(entered_otp.strip()):
                st.stop()

            purpose = otp_data["purpose"]
            username = otp_data["username"]

            if purpose == "signup":

                con = get_conn()

                try:

                    con.execute(
                        """
                        INSERT INTO users
                        (username, password, email, email_verified)
                        VALUES (?, ?, ?, 1)
                        """,
                        (
                            username,
                            otp_data["payload"]["password"],
                            otp_data["email"]
                        )
                    )

                    con.commit()

                    st.session_state.otp_data = None

                    st.success(
                        "Your account has been created successfully. "
                        "You can now log in."
                    )

                    st.rerun()

                except sqlite3.IntegrityError:

                    st.error(
                        "Username already exists. Please choose another."
                    )

                finally:
                    con.close()

            elif purpose == "reset":

                if len(new_reset_password) < 8:

                    st.warning(
                        "New password must contain at least 8 characters."
                    )

                elif new_reset_password != confirm_reset_password:

                    st.error("Passwords do not match.")

                else:

                    con = get_conn()

                    con.execute(
                        """
                        UPDATE users
                        SET password=?
                        WHERE username=?
                        """,
                        (
                            hash_password(new_reset_password),
                            username
                        )
                    )

                    con.commit()
                    con.close()

                    st.session_state.otp_data = None

                    st.success(
                        "Password reset successful. "
                        "Please log in with your new password."
                    )

                    st.rerun()

    st.stop()


# ================= MAIN DASHBOARD =================

username = st.session_state.username

top1, top2 = st.columns([4, 1])

top1.title(f"💰 Welcome, {username}!")

if top2.button("Logout", use_container_width=True):

    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.otp_data = None

    st.rerun()


# ================= ACCOUNT SETTINGS =================

with st.expander("Account Settings"):

    con = get_conn()

    account = con.execute(
        """
        SELECT email, email_verified
        FROM users
        WHERE username=?
        """,
        (username,)
    ).fetchone()

    con.close()

    current_email = account[0] or ""

    st.write(
        "Registered Recovery Email:",
        current_email if current_email else "Not configured"
    )

    if account[1]:
        st.success("Recovery email verified.")
    else:
        st.warning("Recovery email not verified.")

    with st.form("recovery_email_form"):

        recovery_email = st.text_input(
            "Add or Update Recovery Email",
            value=current_email
        )

        email_btn = st.form_submit_button(
            "SEND VERIFICATION CODE"
        )

    if email_btn:

        if "@" not in recovery_email or "." not in recovery_email:

            st.error("Please enter a valid email address.")

        elif recovery_email.strip().lower() == current_email.lower() and account[1]:

            st.info("This email address is already verified.")

        else:

            if start_otp(
                "email_update",
                username,
                recovery_email.strip()
            ):

                st.success(
                    "Verification code sent successfully."
                )

                st.rerun()


# ================= EMAIL UPDATE VERIFICATION =================

otp_data = st.session_state.get("otp_data")

if otp_data and otp_data["purpose"] == "email_update":

    st.divider()

    st.subheader("Verify Recovery Email")

    with st.form("email_update_verification"):

        email_otp = st.text_input("Enter Verification Code")

        email_verify_btn = st.form_submit_button(
            "VERIFY EMAIL"
        )

    if email_verify_btn:

        if check_otp(email_otp.strip()):

            con = get_conn()

            con.execute(
                """
                UPDATE users
                SET email=?, email_verified=1
                WHERE username=?
                """,
                (
                    otp_data["email"],
                    username
                )
            )

            con.commit()
            con.close()

            st.session_state.otp_data = None

            st.success(
                "Recovery email verified successfully."
            )

            st.rerun()


# ================= FETCH USER EXPENSES =================

con = get_conn()

df = pd.read_sql_query(
    """
    SELECT id, date, category, amount, note
    FROM expenses
    WHERE username=?
    ORDER BY id DESC
    """,
    con,
    params=(username,)
)

con.close()


# ================= DASHBOARD METRICS =================

total = df["amount"].sum() if not df.empty else 0

cat = (
    df.groupby("category")["amount"].sum()
    if not df.empty else {}
)

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "TOTAL EXPENSES",
    f"₹ {total:,.2f}",
    f"{len(df)} Transactions"
)

c2.metric(
    "FOOD",
    f"₹ {cat.get('Food', 0):,.2f}"
)

c3.metric(
    "SHOPPING",
    f"₹ {cat.get('Shopping', 0):,.2f}"
)

c4.metric(
    "TRAVEL",
    f"₹ {cat.get('Travel', 0):,.2f}"
)

st.divider()


# ================= ADD EXPENSE =================

st.subheader("Add New Expense")

with st.form("add_expense_form"):

    col1, col2, col3, col4 = st.columns(4)

    expense_date = col1.date_input(
        "Expense Date",
        value=date.today()
    )

    category = col2.selectbox(
        "Category",
        ["Food", "Travel", "Shopping", "Study", "Other"]
    )

    amount = col3.number_input(
        "Amount (₹)",
        min_value=1.0,
        step=10.0
    )

    note = col4.text_input(
        "Description",
        placeholder="Enter expense details"
    )

    submitted = st.form_submit_button(
        "ADD EXPENSE",
        use_container_width=True,
        type="primary"
    )

if submitted:

    con = get_conn()

    con.execute(
        """
        INSERT INTO expenses
        (username, date, category, amount, note)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            username,
            expense_date.strftime("%d-%m-%Y"),
            category,
            amount,
            note
        )
    )

    con.commit()
    con.close()

    st.success("Expense added successfully.")

    st.rerun()


# ================= MONTHLY EXPENSE REPORT =================

st.divider()

st.subheader("📅 Monthly Expense Report")

if not df.empty:

    report_df = df.copy()

    report_df["parsed_date"] = pd.to_datetime(
        report_df["date"],
        format="%d-%m-%Y",
        errors="coerce"
    )

    report_df = report_df.dropna(
        subset=["parsed_date"]
    )

    if not report_df.empty:

        report_df["month"] = (
            report_df["parsed_date"].dt.strftime("%B %Y")
        )

        months = sorted(
            report_df["month"].unique(),
            key=lambda x: datetime.strptime(
                x, "%B %Y"
            )
        )

        selected_month = st.selectbox(
            "Select Month",
            months,
            index=len(months) - 1
        )

        monthly_df = report_df[
            report_df["month"] == selected_month
        ]

        st.metric(
            "MONTHLY EXPENSES",
            f"₹ {monthly_df['amount'].sum():,.2f}"
        )

        fig = px.pie(
            monthly_df,
            names="category",
            values="amount",
            title="Monthly Category Distribution"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info(
            "No valid expense dates are available for reporting."
        )

else:

    st.info(
        "No expense records are available yet."
    )


# ================= DATE-WISE FILTERING =================

st.divider()

st.subheader("🔍 Date-Wise Expense Filtering")

if not df.empty:

    valid_df = df.copy()

    valid_df["parsed_date"] = pd.to_datetime(
        valid_df["date"],
        format="%d-%m-%Y",
        errors="coerce"
    )

    valid_df = valid_df.dropna(
        subset=["parsed_date"]
    )

    if not valid_df.empty:

        col1, col2 = st.columns(2)

        start_date = col1.date_input(
            "From Date",
            value=valid_df["parsed_date"].min().date()
        )

        end_date = col2.date_input(
            "To Date",
            value=valid_df["parsed_date"].max().date()
        )

        if start_date <= end_date:

            filtered_df = valid_df[
                (
                    valid_df["parsed_date"].dt.date
                    >= start_date
                )
                &
                (
                    valid_df["parsed_date"].dt.date
                    <= end_date
                )
            ]

            st.metric(
                "FILTERED EXPENSES",
                f"₹ {filtered_df['amount'].sum():,.2f}"
            )

            st.dataframe(
                filtered_df.drop(
                    columns=["parsed_date", "month"],
                    errors="ignore"
                ),
                use_container_width=True,
                hide_index=True
            )

        else:

            st.error(
                "The start date cannot be later than the end date."
            )


# ================= SPENDING ANALYSIS =================

st.divider()

st.subheader("📊 Spending Analysis")

if not df.empty:

    c1, c2 = st.columns(2)

    with c1:

        fig1 = px.pie(
            df,
            names="category",
            values="amount",
            title="Category-Wise Expense Distribution"
        )

        st.plotly_chart(
            fig1,
            use_container_width=True
        )

    with c2:

        fig2 = px.bar(
            df,
            x="category",
            y="amount",
            color="category",
            title="Expenses by Category"
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

else:

    st.info(
        "Spending analysis will appear after adding expenses."
    )


# ================= RECENT TRANSACTIONS =================

st.divider()

st.subheader("Recent Transactions")

if not df.empty:

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    csv = df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "📥 Download Expense Report (CSV)",
        csv,
        f"{username}_expenses.csv",
        "text/csv"
    )

else:

    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #202A3B, #151B28);
        border: 1px solid #344258;
        border-radius: 15px;
        padding: 35px 20px;
        text-align: center;
        margin-top: 15px;
    ">
        <div style="font-size: 45px;">💸</div>
        <h3 style="color: white;">No Transactions Yet</h3>
        <p style="color: #AAB6C5;">
            Your recent expenses will appear here
            once you add your first transaction.
        </p>
        <p style="color: #60A5FA;">
            Start tracking your expenses!
        </p>
    </div>
    """, unsafe_allow_html=True)


# ================= CLEAR USER DATA =================

st.divider()

with st.expander("Data Management"):

    st.warning(
        "This action permanently deletes all expense records "
        "associated with your account."
    )

    confirm_clear = st.checkbox(
        "I understand that this action cannot be undone."
    )

    if st.button(
        "Clear My Expense Records",
        disabled=not confirm_clear
    ):

        con = get_conn()

        con.execute(
            "DELETE FROM expenses WHERE username=?",
            (username,)
        )

        con.commit()
        con.close()

        st.success(
            "Your expense records have been cleared."
        )

        st.rerun()
