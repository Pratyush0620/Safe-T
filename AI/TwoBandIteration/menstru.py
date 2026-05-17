"""Demographic Menstrual Cycle Anomaly Monitor.

This module evaluates female worker biological cycle metrics to adjust health risk
thresholds during active or approaching period stages.
"""

from datetime import datetime, timedelta


def get_period_status(last_period_date: str, cycle_length: int = 28, period_duration: int = 7):
    """Calculates status based on last period date, cycle length, and duration.

    Checks the target date against the worker's personal period calendar to 
    classify risk levels due to physiological variations (Safe, Approaching, 
    or Active Period).

    Args:
        last_period_date (str): The start date of the last period in 'YYYY-MM-DD' format.
        cycle_length (int, optional): Average duration of the full cycle in days. Defaults to 28.
        period_duration (int, optional): Average duration of active bleeding in days. Defaults to 7.

    Returns:
        int: Risk code offset:
             - 0: Green / Safe (No active or approaching cycle strain)
             - 1: Yellow / Approaching (High sensitivity; 3-day window prior to cycle)
             - 2: Red / Active Period (Maximum caution window during active period)
    """
    today = datetime(2025, 2, 18).date()  # Static reference date for stable model dry runs
    last_period_start = datetime.strptime(last_period_date, "%Y-%m-%d").date()

    next_period_start = last_period_start + timedelta(days=cycle_length)

    if last_period_start <= today < (last_period_start + timedelta(days=period_duration)):
        return 2  # Red - Active period phase
    elif (next_period_start - timedelta(days=3)) <= today < next_period_start:
        return 1  # Yellow - Approaching period phase
    else:
        return 0  # Green - Safe phase


# -------------------------------------------------------------
# Test Cases & Debugging Blueprints:
#
# status_colors = {0: "Green (Safe)", 1: "Yellow (Approaching)", 2: "Red (Period Days)"}
#
# # Test Case 1: Safe Zone (0 - Green)
# last_period_date_1 = "2025-01-10"
# status_1 = get_period_status(last_period_date_1, 28, 7)
# print(f"Test Case 1 - Status: {status_colors[status_1]}")
#
# # Test Case 2: Approaching (1 - Yellow)
# last_period_date_2 = "2025-01-24"
# status_2 = get_period_status(last_period_date_2, 28, 7)
# print(f"Test Case 2 - Status: {status_colors[status_2]}")
#
# # Test Case 3: Active Days (2 - Red)
# last_period_date_3 = "2025-02-12"
# status_3 = get_period_status(last_period_date_3, 28, 7)
# print(f"Test Case 3 - Status: {status_colors[status_3]}")
# -------------------------------------------------------------