# Invoice Validation Automation System

## Overview
Automated system to check if invoice amounts match company agreement rates. Based on **SAFEXPRESS commercial terms**, this system validates invoices with complex freight calculations including base rates, surcharges, GST, and minimum freight rules.

## Features

### ✅ Real-World Agreement Support
- **Base Freight Rate**: ₹6-15/KG (different modes: A, B, C, D, E, Air)
- **Fuel Surcharge**: 10% of base freight
- **State Surcharge**: Special charges for remote areas
- **Value Surcharge**: 0.1% of declared cargo value
- **GST**: 18%
- **Minimum Freight**: ₹500 per waybill

### 📊 Single Invoice Check
- Enter weight and invoice amount
- System calculates expected amount based on agreement terms
- Shows itemized breakdown of all charges
- Clear Match/Mismatch status

### 📤 Bulk Upload
- Upload CSV with multiple invoices
- Check hundreds of invoices in seconds
- Get detailed report with all discrepancies
- Trackable audit trail

### 📜 Validation History
- View all validations performed
- Track discrepancies and patterns
- Export for audit and compliance

## How to Use

### 1. Installation
```bash
pip install flask
python app.py
```
Visit: **http://localhost:5000**

### 2. Single Invoice Verification

**Example 1 - Mode A Surface:**
1. Company: SAFEXPRESS
2. Mode: Mode A (₹6/KG)
3. Weight: 10 KG
4. Declared Value: 5000
5. Click "Check Invoice"

**Calculation:**
- Base: 10 × ₹6 = ₹60
- Fuel Surcharge: ₹60 × 10% = ₹6
- Value Surcharge: ₹5000 × 0.1% = ₹5
- Subtotal: ₹71
- GST (18%): ₹12.78
- **Total Expected: ₹83.78**

### 3. Bulk Upload

**CSV Format:**
```
Weight(KG),Invoice Amount,Declared Value
10,590,5000
15,885,7500
20,1180,10000
```

**Process:**
1. Prepare CSV with columns: Weight, Invoice Amount, Declared Value
2. Select Company (SAFEXPRESS) and Mode
3. Upload file
4. Get complete validation report

### 4. Freight Modes

| Mode | Rate/KG | Usage |
|------|---------|-------|
| Mode A | ₹6 | Standard Surface |
| Mode B | ₹8 | Standard Surface |
| Mode C | ₹10 | Express Surface |
| Mode D | ₹12 | Priority Surface |
| Mode E | ₹15 | Priority Surface |
| Air | ₹50 | Air Cargo |

### 5. State Surcharges

Additional charges for remote areas:
- **Kerala, Assam**: ₹5/KG
- **Meghalaya, Nagaland**: ₹10/KG
- **Arunachal Pradesh, Mizoram, Tripura, Manipur**: ₹15/KG

## Database Structure

### agreement table
```
company: Company name (SAFEXPRESS)
gst: GST percentage (18%)
fuel_surcharge: Fuel surcharge % (10%)
value_surcharge: Value surcharge % (0.1%)
min_freight: Minimum freight (₹500)
contract_validity: Contract period (3 Years)
```

### freight_rates table
```
company: Company name
mode: Shipping mode (A, B, C, D, E, Air)
rate_per_kg: Rate per kilogram
```

### state_surcharge table
```
company: Company name
state: State/Region
surcharge_per_kg: Additional surcharge
```

### invoice_log table
Records all validations with full breakdown:
```
weight_kg, mode, base_freight, fuel_surcharge, state_surcharge,
value_surcharge, gst, invoice_amount, expected_amount, status, difference
```

## Adding New Agreements

Edit `app.py` and update `init_db()` function:

```python
# Add to freight rates
c.execute("INSERT INTO freight_rates(company, mode, rate_per_kg) VALUES(?, ?, ?)", 
          (company, mode, rate))

# Add to state surcharges
c.execute("INSERT INTO state_surcharge(company, state, surcharge_per_kg) VALUES(?, ?, ?)",
          (company, state, charge))
```

## Calculation Formula

```
Base Freight = Weight × Rate per KG
(Apply minimum if less than ₹500)

Fuel Surcharge = Base Freight × 10%

State Surcharge = Weight × State Surcharge Rate (if applicable)

Value Surcharge = Declared Value × 0.1%

Subtotal = Base + Fuel Surcharge + State Surcharge + Value Surcharge

GST = Subtotal × 18%

Total Expected = Subtotal + GST
```

## Real-World Example

**Scenario: Ship 20 KG parcel to Kerala via Mode C**

- Base Rate: ₹10/KG
- Base Freight: 20 × ₹10 = ₹200
- Fuel Surcharge: ₹200 × 10% = ₹20
- State Surcharge (Kerala): 20 × ₹5 = ₹100
- Declared Value: ₹10,000
- Value Surcharge: ₹10,000 × 0.1% = ₹10
- **Subtotal: ₹330**
- **GST (18%): ₹59.40**
- **Total: ₹389.40**

Invoice must be ₹389.40 to match ✅

## Troubleshooting

**Q: Why is invoice showing MISMATCH?**
A: Check:
- Weight is correct
- Mode selection matches agreement
- Declared value for any insured goods
- State surcharges applied if applicable

**Q: Bulk upload showing 0 records?**
A: Verify CSV:
- Has header row: Weight(KG),Invoice Amount,Declared Value
- No extra blank rows
- Numeric values only (no text)

**Q: How to modify rates?**
A: Edit `init_db()` in app.py and restart Flask

## File Structure

```
app.py                      - Main application
db.db                       - SQLite database
requirements.txt            - Dependencies
templates/
  index.html               - Main interface
  result.html              - Single check result
  bulk_result.html         - Bulk report
  history.html             - Validation history
sample_invoices.csv        - Test data
```

## Future Enhancements
- Admin panel for rate management
- PDF report export
- Email notifications for large discrepancies
- Multi-user authentication
- Tolerance percentage settings
- Integration with shipping APIs

