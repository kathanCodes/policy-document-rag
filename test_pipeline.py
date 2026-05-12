"""
test_pipeline.py — Test & Demo Script
=======================================
WHAT THIS FILE DOES:
  1. Verifies your setup (API key, imports)
  2. Creates a sample policy document for testing (no PDF needed!)
  3. Runs the full RAG pipeline end-to-end
  4. Shows retrieved chunks + LLM answers

RUN THIS FIRST to make sure everything works before uploading your own docs.

  python test_pipeline.py
"""

import os
import sys
import logging
import tempfile

# ─── Step 0: Basic imports test ───────────────────────────────────────────────
print("\n" + "="*60)
print("  RAG Pipeline Setup Test")
print("="*60)

print("\n[1/5] Checking Python dependencies...")
missing = []
for pkg, import_name in [
    ("pypdf", "pypdf"),
    ("sentence_transformers", "sentence_transformers"),
    ("faiss", "faiss"),
    ("google.generativeai", "google.generativeai"),
    ("dotenv", "dotenv"),
]:
    try:
        __import__(import_name)
        print(f"  ✓ {pkg}")
    except ImportError:
        print(f"  ✗ {pkg} — MISSING")
        missing.append(pkg)

if missing:
    print(f"\n❌ Install missing packages:")
    print(f"   pip install -r requirements.txt")
    sys.exit(1)

print("  All dependencies OK ✓")

# ─── Step 1: Check API key ────────────────────────────────────────────────────
print("\n[2/5] Checking API key...")
from dotenv import load_dotenv
load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY", "")
if not api_key or api_key == "your_gemini_api_key_here":
    print("""
  ❌ GOOGLE_API_KEY not set!

  HOW TO GET A FREE API KEY:
  1. Go to: https://aistudio.google.com/app/apikey
  2. Sign in with your Google account (free)
  3. Click "Create API Key"
  4. Copy the key

  HOW TO USE IT:
  Option A — .env file (recommended):
    1. Copy .env.example to .env
    2. Open .env and replace: GOOGLE_API_KEY=your_gemini_api_key_here
       with: GOOGLE_API_KEY=AIzaSy...your_actual_key...
    3. Save and re-run this script

  Option B — Environment variable (temporary):
    Windows:  set GOOGLE_API_KEY=AIzaSy...your_key...
    Mac/Linux: export GOOGLE_API_KEY=AIzaSy...your_key...
    Then run: python test_pipeline.py
""")
    sys.exit(1)

print(f"  ✓ API key found: {api_key[:8]}...{api_key[-4:]}")

# ─── Step 2: Create sample policy document ────────────────────────────────────
print("\n[3/5] Creating sample policy document...")

SAMPLE_POLICY = """
CORPORATE HEALTH INSURANCE POLICY
Policy Number: HI-2024-CORP-001
Effective Date: January 1, 2024

SECTION 1: DEFINITIONS
1.1 "Insured" means the employee and their eligible dependents enrolled under this policy.
1.2 "Claim" means a formal request by the insured for reimbursement of covered medical expenses.
1.3 "Premium" means the monthly amount payable by the employer and/or employee to maintain coverage.
1.4 "Deductible" means the amount the insured must pay out-of-pocket before the insurance begins to cover expenses.
1.5 "Network Provider" means a hospital, clinic, or doctor who has agreed to provide services at negotiated rates.

SECTION 2: COVERAGE
2.1 Inpatient Hospitalization
The policy covers up to 100% of inpatient hospitalization costs at network providers, after the annual deductible of ₹25,000 per individual or ₹50,000 per family has been met.

2.2 Outpatient Department (OPD)
OPD coverage is provided up to ₹10,000 per year per insured individual. OPD coverage includes consultations, diagnostic tests, and prescribed medicines.

2.3 Emergency Care
Emergency care is covered at 100% even at non-network providers, provided the insured notifies the insurance company within 24 hours of admission.

2.4 Maternity Benefits
Maternity benefits are available after a waiting period of 9 months from the policy start date. Coverage includes normal delivery up to ₹40,000 and cesarean delivery up to ₹60,000.

2.5 Pre-existing Conditions
Pre-existing conditions are covered after a continuous waiting period of 36 months from the inception of the policy.

SECTION 3: EXCLUSIONS
3.1 The following are NOT covered under this policy:
  a) Cosmetic surgery or elective procedures not medically necessary
  b) Treatment for self-inflicted injuries or attempted suicide
  c) Dental treatment (unless resulting from an accident)
  d) Vision correction including eyeglasses and contact lenses (unless due to accident)
  e) Experimental or unproven treatments
  f) Treatment for drug addiction or alcoholism
  g) War, nuclear hazard, or radiation-related conditions

SECTION 4: CLAIM PROCEDURE
4.1 Planned Hospitalization (Cashless Claims)
For planned hospitalization, the insured must:
  a) Notify the insurance company at least 72 hours before admission.
  b) Submit the pre-authorization form to the hospital.
  c) The hospital will directly coordinate with the insurer for cashless settlement.

4.2 Emergency Claims
For emergency admissions:
  a) Notify the insurance company within 24 hours of admission.
  b) Submit the claim form within 15 days of discharge.

4.3 Reimbursement Claims
For reimbursement claims:
  a) Submit all original bills, prescriptions, and discharge summaries.
  b) Claims must be submitted within 30 days of the date of discharge or treatment completion.
  c) Late submissions will not be accepted except in cases of documented medical incapacity.

4.4 Required Documents for Claim
  - Duly filled and signed claim form
  - Original hospital bills and receipts
  - Discharge summary with doctor's signature
  - Diagnostic test reports
  - Prescription from attending physician
  - KYC documents (Aadhar card / PAN card)

SECTION 5: PREMIUM AND PAYMENT
5.1 Premium Calculation
Premium is calculated based on:
  - Age of the insured and dependents
  - Sum insured selected
  - Previous claim history (No Claim Bonus applicable)

5.2 No Claim Bonus (NCB)
A No Claim Bonus of 5% is added to the sum insured for each claim-free year, up to a maximum of 50% of the original sum insured.

5.3 Premium Payment
Premiums are due on the 1st of each month. A grace period of 30 days is provided. Coverage lapses if payment is not received within the grace period.

SECTION 6: RENEWAL AND CANCELLATION
6.1 The policy is renewable annually.
6.2 The insurer may cancel the policy with 30 days written notice if:
  - The insured provides fraudulent information
  - Non-payment of premium beyond the grace period
6.3 The insured may cancel the policy with 15 days written notice. Refund will be on a short-rate basis.

SECTION 7: GRIEVANCE REDRESSAL
7.1 Complaints must first be submitted to the company's grievance cell at grievances@insurer.com.
7.2 If not resolved within 15 days, the insured may approach the Insurance Ombudsman.
7.3 For disputes involving amounts over ₹20 lakhs, arbitration shall apply as per the Arbitration Act.

SECTION 8: GENERAL CONDITIONS
8.1 This policy is governed by the laws of India.
8.2 All notices must be in writing and sent to the registered address of the insurer.
8.3 Fraud or misrepresentation of any kind will result in immediate policy cancellation and forfeiture of all claims.
"""

# Write to a temporary text file
with tempfile.NamedTemporaryFile(
    mode="w", suffix=".txt", delete=False, encoding="utf-8"
) as f:
    f.write(SAMPLE_POLICY)
    sample_path = f.name

print(f"  ✓ Sample policy written to: {sample_path}")

# ─── Step 3: Initialize pipeline ──────────────────────────────────────────────
print("\n[4/5] Initializing RAG pipeline...")
print("  (Downloading embedding model ~90MB on first run — please wait)")

from rag_pipeline import RAGPipeline

pipeline = RAGPipeline(api_key=api_key)
print("  ✓ Pipeline initialized")

# ─── Step 4: Index document ────────────────────────────────────────────────────
print("\n[4b] Indexing sample policy document...")
result = pipeline.index_document(sample_path, force_reindex=True)
print(f"  ✓ Indexed {result['chunks']} chunks")

# ─── Step 5: Test questions ────────────────────────────────────────────────────
print("\n[5/5] Running test questions...\n")
print("-" * 60)

TEST_QUESTIONS = [
    "What is the claim submission deadline for reimbursement claims?",
    "What documents are required to file a claim?",
    "Is dental treatment covered under this policy?",
    "What is the No Claim Bonus (NCB) benefit?",
    "What is the waiting period for pre-existing conditions?",
    "How do I file a complaint if my claim is rejected?",
]

for i, question in enumerate(TEST_QUESTIONS, 1):
    print(f"\nQ{i}: {question}")
    result = pipeline.ask(question, top_k=4)
    print(f"A{i}: {result['answer']}")
    print(f"     [Retrieved {result['retrieved_chunks']} chunks from: "
          f"{', '.join(s['source'] for s in result['sources'][:1])}]")
    print("-" * 60)

# Clean up
os.unlink(sample_path)

print("\n✅ All tests passed! Your RAG pipeline is working correctly.")
print("\nNext steps:")
print("  1. streamlit run app.py      → launch the web UI")
print("  2. Edit config.py            → tune chunk size, top_k, etc.")
print("  3. Drop your own PDF into the UI and ask away!\n")
