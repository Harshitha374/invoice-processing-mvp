# Invoice Processing MVP – Verification

**Testing Date:** 7 December 2026  
**Testing Type:** Functional testing  
**Test Documents:** 5 synthetic supplier invoices

## 1. Test Results

| Test | Scenario | Actual Risk | Result |
|---|---|---|---|
| A | Clean invoice | LOW | PASS |
| B | Duplicate invoice | HIGH | PASS |
| C | Arithmetic mismatch | MEDIUM | PASS |
| D | Missing vendor name | HIGH | PASS |
| E | Scanned invoice | LOW | PARTIAL |

## 2. Test Details

### Test A – Clean Invoice

**File:** `Test_A_Clean_Invoice.pdf`

- Invoice Number: CG-260701
- Vendor: Cedar Grove Facilities LLC
- Subtotal: $400.00
- Tax: $32.00
- Grand Total: $432.00

**Observed results:**
- 9 verification findings.
- 9 passed.
- 0 failed.
- 0 errors.
- Risk: LOW.
- Decision: Eligible for automatic approval.

**Result: PASS**

### Test B – Duplicate Invoice

**File:** `Test_B_Duplicate_Invoice.png`

- Invoice Number: CG-260701
- Vendor: Cedar Grove Facilities LLC

**Observed results:**
- Previously processed invoice number identified.
- Duplicate verification failed.
- Severity: HIGH.
- Risk: HIGH.
- Decision: Human review required.

**Result: PASS**

### Test C – Arithmetic Mismatch

**File:** `Test_C_Arithmetic_Mismatch.pdf`

- Invoice Number: NS-88420
- Vendor: Northstar Equipment Services
- Line-item total: $500.00
- Stated subtotal: $450.00
- Grand Total: $450.00

**Observed results:**
- Arithmetic discrepancy identified.
- Subtotal verification failed.
- Severity: MEDIUM.
- Risk: MEDIUM.
- Decision: Human review required.

**Result: PASS**

### Test D – Missing Vendor Name

**File:** `Test_D_Missing_Vendor_Name.jpg`

- Invoice Number: MT-44019
- Vendor Name: Missing
- Grand Total: $297.00

**Observed results:**
- Vendor name identified as unavailable.
- Mandatory-field verification failed.
- Severity: HIGH.
- Risk: HIGH.
- Decision: Human review required.

**Result: PASS**

### Test E – Scanned Invoice

**File:** `Test_E_Messy_Scan.png`

- Invoice Number: RB-77106
- Vendor: Riverbend Municipal Supplies
- Subtotal: $750.00
- Tax: $0.00
- Grand Total: $750.00

**Observed results:**
- Document processed successfully.
- Invoice information extracted.
- Displayed verification checks passed.
- Risk: LOW.
- Decision: Eligible for automatic approval.

**Result: PARTIAL**

The intended purchase-order mismatch was not conclusively demonstrated because a separate buyer-side purchase order reference was not available in the test data.

## 3. Testing Summary

- Total invoices tested: 5
- Fully demonstrated scenarios: 4
- Partially demonstrated scenarios: 1
- LOW, MEDIUM and HIGH risk classifications observed.
- Duplicate detection tested.
- Arithmetic verification tested.
- Mandatory-field verification tested.
- Invoice history functionality checked.