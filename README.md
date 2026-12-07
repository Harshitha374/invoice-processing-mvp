# Invoice Processing Challenge – Shinde Harshitha

## The problem, in my words

The challenge is to build an invoice-processing system for public-sector accounts teams that receive supplier invoices in PDF and scanned-image formats.

Processing invoices manually involves reading documents, extracting relevant information, checking financial values and identifying issues before an invoice can be approved. This takes time and can allow duplicate invoices, missing information or calculation discrepancies to go unnoticed.

The objective of my solution is to automate the initial invoice-processing and verification workflow while ensuring that invoices with potential issues are identified for human review.

The system should do more than extract invoice data. It should evaluate the extracted information and determine whether an invoice is eligible for automatic approval or requires further attention.

## Questions I asked (and the answers), and questions I'd still ask

### Questions I'd still ask

- Are invoice numbers globally unique across all suppliers, or only within individual suppliers?
- What purchase order and supplier reference data is available for reconciliation?
- What are the organisation's exact approval and escalation rules?
- What date formats and invoice layouts are commonly encountered?
- What supporting documentation is required for tax exemptions?

## Assumptions I made

1. **Invoice number uniqueness:** Invoice numbers are assumed to be globally unique across suppliers. This is an implementation assumption used by the duplicate-detection registry.
2. **Date interpretation:** Numeric dates are interpreted using MM/DD/YYYY. Dates containing month names are parsed using their textual month representation.
3. **Arithmetic validation:** Invoice arithmetic is checked using the extracted line items, subtotal, tax and total. The current calculation assumes no additional discounts or charges outside the represented invoice data.
4. **Mandatory information:** Missing mandatory invoice fields are treated as verification failures.
5. **Duplicate handling:** A previously processed invoice number is treated as a duplicate and assigned HIGH risk.
6. **Purchase order verification:** Purchase order discrepancies are treated as issues requiring review when the relevant reference information is available.
7. **Tax exemption:** A claimed tax exemption requires supporting information to be considered verified.
8. **AI extraction reliability:** Extracted information is evaluated through verification checks before the system determines the final decision.
9. **Test data:** Synthetic supplier invoices were used for functional testing.

## What I built and how to run it

### What I built

I developed an end-to-end invoice-processing MVP with a React frontend, FastAPI backend, AI-based extraction pipeline, verification engine and SQLite database.

### Technology stack

| Component       | Technology                       |
| --------------- | -------------------------------- |
| Frontend        | React, TypeScript, Vite          |
| Styling         | Tailwind CSS                     |
| Backend         | Python, FastAPI                  |
| OCR             | Document OCR processing pipeline |
| AI extraction   | Google Gemini                    |
| Database        | SQLite                           |
| Verification    | Python-based rule engine         |
| Decision engine | Risk-based classification        |

### Application workflow

1. **Invoice upload:** Users upload an invoice in PDF or supported image format.
2. **Document processing:** The backend validates the uploaded document and processes it through the OCR pipeline.
3. **AI extraction:** Google Gemini extracts invoice information from the processed document.
4. **Reconciliation:** Extracted information is reconciled to identify inconsistencies.
5. **Verification:** Seven verification checks evaluate the extracted invoice data.
6. **Risk classification:** The decision engine evaluates the verification findings and produces a final decision.
7. **Invoice history:** Processed invoice numbers and vendor names are stored in SQLite and displayed in the frontend.

### Running locally

**Prerequisites:**

- Python 3.10
- Node.js and npm
- Google Gemini API key

**1. Clone the repository**

```bash
git clone <repository-url>
cd <repository-folder>
```

**2. Set up the backend**

```bash
cd backend
python -m venv venv
```

Activate the virtual environment on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file using `.env.example` and configure the Gemini API key.

**3. Start the backend**

```bash
uvicorn app.main:app --reload
```

Backend URL:

`http://127.0.0.1:8000`

**4. Set up and start the frontend**

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL:

`http://localhost:5173`

## How I checked it works

I tested the application using five synthetic supplier invoices covering different invoice-processing and verification scenarios.

| Test | Scenario            | Expected Risk         | Observed Risk | Result  |
| ---- | ------------------- | --------------------- | ------------- | ------- |
| A    | Clean invoice       | LOW                   | LOW           | PASS    |
| B    | Duplicate invoice   | HIGH                  | HIGH          | PASS    |
| C    | Arithmetic mismatch | MEDIUM                | MEDIUM        | PASS    |
| D    | Missing vendor name | HIGH                  | HIGH          | PASS    |
| E    | Scanned invoice     | Successful processing | LOW           | PARTIAL |

### Test A – Clean invoice

A complete invoice from Cedar Grove Facilities LLC was uploaded.

- Nine verification findings.
- Nine passed.
- Zero failed.
- Zero errors.
- Final classification: LOW.
- Decision: Eligible for automatic approval.

**Result: PASS**

### Test B – Duplicate invoice

An invoice with the previously processed invoice number CG-260701 was uploaded again.

- Duplicate invoice number identified.
- Duplicate verification failed with HIGH severity.
- Final classification: HIGH.
- Decision: Human review required.

**Result: PASS**

### Test C – Arithmetic mismatch

An invoice from Northstar Equipment Services contained a line-item total of $500 while the stated subtotal and grand total were $450.

- Arithmetic discrepancy identified.
- Subtotal verification failed with MEDIUM severity.
- Final classification: MEDIUM.
- Decision: Human review required.

**Result: PASS**

### Test D – Missing vendor name

An invoice with invoice number MT-44019 did not contain a vendor name.

- Missing vendor information identified.
- Mandatory-field verification failed with HIGH severity.
- Final classification: HIGH.
- Decision: Human review required.

**Result: PASS**

### Test E – Scanned invoice

A scanned invoice from Riverbend Municipal Supplies was uploaded.

- Document processing completed.
- Invoice information extracted.
- Displayed verification checks passed.
- Final classification: LOW.
- Decision: Eligible for automatic approval.

**Result: PASS**

The scanned document was successfully processed. The intended purchase-order mismatch was not conclusively demonstrated because a separate buyer-side purchase order reference was not available in the test data.

### Testing summary

- Five invoice documents processed.
- Four scenarios fully demonstrated.
- One scenario partially demonstrated.
- LOW, MEDIUM and HIGH classifications observed.
- Duplicate detection, arithmetic validation and mandatory-field verification demonstrated.
- Invoice history functionality verified.

Detailed results are available in [Verification.md](./Verification.md).

## How I used AI tools

AI tools were used during development and as part of the implemented application.

- **ChatGPT:** Used for architecture discussions, implementation guidance, debugging assistance, verification logic review and documentation
- **Google Gemini:** Integrated into the backend for AI-based invoice information extraction.

The application uses Gemini to extract invoice information. The extracted information is then evaluated by the implemented reconciliation, verification and decision-engine components.

## What I'd do next with more time

I would focus on improving the reliability of the existing invoice-processing workflow through:

- Testing with a larger variety of real-world invoice layouts and scanned documents.
- Evaluating extraction and verification performance across a larger invoice dataset.
- Refining extraction and verification behaviour based on observed processing results.
- Validating the duplicate-detection assumption against the organisation's actual invoice-number policy.
- Evaluating the verification rules against the organisation's actual purchase order and tax requirements.
-PDF security and integrity validation: Introduce a validation layer before document processing to detect corrupted, malformed or invalid PDF files and reject them before they enter the OCR and AI extraction pipeline.

## Demo: https://drive.google.com/file/d/1gZ6DGFkre2Rmtj6wfTlBj-Ga4MtfssgW/view?usp=drivesdk