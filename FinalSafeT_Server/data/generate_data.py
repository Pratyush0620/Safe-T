import csv
import random

def generate_data(num_rows=2000):
    header = [
        "Gender", "Age", "Diabetes", "Asthma", "Heart_Disease",
        "Body_Temp_Upper", "Body_Temp_lower", "Humidity_Upper", "Humidity_Lower",
        "AQI_Upper", "Heart_Rate_Upper", "Heart_Rate_Lower",
        "SpO2_Upper", "SpO2_Lower", "Surrounding_lower_temp", "Surrounding_upper_temp"
    ]
    
    data = []
    
    # 2 (Gender) * 3 (Age) * 2 (Diabetes) * 2 (Asthma) * 2 (Heart_Disease) = 48 combinations
    combinations = []
    for g in [0, 1]:
        for a in [0, 1, 2]:
            for d in [0, 1]:
                for ast in [0, 1]:
                    for hd in [0, 1]:
                        combinations.append((g, a, d, ast, hd))
    
    rows_per_combination = num_rows // len(combinations)
    extra_rows = num_rows % len(combinations)
    
    for i, combo in enumerate(combinations):
        g, a, d, ast, hd = combo
        
        current_rows = rows_per_combination + (1 if i < extra_rows else 0)
        
        for _ in range(current_rows):
            # Base ranges (Healthy Young)
            bt_u, bt_l = 37.0, 36.0
            h_u, h_l = 55.0, 35.0
            aqi_u = 100.0
            hr_u, hr_l = 100.0, 60.0
            spo2_u, spo2_l = 100.0, 95.0
            sur_l, sur_u = 10.0, 30.0
            
            # Apply modifiers
            # Age: 0(18-35), 1(36-50), 2(51-70)
            if a == 1:
                aqi_u -= 5
                hr_u -= 5
                spo2_l -= 0.5
            elif a == 2:
                aqi_u -= 15
                hr_u -= 10
                hr_l -= 5
                spo2_l -= 2.0
                bt_u += 0.5
            
            # Diabetes
            if d == 1:
                bt_u += 0.5
                hr_u -= 5
                h_u -= 5 # Sensitivity to extreme humidity
                h_l += 5
            
            # Asthma
            if ast == 1:
                aqi_u -= 20
                spo2_l -= 2.0
                h_u -= 10 # More sensitive to humidity
                h_l += 10
            
            # Heart Disease
            if hd == 1:
                hr_u -= 15
                hr_l -= 5
                spo2_l -= 1.0
                bt_u += 0.5
                aqi_u -= 10
            
            # Add some controlled randomness (Strictness)
            bt_u += random.uniform(-0.2, 0.2)
            bt_l += random.uniform(-0.2, 0.2)
            h_u += random.uniform(-2, 2)
            h_l += random.uniform(-2, 2)
            aqi_u += random.uniform(-5, 5)
            hr_u += random.uniform(-3, 3)
            hr_l += random.uniform(-3, 3)
            spo2_l += random.uniform(-0.5, 0.5)
            sur_l += random.uniform(-2, 2)
            sur_u += random.uniform(-2, 2)
            
            # Rounding for cleanliness
            row = [
                g, a, d, ast, hd,
                round(bt_u, 2), round(bt_l, 2),
                round(h_u, 1), round(h_l, 1),
                round(aqi_u, 0),
                round(hr_u, 0), round(hr_l, 0),
                round(spo2_u, 0), round(spo2_l, 0),
                round(sur_l, 0), round(sur_u, 0)
            ]
            data.append(row)
            
    # Shuffle data to avoid ordering bias
    random.shuffle(data)
    
    return header, data

def save_csv(filename, header, data):
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(data)

if __name__ == "__main__":
    header, data = generate_data(2000)
    save_csv("c:/Users/ASHISH/Desktop/SAFE-T/Safe-T/FinalSafeT_Server/data/train_data_updated.csv", header, data)
    print(f"Generated {len(data)} rows in train_data_updated.csv")
