# 🚀 Quick Start Guide - SAFEXPRESS Invoice Validator

## Setup (First Time)

### Step 1: Install Flask
```bash
python -m pip install flask
```

If `pip` is not found, try:
```bash
python -m pip install --upgrade pip
```

### Step 2: Run the Application
```bash
python app.py
```

### Step 3: Open Browser
Go to: **http://localhost:5000**

---

## Usage Examples

### Example 1: Single Invoice Check ✓

**Scenario:** SAFEXPRESS invoice for 10 KG via Mode A

1. Click **Single Check** tab
2. **Company**: SAFEXPRESS
3. **Mode**: Mode A (₹6/KG)
4. **Weight**: 10 KG
5. **Declared Value**: 5000
6. **State**: (leave blank if not applicable)
7. **Invoice Amount**: 590

**Expected Calculation:**
- Base Freight: 10 × ₹6 = ₹60
- Fuel Surcharge: ₹60 × 10% = ₹6
- Value Surcharge: ₹5000 × 0.1% = ₹5
- Subtotal: ₹71
- GST: ₹71 × 18% = ₹12.78
- **Total: ₹83.78**

Result: If invoice = ₹83.78 → ✅ **MATCH**

---

### Example 2: Detect Mismatch ❌

**Same invoice but amount wrong:**
- Invoice Amount: **₹100** (instead of ₹83.78)
- Result: ❌ **MISMATCH** - Difference: ₹16.22

---

### Example 3: Bulk Upload 📊

**Step 1:** Create CSV file with sample data:
```
Weight(KG),Invoice Amount,Declared Value
10,590,5000
15,885,7500
20,1200,10000
25,1500,12500
30,1800,15000
```

**Step 2:** Go to **Bulk Upload** tab

**Step 3:** 
- Company: **SAFEXPRESS**
- Mode: **Mode A**
- Upload CSV file

**Step 4:** Get report showing:
- ✅ How many invoices MATCH
- ❌ How many have MISMATCH
- Itemized breakdown for each

---

## Freight Modes

| Mode | Price/KG | Best For |
|------|----------|----------|
| **A** | ₹6 | Standard |
| **B** | ₹8 | Regional |
| **C** | ₹10 | Express |
| **D** | ₹12 | Priority |
| **E** | ₹15 | Premium |
| **Air** | ₹50 | Air Cargo |

---

## Important Numbers

| Item | Amount |
|------|--------|
| GST | 18% |
| Fuel Surcharge | 10% of base |
| Value Surcharge | 0.1% of value |
| Minimum Freight | ₹500 |

---

## State Surcharges (Extra Charges)

- 🟢 **Kerala, Assam**: +₹5/KG
- 🟠 **Meghalaya, Nagaland**: +₹10/KG  
- 🔴 **Arunachal Pradesh, Mizoram, Tripura, Manipur**: +₹15/KG

---

## Feature Tour

### 📋 Single Check Tab
- ✅ Check one invoice at a time
- ✅ See detailed breakdown
- ✅ Print receipt

### 📤 Bulk Upload Tab
- ✅ Upload CSV with multiple invoices
- ✅ Auto-check all at once
- ✅ Get summary report

### 📜 History Tab
- ✅ View last 100 checks
- ✅ Full audit trail
- ✅ Printable report

---

## Real Example Walkthrough

**You receive an invoice from SAFEXPRESS:**

```
Waybill: SF-12345
Weight: 20 KG
Mode: C (Express)
Declared Value: 10,000
Invoice Amount: 1,236
```

**Check it:**
1. Open app → Click "Single Check"
2. Select Mode C
3. Enter Weight: 20
4. Enter Declared Value: 10,000
5. Enter Invoice Amount: 1,236
6. Click "Check Invoice"

**System calculates:**
- Base (20 × ₹10): ₹200
- Fuel (₹200 × 10%): ₹20
- Value (₹10,000 × 0.1%): ₹10
- Subtotal: ₹230
- GST (18%): ₹41.40
- **Expected: ₹271.40**

**Result:** Invoice ₹1,236 vs Expected ₹271.40
- ❌ **MISMATCH!** - Invoice is TOO HIGH by ₹964.60
- Action: Contact vendor to correct invoice

---

## Tips & Tricks

✅ **Pro Tips:**
- Keep CSV file format exact (3 columns, header row)
- Check "History" tab regularly to spot patterns
- Use "Print" button to save records
- State surcharge is optional - only add if applicable

❌ **Common Mistakes:**
- Forgetting to include "Declared Value" column
- Extra blank rows in CSV
- Wrong Mode selected
- Not checking State surcharge requirement

---

## Troubleshooting

**Error: "pip not found"**
```
Solution: Use python -m pip install flask
```

**Error: "Port 5000 already in use"**
```
Edit app.py last line:
app.run(debug=True, port=5001)
```

**Error: "CSV has 0 records"**
```
Check:
1. Header row: Weight(KG),Invoice Amount,Declared Value
2. No blank rows at end
3. All values are numbers
```

**Bulk upload shows wrong totals**
```
Verify:
1. Mode is correct
2. Company is SAFEXPRESS
3. CSV format matches example
```

---

## File Locations

- **Main App**: `app.py`
- **Database**: `db.db` (auto-created)
- **HTML Pages**: `templates/` folder
- **Sample CSV**: `sample_invoices.csv`
- **Instructions**: `README.md`

---

## Next Steps

1. ✅ Install & run app
2. ✅ Try single invoice check
3. ✅ Upload bulk CSV file
4. ✅ Check history
5. ✅ Print reports for records

---

**Need Help?** Check README.md for full documentation 📚

Happy validating! 🎉

---

### Contact Information
For questions about SAFEXPRESS rates, visit: www.safexpress.com
