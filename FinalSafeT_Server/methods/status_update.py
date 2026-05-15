def get_status(
    surtemp, surhumid,
    heart_rate, spo2, body_temp,
    surtemp_upper, surtemp_lower,
    humid_upper, humid_lower,
    heart_upper, heart_lower,
    spo2_upper, spo2_lower,
    body_upper, body_lower,
    gender
):
    """
    Determines the health status of a worker based on sensor readings and AI-predicted thresholds.
    0: Normal (Green)
    1: Warning (Yellow)
    2: Critical (Red)
    """
    
    # Check for Critical Conditions (Beyond normal bounds)
    if (heart_rate > heart_upper + 5 or heart_rate < heart_lower - 5 or
        spo2 < spo2_lower - 2 or
        body_temp > body_upper + 0.3 or body_temp < body_lower - 0.3):
        return 2  # Red
    
    # Check for Warning Conditions (At the bounds)
    if (heart_rate > heart_upper or heart_rate < heart_lower or
        spo2 < spo2_lower or
        body_temp > body_upper or body_temp < body_lower or
        surtemp > surtemp_upper or surtemp < surtemp_lower or
        surhumid > humid_upper or surhumid < humid_lower):
        return 1  # Yellow
    
    return 0  # Green
