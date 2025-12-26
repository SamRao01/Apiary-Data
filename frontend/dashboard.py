import streamlit as st
import pymongo
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, date

# --------------------------------------- Streamlit setup ------------------------------------------------------------
st.set_page_config(page_title="Hive Sensor Dashboard", layout="wide")
st.title("🐝 Hive Sensor Data Dashboard")

# --------------------------------------- Sidebar main navigation ----------------------------------------------------
st.sidebar.markdown("## 📄 Select View")  
main_view = st.sidebar.radio(
    "",
    [
        "Sensor Data Visualisation",
        "BroodMinder Sensor vs DIY Sensor"
    ],
    key="mainview"
)

# ---------------------------------------- MongoDB Setup -------------------------------------------------------------
client = pymongo.MongoClient("mongodb://localhost:27017/")
db = client["BonusExercise"]

# ---------------------------------------- Collection Map ------------------------------------------------------------
collection_map = {
    "B": {
        "temp": "DIYSensorB_TS",
        "hum": "DIYSensorB_TS",
        "temp_rit": "BroodSensorB_TS",
        "hum_rit": "BroodSensorB_TS"
    },
    "C": {
        "temp": "DIYSensorC_TS",
        "hum": "DIYSensorC_TS",
        "temp_rit": "BroodSensorC_TS",
        "hum_rit": "BroodSensorC_TS"
    },
    "E": {
        "temp": "DIYSensorE_TS",
        "hum": "DIYSensorE_TS",
        "temp_rit": "BroodSensorE_TS",
        "hum_rit": "BroodSensorE_TS"
    }
}

# ------------------------------- Function to clean and load the data into data frames -------------------------------

def load_and_clean_sensor_data(db, collection_map, selected_hive):
    # Load data
    diy_temp = pd.DataFrame(list(db[collection_map[selected_hive]["temp"]].find()))
    rit_temp = pd.DataFrame(list(db[collection_map[selected_hive]["temp_rit"]].find()))
    diy_hum = pd.DataFrame(list(db[collection_map[selected_hive]["hum"]].find()))
    rit_hum = pd.DataFrame(list(db[collection_map[selected_hive]["hum_rit"]].find()))

    # Clean temperature data
    diy_temp['timestamp'] = pd.to_datetime(diy_temp['timestamp'], errors='coerce')
    diy_temp['timestamp'] = diy_temp['timestamp'].dt.tz_localize('UTC')
    diy_temp['hive temp'] = pd.to_numeric(diy_temp['hive temp'], errors='coerce')
    diy_temp = diy_temp.dropna(subset=['timestamp', 'hive temp']).sort_values('timestamp')

    rit_temp['UTC_TimeStamp'] = pd.to_datetime(rit_temp['UTC_TimeStamp'], errors='coerce')
    rit_temp['UTC_TimeStamp'] = rit_temp['UTC_TimeStamp'].dt.tz_localize('UTC')
    rit_temp['Temperature'] = pd.to_numeric(rit_temp['Temperature'], errors='coerce')
    # Convert from Fahrenheit to Celsius
    rit_temp['Temperature'] = (rit_temp['Temperature'] - 32) * 5.0 / 9.0

    rit_temp = rit_temp.dropna(subset=['UTC_TimeStamp', 'Temperature']).sort_values('UTC_TimeStamp')

    # Clean humidity data
    diy_hum['timestamp'] = pd.to_datetime(diy_hum['timestamp'], errors='coerce')
    diy_hum['timestamp'] = diy_hum['timestamp'].dt.tz_localize('UTC')
    diy_hum['hive humidity'] = pd.to_numeric(diy_hum['hive humidity'], errors='coerce')
    diy_hum = diy_hum.dropna(subset=['timestamp', 'hive humidity']).sort_values('timestamp')

    rit_hum['UTC_TimeStamp'] = pd.to_datetime(rit_hum['UTC_TimeStamp'], errors='coerce')
    rit_hum['UTC_TimeStamp'] = rit_hum['UTC_TimeStamp'].dt.tz_localize('UTC')
    rit_hum['Humidity'] = pd.to_numeric(rit_hum['Humidity'], errors='coerce')
    rit_hum = rit_hum.dropna(subset=['UTC_TimeStamp', 'Humidity']).sort_values('UTC_TimeStamp')

    # Resample both temperature datasets to 15-minute intervals
    diy_temp_resampled = diy_temp.set_index('timestamp')[['hive temp']].resample('15T').mean()
    rit_temp_resampled = rit_temp.set_index('UTC_TimeStamp')[['Temperature']].resample('15T').mean()

    # Join on timestamp index for matched temp
    matched_temp = diy_temp_resampled[['hive temp']].join(
        rit_temp_resampled[['Temperature']], how='inner'
    )
    matched_temp = matched_temp.reset_index().rename(columns={'index': 'timestamp'})
    matched_temp = matched_temp.dropna()
    matched_temp = matched_temp.reset_index()

    return diy_temp, rit_temp, diy_hum, rit_hum, matched_temp

# --------------------------------------------------------------------------------------------------------------------
# ------------------------------------ Sensor Data Visualisation Page ------------------------------------------------
# --------------------------------------------------------------------------------------------------------------------

if main_view == "Sensor Data Visualisation":


    tab1, tab2 = st.tabs(["Hive Environment Statistics", "Sensor Battery Statistics"])

    # --------------------------------- Hive Environment Statistics Tab ----------------------------------------------
    with tab1:
        st.markdown("Plots the change in hive temperature and humidity over time, and estimates the dates " \
        "of minimum temperature violations and brood rearing days based on the data obtained from " \
        "BroodMinder sensors.")
        selected_hive = st.selectbox("Select Hive", options=["B", "C", "E"])
        diy_temp, rit_temp, diy_hum, rit_hum, matched_temp = load_and_clean_sensor_data(db, collection_map, 
                                                                                        selected_hive)
        
        st.subheader(f"🌡 BroodMinder Sensor Temperature vs UTC Timestamp — Hive {selected_hive}")
        fig_rit_temp = go.Figure()
        fig_rit_temp.add_trace(go.Scatter(
            x=rit_temp['UTC_TimeStamp'],
            y=rit_temp['Temperature'],
            mode='lines+markers',
            name=f'BroodMinder Sensor {selected_hive}',
            line=dict(color='orange')
        ))
        fig_rit_temp.update_layout(
            xaxis_title="UTC Timestamp",
            yaxis_title="Temperature (°C)",
            hovermode="x unified",
            template="plotly_white"
        )
        st.plotly_chart(fig_rit_temp, use_container_width=True)

        st.subheader(f"💧 BroodMinder Sensor Humidity vs UTC Timestamp — Hive {selected_hive}")
        fig_rit_hum = go.Figure()
        fig_rit_hum.add_trace(go.Scatter(
            x=rit_hum['UTC_TimeStamp'],
            y=rit_hum['Humidity'],
            mode='lines+markers',
            name=f'BroodMinder Sensor {selected_hive} Humidity',
            line=dict(color='blue')
        ))
        fig_rit_hum.update_layout(
            xaxis_title="UTC Timestamp",
            yaxis_title="Humidity (%)",
            hovermode="x unified",
            template="plotly_white"
        )
        st.plotly_chart(fig_rit_hum, use_container_width=True)

        # Minimum temp violation
        low_temp_rit = rit_temp[rit_temp['Temperature'] < 32].copy()
        low_temp_rit['Date'] = low_temp_rit['UTC_TimeStamp'].dt.date
        low_temp_dates = sorted(low_temp_rit['Date'].unique())
        num_low_temp_dates = len(low_temp_dates)
        st.subheader(f"❄️ Minimum Temperature Violation — Hive {selected_hive}")
        if num_low_temp_dates > 0:
            with st.expander(f"❄️ {num_low_temp_dates} date(s) with hive temperature < 32°C — Click to view"):
                st.dataframe(pd.DataFrame({"Date": low_temp_dates}))
        else:
            st.success(f"✅ No BroodMinder temperature readings below 32°C for Hive {selected_hive}.")

        # Brood rearing days
        st.subheader(f"🍼 Brood Rearing Days — Hive {selected_hive}")
        df_merged = pd.merge_asof(
            rit_temp.sort_values('UTC_TimeStamp'),
            rit_hum.sort_values('UTC_TimeStamp'),
            on='UTC_TimeStamp',
            direction='nearest',
            tolerance=pd.Timedelta("5min"),
            suffixes=('_temp', '_hum')
        )
        df_brood = df_merged[
            df_merged['Temperature_temp'].between(34, 36) &
            df_merged['Humidity_hum'].between(45, 60)
        ].copy()
        df_brood['Date'] = df_brood['UTC_TimeStamp'].dt.date
        brood_dates = sorted(df_brood['Date'].unique())
        num_brood_days = len(brood_dates)
        if num_brood_days > 0:
            with st.expander(f"🍼 {num_brood_days} brood-rearing day(s) with hive temperature in 34°C -36°C range \
                             and humidity percentage in 45-60 range — Click to view"):
                st.dataframe(pd.DataFrame({"Date": brood_dates}))
        else:
            st.success(f"✅ No brood-rearing days detected for Hive {selected_hive} based on temp/humidity \
                       thresholds.")

    # ----------------------------- Sensor Battery Statistics Tab ---------------------------------------------------
    with tab2:
        st.subheader("🔋 Average Monthly Battery Life per Hive")
        st.markdown("Plots a bar graph showing the average monthly sensor battery life of the selected hive for " \
        "each month from Oct 20204 till Apr 2025 based on the data obtained from the BroodMinder sensors.")
        hives = ['B', 'C', 'E']
        battery_monthly = []

        for hive in hives:
            collection = f"BroodSensor{hive}_TS"
            df = pd.DataFrame(list(db[collection].find()))
            df['UTC_TimeStamp'] = pd.to_datetime(df['UTC_TimeStamp'], errors='coerce')
            df['Battery'] = pd.to_numeric(df['Battery'], errors='coerce')
            df = df.dropna(subset=['UTC_TimeStamp', 'Battery'])
            df['Month'] = df['UTC_TimeStamp'].dt.to_period('M').astype(str)
            grouped = df.groupby('Month')['Battery'].mean().reset_index()
            grouped['Hive'] = hive
            battery_monthly.append(grouped)

        battery_df = pd.concat(battery_monthly)
        fig_battery_bar = go.Figure()
        for hive in hives:
            hive_data = battery_df[battery_df['Hive'] == hive]
            fig_battery_bar.add_trace(go.Bar(
                x=hive_data['Month'],
                y=hive_data['Battery'],
                name=f'Hive {hive}'
            ))
        fig_battery_bar.update_layout(
            barmode='group',
            title="Average Monthly Battery Life",
            xaxis_title="Month",
            yaxis_title="Battery Life (%)",
            template="plotly_white"
        )
        st.plotly_chart(fig_battery_bar, use_container_width=True)

        st.subheader("📆 Battery Life Within a Given Time Period")
        st.markdown("Shows the battery life of each hive sensor over a selected time period based on the data " \
        "obtained from BroodMinder sensors.")
        start_date, end_date = st.date_input(
            "Select date range",
            value=(date(2024, 11, 24), date(2024, 11, 25)),  # default range
            min_value=date(2024, 1, 1),
            max_value=date.today()
        )
        if start_date > end_date:
            st.error("⚠️ Invalid range: start date must be before end date.")
        else:
            hives = ['B', 'C', 'E']
            battery_range_all = []
            battery_slope_report = []

            for hive in hives:
                df = pd.DataFrame(list(db[f"BroodSensor{hive}_TS"].find()))
                df['UTC_TimeStamp'] = pd.to_datetime(df['UTC_TimeStamp'], errors='coerce')
                df['Battery'] = pd.to_numeric(df['Battery'], errors='coerce')
                df = df.dropna(subset=['UTC_TimeStamp', 'Battery'])
                df = df[
                    (df['UTC_TimeStamp'].dt.date >= start_date) &
                    (df['UTC_TimeStamp'].dt.date <= end_date)
                ].sort_values('UTC_TimeStamp')
                if not df.empty:
                    df['Hive'] = hive
                    battery_range_all.append(df)
                    start_battery = df['Battery'].iloc[0]
                    end_battery = df['Battery'].iloc[-1]
                    start_time = df['UTC_TimeStamp'].iloc[0]
                    end_time = df['UTC_TimeStamp'].iloc[-1]
                    drop = start_battery - end_battery
                    hours = (end_time - start_time).total_seconds() / 3600
                    slope = drop / hours if hours > 0 else 0
                    battery_slope_report.append((hive, round(drop, 2), round(slope, 4)))
            if battery_range_all:
                battery_range_df = pd.concat(battery_range_all)
                fig_battery_range = go.Figure()
                for hive in hives:
                    hive_data = battery_range_df[battery_range_df['Hive'] == hive]
                    fig_battery_range.add_trace(go.Scatter(
                        x=hive_data['UTC_TimeStamp'],
                        y=hive_data['Battery'],
                        mode='lines+markers',
                        name=f'Hive {hive}'
                    ))
                fig_battery_range.update_layout(
                    title=f"Battery Life — {start_date} to {end_date}",
                    xaxis_title="Time (UTC)",
                    yaxis_title="Battery Life (%)",
                    hovermode="x unified",
                    template="plotly_white"
                )
                st.plotly_chart(fig_battery_range, use_container_width=True)
                st.markdown("### 🔻 Battery Drop Summary")
                for hive, drop, slope in battery_slope_report:
                    st.markdown(f"- **Hive {hive}** → Drop: `{drop}%`, Slope: `{slope} %/hr`")
            else:
                st.warning("No battery data available for the selected date range.")

# --------------------------------------------------------------------------------------------------------------------
# ------------------------------------ RIT Sensor vs DIY Sensor Page -------------------------------------------------
# --------------------------------------------------------------------------------------------------------------------
elif main_view == "BroodMinder Sensor vs DIY Sensor":
    st.header("🔬 BroodMinder Sensor vs DIY Sensor")
   
    st.markdown("Compares hive temperature and humidity readings over time of BroodMinder and DIY sensors.")
    selected_hive = st.selectbox("Select Hive", options=["B", "C", "E"])
    diy_temp, rit_temp, diy_hum, rit_hum, matched_temp = load_and_clean_sensor_data(db, collection_map, selected_hive)

    # Date range selector
    start_date, end_date = st.date_input(
        "Choose date range",
        value=(date(2024, 10, 17), date(2025, 3, 4)),  # default range
        min_value=date(2024, 10, 17),
        max_value=date(2025, 3, 4)
    )

    # Filter temperature data (matched)
    filtered_matched_temp = matched_temp[
        (matched_temp['timestamp'].dt.date >= start_date) &
        (matched_temp['timestamp'].dt.date <= end_date)
    ]

    # Filter humidity data
    filtered_diy_hum = diy_hum[
        (diy_hum['timestamp'].dt.date >= start_date) &
        (diy_hum['timestamp'].dt.date <= end_date)
    ]

    filtered_rit_hum = rit_hum[
        (rit_hum['UTC_TimeStamp'].dt.date >= start_date) &
        (rit_hum['UTC_TimeStamp'].dt.date <= end_date)
    ]

    # Filter temperature data (independent)
    filtered_diy_temp = diy_temp[
        (diy_temp['timestamp'].dt.date >= start_date) &
        (diy_temp['timestamp'].dt.date <= end_date)
    ]
    filtered_rit_temp = rit_temp[
        (rit_temp['UTC_TimeStamp'].dt.date >= start_date) &
        (rit_temp['UTC_TimeStamp'].dt.date <= end_date)
    ]

    filtered_diy_temp = filtered_diy_temp[
        (filtered_diy_temp['hive temp'] >= 0) & (filtered_diy_temp['hive temp'] <= 100)
    ]

    # Restrict humidity values to 0-100% range
    filtered_diy_hum = filtered_diy_hum[
        (filtered_diy_hum['hive humidity'] >= 0) & (filtered_diy_hum['hive humidity'] <= 100)
    ]
    filtered_rit_hum = filtered_rit_hum[
        (filtered_rit_hum['Humidity'] >= 0) & (filtered_rit_hum['Humidity'] <= 100)
    ]

    st.subheader(f"🌡 Hive {selected_hive} Temperature Comparison (Independent Timestamps)")

    fig_temp = go.Figure()
    fig_temp.add_trace(go.Scatter(
        x=filtered_diy_temp['timestamp'], y=filtered_diy_temp['hive temp'],
        mode='lines', name=f'DIY Sensor {selected_hive}'
    ))
    fig_temp.add_trace(go.Scatter(
        x=filtered_rit_temp['UTC_TimeStamp'], y=filtered_rit_temp['Temperature'],
        mode='lines', name=f'BroodMinder Sensor {selected_hive}'
    ))
    fig_temp.update_layout(
        xaxis_title="Date (UTC)",
        yaxis_title="Temperature (°C)",
        hovermode="x unified",
        template="plotly_white"
    )
    st.plotly_chart(fig_temp, use_container_width=True)

    # Calculate temperature error (only where both values exist)
    if not filtered_matched_temp.empty:
        temp_error = filtered_matched_temp['hive temp'] - filtered_matched_temp['Temperature']
        st.markdown("### 🧮 Temperature Error Statistics (DIY − BroodMinder)")
        st.markdown(f"- **Mean Error:** `{temp_error.mean():.2f} °C`")
        st.markdown(f"- **Max Absolute Error:** `{temp_error.abs().max():.2f} °C`")
        st.markdown(f"- **Standard Deviation:** `{temp_error.std():.2f} °C`")
    else:
        st.info("ℹ️ Not enough matched temperature data in selected range.")

    st.subheader(f"💧 Hive {selected_hive} Humidity Over Time (UTC)")
    fig_hum = go.Figure()
    fig_hum.add_trace(go.Scatter(
        x=filtered_diy_hum['timestamp'], y=filtered_diy_hum['hive humidity'],
        mode='lines', name=f'DIY Sensor {selected_hive}'
    ))
    fig_hum.add_trace(go.Scatter(
        x=filtered_rit_hum['UTC_TimeStamp'], y=filtered_rit_hum['Humidity'],
        mode='lines', name=f'BroodMinder Sensor {selected_hive}'
    ))
    fig_hum.update_layout(
        xaxis_title="Date (UTC)",
        yaxis_title="Humidity (%)",
        hovermode="x unified",
        template="plotly_white"
    )
    st.plotly_chart(fig_hum, use_container_width=True)

    # Merge humidity readings on rounded timestamps (nearest minute)
    df_hum_merged = pd.merge_asof(
        filtered_diy_hum.sort_values('timestamp'),
        filtered_rit_hum.sort_values('UTC_TimeStamp'),
        left_on='timestamp',
        right_on='UTC_TimeStamp',
        direction='nearest',
        tolerance=pd.Timedelta("5min")  # only match if within 5 minutes
    )

    # Calculate error
    if not df_hum_merged.empty:
        hum_error = df_hum_merged['hive humidity'] - df_hum_merged['Humidity']
        st.markdown("### 🧮 Humidity Error Statistics (DIY − BroodMinder)")
        st.markdown(f"- **Mean Error:** `{hum_error.mean():.2f} %`")
        st.markdown(f"- **Max Absolute Error:** `{hum_error.abs().max():.2f} %`")
        st.markdown(f"- **Standard Deviation:** `{hum_error.std():.2f} %`")
    else:
        st.info("ℹ️ Not enough comparable humidity readings in the selected range.")