import numpy as np
import pandas as pd
import joblib




from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.exceptions import NotFittedError


def train_ai_model():
    df = pd.read_csv("FinalSafeT_Server/data/train_data_updated.csv")

    X = df[["Gender", "Age", "Diabetes", "Asthma", "Heart_Disease"]]

    y = df[[
        "Body_Temp_Upper",
        "Body_Temp_lower",
        "Humidity_Upper",
        "Humidity_Lower",
        "AQI_Upper",
        "Heart_Rate_Upper",
        "Heart_Rate_Lower",
        "SpO2_Upper",
        "SpO2_Lower",
        "Surrounding_lower_temp",
        "Surrounding_upper_temp"
    ]]

    # Scale input features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Train model
    model = RandomForestRegressor(
        n_estimators=100,
        random_state=42
    )

    model.fit(X_scaled, y)

    # Save model and scaler as .pkl files
    joblib.dump(model, "FinalSafeT_Server/model/ai_model.pkl")
    joblib.dump(scaler, "FinalSafeT_Server/model/scaler.pkl")

    print("Model saved as FinalSafeT_Server/model/ai_model.pkl")
    print("Scaler saved as FinalSafeT_Server/model/scaler.pkl")

    model = joblib.load("FinalSafeT_Server/model/ai_model.pkl")
    scaler = joblib.load("FinalSafeT_Server/model/scaler.pkl")

    return model, scaler


# Run training
model, scaler = train_ai_model()