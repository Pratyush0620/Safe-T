import numpy as np
import pandas as pd
from sklearn.exceptions import NotFittedError
import joblib


import os

def predict_using_model(gender, age, diabetes, asthma, heart_disease):
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(base_dir, "ai_model.pkl")
        scaler_path = os.path.join(base_dir, "scaler.pkl")

        model = joblib.load(model_path)
        scaler = joblib.load(scaler_path)
        input_data = np.array([[gender, age, diabetes, asthma, heart_disease]])
        input_scaled = scaler.transform(input_data)

        prediction = model.predict(input_scaled)[0]

        return {
            "Body_Temp_Upper": prediction[0], "Body_Temp_lower": prediction[1],
            "Humidity_Upper": prediction[2], "Humidity_Lower": prediction[3],
            "AQI_Upper": prediction[4], "Heart_Rate_Upper": prediction[5],
            "Heart_Rate_Lower": prediction[6], "SpO2_Upper": prediction[7],
            "SpO2_Lower": prediction[8], "Surrounding_lower_temp": prediction[9],
            "Surrounding_upper_temp": prediction[10], "gender": gender
        }

    except NotFittedError:
        print("Scaler is not fitted. Train the model first.")
        return None
    except ValueError as e:
        print(f"ValueError: {e}. Ensure input values are numerical and in the correct format.")
        return None
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return None
