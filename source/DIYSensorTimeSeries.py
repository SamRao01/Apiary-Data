import pandas as pd
import pymongo

# --- Config ---
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "BonusExercise"

DIY_COLLECTIONS = {
    "B": ("/Users/sameeksharao/bonus-exercise-apiary-data-SamRao01/data/DIY/DIY_Sensor_B.csv", "DIYSensorB_TS"),
    "C": ("/Users/sameeksharao/bonus-exercise-apiary-data-SamRao01/data/DIY/DIY_Sensor_C.csv", "DIYSensorC_TS"),
    "E": ("/Users/sameeksharao/bonus-exercise-apiary-data-SamRao01/data/DIY/DIY_Sensor_E.csv", "DIYSensorE_TS")
}
TS_FIELD = "timestamp"  # or your actual column name

# --- Connect to MongoDB ---
client = pymongo.MongoClient(MONGO_URI)
db = client[DB_NAME]

for hive, (csv_file, coll_name) in DIY_COLLECTIONS.items():

    # --- Read and clean data ---
    df = pd.read_csv(csv_file)
    df[TS_FIELD] = pd.to_datetime(df[TS_FIELD], errors='coerce')
    df = df.dropna(subset=[TS_FIELD])
    records = df.to_dict(orient="records")

    # --- Create time series collection if it doesn't exist ---
    if coll_name not in db.list_collection_names():
        db.create_collection(
            coll_name,
            timeseries={
                'timeField': TS_FIELD,
                'granularity': 'minutes'
            }
        )
        print(f"Created time series collection: {coll_name}")

    # --- Insert data ---
    col = db[coll_name]
    col.delete_many({})  # Optional: Clear before insert
    if records:
        col.insert_many(records)
        print(f"Inserted {len(records)} records into {coll_name}")
    else:
        print("No valid records found.")

    print("✅ Done ingesting DIY sensor data as time series.")
