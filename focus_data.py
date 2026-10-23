"""Pandas calculations used by the Focus Forge dashboard."""

import sqlite3
import pandas as pd


def load_sessions(user_id=None):
    """Load session rows. A user id keeps each student's report separate."""
    conn = sqlite3.connect("focus.db")

    if user_id is None:
        sessions = pd.read_sql_query("SELECT * FROM sessions", conn)
    else:
        sessions = pd.read_sql_query(
            "SELECT * FROM sessions WHERE User_id = ?",
            conn,
            params=(user_id,)
        )

    conn.close()
    return sessions


def total_focus_time(user_id=None):
    sessions = load_sessions(user_id)
    if sessions.empty:
        return 0
    return sessions["Focus_minutes"].fillna(0).sum()


def total_sessions(user_id=None):
    sessions = load_sessions(user_id)
    return len(sessions)


def total_duration(user_id=None):
    sessions = load_sessions(user_id)
    if sessions.empty:
        return 0
    return sessions["Duration_minutes"].fillna(0).sum()


def avg_focus_time(user_id=None):
    sessions = load_sessions(user_id)
    if sessions.empty:
        return 0
    return sessions["Focus_minutes"].fillna(0).mean()


def subject_wise_focus(user_id=None):
    sessions = load_sessions(user_id)
    if sessions.empty:
        return pd.Series(dtype="float64")
    return sessions.groupby("Subject")["Focus_minutes"].sum().sort_values(ascending=False)


def get_focus_percentage(user_id=None):
    focus_minutes = total_focus_time(user_id)
    duration_minutes = total_duration(user_id)
    if duration_minutes == 0:
        return 0
    return focus_minutes / duration_minutes * 100


def get_average_focus(period, user_id=None):
    """Average focus minutes per active day, week, month, or year."""
    sessions = load_sessions(user_id)
    if sessions.empty:
        return 0

    sessions["Start_time"] = pd.to_datetime(sessions["Start_time"])
    sessions["Focus_minutes"] = sessions["Focus_minutes"].fillna(0)

    if period == "D":
        sessions["Date"] = sessions["Start_time"].dt.date
        focus_by_period = sessions.groupby("Date")["Focus_minutes"].sum()
    else:
        sessions = sessions.set_index("Start_time")
        focus_by_period = sessions["Focus_minutes"].resample(period).sum()

    return focus_by_period.mean()


def avg_daily_focus(user_id=None):
    return get_average_focus("D", user_id)


def avg_weekly_focus(user_id=None):
    return get_average_focus("W", user_id)


def avg_monthly_focus(user_id=None):
    return get_average_focus("ME", user_id)


def avg_yearly_focus(user_id=None):
    return get_average_focus("YE", user_id)


def avg_lifetime_focus(user_id=None):
    """Average focus time per day that the student studied."""
    return avg_daily_focus(user_id)
