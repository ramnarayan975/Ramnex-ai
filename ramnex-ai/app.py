import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import hashlib
import secrets
import io
import os
from datetime import datetime

# ---------------- CONFIGURATION ----------------

st.set_page_config(
    page_title="Ramnex AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

os.makedirs("database", exist_ok=True)
os.makedirs("uploads", exist_ok=True)
DB = "database/ramnex.db"

# ---------------- DATABASE ----------------

def connect_db():
    return sqlite3.connect(DB)

def init_db():
    with connect_db() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'customer',
            plan TEXT DEFAULT 'Free',
            created_at TEXT
        )
        """)

        con.execute("""
        CREATE TABLE IF NOT EXISTS uploads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT,
            filename TEXT,
            rows_count INTEGER,
            created_at TEXT
        )
        """)

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 200000
    ).hex()
    return f"{salt}${hashed}"

def verify_password(password, stored):
    try:
        salt, old_hash = stored.split("$")
        return secrets.compare_digest(
            hash_password(password, salt).split("$")[1],
            old_hash
        )
    except Exception:
        return False

def create_admin():
    try:
        email = st.secrets["ADMIN_EMAIL"].strip().lower()
        password = st.secrets["ADMIN_PASSWORD"]

        with connect_db() as con:
            existing = con.execute(
                "SELECT id FROM users WHERE role='admin'"
            ).fetchone()

            if not existing:
                con.execute("""
                INSERT INTO users
                (name,email,password,role,plan,created_at)
                VALUES (?,?,?,?,?,?)
                """, (
                    "Ramnex Owner",
                    email,
                    hash_password(password),
                    "admin",
                    "Owner",
                    datetime.now().isoformat()
                ))
    except Exception:
        pass

init_db()
create_admin()

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background: #0b1120;
    color: #f1f5f9;
}
[data-testid="stSidebar"] {
    background: #111c31;
}
div[data-testid="stMetric"] {
    background: #14223a;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #263b59;
}
.stButton button {
    background: #2563eb;
    color: white;
    border-radius: 8px;
    border: none;
}
h1, h2, h3 {
    color: #60a5fa;
}
</style>
""", unsafe_allow_html=True)

# ---------------- SESSION ----------------

if "user" not in st.session_state:
    st.session_state.user = None

# ---------------- AUTHENTICATION ----------------

def register_user(name, email, password):
    try:
        with connect_db() as con:
            con.execute("""
            INSERT INTO users
            (name,email,password,role,plan,created_at)
            VALUES (?,?,?,?,?,?)
            """, (
                name.strip(),
                email.strip().lower(),
                hash_password(password),
                "customer",
                "Free",
                datetime.now().isoformat()
            ))
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(email, password):
    with connect_db() as con:
        user = con.execute("""
        SELECT id,name,email,password,role,plan
        FROM users WHERE email=?
        """, (email.strip().lower(),)).fetchone()

    if user and verify_password(password, user[3]):
        return {
            "id": user[0],
            "name": user[1],
            "email": user[2],
            "role": user[4],
            "plan": user[5]
        }
    return None

# ---------------- PUBLIC HOME ----------------

def home_page():
    st.markdown("# 🤖 RAMNEX AI")
    st.subheader("Transform Your Data Into Business Intelligence")

    st.write(
        "AI-powered analytics, automated data cleaning "
        "and intelligent business dashboards."
    )

    st.markdown("---")

    c1, c2, c3 = st.columns(3)

    c1.metric("Platform", "AI Analytics")
    c2.metric("Service", "Data Automation")
    c3.metric("Plans", "Free + Paid")

    st.markdown("## Our Services")

    a, b, c = st.columns(3)

    with a:
        st.markdown("### 📊 Data Analytics")
        st.write("Understand your business data.")

    with b:
        st.markdown("### 🧹 Data Cleaning")
        st.write("Find duplicates and missing values.")

    with c:
        st.markdown("### 📈 Business Intelligence")
        st.write("Interactive charts and reports.")

    st.markdown("## Pricing")

    p1, p2 = st.columns(2)

    with p1:
        st.markdown("### Free Plan")
        st.subheader("₹0")
        st.write("• Basic data cleaning")
        st.write("• File analysis")
        st.write("• Basic visualizations")

    with p2:
        st.markdown("### Pro Plan")
        st.subheader("Coming Soon")
        st.write("• Advanced analytics")
        st.write("• Premium reports")
        st.write("• Advanced AI features")

# ---------------- CUSTOMER DASHBOARD ----------------

def customer_dashboard():
    user = st.session_state.user

    st.title("📊 Customer Dashboard")
    st.write(f"Welcome, {user['name']}!")

    c1, c2, c3 = st.columns(3)

    with connect_db() as con:
        total = con.execute(
            "SELECT COUNT(*) FROM uploads WHERE user_email=?",
            (user["email"],)
        ).fetchone()[0]

    c1.metric("Your Uploads", total)
    c2.metric("Your Plan", user["plan"])
    c3.metric("Account", "Active")

    st.markdown("---")
    st.subheader("Upload Your Business Data")

    file = st.file_uploader(
        "Upload CSV or Excel file",
        type=["csv", "xlsx"]
    )

    if file:
        try:
            if file.name.lower().endswith(".csv"):
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)

            st.success("File uploaded successfully!")

            with connect_db() as con:
                con.execute("""
                INSERT INTO uploads
                (user_email,filename,rows_count,created_at)
                VALUES (?,?,?,?)
                """, (
                    user["email"],
                    file.name,
                    len(df),
                    datetime.now().isoformat()
                ))

            st.markdown("### Dataset Overview")

            a, b, c = st.columns(3)
            a.metric("Rows", len(df))
            b.metric("Columns", len(df.columns))
            c.metric("Duplicates", int(df.duplicated().sum()))

            st.markdown("### Data Preview")
            st.dataframe(df.head(20), use_container_width=True)

            st.markdown("### Missing Values")
            missing = df.isnull().sum()
            st.dataframe(
                missing.reset_index().rename(
                    columns={"index": "Column", 0: "Missing Values"}
                ),
                use_container_width=True
            )

            st.markdown("### Automatic Data Cleaning")

            if st.button("Clean My Dataset"):
                cleaned = df.drop_duplicates().copy()

                for col in cleaned.columns:
                    if cleaned[col].isnull().any():
                        if pd.api.types.is_numeric_dtype(cleaned[col]):
                            median = cleaned[col].median()
                            cleaned[col] = cleaned[col].fillna(median)
                        else:
                            mode = cleaned[col].mode(dropna=True)
                            if not mode.empty:
                                cleaned[col] = cleaned[col].fillna(mode.iloc[0])

                st.success("Data cleaning completed!")

                st.metric(
                    "Duplicates Removed",
                    len(df) - len(df.drop_duplicates())
                )

                st.dataframe(cleaned, use_container_width=True)

                csv_data = cleaned.to_csv(index=False).encode("utf-8")

                st.download_button(
                    "⬇ Download Cleaned CSV",
                    data=csv_data,
                    file_name="ramnex_cleaned_data.csv",
                    mime="text/csv"
                )

                excel_buffer = io.BytesIO()
                cleaned.to_excel(excel_buffer, index=False)

                st.download_button(
                    "⬇ Download Cleaned Excel",
                    data=excel_buffer.getvalue(),
                    file_name="ramnex_cleaned_data.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

            st.markdown("### Numeric Data Visualization")

            numeric = df.select_dtypes(include="number")

            if len(numeric.columns) > 0:
                column = st.selectbox(
                    "Choose a numeric column",
                    numeric.columns
                )

                fig = px.histogram(
                    df,
                    x=column,
                    title=f"Distribution of {column}"
                )

                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No numeric columns found.")

        except Exception as e:
            st.error(f"Unable to process this file: {e}")

# ---------------- ADMIN DASHBOARD ----------------

def admin_dashboard():
    st.title("👑 Ramnex AI - Owner Dashboard")

    with connect_db() as con:
        users = pd.read_sql_query(
            "SELECT id,name,email,role,plan,created_at FROM users",
            con
        )

        uploads = pd.read_sql_query(
            "SELECT * FROM uploads ORDER BY id DESC",
            con
        )

    total_users = len(users)
    customers = len(users[users["role"] == "customer"])
    total_uploads = len(uploads)
    total_rows = int(uploads["rows_count"].sum()) if total_uploads else 0

    a, b, c, d = st.columns(4)

    a.metric("Total Users", total_users)
    b.metric("Customers", customers)
    c.metric("Total Uploads", total_uploads)
    d.metric("Rows Processed", total_rows)

    st.markdown("---")
    st.subheader("Registered Users")

    st.dataframe(users, use_container_width=True)

    st.subheader("Customer Activity")

    st.dataframe(uploads, use_container_width=True)

    if total_users > 0:
        plan_counts = users["plan"].value_counts().reset_index()
        plan_counts.columns = ["Plan", "Users"]

        fig = px.pie(
            plan_counts,
            names="Plan",
            values="Users",
            title="User Plan Distribution"
        )

        st.plotly_chart(fig, use_container_width=True)

    st.info(
        "Revenue and payment tracking will be activated "
        "after payment gateway integration."
    )

# ---------------- APPLICATION ROUTING ----------------

st.sidebar.markdown("# 🤖 RAMNEX AI")
st.sidebar.caption("AI • Analytics • Automation")

if st.session_state.user is None:

    menu = st.sidebar.radio(
        "Navigation",
        ["Home", "Login", "Register"]
    )

    if menu == "Home":
        home_page()

    elif menu == "Register":
        st.title("Create Your Account")

        with st.form("register_form"):
            name = st.text_input("Full Name")
            email = st.text_input("Email")
            password = st.text_input(
                "Password",
                type="password"
            )
            confirm = st.text_input(
                "Confirm Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Create Account"
            )

        if submitted:
            if not name.strip() or not email.strip():
                st.error("Name and email are required.")
            elif len(password) < 10:
                st.error("Use a password of at least 10 characters.")
            elif password != confirm:
                st.error("Passwords do not match.")
            else:
                if register_user(name, email, password):
                    st.success("Account created! Please login.")
                else:
                    st.error("This email is already registered.")

    elif menu == "Login":
        st.title("Login to Ramnex AI")

        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button("Login")

        if submitted:
            user = login_user(email, password)

            if user:
                st.session_state.user = user
                st.rerun()
            else:
                st.error("Invalid email or password.")

else:
    user = st.session_state.user

    st.sidebar.success(f"Logged in: {user['name']}")
    st.sidebar.write(f"Role: {user['role'].title()}")

    if user["role"] == "admin":
        admin_dashboard()
    else:
        customer_dashboard()

    if st.sidebar.button("Logout"):
        st.session_state.user = None
        st.rerun()

st.markdown("---")
st.caption("© 2027 Ramnex AI | Built with Python")
