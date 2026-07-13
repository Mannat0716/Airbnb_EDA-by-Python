import streamlit as st
import pandas as pd

# Page title
st.title("Airbnb EDA Dashboard")

# Load the dataset
df = pd.read_csv("data/airbnb_data.csv")

# Show basic information
st.header("Dataset Preview")
st.dataframe(df.head())

st.write(f"Total Rows: {df.shape[0]}")
st.write(f"Total Columns: {df.shape[1]}")

st.header("Column Names")
st.write(df.columns)