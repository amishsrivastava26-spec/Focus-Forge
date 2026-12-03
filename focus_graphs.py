"""Simple Matplotlib graph functions used by the dashboard."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from focus_data import load_sessions


# Daily focus graph
def daily_focus_graph(user_id):
    sessions = load_sessions(user_id)
    figure, axis = plt.subplots(figsize=(8, 4))

    if sessions.empty:
        axis.text(0.5, 0.5, "No session data available", ha="center")
    else:
        sessions["Start_time"] = pd.to_datetime(sessions["Start_time"])
        sessions["Date"] = sessions["Start_time"].dt.date
        daily_focus = sessions.groupby("Date")["Focus_minutes"].sum()

        axis.bar(daily_focus.index.astype(str), daily_focus.values, color="#4f7cff")
        axis.set_ylim(bottom=5)
        axis.set_title("Daily Focus")
        axis.set_xlabel("Date")
        axis.set_ylabel("Focus Minutes")
        axis.tick_params(axis="x", rotation=45)
        axis.grid(True)

    figure.tight_layout()
    return figure


# Weekly focus graph
def weekly_focus_graph(user_id):
    sessions = load_sessions(user_id)
    figure, axis = plt.subplots(figsize=(8, 4))

    if sessions.empty:
        axis.text(0.5, 0.5, "No session data available", ha="center")
    else:
        sessions["Start_time"] = pd.to_datetime(sessions["Start_time"])
        sessions = sessions.set_index("Start_time")
        weekly_focus = sessions["Focus_minutes"].resample("W").sum()

        axis.plot(weekly_focus.index.strftime("%Y-%m-%d"), weekly_focus.values, marker="o")
        axis.set_title("Weekly Focus")
        axis.set_xlabel("Week ending")
        axis.set_ylabel("Focus Minutes")
        axis.tick_params(axis="x", rotation=45)
        axis.grid(True)

    figure.tight_layout()
    return figure


# Monthly focus graph
def monthly_focus_graph(user_id):
    sessions = load_sessions(user_id)
    figure, axis = plt.subplots(figsize=(8, 4))

    if sessions.empty:
        axis.text(0.5, 0.5, "No session data available", ha="center")
    else:
        sessions["Start_time"] = pd.to_datetime(sessions["Start_time"])
        sessions["Month"] = sessions["Start_time"].dt.to_period("M").astype(str)
        monthly_focus = sessions.groupby("Month")["Focus_minutes"].sum()

        axis.plot(monthly_focus.index, monthly_focus.values, marker="o")
        axis.set_title("Monthly Focus")
        axis.set_xlabel("Month")
        axis.set_ylabel("Focus Minutes")
        axis.tick_params(axis="x", rotation=45)
        axis.grid(True)

    figure.tight_layout()
    return figure


# Yearly focus graph
def yearly_focus_graph(user_id):
    sessions = load_sessions(user_id)
    figure, axis = plt.subplots(figsize=(8, 4))

    if sessions.empty:
        axis.text(0.5, 0.5, "No session data available", ha="center")
    else:
        sessions["Start_time"] = pd.to_datetime(sessions["Start_time"])
        sessions["Year"] = sessions["Start_time"].dt.year
        yearly_focus = sessions.groupby("Year")["Focus_minutes"].sum()

        axis.plot(yearly_focus.index, yearly_focus.values, marker="o")
        axis.set_title("Yearly Focus")
        axis.set_xlabel("Year")
        axis.set_ylabel("Focus Minutes")
        axis.grid(True)

    figure.tight_layout()
    return figure


# Subject-wise focus graph
def subject_wise_focus_graph(user_id):
    sessions = load_sessions(user_id)
    figure, axis = plt.subplots(figsize=(8, 4))

    if sessions.empty:
        axis.text(0.5, 0.5, "No session data available", ha="center")
    else:
        subject_focus = sessions.groupby("Subject")["Focus_minutes"].sum()

        axis.bar(subject_focus.index, subject_focus.values, color="#4f7cff")
        axis.set_title("Subject-wise Focus")
        axis.set_xlabel("Subject")
        axis.set_ylabel("Focus Minutes")
        axis.tick_params(axis="x", rotation=30)

    figure.tight_layout()
    return figure


# Focus versus non-focus time graph
def focus_non_focus(user_id):
    sessions = load_sessions(user_id)
    figure, axis = plt.subplots(figsize=(6, 4))

    if sessions.empty:
        axis.text(0.5, 0.5, "No session data available", ha="center")
    else:
        focus_minutes = sessions["Focus_minutes"].fillna(0).sum()
        duration_minutes = sessions["Duration_minutes"].fillna(0).sum()
        other_minutes = duration_minutes - focus_minutes

        axis.pie(
            [focus_minutes, other_minutes],
            labels=["Focus Time", "Other Session Time"],
            autopct="%1.1f%%"
        )
        axis.set_title("Focus Time Distribution")

    figure.tight_layout()
    return figure


# Choose which graph to show on the dashboard
def make_graph(graph_type, user_id):
    if graph_type == "daily":
        return daily_focus_graph(user_id)
    elif graph_type == "weekly":
        return weekly_focus_graph(user_id)
    elif graph_type == "monthly":
        return monthly_focus_graph(user_id)
    elif graph_type == "yearly":
        return yearly_focus_graph(user_id)
    elif graph_type == "subjects":
        return subject_wise_focus_graph(user_id)
    else:
        return focus_non_focus(user_id)
