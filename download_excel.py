import streamlit as st
import pandas as pd
import requests

st.title("Excel Downloader (Streamlit + Flask)")

# Fetch Excel file list from Flask API
try:
    response = requests.get("http://127.0.0.1:5000/list_excels")
    if response.status_code == 200:
        files = response.json().get("files", [])
    else:
        st.error("Failed to fetch files")
        files = []
except Exception as e:
    st.error(f"Error: {e}")
    files = []

# Show files in a table with download links
if files:
    st.write("Available Excel Files:")

    # Create a DataFrame
    data = {
        "File Name": files,
        "Download": [f"[Download](http://127.0.0.1:5000/download_excel/{f})" for f in files]
    }
    df = pd.DataFrame(data)

    # Display the table
    st.markdown(df.to_html(escape=False, index=False), unsafe_allow_html=True)
else:
    st.info("No Excel files found.")
