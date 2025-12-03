# app.py - Your full login task tracker (Python + Streamlit)
import streamlit as st
import pandas as pd
from datetime import date
import sqlite3
import os

st.set_page_config(page_title="Task Tracker", layout="wide")

# Database
db_file = "tasks.db"
conn = sqlite3.connect(db_file, check_same_thread=False)
c = conn.cursor()
c.execute("""CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE,
    password TEXT,
    name TEXT
)""")
c.execute("""CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    task TEXT,
    priority TEXT,
    due DATE,
    done INTEGER DEFAULT 0
)""")

# Login state
if "user" not in st.session_state:
    st.session_state.user = None

# Login page
if not st.session_state.user:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.title("Task Tracker")
        st.write("### Please log in")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.button("Log in", type="primary"):
            c.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password))
            user = c.fetchone()
            if user:
                st.session_state.user = {"id": user[0], "name": user[3] or email.split("@")[0]}
                st.success("Logged in!")
                st.rerun()
            else:
                st.error("Wrong email or password")
        st.caption("Demo account: demo@task.com | password: 123")

else:
    user = st.session_state.user
    st.sidebar.title(f"{user['name']}'s Tasks")

    # Add new task
    with st.sidebar.form("add_task"):
        task = st.text_input("New task")
        priority = st.selectbox("Priority", ["Low", "Medium", "High", "Urgent"])
        due = st.date_input("Due date", date.today())
        submitted = st.form_submit_button("Add Task")
        if submitted and task:
            c.execute("INSERT INTO tasks (user_id, task, priority, due) VALUES (?,?,?,?)",
                      (user["id"], task, priority, due))
            conn.commit()
            st.success("Task added!")

    if st.sidebar.button("Logout"):
        st.session_state.user = None
        st.rerun()

    # Load user's tasks
    df = pd.read_sql(f"SELECT * FROM tasks WHERE user_id = {user['id']}", conn)
    if not df.empty:
        df["due"] = pd.to_datetime(df["due"]).dt.date

    # Dashboard
    active = df[df["done"] == 0] if not df.empty else pd.DataFrame()
    completed = df[df["done"] == 1] if not df.empty else pd.DataFrame()

    col1, col2, col3 = st.columns(3)
    col1.metric("Active", len(active))
    col2.metric("Completed", len(completed))
    col3.metric("Total", len(df))

    if not active.empty:
        st.subheader("Active Tasks")
        for _, row in active.iterrows():
            col1, col2, col3, col4 = st.columns([4,2,2,1])
            col1.write(row["task"])
            col2.write(row["priority"])
            col3.write(row["due"])
            if col4.button("Done", key=row["id"]):
                c.execute("UPDATE tasks SET done=1 WHERE id=?", (row["id"],))
                conn.commit()
                st.rerun()

    else:
        st.success("All tasks completed!")

# Create demo user on first run
c.execute("SELECT COUNT(*) FROM users")
if c.fetchone()[0] == 0:
    c.execute("INSERT INTO users (email, password, name) VALUES ('demo@task.com', '123', 'Demo User')")
    conn.commit()