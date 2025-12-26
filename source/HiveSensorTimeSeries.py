import pandas as pd
import pymongo

# ---- Config ----
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "BonusExercise"
COLLECTIONS = {
    "B": ("/Users/sameeksharao/bonus-exercise-apiary-data-SamRao01/data/rit_apiary_data/HiveBBroodSensor.csv", "BroodSensorB_TS"),
    "C": ("/Users/sameeksharao/bonus-exercise-apiary-data-SamRao01/data/rit_apiary_data/HiveCBroodSensor.csv", "BroodSensorC_TS"),
    "E": ("/Users/sameeksharao/bonus-exercise-apiary-data-SamRao01/data/rit_apiary_data/HiveEBroodSensor.csv", "BroodSensorE_TS")
}
TS_FIELD = "UTC_TimeStamp"  # Time series timestamp field

# ---- Connect to MongoDB ----
client = pymongo.MongoClient(MONGO_URI)
db = client[DB_NAME]

for hive, (csv_file, collection_name) in COLLECTIONS.items():
    print(f"Processing Hive {hive} ({csv_file}) ...")
    # 1. Read the CSV
    df = pd.read_csv(csv_file)
    df[TS_FIELD] = pd.to_datetime(df[TS_FIELD], errors='coerce')
    df = df.dropna(subset=[TS_FIELD])
    records = df.to_dict(orient="records")

    # 2. Create time series collection if it doesn't exist
    if collection_name not in db.list_collection_names():
        db.create_collection(
            collection_name,
            timeseries={
                'timeField': TS_FIELD,
                'metaField': None,  # You can add 'metaField' if you want meta info
                'granularity': 'minutes'
            }
        )
        print(f"Created time series collection: {collection_name}")

    # 3. Insert data
    col = db[collection_name]
    # Remove existing docs (optional)
    col.delete_many({})  # Comment out if you want to append
    if records:
        col.insert_many(records)
        print(f"Inserted {len(records)} records into {collection_name}")
    else:
        print("No valid records found.")

print("✅ All broodsensor CSVs ingested as time series.")