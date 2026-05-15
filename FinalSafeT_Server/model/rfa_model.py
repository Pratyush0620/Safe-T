import numpy as np
import pandas as pd
import joblib
import os
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.exceptions import NotFittedError

def train_ai_model():
    # Define paths relative to the script location
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "..", "data", "train_data_updated.csv")
    model_path = os.path.join(base_dir, "ai_model.pkl")
    scaler_path = os.path.join(base_dir, "scaler.pkl")

    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Training data not found at {data_path}")

    print(f"Loading data from {data_path}...")
    df = pd.read_csv(data_path)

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
    print("Fitting model...")
    model = RandomForestRegressor(
        n_estimators=100,
        random_state=42
    )
    model.fit(X_scaled, y)

    # Save model and scaler as .pkl files in FinalSafeT_Server/model
    print(f"Saving model to {model_path}...")
    joblib.dump(model, model_path)
    print(f"Saving scaler to {scaler_path}...")
    joblib.dump(scaler, scaler_path)

    # Load back for verification/return
    model = joblib.load(model_path)
    scaler = joblib.load(scaler_path)

    return model, scaler

if __name__ == "__main__":
    # Run training
    model, scaler = train_ai_model()
    print("Training and saving complete.")
