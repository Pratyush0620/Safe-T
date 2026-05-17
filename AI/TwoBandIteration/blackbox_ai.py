"""Worker Safety Status Classification Engine.

This module provides the core classification function (get_status) that compares 
real-time physiological and environmental parameters against demographic safety 
ranges, outputting a combined risk state.
"""

from menstru import get_period_status


def get_status(temp, humid, hrtbt, spo2, body_temp,
               tempuplim, templowlim, humidup, humidlow,
               heartrateup, heartratedown, spo2up, spo2down,
               body_temp_upper, body_temp_lower, gender):
    """Evaluates multiple worker and environmental parameters to classify safety risk levels.

    Compares current readings against model-predicted upper and lower boundaries.
    Applies custom logic thresholds for ambient parameters and biological signals.
    Also incorporates menstrual cycles when evaluating female workers.

    Args:
        temp (float): Ambient surrounding temperature in Celsius.
        humid (float): Ambient relative humidity percentage.
        hrtbt (int): Worker heart rate in beats per minute (BPM).
        spo2 (int): Worker blood oxygen level percentage (%).
        body_temp (float): Worker core body temperature in Celsius.
        tempuplim (float): Personal ambient upper temperature boundary limit.
        templowlim (float): Personal ambient lower temperature boundary limit.
        humidup (float): Personal ambient upper humidity boundary limit.
        humidlow (float): Personal ambient lower humidity boundary limit.
        heartrateup (float): Personal heart rate upper safe boundary.
        heartratedown (float): Personal heart rate lower safe boundary.
        spo2up (float): Personal SpO2 upper safe boundary.
        spo2down (float): Personal SpO2 lower safe boundary.
        body_temp_upper (float): Personal core body temperature upper safe limit.
        body_temp_lower (float): Personal core body temperature lower safe limit.
        gender (int): Worker gender (0 = Male, 1 = Female).

    Returns:
        int: Risk code representing safety assessment:
             - 0: Safe (Normal baseline vitals and environment)
             - 1: Warning (Borderline anomaly or ambient exposure detected)
             - 2: Critical (Severe anomaly; immediate response required)
    """
    status = 0  # Initialize to normal status (Safe)

    # 1. Gender-specific menstrual cycle evaluation (Female profiles only)
    if gender == 1:
        # Mock last period date to calculate standard cycle risk
        lpd = "2025-01-10"
        print(get_period_status(lpd), end=" ")
        status = max(status, get_period_status(lpd))

    # 2. Define dynamic range thresholds for each measured factor
    # Ambient Temperature thresholds
    temp_thresholds = [(tempuplim, tempuplim + 2, 1),
                       (templowlim - 2, templowlim, 1),
                       (tempuplim + 2, float('inf'), 2),
                       (float('-inf'), templowlim - 2, 2)]

    # Worker Core Body Temperature thresholds
    body_temp_thresholds = [(body_temp_upper, body_temp_upper + 2, 1),
                             (body_temp_lower - 2, body_temp_lower, 1),
                             (body_temp_upper + 2, float('inf'), 2),
                             (float('-inf'), body_temp_lower - 2, 2)]

    # Ambient Relative Humidity thresholds
    humid_thresholds = [(humidup, humidup + 8, 1),
                         (humidlow - 8, humidlow, 1),
                         (humidup + 8, float('inf'), 2),
                         (float('-inf'), humidlow - 8, 2)]

    # Physiological Heart Rate thresholds
    hrtbt_thresholds = [(heartrateup, heartrateup + 10, 1),
                         (heartratedown - 10, heartratedown, 1),
                         (heartrateup + 10, float('inf'), 2),
                         (float('-inf'), heartratedown - 10, 2)]

    # Physiological Blood Oxygen (SpO2) thresholds
    spo2_thresholds = [(spo2up, spo2up + 2, 1),
                       (spo2down - 2, spo2down, 1),
                       (spo2up + 2, float('inf'), 2),
                       (float('-inf'), spo2down - 2, 2)]

    # 3. Classify risks based on active parameter boundaries
    for lower, upper, level in temp_thresholds:
        if lower < temp < upper:
            status = max(status, level)

    for lower, upper, level in body_temp_thresholds:
        if lower < body_temp < upper:
            status = max(status, level)

    for lower, upper, level in humid_thresholds:
        if lower < humid < upper:
            status = max(status, level)

    for lower, upper, level in hrtbt_thresholds:
        if lower < hrtbt < upper:
            status = max(status, level)

    for lower, upper, level in spo2_thresholds:
        if lower < spo2 < upper:
            status = max(status, level)

    return status
