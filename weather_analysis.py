import streamlit as st
import pandas as pd

st.title("Weather Data Analysis Dashboard")

# Read the weather data file directly
file_path = '/Users/mac/Downloads/weatherHistory.csv'
df = pd.read_csv(file_path)

# Ensure 'Formatted Date' is parsed as datetime with utc=True
if 'Formatted Date' in df.columns:
    df['Formatted Date'] = pd.to_datetime(df['Formatted Date'], errors='coerce', utc=True)
    if pd.api.types.is_datetime64_any_dtype(df['Formatted Date']):
        df['Month'] = df['Formatted Date'].dt.month
        df['Year'] = df['Formatted Date'].dt.year

        # Sidebar filters
        st.sidebar.header("Filters")
        years = df['Year'].dropna().unique()
        years.sort()
        selected_years = st.sidebar.multiselect("Select Year(s)", years, default=years)
        months = list(range(1, 13))
        selected_months = st.sidebar.multiselect("Select Month(s)", months, default=months)

        filtered_df = df[df['Year'].isin(selected_years) & df['Month'].isin(selected_months)]

        st.subheader("Data Preview")
        st.dataframe(filtered_df.head())

        # Extreme Events: Identify and visualize days with extreme temperatures, high winds, or low visibility
        st.subheader("Extreme Weather Events")
        extreme_temp = filtered_df['Temperature (C)'].quantile(0.99)
        extreme_wind = filtered_df['Wind Speed (km/h)'].quantile(0.99)
        low_visibility = filtered_df['Visibility (km)'].quantile(0.01)

        extreme_days = filtered_df[(filtered_df['Temperature (C)'] >= extreme_temp) |
                                   (filtered_df['Wind Speed (km/h)'] >= extreme_wind) |
                                   (filtered_df['Visibility (km)'] <= low_visibility)]

        st.write(f"Number of extreme temperature days (>{extreme_temp:.2f}°C):", (filtered_df['Temperature (C)'] >= extreme_temp).sum())
        st.write(f"Number of extreme wind speed days (>{extreme_wind:.2f} km/h):", (filtered_df['Wind Speed (km/h)'] >= extreme_wind).sum())
        st.write(f"Number of low visibility days (<{low_visibility:.2f} km):", (filtered_df['Visibility (km)'] <= low_visibility).sum())

        st.dataframe(extreme_days[['Formatted Date', 'Temperature (C)', 'Wind Speed (km/h)', 'Visibility (km)']])

        # Plot extreme temperature events using Streamlit's built-in chart
        st.subheader("Extreme Temperature Events (Scatter)")
        temp_data = filtered_df[['Formatted Date', 'Temperature (C)']].copy()
        temp_data['Extreme'] = temp_data['Temperature (C)'] >= extreme_temp
        st.vega_lite_chart(temp_data, {
            'mark': {'type': 'point', 'tooltip': True},
            'encoding': {
                'x': {'field': 'Formatted Date', 'type': 'temporal'},
                'y': {'field': 'Temperature (C)', 'type': 'quantitative'},
                'color': {'field': 'Extreme', 'type': 'nominal', 'scale': {'range': ['#1f77b4', '#d62728']}}
            }
        })

        # Custom Visualizations: Boxplot and Scatter Plot using Streamlit
        st.subheader("Custom Visualizations")
        # Boxplot: Temperature by Month (using altair)
        import altair as alt
        box_data = filtered_df[['Month', 'Temperature (C)']].dropna()
        box_chart = alt.Chart(box_data).mark_boxplot(extent='min-max').encode(
            x=alt.X('Month:O', title='Month'),
            y=alt.Y('Temperature (C):Q', title='Temperature (C)')
        ).properties(title='Temperature Distribution by Month', width=600)
        st.altair_chart(box_chart)

        # Scatter Plot: Temperature vs. Humidity (using altair)
        scatter_data = filtered_df[['Temperature (C)', 'Humidity']].dropna()
        scatter_chart = alt.Chart(scatter_data).mark_circle(size=30, opacity=0.3).encode(
            x='Temperature (C):Q',
            y='Humidity:Q',
            tooltip=['Temperature (C)', 'Humidity']
        ).properties(title='Temperature vs. Humidity', width=600)
        st.altair_chart(scatter_chart)

        # Weather Condition Analysis: Frequency and impact of weather summaries and precipitation types
        st.subheader("Weather Condition Analysis")
        if 'Summary' in filtered_df.columns:
            summary_counts = filtered_df['Summary'].value_counts().reset_index()
            summary_counts.columns = ['Summary', 'Count']
            st.write("Frequency of Weather Summaries:")
            st.dataframe(summary_counts)
            # Bar chart for summary frequency
            st.bar_chart(summary_counts.set_index('Summary'))
        if 'Precip Type' in filtered_df.columns:
            precip_counts = filtered_df['Precip Type'].value_counts().reset_index()
            precip_counts.columns = ['Precip Type', 'Count']
            st.write("Frequency of Precipitation Types:")
            st.dataframe(precip_counts)
            st.bar_chart(precip_counts.set_index('Precip Type'))
        # Impact: Average temperature and humidity by summary
        if 'Summary' in filtered_df.columns:
            impact_summary = filtered_df.groupby('Summary')[['Temperature (C)', 'Humidity']].mean().reset_index()
            st.write("Average Temperature and Humidity by Weather Summary:")
            st.dataframe(impact_summary)
            import altair as alt
            impact_chart = alt.Chart(impact_summary).mark_bar().encode(
                x=alt.X('Summary:N', sort='-y'),
                y=alt.Y('Temperature (C):Q'),
                color=alt.Color('Humidity:Q', scale=alt.Scale(scheme='blues')),
                tooltip=['Summary', 'Temperature (C)', 'Humidity']
            ).properties(width=600, title='Avg Temperature by Weather Summary (Color: Humidity)')
            st.altair_chart(impact_chart)
        # Impact: Average temperature and humidity by precipitation type
        if 'Precip Type' in filtered_df.columns:
            impact_precip = filtered_df.groupby('Precip Type')[['Temperature (C)', 'Humidity']].mean().reset_index()
            st.write("Average Temperature and Humidity by Precipitation Type:")
            st.dataframe(impact_precip)
            impact_precip_chart = alt.Chart(impact_precip).mark_bar().encode(
                x=alt.X('Precip Type:N'),
                y=alt.Y('Temperature (C):Q'),
                color=alt.Color('Humidity:Q', scale=alt.Scale(scheme='greens')),
                tooltip=['Precip Type', 'Temperature (C)', 'Humidity']
            ).properties(width=400, title='Avg Temperature by Precip Type (Color: Humidity)')
            st.altair_chart(impact_precip_chart)

        # 1. Download Filtered Data
        st.sidebar.markdown("---")
        st.sidebar.subheader("Download Data")
        csv = filtered_df.to_csv(index=False).encode('utf-8')
        st.sidebar.download_button(
            label="Download filtered data as CSV",
            data=csv,
            file_name='filtered_weather_data.csv',
            mime='text/csv',
        )

        # 2. Summary Cards / KPIs
        st.markdown("---")
        st.subheader("Key Weather Statistics")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Max Temp (°C)", f"{filtered_df['Temperature (C)'].max():.2f}")
        with col2:
            st.metric("Min Temp (°C)", f"{filtered_df['Temperature (C)'].min():.2f}")
        with col3:
            st.metric("Max Wind (km/h)", f"{filtered_df['Wind Speed (km/h)'].max():.2f}")
        with col4:
            st.metric("Avg Humidity", f"{filtered_df['Humidity'].mean():.2f}")

        # 3. Interactive Date Range Selector (with timezone fix)
        st.sidebar.markdown("---")
        st.sidebar.subheader("Date Range Selector")
        min_date = filtered_df['Formatted Date'].min()
        max_date = filtered_df['Formatted Date'].max()
        date_range = st.sidebar.date_input(
            "Select date range",
            [min_date, max_date],
            min_value=min_date,
            max_value=max_date
        )
        if len(date_range) == 2:
            start_date = pd.to_datetime(date_range[0])
            end_date = pd.to_datetime(date_range[1])
            if start_date.tzinfo is None:
                start_date = start_date.tz_localize('UTC')
            if end_date.tzinfo is None:
                end_date = end_date.tz_localize('UTC')
            filtered_df = filtered_df[(filtered_df['Formatted Date'] >= start_date) &
                                      (filtered_df['Formatted Date'] <= end_date)]

        # 4. Trend Detection (Rapid Temp Change)
        st.markdown("---")
        st.subheader("Trend Detection: Rapid Temperature Change")
        filtered_df = filtered_df.sort_values('Formatted Date')
        filtered_df['Temp Change'] = filtered_df['Temperature (C)'].diff().abs()
        rapid_change = filtered_df[filtered_df['Temp Change'] > filtered_df['Temp Change'].quantile(0.99)]
        st.write(f"Number of rapid temperature change events: {len(rapid_change)}")
        st.dataframe(rapid_change[['Formatted Date', 'Temperature (C)', 'Temp Change']])

        # 5. User-Defined Thresholds for Extreme Events
        st.sidebar.markdown("---")
        st.sidebar.subheader("Custom Extreme Event Thresholds")
        user_temp = st.sidebar.slider("Extreme Temp (°C)", float(filtered_df['Temperature (C)'].min()), float(filtered_df['Temperature (C)'].max()), float(filtered_df['Temperature (C)'].quantile(0.99)))
        user_wind = st.sidebar.slider("Extreme Wind (km/h)", float(filtered_df['Wind Speed (km/h)'].min()), float(filtered_df['Wind Speed (km/h)'].max()), float(filtered_df['Wind Speed (km/h)'].quantile(0.99)))
        user_vis = st.sidebar.slider("Low Visibility (km)", float(filtered_df['Visibility (km)'].min()), float(filtered_df['Visibility (km)'].max()), float(filtered_df['Visibility (km)'].quantile(0.01)))
        user_extreme = filtered_df[(filtered_df['Temperature (C)'] >= user_temp) |
                                   (filtered_df['Wind Speed (km/h)'] >= user_wind) |
                                   (filtered_df['Visibility (km)'] <= user_vis)]
        st.write(f"Custom extreme events found: {len(user_extreme)}")
        st.dataframe(user_extreme[['Formatted Date', 'Temperature (C)', 'Wind Speed (km/h)', 'Visibility (km)']])

        # 6. Correlation Matrix (Interactive)
        st.markdown("---")
        st.subheader("Correlation Matrix")
        import altair as alt
        numeric_cols = ['Temperature (C)', 'Apparent Temperature (C)', 'Humidity', 'Wind Speed (km/h)', 'Visibility (km)', 'Pressure (millibars)']
        corr = filtered_df[numeric_cols].corr().reset_index().melt('index')
        corr_chart = alt.Chart(corr).mark_rect().encode(
            x=alt.X('index:N', title=''),
            y=alt.Y('variable:N', title=''),
            color=alt.Color('value:Q', scale=alt.Scale(scheme='redblue', domain=[-1,1])),
            tooltip=['index', 'variable', 'value']
        ).properties(width=400, height=400, title='Correlation Matrix')
        st.altair_chart(corr_chart)

        # 7. Simple Forecasting (Linear Regression)
        st.markdown("---")
        st.subheader("Simple Temperature Forecast (Linear Regression)")
        from sklearn.linear_model import LinearRegression
        import numpy as np
        # Use only numeric dates for regression
        filtered_df = filtered_df.dropna(subset=['Formatted Date', 'Temperature (C)'])
        filtered_df['DateOrdinal'] = filtered_df['Formatted Date'].map(pd.Timestamp.toordinal)
        X = filtered_df[['DateOrdinal']]
        y = filtered_df['Temperature (C)']
        if len(filtered_df) > 10:
            model = LinearRegression().fit(X, y)
            future_days = 30
            last_date = filtered_df['Formatted Date'].max()
            future_dates = pd.date_range(last_date, periods=future_days+1, freq='D')[1:]
            future_ordinals = future_dates.map(pd.Timestamp.toordinal).values.reshape(-1,1)
            preds = model.predict(future_ordinals)
            forecast_df = pd.DataFrame({'Date': future_dates, 'Forecast Temp (C)': preds})
            st.write("Next 30 Days Temperature Forecast:")
            st.dataframe(forecast_df)
            forecast_chart = alt.Chart(forecast_df).mark_line().encode(
                x='Date:T',
                y='Forecast Temp (C):Q'
            ).properties(width=600, title='Temperature Forecast (Next 30 Days)')
            st.altair_chart(forecast_chart)
        else:
            st.info("Not enough data for forecasting.")

        # 8. Custom Alerts
        st.markdown("---")
        st.subheader("Custom Alerts")
        alert_msgs = []
        if (filtered_df['Temperature (C)'] > 40).any():
            alert_msgs.append("⚠️ Very hot day detected!")
        if (filtered_df['Wind Speed (km/h)'] > 50).any():
            alert_msgs.append("💨 Stormy wind detected!")
        if (filtered_df['Visibility (km)'] < 1).any():
            alert_msgs.append("🌫️ Very low visibility detected!")
        if alert_msgs:
            for msg in alert_msgs:
                st.warning(msg)
        else:
            st.success("No extreme alerts for the selected data.")

        # 9. Documentation/Help Section
        st.markdown("---")
        with st.expander("ℹ️ About this Dashboard / Help"):
            st.write("""
            **Weather Data Analysis Dashboard**
            
            - Use the sidebar to filter by year, month, and date range.
            - Download filtered data for your own analysis.
            - View key statistics and trends.
            - Detect extreme events and rapid changes.
            - Set your own thresholds for what you consider 'extreme.'
            - See a simple temperature forecast for the next 30 days.
            - Custom alerts notify you of unusual weather conditions.
            - All visualizations are interactive and update with your filters.
            """)
        # 10. Findings/Insights Section
        st.markdown("---")
        with st.expander("📊 Key Findings & Insights from the Data"):
            st.write("""
            ### Weather Data Insights
            - **Temperature:** The dataset shows a wide range of temperatures, with extreme values and rapid changes detected. Monthly and yearly trends reveal clear seasonal patterns.
            - **Humidity & Wind:** Humidity and wind speed also vary seasonally, with some days experiencing very high winds or low visibility (potentially foggy or stormy conditions).
            - **Weather Conditions:** The most frequent weather summaries and precipitation types are displayed, with their impact on temperature and humidity. Certain weather types (e.g., rain, snow) are associated with lower temperatures and higher humidity.
            - **Extreme Events:** The dashboard highlights days with extreme temperatures, high winds, and low visibility, as well as user-defined thresholds for custom analysis.
            - **Trends & Anomalies:** Rapid temperature changes and other anomalies are detected and shown, helping to identify unusual weather events.
            - **Forecasting:** A simple linear regression model provides a 30-day temperature forecast, giving a sense of expected future trends.
            - **Custom Alerts:** The dashboard notifies you of any detected extreme weather conditions for the selected data.
            - **Interactivity:** All analyses and visualizations update instantly with your filters, allowing for deep exploration of the data.
            
            _Use the filters and visualizations above to explore these findings in detail for any time period or weather condition of interest!_
            """)
    else:
        st.error("'Formatted Date' column is not in datetime format after conversion. Please check your data.")
else:
    st.error("'Formatted Date' column not found in the dataset.")
