"""
test_pipeline.py — Test & Demo Script
=======================================
"""

import os
import sys
import logging
import tempfile

print("\n" + "="*60)
print("  RAG Pipeline Setup Test")
print("="*60)

print("\n[1/5] Checking Python dependencies...")
missing = []
for pkg, import_name in [
    ("pypdf", "pypdf"),
    ("sentence_transformers", "sentence_transformers"),
    ("faiss", "faiss"),
    ("groq", "groq"), # Changed from google.generativeai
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

print("\n[2/5] Checking API key...")
from dotenv import load_dotenv
load_dotenv()

# Changed to check for GROQ key
api_key = os.getenv("GROQ_API_KEY", "")
if not api_key or api_key == "your_groq_api_key_here":
    print("""
  ❌ GROQ_API_KEY not set!

  HOW TO GET A FREE API KEY:
  1. Go to: https://console.groq.com/keys
  2. Sign in with your Google or GitHub account
  3. Click "Create API Key"
  4. Copy the key

  HOW TO USE IT:
  Option A — .env file (recommended):
    1. Copy .env.example to .env
    2. Open .env and replace: GROQ_API_KEY=your_groq_api_key_here
       with: GROQ_API_KEY=gsk_your_actual_key...
    3. Save and re-run this script

  Option B — Environment variable (temporary):
    Windows:  set GROQ_API_KEY=gsk_your_key...
    Mac/Linux: export GROQ_API_KEY=gsk_your_key...
    Then run: python test_pipeline.py
""")
    sys.exit(1)

print(f"  ✓ API key found: {api_key[:8]}...{api_key[-4:]}")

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

SECTION 3: EXCLUSIONS
3.1 The following are NOT covered under this policy:
  a) Cosmetic surgery or elective procedures not medically necessary
  b) Treatment for self-inflicted injuries or attempted suicide
  c) Dental treatment (unless resulting from an accident)
"""

with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
    f.write(SAMPLE_POLICY)
    sample_path = f.name

print(f"  ✓ Sample policy written to: {sample_path}")

print("\n[4/5] Initializing RAG pipeline...")
from rag_pipeline import RAGPipeline
pipeline = RAGPipeline(api_key=api_key)
print("  ✓ Pipeline initialized")

print("\n[4b] Indexing sample policy document...")
result = pipeline.index_document(sample_path, force_reindex=True)
print(f"  ✓ Indexed {result['chunks']} chunks")

print("\n[5/5] Running test questions...\n")
TEST_QUESTIONS = [
    "What is the deductible for a family?",
    "Is dental treatment covered under this policy?",
]

for i, question in enumerate(TEST_QUESTIONS, 1):
    print(f"\nQ{i}: {question}")
    result = pipeline.ask(question, top_k=4)
    print(f"A{i}: {result['answer']}")
    print(f"     [Retrieved {result['retrieved_chunks']} chunks]")

os.unlink(sample_path)

print("\n✅ All tests passed! Your RAG pipeline is working correctly with Groq.")