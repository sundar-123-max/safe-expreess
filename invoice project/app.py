from flask import Flask, render_template, request, jsonify
import sqlite3
import os
import csv
from io import StringIO
import re
import tempfile
from werkzeug.utils import secure_filename
import json

# Optional libraries for file processing
try:
    import openpyxl
except Exception:
    openpyxl = None

try:
    import pandas as pd
except Exception:
    pd = None

# Optional OCR support (if user installs these packages)
try:
    import pytesseract
    from PIL import Image
except Exception:
    pytesseract = None

try:
    from pdf2image import convert_from_path
except Exception:
    convert_from_path = None

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists("uploads"):
    os.mkdir("uploads")

# Database create
def init_db():
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    
    # Drop old schema tables if they exist (to support schema changes)
    c.execute("DROP TABLE IF EXISTS freight_rates")
    c.execute("DROP TABLE IF EXISTS zone_matrix")
    
    c.execute("""
    CREATE TABLE IF NOT EXISTS agreement(
        id INTEGER PRIMARY KEY,
        company TEXT UNIQUE,
        gst REAL,
        fuel_surcharge REAL,
        value_surcharge REAL,
        min_freight REAL,
        contract_validity TEXT
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS freight_rates(
        id INTEGER PRIMARY KEY,
        company TEXT,
        transport_mode TEXT,
        zone_category TEXT,
        rate_per_kg REAL,
        UNIQUE(company, transport_mode, zone_category),
        FOREIGN KEY(company) REFERENCES agreement(company)
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS state_surcharge(
        id INTEGER PRIMARY KEY,
        company TEXT,
        state TEXT,
        surcharge_per_kg REAL,
        FOREIGN KEY(company) REFERENCES agreement(company)
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS zones(
        id INTEGER PRIMARY KEY,
        company TEXT,
        zone_name TEXT,
        UNIQUE(company, zone_name)
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS state_zone_map(
        id INTEGER PRIMARY KEY,
        state TEXT UNIQUE,
        zone_name TEXT
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS zone_matrix(
        id INTEGER PRIMARY KEY,
        company TEXT,
        source_zone TEXT,
        dest_zone TEXT,
        zone_category TEXT,
        UNIQUE(company, source_zone, dest_zone)
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS invoice_log(
        id INTEGER PRIMARY KEY,
        company TEXT,
        weight_kg REAL,
        mode TEXT,
        base_freight REAL,
        fuel_surcharge REAL,
        state_surcharge REAL,
        value_surcharge REAL,
        gst REAL,
        invoice_amount REAL,
        expected_amount REAL,
        status TEXT,
        difference REAL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Clear existing data
    c.execute("DELETE FROM agreement")
    c.execute("DELETE FROM state_surcharge")
    c.execute("DELETE FROM zones")
    c.execute("DELETE FROM state_zone_map")
    
    # SAFEXPRESS Agreement Data
    c.execute("""INSERT INTO agreement(company, gst, fuel_surcharge, value_surcharge, min_freight, contract_validity) 
                 VALUES('SAFEXPRESS', 18, 10, 0.1, 500, '3 Years')""")
    
    # Define zones for SAFEXPRESS
    zones = [
        'NORTH ONE', 'NORTH TWO', 'EAST', 'NORTH EAST', 'WEST ONE', 'WEST TWO',
        'SOUTH ONE', 'SOUTH TWO', 'CENTRAL'
    ]
    for zone in zones:
        c.execute("INSERT INTO zones(company, zone_name) VALUES('SAFEXPRESS', ?)", (zone,))
    
    # State to Zone mapping based on Annexure 2 - SAFEXPRESS Zone Matrix
    state_zone_mapping = {
        'Delhi': 'NORTH ONE', 'Uttar Pradesh': 'NORTH ONE', 'Haryana': 'NORTH ONE', 'Rajasthan': 'NORTH ONE',
        'Chandigarh': 'NORTH TWO', 'Punjab': 'NORTH TWO', 'Himachal Pradesh': 'NORTH TWO', 
        'Uttarakhand': 'NORTH TWO', 'Jammu & Kashmir': 'NORTH TWO',
        'West Bengal': 'EAST', 'Odisha': 'EAST', 'Bihar': 'EAST', 'Jharkhand': 'EAST', 'Chhattisgarh': 'EAST',
        'Assam': 'NORTH EAST', 'Meghalaya': 'NORTH EAST', 'Tripura': 'NORTH EAST', 
        'Arunachal Pradesh': 'NORTH EAST', 'Mizoram': 'NORTH EAST', 'Manipur': 'NORTH EAST', 
        'Nagaland': 'NORTH EAST', 'Sikkim': 'NORTH EAST',
        'Gujarat': 'WEST ONE', 'Daman & Diu': 'WEST ONE', 'Dadra & Nagar Haveli': 'WEST ONE',
        'Maharashtra': 'WEST TWO', 'Goa': 'WEST TWO',
        'Andhra Pradesh': 'SOUTH ONE', 'Telangana': 'SOUTH ONE', 'Karnataka': 'SOUTH ONE', 'Tamil Nadu': 'SOUTH ONE',
        'Kerala': 'SOUTH TWO', 'Puducherry': 'SOUTH TWO',
        'Madhya Pradesh': 'CENTRAL'
    }
    for state, zone in state_zone_mapping.items():
        c.execute("INSERT INTO state_zone_map(state, zone_name) VALUES(?, ?)", (state, zone))
    
    # Zone Matrix based on Annexure 2 (source zone → dest zone → zone_category for SAFEXPRESS)
    zone_matrix_data = {
        ('NORTH ONE', 'NORTH ONE'): 'A',
        ('NORTH ONE', 'NORTH TWO'): 'A',
        ('NORTH ONE', 'EAST'): 'B',
        ('NORTH ONE', 'NORTH EAST'): 'E',
        ('NORTH ONE', 'WEST ONE'): 'B',
        ('NORTH ONE', 'WEST TWO'): 'C',
        ('NORTH ONE', 'SOUTH ONE'): 'C',
        ('NORTH ONE', 'SOUTH TWO'): 'D',
        ('NORTH ONE', 'CENTRAL'): 'B',
        ('NORTH TWO', 'NORTH ONE'): 'A',
        ('NORTH TWO', 'NORTH TWO'): 'A',
        ('NORTH TWO', 'EAST'): 'B',
        ('NORTH TWO', 'NORTH EAST'): 'E',
        ('NORTH TWO', 'WEST ONE'): 'C',
        ('NORTH TWO', 'WEST TWO'): 'D',
        ('NORTH TWO', 'SOUTH ONE'): 'D',
        ('NORTH TWO', 'SOUTH TWO'): 'D',
        ('NORTH TWO', 'CENTRAL'): 'B',
        ('EAST', 'NORTH ONE'): 'C',
        ('EAST', 'NORTH TWO'): 'D',
        ('EAST', 'EAST'): 'A',
        ('EAST', 'NORTH EAST'): 'B',
        ('EAST', 'WEST ONE'): 'C',
        ('EAST', 'WEST TWO'): 'D',
        ('EAST', 'SOUTH ONE'): 'C',
        ('EAST', 'SOUTH TWO'): 'D',
        ('EAST', 'CENTRAL'): 'B',
        ('NORTH EAST', 'NORTH ONE'): 'C',
        ('NORTH EAST', 'NORTH TWO'): 'B',
        ('NORTH EAST', 'EAST'): 'B',
        ('NORTH EAST', 'NORTH EAST'): 'A',
        ('NORTH EAST', 'WEST ONE'): 'D',
        ('NORTH EAST', 'WEST TWO'): 'D',
        ('NORTH EAST', 'SOUTH ONE'): 'D',
        ('NORTH EAST', 'SOUTH TWO'): 'E',
        ('NORTH EAST', 'CENTRAL'): 'C',
        ('WEST ONE', 'NORTH ONE'): 'B',
        ('WEST ONE', 'NORTH TWO'): 'C',
        ('WEST ONE', 'EAST'): 'D',
        ('WEST ONE', 'NORTH EAST'): 'E',
        ('WEST ONE', 'WEST ONE'): 'A',
        ('WEST ONE', 'WEST TWO'): 'A',
        ('WEST ONE', 'SOUTH ONE'): 'C',
        ('WEST ONE', 'SOUTH TWO'): 'D',
        ('WEST ONE', 'CENTRAL'): 'B',
        ('WEST TWO', 'NORTH ONE'): 'C',
        ('WEST TWO', 'NORTH TWO'): 'B',
        ('WEST TWO', 'EAST'): 'D',
        ('WEST TWO', 'NORTH EAST'): 'E',
        ('WEST TWO', 'WEST ONE'): 'A',
        ('WEST TWO', 'WEST TWO'): 'A',
        ('WEST TWO', 'SOUTH ONE'): 'B',
        ('WEST TWO', 'SOUTH TWO'): 'D',
        ('WEST TWO', 'CENTRAL'): 'B',
        ('SOUTH ONE', 'NORTH ONE'): 'C',
        ('SOUTH ONE', 'NORTH TWO'): 'D',
        ('SOUTH ONE', 'EAST'): 'B',
        ('SOUTH ONE', 'NORTH EAST'): 'E',
        ('SOUTH ONE', 'WEST ONE'): 'C',
        ('SOUTH ONE', 'WEST TWO'): 'B',
        ('SOUTH ONE', 'SOUTH ONE'): 'A',
        ('SOUTH ONE', 'SOUTH TWO'): 'B',
        ('SOUTH ONE', 'CENTRAL'): 'B',
        ('SOUTH TWO', 'NORTH ONE'): 'D',
        ('SOUTH TWO', 'NORTH TWO'): 'D',
        ('SOUTH TWO', 'EAST'): 'D',
        ('SOUTH TWO', 'NORTH EAST'): 'E',
        ('SOUTH TWO', 'WEST ONE'): 'C',
        ('SOUTH TWO', 'WEST TWO'): 'A',
        ('SOUTH TWO', 'SOUTH ONE'): 'A',
        ('SOUTH TWO', 'SOUTH TWO'): 'B',
        ('SOUTH TWO', 'CENTRAL'): 'B',
        ('CENTRAL', 'NORTH ONE'): 'B',
        ('CENTRAL', 'NORTH TWO'): 'C',
        ('CENTRAL', 'EAST'): 'D',
        ('CENTRAL', 'NORTH EAST'): 'E',
        ('CENTRAL', 'WEST ONE'): 'A',
        ('CENTRAL', 'WEST TWO'): 'B',
        ('CENTRAL', 'SOUTH ONE'): 'B',
        ('CENTRAL', 'SOUTH TWO'): 'D',
        ('CENTRAL', 'CENTRAL'): 'A',
    }
    for (src, dst), zone_cat in zone_matrix_data.items():
        c.execute("INSERT INTO zone_matrix(company, source_zone, dest_zone, zone_category) VALUES(?, ?, ?, ?)",
                  ('SAFEXPRESS', src, dst, zone_cat))
    
    # Freight rates for SAFEXPRESS (Annexure 1)
    # SURFACE mode: A=6, B=8, C=10, D=12, E=15 Rs/kg
    # AIR mode: A=50, B=60, C=70, D=80, E=120 Rs/kg
    rates = [
        ('SAFEXPRESS', 'SURFACE', 'A', 6),
        ('SAFEXPRESS', 'SURFACE', 'B', 8),
        ('SAFEXPRESS', 'SURFACE', 'C', 10),
        ('SAFEXPRESS', 'SURFACE', 'D', 12),
        ('SAFEXPRESS', 'SURFACE', 'E', 15),
        ('SAFEXPRESS', 'AIR', 'A', 50),
        ('SAFEXPRESS', 'AIR', 'B', 60),
        ('SAFEXPRESS', 'AIR', 'C', 70),
        ('SAFEXPRESS', 'AIR', 'D', 80),
        ('SAFEXPRESS', 'AIR', 'E', 120)
    ]
    for company, transport_mode, zone_cat, rate in rates:
        c.execute("INSERT INTO freight_rates(company, transport_mode, zone_category, rate_per_kg) VALUES(?, ?, ?, ?)", 
                  (company, transport_mode, zone_cat, rate))
    
    # State surcharges
    state_charges = [
        ('SAFEXPRESS', 'Kerala, Assam', 5),
        ('SAFEXPRESS', 'Meghalaya, Nagaland', 10),
        ('SAFEXPRESS', 'Arunachal Pradesh, Mizoram, Tripura, Manipur', 15),
    ]
    for company, state, charge in state_charges:
        c.execute("INSERT INTO state_surcharge(company, state, surcharge_per_kg) VALUES(?, ?, ?)", 
                  (company, state, charge))
    
    conn.commit()
    conn.close()

init_db()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/states", methods=["GET"])
def get_states():
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    c.execute("SELECT DISTINCT state FROM state_zone_map ORDER BY state")
    states = [row[0] for row in c.fetchall()]
    conn.close()
    return jsonify(states)

@app.route("/api/companies", methods=["GET"])
def get_companies():
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    c.execute("SELECT company FROM agreement ORDER BY company")
    companies = [row[0] for row in c.fetchall()]
    conn.close()
    return jsonify(companies)

@app.route("/api/modes/<company>", methods=["GET"])
def get_modes(company):
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    c.execute("SELECT DISTINCT transport_mode FROM freight_rates WHERE company=? ORDER BY transport_mode", (company,))
    modes = [row[0] for row in c.fetchall()]
    conn.close()
    return jsonify(modes)

@app.route("/api/agreement/<company>", methods=["GET"])
def get_agreement(company):
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    c.execute("SELECT * FROM agreement WHERE company=?", (company,))
    agreement = c.fetchone()
    
    if agreement:
        return jsonify({
            "gst": agreement[2],
            "fuel_surcharge": agreement[3],
            "value_surcharge": agreement[4],
            "min_freight": agreement[5],
            "contract_validity": agreement[6]
        })
    conn.close()
    return jsonify({})


# Accept all file types
def allowed_file(filename):
    return True  # Accept any file type


def extract_text_from_file(path, filename):
    """Try to extract text from an uploaded file. Uses pytesseract for images and pdf2image->pytesseract for PDFs.
    Returns extracted text (may be empty string).
    """
    ext = filename.rsplit('.', 1)[-1].lower()
    text = ""
    try:
        if ext == 'pdf' and convert_from_path and pytesseract:
            # convert first few pages to images and OCR
            images = convert_from_path(path)
            for img in images:
                text += pytesseract.image_to_string(img)
        elif ext in ('png','jpg','jpeg','tiff') and pytesseract:
            img = Image.open(path)
            text = pytesseract.image_to_string(img)
        elif ext == 'txt':
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        else:
            # no OCR available or unsupported type
            text = ""
    except Exception:
        text = ""
    return text


def parse_amount_from_text(text):
    """Find candidate currency amounts in text and return the most likely invoice total (float) or None.
    Strategy: find all numbers with optional currency symbols, pick the largest reasonable one.
    """
    if not text:
        return None
    # Normalize common markers
    text = text.replace('₹', ' ').replace('Rs.', ' ').replace('Rs', ' ')
    # regex for amounts like 1,234.56 or 1234 or 1 234
    pattern = r"(\d{1,3}(?:[\,\s]\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)"
    matches = re.findall(pattern, text)
    nums = []
    for m in matches:
        cleaned = m.replace(',', '').replace(' ', '')
        try:
            val = float(cleaned)
            # ignore very small values (like page numbers)
            if val > 1:
                nums.append(val)
        except:
            continue
    if not nums:
        return None
    # Heuristic: invoice total is often the largest numeric value on invoice
    return max(nums)


def extract_rows_from_file(file_path, file_ext):
    """
    Extract rows of data from various file formats.
    Returns list of rows: [[[weight, invoice_amount, declared_value (optional)], ...], error_message]
    Tries to intelligently parse ANY file type, including images and PDFs.
    """
    rows = []
    error = None
    
    try:
        # Try CSV format first (most common)
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                # Check if it looks like CSV
                if ',' in content or '\t' in content:
                    f = open(file_path, 'r', encoding='utf-8', errors='ignore')
                    csv_reader = csv.reader(f)
                    header = next(csv_reader, None)
                    for row in csv_reader:
                        if len(row) >= 2:
                            rows.append(row)
                    f.close()
                    if rows:
                        return rows, None
        except:
            pass
        
        # Try Excel format
        if file_ext in ('xlsx', 'xls') and openpyxl:
            try:
                wb = openpyxl.load_workbook(file_path)
                ws = wb.active
                header_skipped = False
                for row in ws.iter_rows(values_only=True):
                    if not header_skipped:
                        header_skipped = True
                        continue
                    if row and len(row) >= 2:
                        cleaned_row = [str(cell) if cell else "" for cell in row]
                        if cleaned_row[0].strip() and cleaned_row[1].strip():
                            rows.append(cleaned_row)
                if rows:
                    return rows, None
            except:
                pass
        
        # Try JSON format
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            weight = item.get('weight') or item.get('weight_kg') or item.get('invoiced_weight') or item.get('WEIGHT')
                            invoice = item.get('invoice') or item.get('invoice_amount') or item.get('amount') or item.get('TOTAL') or item.get('total_amount')
                            declared = item.get('declared_value') or item.get('value') or ''
                            if weight and invoice:
                                rows.append([str(weight), str(invoice), str(declared)])
                        elif isinstance(item, (list, tuple)) and len(item) >= 2:
                            rows.append([str(i) if i else "" for i in item])
                if rows:
                    return rows, None
        except:
            pass
        
        # Try OCR for PDF/Images first to get text
        ocr_text = None
        if file_ext in ('pdf', 'png', 'jpg', 'jpeg', 'tiff'):
            if pytesseract and convert_from_path:
                try:
                    ocr_text = extract_text_from_file(file_path, f"file.{file_ext}")
                except:
                    pass
        
        # Parse extracted text or regular text file
        text_to_parse = None
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text_to_parse = f.read()
        except:
            if ocr_text:
                text_to_parse = ocr_text
        
        if text_to_parse:
            # Enhanced parsing for both text files and OCR extracts
            lines = text_to_parse.split('\n')
            
            for line in lines:
                # Skip header lines
                if any(keyword in line.upper() for keyword in ['HEADER', 'BRANCH', 'DATE', 'DESTINATION', 'BOOKING', 'WEIGHT', 'AMOUNT', 'PIECES', 'TOTAL', 'INV', 'SR.NO']):
                    continue
                
                # Extract all numbers from line
                numbers = re.findall(r'\d+(?:\.\d+)?', line)
                
                # Look for patterns like: weight, amount, value (minimum 2 numbers)
                if len(numbers) >= 2:
                    # Try to identify which numbers are likely weight and amount
                    # Usually weight is smaller, amount is larger
                    try:
                        nums = [float(n) for n in numbers]
                        
                        # Filter out very small numbers (page numbers, IDs)
                        nums = [n for n in nums if n > 0.5]
                        
                        if len(nums) >= 2:
                            # Sort by size
                            nums_sorted = sorted(nums)
                            
                            # Try this line - take first number as weight, second as amount
                            weight_candidate = nums_sorted[0]
                            amount_candidate = nums_sorted[-1]  # Usually the largest is the amount
                            
                            # Sanity checks
                            # Weight should be between 0.1 and 10000 kg
                            # Amount should be between 10 and 1000000
                            if 0.1 <= weight_candidate <= 10000 and 10 <= amount_candidate <= 1000000:
                                declared = nums_sorted[1] if len(nums_sorted) >= 3 else ''
                                rows.append([str(weight_candidate), str(amount_candidate), str(declared)])
                    except:
                        pass
            
            if rows:
                return rows, None
        
        # Last fallback: Try to extract any numeric data
        if ocr_text:
            lines = ocr_text.split('\n')
        else:
            try:
                with open(file_path, 'rb') as f:
                    content = f.read()
                    try:
                        text = content.decode('utf-8', errors='ignore')
                    except:
                        text = content.decode('latin-1', errors='ignore')
                    lines = text.split('\n')
            except:
                lines = []
        
        for line in lines:
            numbers = re.findall(r'\d+(?:\.\d+)?', line)
            if len(numbers) >= 2:
                try:
                    nums = [float(n) for n in numbers if float(n) > 0.5]
                    if len(nums) >= 2:
                        rows.append([str(nums[0]), str(nums[-1])])
                except:
                    pass
        
        if rows:
            return rows, None
        
        # If we get here, no data was extracted
        if not rows:
            error = "<strong>Could not extract invoice data from file.</strong><br><br>" \
                    "The system looks for: <strong>Weight (kg), Invoice Amount (₹), Declared Value</strong><br><br>" \
                    "<strong>For Images/PDFs:</strong><br>" \
                    "✓ Make sure the document clearly shows Weight and Total Amount<br>" \
                    "✓ Numbers should be visible and not merged with text<br>" \
                    "✓ If OCR doesn't work, try CSV format instead<br><br>" \
                    "<strong>Example CSV format:</strong><br>" \
                    "10, 590, 5000<br>" \
                    "15, 885, 7500<br><br>" \
                    "<strong>Tip:</strong> If uploading multiple invoices from images, we recommend converting to CSV/Excel first."
    
    except Exception as e:
        error = f"Error parsing file: {str(e)}"
    
    return rows, error


def calculate_expected(company, transport_mode, weight_kg, declared_value, zone_category=None, state=None, source_state=None, dest_state=None):
    """
    Calculate expected freight cost.
    
    For SAFEXPRESS (zone-based):
    - If zone_category is provided, use it directly
    - If source_state and dest_state are provided, look up zone_category from zone_matrix
    - Otherwise return None
    
    For other companies (legacy): Fall back to old logic if zone_category not available
    """
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    
    # Get agreement details
    c.execute("SELECT gst, fuel_surcharge, value_surcharge, min_freight FROM agreement WHERE company=?", (company,))
    agreement = c.fetchone()
    if not agreement:
        conn.close()
        return None
    
    gst_pct, fuel_pct, value_pct, min_freight = agreement
    
    # Determine zone category if not provided
    if not zone_category and source_state and dest_state:
        c.execute("SELECT zone_name FROM state_zone_map WHERE state=?", (source_state,))
        src_result = c.fetchone()
        c.execute("SELECT zone_name FROM state_zone_map WHERE state=?", (dest_state,))
        dst_result = c.fetchone()
        if src_result and dst_result:
            source_zone = src_result[0]
            dest_zone = dst_result[0]
            c.execute("SELECT zone_category FROM zone_matrix WHERE company=? AND source_zone=? AND dest_zone=?",
                      (company, source_zone, dest_zone))
            zone_result = c.fetchone()
            if zone_result:
                zone_category = zone_result[0]
    
    # Look up rate per kg
    if zone_category:
        c.execute("SELECT rate_per_kg FROM freight_rates WHERE company=? AND transport_mode=? AND zone_category=?", 
                  (company, transport_mode, zone_category))
    else:
        # Fallback for legacy mode (shouldn't happen for SAFEXPRESS)
        c.execute("SELECT rate_per_kg FROM freight_rates WHERE company=? AND transport_mode=?", 
                  (company, transport_mode))
    
    rate_result = c.fetchone()
    if not rate_result:
        conn.close()
        return None
    
    rate_per_kg = rate_result[0]

    base_freight = weight_kg * rate_per_kg
    if base_freight < min_freight:
        base_freight = min_freight

    fuel_surcharge = base_freight * (fuel_pct / 100)

    state_surcharge = 0
    if state:
        c.execute("SELECT surcharge_per_kg FROM state_surcharge WHERE company=? AND state LIKE ?", 
                  (company, f"%{state}%"))
        state_result = c.fetchone()
        if state_result:
            state_surcharge = weight_kg * state_result[0]

    value_surcharge = declared_value * (value_pct / 100) if declared_value > 0 else 0

    subtotal = base_freight + fuel_surcharge + state_surcharge + value_surcharge
    gst_amount = subtotal * (gst_pct / 100)
    total = subtotal + gst_amount
    conn.close()
    return {
        'base_freight': base_freight,
        'fuel_surcharge': fuel_surcharge,
        'state_surcharge': state_surcharge,
        'value_surcharge': value_surcharge,
        'gst': gst_amount,
        'expected': total,
        'zone_category': zone_category
    }


def calculate_zone_cost(company, transport_mode, source_state, dest_state, weight_kg, volume_cbm, declared_value=0):
    """
    Calculate freight cost using zone matrix.
    Inputs: transport_mode (AIR/SURFACE), source state, dest state, actual weight (kg), volume (cubic meters), declared value (optional)
    Returns dict with zone_category, volumetric_weight, chargeable_weight, and full cost breakdown. On error returns None.
    Volume conversion: 1 CBM = 250 KG (industry standard)
    """
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    
    # Get source and dest zones
    c.execute("SELECT zone_name FROM state_zone_map WHERE state=?", (source_state,))
    src_result = c.fetchone()
    c.execute("SELECT zone_name FROM state_zone_map WHERE state=?", (dest_state,))
    dst_result = c.fetchone()
    
    if not src_result or not dst_result:
        conn.close()
        return None
    
    source_zone = src_result[0]
    dest_zone = dst_result[0]
    
    # Get zone category from zone matrix
    c.execute("SELECT zone_category FROM zone_matrix WHERE company=? AND source_zone=? AND dest_zone=?",
              (company, source_zone, dest_zone))
    zone_result = c.fetchone()
    
    if not zone_result:
        conn.close()
        return None
    
    zone_category = zone_result[0]
    
    # Calculate chargeable weight (greater of actual or volumetric)
    volumetric_weight = volume_cbm * 250 if volume_cbm > 0 else weight_kg
    chargeable_weight = max(weight_kg, volumetric_weight)
    
    conn.close()
    
    # Use calculate_expected to get cost breakdown with transport_mode and zone_category
    calc = calculate_expected(company, transport_mode, chargeable_weight, declared_value, zone_category=zone_category)
    if not calc:
        return None
    
    calc['transport_mode'] = transport_mode
    calc['source_state'] = source_state
    calc['dest_state'] = dest_state
    calc['source_zone'] = source_zone
    calc['dest_zone'] = dest_zone
    calc['weight_kg'] = weight_kg
    calc['volumetric_weight'] = volumetric_weight
    calc['chargeable_weight'] = chargeable_weight
    calc['volume_cbm'] = volume_cbm
    return calc


@app.route("/check", methods=["POST"])
def check():
    company = request.form.get("company")
    transport_mode = request.form.get("mode")
    weight_kg = float(request.form.get("weight_kg", 0))
    invoice_amount = float(request.form.get("invoice_amount", 0))
    declared_value = float(request.form.get("declared_value", 0))
    state = request.form.get("state", "")
    zone_category = request.form.get("zone_category", "")

    calc = calculate_expected(company, transport_mode, weight_kg, declared_value, zone_category=zone_category if zone_category else None, state=state)
    if not calc:
        return f"<h2>Error: Company '{company}' or Mode '{transport_mode}' or Zone '{zone_category}' not found</h2><a href='/'>Back</a>"

    total = calc['expected']
    difference = abs(invoice_amount - total)
    if abs(difference) < 0.01:
        status = "✅ MATCH"
    else:
        status = "❌ MISMATCH"

    # Log the check
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    c.execute("""INSERT INTO invoice_log(company, weight_kg, mode, base_freight, fuel_surcharge, 
                 state_surcharge, value_surcharge, gst, invoice_amount, expected_amount, status, difference) 
                 VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", 
              (company, weight_kg, transport_mode, calc['base_freight'], calc['fuel_surcharge'], calc['state_surcharge'], 
               calc['value_surcharge'], calc['gst'], invoice_amount, total, status, difference))
    conn.commit()
    conn.close()

    return render_template("result.html", 
                         company=company,
                         weight=weight_kg,
                         mode=transport_mode,
                         invoice_amount=invoice_amount,
                         base_freight=calc['base_freight'],
                         fuel_surcharge=calc['fuel_surcharge'],
                         state_surcharge=calc['state_surcharge'],
                         value_surcharge=calc['value_surcharge'],
                         gst=calc['gst'],
                         expected=total,
                         difference=difference,
                         status=status)

@app.route("/bulk-check", methods=["POST"])
def bulk_check():
    """Check multiple invoices from various file formats (CSV, Excel, JSON, PDF, images, etc.)"""
    file = request.files.get("file")
    company = request.form.get("company")
    transport_mode = request.form.get("mode")
    zone_category = request.form.get("zone_category", "")
    
    if not file:
        return "<h2>No file uploaded</h2>"
    
    if not allowed_file(file.filename):
        return "<h2>Unsupported file type. Allowed: CSV, Excel, JSON, PDF, images (PNG, JPG, etc.), TXT</h2>"
    
    # Get file extension
    file_ext = file.filename.rsplit('.', 1)[-1].lower()
    
    # Save file temporarily
    filename = secure_filename(file.filename)
    tmpdir = tempfile.gettempdir()
    saved_path = os.path.join(tmpdir, filename)
    file.save(saved_path)
    
    # Extract rows from file
    rows, parse_error = extract_rows_from_file(saved_path, file_ext)
    
    if parse_error:
        return f"""
        <html>
        <head><title>Upload Error</title>
        <style>
            body {{ font-family: Arial; margin: 20px; background: #f5f5f5; }}
            .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }}
            .error {{ background: #fdd; padding: 15px; border-radius: 5px; border-left: 4px solid #c33; margin-bottom: 20px; }}
            .solution {{ background: #efe; padding: 15px; border-radius: 5px; border-left: 4px solid #3c3; margin-bottom: 20px; }}
            .tip {{ background: #e7f3ff; padding: 15px; border-radius: 5px; border-left: 4px solid #2196F3; margin-bottom: 20px; }}
            h2, h3 {{ margin-top: 0; color: #333; }}
            code {{ background: #f0f0f0; padding: 5px 10px; border-radius: 3px; font-family: monospace; }}
            .example {{ background: #f9f9f9; padding: 10px; border-radius: 5px; margin: 10px 0; font-family: monospace; border-left: 3px solid #ddd; }}
            a {{ color: #4CAF50; text-decoration: none; }}
            a.btn {{ background: #4CAF50; color: white; padding: 10px 20px; border-radius: 5px; display: inline-block; margin-top: 10px; text-decoration: none; }}
            a.btn:hover {{ background: #45a049; }}
            ol, ul {{ margin: 10px 0; padding-left: 20px; }}
            li {{ margin: 5px 0; }}
        </style>
        </head>
        <body>
        <div class="container">
            <h2>⚠️ Could Not Extract Data from File</h2>
            
            <div class="error">
                <strong>Issue:</strong> {parse_error}
            </div>
            
            <div class="solution">
                <h3>✅ Recommended Solution - Use CSV Format</h3>
                <p>The best way to upload multiple invoices is using CSV format:</p>
                <ol>
                    <li>Open Excel or Google Sheets</li>
                    <li>Create 3 columns:
                        <div class="example">Weight(KG) | Invoice Amount | Declared Value</div>
                    </li>
                    <li>Add your invoice data (one per row):
                        <div class="example">10 | 590 | 5000<br>15 | 885 | 7500<br>20 | 1180 | 10000</div>
                    </li>
                    <li>Save/Export as CSV (.csv)</li>
                    <li>Upload the CSV file here</li>
                </ol>
            </div>
            
            <div class="tip">
                <h3>📝 Tips for Image/PDF Uploads</h3>
                <p>If you want to extract from images/PDFs directly:</p>
                <ul>
                    <li>Make sure Weight and Amount are clearly visible and separated</li>
                    <li>Images should be clear and high-resolution</li>
                    <li>For batch processing, CSV is much more reliable</li>
                    <li>Consider using <a href="https://www.google.com/drive/" target="_blank">Google Lens or similar tools</a> to extract numbers first</li>
                </ul>
            </div>
            
            <a href="/" class="btn">← Back to Upload</a> &nbsp; <a href="/history" class="btn">View History</a>
        </div>
        </body>
        </html>
        """
    
    if not rows:
        return "<h2>No data found in file. Please provide weight and invoice amount columns.</h2><a href='/'>Back</a>"
    
    results = []
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    
    # Get agreement details
    c.execute("SELECT gst, fuel_surcharge, value_surcharge, min_freight FROM agreement WHERE company=?", (company,))
    agreement = c.fetchone()
    
    if not agreement:
        return f"<h2>Error: Company '{company}' not found</h2>"
    
    gst_pct, fuel_pct, value_pct, min_freight = agreement
    
    # Get freight rate with transport_mode and zone_category
    if zone_category:
        c.execute("SELECT rate_per_kg FROM freight_rates WHERE company=? AND transport_mode=? AND zone_category=?", 
                  (company, transport_mode, zone_category))
    else:
        c.execute("SELECT rate_per_kg FROM freight_rates WHERE company=? AND transport_mode=?", 
                  (company, transport_mode))
    
    rate_result = c.fetchone()
    
    if not rate_result:
        return f"<h2>Error: Mode '{transport_mode}' or Zone '{zone_category}' not found</h2>"
    
    rate_per_kg = rate_result[0]
    
    # Process each row
    for row in rows:
        try:
            weight_kg = float(row[0])
            invoice_amount = float(row[1])
            declared_value = float(row[2]) if len(row) > 2 and row[2] else 0
            
            # Calculate freight
            base_freight = weight_kg * rate_per_kg
            if base_freight < min_freight:
                base_freight = min_freight
            
            # Fuel surcharge
            fuel_surcharge = base_freight * (fuel_pct / 100)
            
            # Value surcharge
            value_surcharge = declared_value * (value_pct / 100) if declared_value > 0 else 0
            
            # Subtotal and GST
            subtotal = base_freight + fuel_surcharge + value_surcharge
            gst_amount = subtotal * (gst_pct / 100)
            total = subtotal + gst_amount
            
            difference = abs(invoice_amount - total)
            status = "✅ MATCH" if abs(invoice_amount - total) < 0.01 else "❌ MISMATCH"
            
            c.execute("""INSERT INTO invoice_log(company, weight_kg, mode, base_freight, fuel_surcharge, 
                         value_surcharge, gst, invoice_amount, expected_amount, status, difference) 
                         VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", 
                      (company, weight_kg, transport_mode, base_freight, fuel_surcharge, value_surcharge, 
                       gst_amount, invoice_amount, total, status, difference))
            
            results.append({
                "weight": weight_kg,
                "mode": transport_mode,
                "invoice": invoice_amount,
                "base_freight": base_freight,
                "fuel_surcharge": fuel_surcharge,
                "value_surcharge": value_surcharge,
                "gst": gst_amount,
                "expected": total,
                "difference": difference,
                "status": status
            })
        except (ValueError, IndexError):
            continue
    
    conn.commit()
    conn.close()
    
    if not results:
        return "<h2>No valid data could be processed from the file.</h2><a href='/'>Back</a>"
    
    return render_template("bulk_result.html", results=results, company=company, mode=transport_mode, total=len(results))


@app.route('/calculate-zone-cost', methods=['POST'])
def calculate_zone_cost_route():
    """Zone-based cost calculator: takes transport_mode, source_state, dest_state, weight_kg, volume_cbm, declared_value"""
    company = 'SAFEXPRESS'
    transport_mode = request.form.get('mode', 'SURFACE')
    source_state = request.form.get('source_state')
    dest_state = request.form.get('dest_state')
    weight_kg = float(request.form.get('weight_kg', 0))
    volume_cbm = float(request.form.get('volume_cbm', 0))
    declared_value = float(request.form.get('declared_value', 0))

    result = calculate_zone_cost(company, transport_mode, source_state, dest_state, weight_kg, volume_cbm, declared_value)
    if not result:
        return "<h2>Error: Could not calculate cost. Check states and try again.</h2><a href='/'>Back</a>"

    # Log to invoice_log
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    c.execute("""INSERT INTO invoice_log(company, weight_kg, mode, base_freight, fuel_surcharge, 
                 state_surcharge, value_surcharge, gst, invoice_amount, expected_amount, status, difference) 
                 VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", 
              (company, result['chargeable_weight'], result['transport_mode'], result['base_freight'], result['fuel_surcharge'], 0, 
               result['value_surcharge'], result['gst'], 0, result['expected'], 'Zone Calc', 0))
    conn.commit()
    conn.close()

    return render_template("zone_result.html", result=result)


@app.route('/check-file', methods=['POST'])
def check_file():
    """Accept an uploaded document (pdf/image/txt), try to extract invoice amount and validate.
    Requires additional form fields: company, mode, weight_kg, declared_value (optional), state (optional), zone_category (optional).
    """
    file = request.files.get('file')
    company = request.form.get('company')
    transport_mode = request.form.get('mode')
    weight_kg = float(request.form.get('weight_kg', 0))
    declared_value = float(request.form.get('declared_value', 0))
    state = request.form.get('state', '')
    zone_category = request.form.get('zone_category', '')

    if not file or not allowed_file(file.filename):
        return "<h2>No valid file uploaded (allowed: pdf, png, jpg, jpeg, tiff, txt)</h2><a href='/'>Back</a>"

    filename = secure_filename(file.filename)
    tmpdir = tempfile.gettempdir()
    saved_path = os.path.join(tmpdir, filename)
    file.save(saved_path)

    text = extract_text_from_file(saved_path, filename)
    invoice_amount = parse_amount_from_text(text)
    if invoice_amount is None:
        return "<h2>Could not extract invoice amount from document.</h2><a href='/'>Back</a>"

    calc = calculate_expected(company, transport_mode, weight_kg, declared_value, zone_category=zone_category if zone_category else None, state=state)
    if not calc:
        return f"<h2>Error: Company '{company}' or Mode '{transport_mode}' or Zone '{zone_category}' not found</h2><a href='/'>Back</a>"

    total = calc['expected']
    difference = abs(invoice_amount - total)
    if abs(difference) < 0.01:
        status = "✅ MATCH"
    else:
        status = "❌ MISMATCH"

    # Log
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    c.execute("""INSERT INTO invoice_log(company, weight_kg, mode, base_freight, fuel_surcharge, 
                 state_surcharge, value_surcharge, gst, invoice_amount, expected_amount, status, difference) 
                 VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", 
              (company, weight_kg, transport_mode, calc['base_freight'], calc['fuel_surcharge'], calc['state_surcharge'], 
               calc['value_surcharge'], calc['gst'], invoice_amount, total, status, difference))
    conn.commit()
    conn.close()

    return render_template("result.html", 
                         company=company,
                         weight=weight_kg,
                         mode=transport_mode,
                         invoice_amount=invoice_amount,
                         base_freight=calc['base_freight'],
                         fuel_surcharge=calc['fuel_surcharge'],
                         state_surcharge=calc['state_surcharge'],
                         value_surcharge=calc['value_surcharge'],
                         gst=calc['gst'],
                         expected=total,
                         difference=difference,
                         status=status)

@app.route("/history")
def history():
    conn = sqlite3.connect("db.db")
    c = conn.cursor()
    c.execute("SELECT * FROM invoice_log ORDER BY timestamp DESC LIMIT 100")
    logs = c.fetchall()
    conn.close()
    return render_template("history.html", logs=logs)

app.run(debug=True)
