

import os
import sys
import re
import unicodedata
import argparse
from datetime import datetime
import pandas as pd

try:
    import pdfplumber
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog
    from tkinterdnd2 import TkinterDnD, DND_FILES
    GUI_AVAILABLE = True
except ImportError:
    GUI_AVAILABLE = False

# =====================================================================
# CONFIG
# =====================================================================

COLUMN_PATTERNS = {
    "date": re.compile(r"DATE.*OP|DATE", re.IGNORECASE),
    "description": re.compile(r"^(?!.*(REF|NUM)).*(OPERATION|LIBELLE|DESCRIPTION|MOTIF)", re.IGNORECASE),
    "debit": re.compile(r"^DEBIT|^DEB", re.IGNORECASE),
    "credit": re.compile(r"^CREDIT|^CRED", re.IGNORECASE),
    "reference": re.compile(r"REF|REFERENCE|CHQ|CHEQUE|NUM", re.IGNORECASE)
}

FIXED_JRN = "08"
BANK_ACCOUNT = "512000"
DEFAULT_SUPPLIER_ACCOUNT = "401000"
DEFAULT_CLIENT_ACCOUNT = "411000"
FALLBACK_ACCOUNT = "999999"

# =====================================================================
# UTILITIES
# =====================================================================

def normalize_string(text: str) -> str:
    if pd.isna(text) or not isinstance(text, str):
        return ""
    text = unicodedata.normalize('NFD', text)
    text = "".join([c for c in text if unicodedata.category(c) != 'Mn'])
    return " ".join(text.upper().split())


def parse_amount(val) -> float:
    if pd.isna(val) or val == "":
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)

    s = str(val).replace(" ", "").replace("\xa0", "").replace(",", ".")

    if s.endswith("-") or s.endswith("CR"):
        s = "-" + s.replace("-", "").replace("CR", "")

    try:
        return float(s)
    except:
        return 0.0



def clean_date_to_dlg(raw_date) -> str:
    if pd.isna(raw_date) or str(raw_date).strip() == "":
        return ""
    if isinstance(raw_date, datetime):
        return raw_date.strftime("%Y%m%d")
        
    s = str(raw_date).strip()
    for fmt in ("%m/%d/%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.strftime("%Y%m%d")
        except ValueError:
            continue
    digits = "".join([c for c in s if c.isdigit()])
    return digits[:8] if len(digits) >= 8 else s


def detect_columns(df: pd.DataFrame) -> dict:
    detected = {}
    for original_col in df.columns:
        col_clean = normalize_string(str(original_col))
        for field, pattern in COLUMN_PATTERNS.items():
            if field not in detected and pattern.search(col_clean):
                detected[field] = original_col
                break

    if all(field in detected for field in ["date", "description", "debit", "credit"]):
        return detected

    # Fallback based on value patterns if the header row is not standard.
    sample = df.head(10)
    scores = {col: {"date": 0, "amount": 0, "text": 0} for col in df.columns}
    for col in df.columns:
        for val in sample[col]:
            if isinstance(val, str) and re.search(r"\d{2}/\d{2}/\d{4}", val):
                scores[col]["date"] += 1
            if isinstance(val, (int, float)) or re.match(r"^[0-9\s\.,\-]+$", str(val).strip()):
                scores[col]["amount"] += 1
            if isinstance(val, str) and val.strip() and not re.match(r"^[0-9\s\.,\-]+$", val.strip()):
                scores[col]["text"] += 1

    if "date" not in detected:
        best_date = max(df.columns, key=lambda c: scores[c]["date"])
        if scores[best_date]["date"] > 0:
            detected["date"] = best_date
    if "description" not in detected:
        best_text = max(df.columns, key=lambda c: scores[c]["text"])
        if scores[best_text]["text"] > 0:
            detected["description"] = best_text
    amount_cols = sorted(df.columns, key=lambda c: scores[c]["amount"], reverse=True)
    if "debit" not in detected and amount_cols:
        detected["debit"] = amount_cols[0]
    if "credit" not in detected and len(amount_cols) > 1:
        detected["credit"] = amount_cols[1]
    if "reference" not in detected:
        for col in df.columns:
            if normalize_string(str(col)) in ["reference", "ref", "num", "cheque"]:
                detected["reference"] = col
                break

    return detected


# =====================================================================
# PDF CLEANER (IMPORTANT FIX)
# =====================================================================

def clean_line(line: str) -> str:
    ignore_keywords = [
        "Crédit Populaire",
        "Agence :",
        "Adresse :",
        "Date d'édition"
    ]

    for k in ignore_keywords:
        if k in line:
            return ""

    return re.sub(r"\s+", " ", line).strip()


# =====================================================================
# CRITICAL FIX: robust transaction extraction
# =====================================================================

def extract_transaction(line: str):
    date_match = re.search(r"\d{2}/\d{2}/\d{4}", line)
    if not date_match:
        return None

    trimmed = line[date_match.start():]

    m = re.match(
        r"(?P<date>\d{2}/\d{2}/\d{4})\s+(?P<ref>[0-9A-Z-]+)\s+(?P<rest>.+)",
        trimmed
    )

    if not m:
        return None

    return m.group("date"), m.group("ref"), m.group("rest")


# =====================================================================
# PDF PARSER
# =====================================================================

def parse_pdf_statement(file_path: str) -> pd.DataFrame:
    if not PDF_AVAILABLE:
        raise ImportError("pdfplumber requis")

    rows = []

    num_pattern = r"[0-9]{1,3}(?:[ \u00A0][0-9]{3})*(?:[.,][0-9]{2})?"

    detail_pattern = re.compile(
        rf"(?P<desc>.+?)\s+(?P<value_date>\d{{2}}/\d{{2}}/\d{{4}})\s+(?P<debit>{num_pattern})(?:\s+(?P<credit>{num_pattern}))?"
    )

    fallback_pattern = re.compile(
        rf"(?P<desc>.+?)\s+(?P<debit>{num_pattern})(?:\s+(?P<credit>{num_pattern}))?"
    )

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue

            cleaned_lines = []

            for line in text.splitlines():
                line = clean_line(line)
                if line:
                    cleaned_lines.append(line)

            for line in cleaned_lines:

                tx = extract_transaction(line)

                if tx:
                    date, ref, rest = tx

                    m2 = detail_pattern.match(rest)
                    if m2:
                        rows.append([
                            date,
                            ref,
                            m2.group("desc").strip(),
                            m2.group("value_date"),
                            m2.group("debit") or "",
                            m2.group("credit") or ""
                        ])
                        continue

                    m3 = fallback_pattern.match(rest)
                    if m3:
                        rows.append([
                            date,
                            ref,
                            m3.group("desc").strip(),
                            "",
                            m3.group("debit") or "",
                            m3.group("credit") or ""
                        ])
                        continue

    return pd.DataFrame(rows, columns=[
        "date", "reference", "description", "value_date", "debit", "credit"
    ])


# =====================================================================
# ACCOUNT MAPPING
# =====================================================================

ACCOUNT_MAPPING = {
    "FRAIS": "627000",
    "CHQ": "401000",
    "CHEQUE": "401000",
    "VRT": "411000",
    "VERSEMENT": "455100"
}


def map_description_to_account(desc: str) -> str:
    desc = normalize_string(desc)
    for k, v in ACCOUNT_MAPPING.items():
        if k in desc:
            return v
    return FALLBACK_ACCOUNT


# =====================================================================
# CORE ENGINE
# =====================================================================

def process_bank_statement(file_path: str):
    ext = os.path.splitext(file_path)[-1].lower()

    if ext == ".pdf":
        df = parse_pdf_statement(file_path)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(file_path)
    elif ext == ".csv":
        df = pd.read_csv(file_path, sep=None, engine="python", encoding="utf-8-sig")
    else:
        return False, "Format non supporté"

    df = df.dropna(how="all")

    detected_cols = detect_columns(df)
    required = ["date", "description", "debit", "credit"]
    missing = [field for field in required if field not in detected_cols]
    if missing:
        return False, f"Colonnes manquantes: {', '.join(missing)}"

    df = df.rename(columns={
        detected_cols["date"]: "date",
        detected_cols["description"]: "description",
        detected_cols["debit"]: "debit",
        detected_cols["credit"]: "credit",
        **({detected_cols["reference"]: "reference"} if "reference" in detected_cols else {})
    })

    # Tri par date pour garantir la cohérence des regroupements de pièces
    df["parsed_date_temp"] = df["date"].apply(clean_date_to_dlg)
    df = df[df["parsed_date_temp"] != ""].copy()
    df.sort_values(by="parsed_date_temp", ascending=True, inplace=True)

    journal = []
    piece_map = {}
    counter = 1

    for i, row in df.iterrows():

        date = clean_date_to_dlg(row["date"])
        if not date:
            continue

        desc = str(row.get("description", ""))
        ref = str(row.get("reference", ""))

        debit = parse_amount(row.get("debit", 0))
        credit = parse_amount(row.get("credit", 0))

        # FIX IMPORTANT (swap safe)
        if debit == 0 and credit > 0:
            debit, credit = credit, 0

        if date not in piece_map:
            piece_map[date] = f"{counter:05d}"
            counter += 1

        piece = piece_map[date]
        acc = map_description_to_account(desc)

        if debit > 0:
            journal.append([piece, date, ref, desc, acc, debit, 0])
            journal.append([piece, date, ref, desc, BANK_ACCOUNT, 0, debit])

        if credit > 0:
            journal.append([piece, date, ref, desc, BANK_ACCOUNT, credit, 0])
            journal.append([piece, date, ref, desc, acc, 0, credit])

    out = pd.DataFrame(journal, columns=[
        "PIECE", "DATE", "REFERENCE", "LIBELLE", "COMPTE", "DEBIT", "CREDIT"
    ])

    out.to_excel("dlg_export.xlsx", index=False)

    return True, len(out)


# =====================================================================
# MAIN
# =====================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", nargs="?")
    args = parser.parse_args()

    if args.file:
        ok, res = process_bank_statement(args.file)
        print("OK" if ok else "ERROR", res)
    else:
        print("Usage: python script.py file.pdf")