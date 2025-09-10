import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import pymysql

# -------------------------------
# Database Connection
# -------------------------------
def get_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="synergy",
        database="campus_db",
        cursorclass=pymysql.cursors.DictCursor
    )

def get_rooms():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, capacity, is_available FROM rooms")
    rows = cursor.fetchall()
    df = pd.DataFrame(rows)
    conn.close()
    return df

def get_bookings():
    conn = get_connection()
    query = """
        SELECT b.id, r.name AS room_name, b.start_time, b.end_time, b.booked_by
        FROM bookings b
        JOIN rooms r ON b.room_id = r.id
    """
    df = pd.read_sql(query, conn)
    conn.close()
    # Ensure datetime columns are correct
    df['start_time'] = pd.to_datetime(df['start_time'])
    df['end_time'] = pd.to_datetime(df['end_time'])
    return df

def add_booking(room_id, start, end, booked_by):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO bookings (room_id, start_time, end_time, booked_by) VALUES (%s,%s,%s,%s)",
        (room_id, start, end, booked_by)
    )
    conn.commit()
    conn.close()

# -------------------------------
# Home Page - Role Selection
# -------------------------------
if "role" not in st.session_state:
    st.title("🎓 Campus Resource Portal")
    st.write("Please select your role to continue:")
    role = st.radio("I am a...", ["Student", "Faculty"])
    if st.button("Continue"):
        st.session_state.role = role
        st.rerun()
else:
    role = st.session_state.role
    st.sidebar.write(f"👤 Logged in as: {role}")

    # -------------------------------
    # Dashboard
    # -------------------------------
    st.title("📊 Campus Resource Dashboard")
    df = get_rooms()
    bookings = get_bookings()

    now = datetime.now()

    # Compute occupancy
    def is_room_occupied(row):
        ongoing = bookings[
            (bookings["room_name"] == row["name"]) &
            (bookings["start_time"] <= now) &
            (bookings["end_time"] >= now)
        ]
        return not ongoing.empty or not row["is_available"]

    df['occupied'] = df.apply(is_room_occupied, axis=1)

    # -------------------------------
    # Room Filter
    # -------------------------------
    st.subheader("🏫 Current Availability")
    filter_option = st.selectbox("Filter Rooms", ["All", "Available", "Unavailable"])

    if filter_option == "Available":
        df_filtered = df[df['occupied'] == False]
    elif filter_option == "Unavailable":
        df_filtered = df[df['occupied'] == True]
    else:
        df_filtered = df

    for _, row in df_filtered.iterrows():
        st.markdown(
            f"""
            <div style="padding:15px; margin-bottom:10px; border-radius:10px; 
            border-left: 6px solid {'#22c55e' if not row['occupied'] else '#ef4444'}; 
            background-color:white; box-shadow:0 2px 4px rgba(0,0,0,0.1);">
                <h4 style="margin:0;">{row['name']}</h4>
                <p style="margin:5px 0;">Capacity: <b>{row['capacity']}</b></p>
                <p style="margin:5px 0;">Status: <b style="color:{'#22c55e' if not row['occupied'] else '#ef4444'};">
                {"Available" if not row['occupied'] else "Occupied"}</b></p>
            </div>
            """,
            unsafe_allow_html=True
        )

    # -------------------------------
    # Booking Section (Faculty only)
    # -------------------------------
    if role == "Faculty":
        st.subheader("📅 Book a Room")

        room_choice = st.selectbox("Select Room", df["name"])

        # Default times
        default_start = datetime.now() + timedelta(minutes=30)
        default_end = datetime.now() + timedelta(hours=1)

        # Date + time inputs
        start_date = st.date_input("Start Date", default_start.date())
        start_time_input = st.time_input("Start Time", default_start.time())
        end_date = st.date_input("End Date", default_end.date())
        end_time_input = st.time_input("End Time", default_end.time())

        start_time = datetime.combine(start_date, start_time_input)
        end_time = datetime.combine(end_date, end_time_input)

        if st.button("Book Room"):
            room_id = df[df["name"] == room_choice]["id"].iloc[0]
            add_booking(room_id, start_time, end_time, "Faculty User")
            st.success(f"Room '{room_choice}' booked from {start_time} to {end_time}")
            st.rerun()

    # -------------------------------
    # Booking Schedule (All Users)
    # -------------------------------
    st.subheader("📋 Upcoming Schedule")
    upcoming_bookings = bookings[bookings["end_time"] > now]
    if upcoming_bookings.empty:
        st.info("No upcoming bookings.")
    else:
        st.dataframe(upcoming_bookings)
