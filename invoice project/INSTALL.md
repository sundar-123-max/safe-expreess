# Windows Installation Guide for Invoice Validator

## Prerequisites Check
- Windows 10/11
- Python 3.7+ installed
- Administrator access (recommended)

## Step 1: Verify Python Installation

Open **PowerShell** and run:
```powershell
python --version
```

If Python is not recognized:
1. Go to [python.org](https://www.python.org)
2. Download Python 3.10+
3. During installation, **CHECK** "Add Python to PATH"
4. Complete installation
5. Restart PowerShell

---

## Step 2: Navigate to Project Directory

```powershell
cd "c:\Users\LENOVO\Desktop\invoice project"
```

---

## Step 3: Install Dependencies

### Method 1 (Recommended):
```powershell
python -m pip install --upgrade pip
python -m pip install flask
```

### Method 2 (If above fails):
```powershell
python -m pip install -r requirements.txt
```

---

## Step 4: Run the Application

```powershell
python app.py
```

You should see:
```
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
```

---

## Step 5: Open in Browser

Click or paste in address bar:
```
http://localhost:5000
```

---

## Troubleshooting

### "Python is not recognized"
```powershell
# Try full path
C:\Users\LENOVO\AppData\Local\Programs\Python\Python310\python.exe app.py
```

### "pip is not recognized"
```powershell
python -m pip --version
# If that works, use: python -m pip install flask
```

### "Port 5000 is in use"
Edit `app.py`, last line:
```python
app.run(debug=True, port=5001)  # Change to 5001
```
Then restart

### "ModuleNotFoundError: No module named 'flask'"
```powershell
python -m pip install flask --upgrade
```

### Database errors
Delete `db.db` file and restart app:
```powershell
Remove-Item db.db
python app.py
```

---

## Running in Background

To run Flask without keeping PowerShell open:

1. Create `start.bat` in project folder with:
```batch
@echo off
python app.py
pause
```

2. Double-click `start.bat`

---

## Stop the Application

Press `Ctrl + C` in PowerShell

---

## File Locations

```
c:\Users\LENOVO\Desktop\invoice project\
├── app.py                  (Main application)
├── db.db                   (Database - auto-created)
├── requirements.txt        (Dependencies)
├── sample_invoices.csv     (Test data)
├── README.md               (Full docs)
├── QUICKSTART.md           (Quick start)
└── templates\
    ├── index.html
    ├── result.html
    ├── bulk_result.html
    └── history.html
```

---

## Optional: Enable PDF/Image OCR Support

**Note:** PDF and Image processing requires additional software. Our system works perfectly with CSV and Excel - OCR is optional!

### To Add PDF/Image Processing:

#### Step 1: Install Python packages
```powershell
cd "c:\Users\LENOVO\Desktop\invoice project"
python -m pip install pytesseract pillow pdf2image
```

#### Step 2: Install Tesseract Engine

**Windows:**
1. Download Tesseract installer: https://github.com/UB-Mannheim/tesseract/wiki
2. Run installer (keep default path: `C:\Program Files\Tesseract-OCR`)
3. After installation, verify:
```powershell
"C:\Program Files\Tesseract-OCR\tesseract.exe" --version
```

#### Step 3: Verify Installation
```powershell
python -c "import pytesseract; print('✓ PyTesseract installed')"
```

### After Installation:
- Reload the app
- PDF and Image uploads will now work!

### Manual Tesseract Path (if needed)
If Tesseract is in a custom location, edit `app.py`:
```python
import pytesseract
pytesseract.pytesseract.pytesseract_cmd = r'C:\path\to\tesseract.exe'
```

---



1. ✅ App is running (no errors in PowerShell)
2. ✅ Browser shows colorful interface
3. ✅ Company dropdown loads SAFEXPRESS
4. ✅ Try single invoice check
5. ✅ Upload sample CSV and check results

---

## Need Help?

- **Full Documentation**: README.md
- **Quick Examples**: QUICKSTART.md
- **Sample Data**: sample_invoices.csv

---

**You're ready to validate invoices! 🎉**
