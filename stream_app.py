import streamlit as st
import pandas as pd
import requests
import io

st.title("PDF Uploader & Excel Downloader")

# -------------------------
# PDF Upload Section
# -------------------------
uploaded_file = st.file_uploader("Upload PDF", type="pdf")
if uploaded_file:
    st.write("File selected:", uploaded_file.name)
    if st.button("Upload to Flask API"):
        files = {"file": (uploaded_file.name, uploaded_file, "application/pdf")}
        response = requests.post("http://127.0.0.1:5000/upload_pdf", files=files)
        if response.status_code == 200:
            st.success("PDF uploaded successfully!")
            st.json(response.json())
        else:
            st.error("Upload failed")
            st.json(response.json())


# -------------------------
# Excel Download Section
# -------------------------
st.header("Available Excel Files")

try:
    response = requests.get("http://127.0.0.1:5000/list_excels")
    if response.status_code == 200:
        files = response.json().get("files", [])
    else:
        st.error("Failed to fetch Excel files")
        files = []
except Exception as e:
    st.error(f"Error: {e}")
    files = []

if files:
    for f in files:
        st.write(f"**{f}**")
        # Fetch the file content from Flask
        file_response = requests.get(f"http://127.0.0.1:5000/download_excel/{f}")
        if file_response.status_code == 200:
            file_bytes = io.BytesIO(file_response.content)
            st.download_button(
                label="Download",
                data=file_bytes,
                file_name=f,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        else:
            st.error(f"Failed to fetch {f}")
else:
    st.info("No Excel files found.")

