from flask import Flask, request, jsonify, send_from_directory, url_for
import os
import pdfplumber
import re
import pandas as pd
from pathlib import Path
from main import run_extractor


app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)


@app.route("/upload_pdf", methods=["POST"])
def upload_pdf():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    pdf_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(pdf_path)

    output_filename = file.filename.rsplit(".", 1)[0] + ".xlsx"
    output_path = os.path.join(OUTPUT_FOLDER, output_filename)

    try:
        run_extractor(pdf_path, output_path)

        # Build full download URL
        full_url = request.host_url.rstrip("/") + url_for("download_excel", filename=output_filename)

        # HTML button
        download_button = f"""
        <a href="{full_url}" download>
            <button style="padding:10px 20px; background:#28a745; color:white; border:none; border-radius:5px;">
                Download Excel File
            </button>
        </a>
        """

        return jsonify({
            "message": "PDF processed and Excel generated successfully",
            "download_url": full_url,
            "download_button": download_button
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/download_excel/<filename>")
def download_excel(filename):
    return send_from_directory(OUTPUT_FOLDER, filename, as_attachment=True)

@app.route("/list_excels")
def list_excels():
    try:
        files = os.listdir(OUTPUT_FOLDER)
        excel_files = [f for f in files if f.endswith(".xlsx") or f.endswith(".xls")]
        return jsonify({"files": excel_files})
    except Exception as e:
        return jsonify({"error": str(e)}), 500



if __name__ == "__main__":
    app.run(debug=True)