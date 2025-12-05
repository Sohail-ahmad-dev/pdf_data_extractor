"""
Final extractor for Name, Designation, Grade and Basic Pay
with clean Name values (ID removed completely).
"""

import pdfplumber
import re
import pandas as pd
from pathlib import Path


def run_extractor(pdf_path, output_file):

    pdf_path = Path(pdf_path)
    output_file = Path(output_file)


    def read_full_text(pdf_path):
        pages = []
        with pdfplumber.open(pdf_path) as pdf:
            for p in pdf.pages:
                text = p.extract_text() or ""
                text = text.replace("\r", "\n")
                pages.append(text)
        return "\n<PG>\n".join(pages)

    full_text = read_full_text(pdf_path)
    normalized = re.sub(r"[ \t]+", " ", full_text)

    # Updated header pattern - will capture ID and name separately
    header_re = re.compile(
        r"(?m)(\d{5,})\s+([A-Z0-9 .'&/-]+?)\s+Prev\b",
        re.UNICODE
    )

    headers = list(header_re.finditer(normalized))
    records = []

    def find_designation(block):
        m = re.search(r"Desig:\s*([A-Za-z0-9\s\.\-\/&()]+?)(?:\(|Prev|Grade:|\n)", block, re.IGNORECASE)
        if m:
            return m.group(1).strip()
        return ""

    def find_grade(block):
        m = re.search(r"Grade:\s*([A-Za-z0-9-]+)", block, re.IGNORECASE)
        if m:
            return m.group(1).strip()
        return ""

    def find_basic_pay(block):
        amount_re = r"([0-9]{1,3}(?:,[0-9]{3})*(?:\.\d{1,2})?)"

        m = re.search(r"0001.{0,80}?Basic\s*Pay.{0,20}?"+amount_re, block, re.IGNORECASE)
        if m:
            return m.group(1).replace(",", "")

        m = re.search(r"0001.{0,80}?Basic\s*Pay\s*\n.{0,60}?"+amount_re, block, re.IGNORECASE)
        if m:
            return m.group(1).replace(",", "")

        m = re.search(r"Basic\s*Pay(?:.{0,200}?)(?P<amt>"+amount_re+")", block, re.IGNORECASE | re.DOTALL)
        if m:
            return m.group("amt").replace(",", "")

        m = re.search(r"0001(?:.{0,200}?)(?P<amt>"+amount_re+")", block, re.IGNORECASE | re.DOTALL)
        if m:
            return m.group("amt").replace(",", "")

        return ""

    def extract_allowances_correct(block):
        # List of allowance keywords to look for
        allowances_keywords = [
            # "Basic Pay",
            "House Rent Allowance",
            "Convey Allowance",
            "Medical Allowance",
            "Special Allow 2021",
            "Adhoc Rel Al 15% 22",
            "Special All 15% 22",
            "Adhoc Relief All 202",
            "Adhoc Relief 2025",
            "Integrated Allwnce",
        ]
        
        results = {key: "" for key in allowances_keywords}
        
        # Process line by line
        for line in block.splitlines():
            for keyword in allowances_keywords:
                if keyword.lower() in line.lower():
                    # Grab the last number in the line (the allowance amount)
                    nums = re.findall(r"([0-9]{1,3}(?:,[0-9]{3})*(?:\.\d{1,2})?)", line)
                    if nums:
                        results[keyword] = nums[-1].replace(",", "")
        
        return results


    def extract_payments(block):
        """
        Extracts all payment items including complex names:
        e.g. '2347 Adhoc Rel Al 15% 22(' : '1,885.00'
        """
        payments = {}

        # Updated regex to catch EVERYTHING before the amount
        pattern = r"(\d{4})\s+([A-Za-z0-9\s\.\-\(\)/%]+?)\s+([0-9,]+\.\d{2})"

        for code, label, amount in re.findall(pattern, block):
            key = f"{code} {label.strip()}"
            payments[key] = amount.strip()

        return payments


    # Process each block
    for i, h in enumerate(headers):

        start = h.start()
        end = headers[i+1].start() if i+1 < len(headers) else len(normalized)
        block = normalized[start:end]


        emp_id = h.group(1)
        name_raw = h.group(2).strip()
        
        contact_arr = name_raw.split()
        
        
        match33 = re.search(r"^(\d{8})\s+([A-Z ]+)", block)
        if match33:
            emp_id2 = match33.group(1)
        else:
            emp_id2 = ""
        
        # print(">>>>>>>>>>>>>>>>>>")
        # print(emp_id2)
        # print(">>>>>>>>>>>>>>>>>>")

        # Clean name: remove any accidental numbers leaking into the name
        name = re.sub(r"\b\d+\b", "", name_raw).strip()
        name = re.sub(r"\s{2,}", " ", name)

        desig = find_designation(block)
        grade = find_grade(block)
        basic = find_basic_pay(block)
        
        payments = extract_payments(block)

        
        # print(record)
        record = {
            "Employee contact": emp_id2 or contact_arr[0] if contact_arr else "",
            "Name": name,
            "Designation": desig,
            "Grade": grade,
            "Basic Pay": basic,
        }
        
        record = {**record, **payments}

        records.append(record)
        # break

    df = pd.DataFrame(records)

    def safe_float(x):
        try:
            return float(str(x))
        except:
            return None

    df["Basic Pay (numeric)"] = df["Basic Pay"].apply(lambda x: safe_float(x))

    df.to_excel(output_file, index=False)

    print(f"Done — Clean names extracted. Saved to:\n{output_file.resolve()}")
