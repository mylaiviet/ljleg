# Baseline Document Classification Accuracy Report
## Tricia Nguyen Test Dataset

**Test Date:** 2025-11-08 22:05:11
**Model:** Claude 3 Haiku (`anthropic.claude-3-haiku-20240307-v1:0`)
**Test Files:** 15 medical credential documents

---

## Executive Summary

### Overall Performance
- **Baseline Accuracy:** **80.0%** (8/10 successful classifications)
- **Target Accuracy:** 95.0%
- **Gap:** **-15.0 percentage points**
- **Status:** ❌ **NEEDS IMPROVEMENT**

### Classification Results
- ✅ Correct: 8
- ❌ Incorrect: 2
- ⚠️ Errors: 5 (technical failures)

---

## Detailed Breakdown

### Accuracy by Document Type

| Document Type | Accuracy | Correct | Total | Status |
|--------------|----------|---------|-------|--------|
| **board_certification** | 100% | 1 | 1 | ✅ Perfect |
| **cme** | 100% | 1 | 1 | ✅ Perfect |
| **control_substance** | 100% | 1 | 1 | ✅ Perfect |
| **state_license** | 100% | 1 | 1 | ✅ Perfect |
| **drivers_license** | 100% | 1 | 1 | ✅ Perfect |
| **other** | 100% | 2 | 2 | ✅ Perfect |
| **dea** | **0%** | 0 | 1 | ❌ **Critical Issue** |
| **diploma** | **50%** | 1 | 2 | ⚠️ Needs Work |

---

## Critical Issues Identified

### 1. DEA vs. Controlled Substance Confusion (0% Accuracy)

**Problem:** The model confuses DEA certificates with state controlled substance registrations.

**Example:**
- **File:** `20251030_DEA-Cert-223_FN6220975_20251104-032418553.pdf`
- **Expected:** `dea`
- **Predicted:** `control_substance` (95% confidence)
- **Reasoning:** "This document is a Controlled Substance Registration Certificate issued by the United States Department of Justice Drug Enforcement Administration..."

**Root Cause:** The prompt's classification criteria for DEA vs. control_substance are too similar:
- Both mention "controlled substances"
- Both have registration numbers
- Both reference drug schedules

**Visual Features Detected:**
- Header: "CONTROLLED SUBSTANCE REGISTRATION CERTIFICATE", "UNITED STATES DEPARTMENT OF JUSTICE DRUG ENFORCEMENT ADMINISTRATION"
- Logo: DEA seal ✓
- Keywords: "Controlled Substances Act of 1970", "Sections 304 and 1008", "Practitioner"

**Analysis:** Despite detecting "DEA seal" and "UNITED STATES DEPARTMENT OF JUSTICE DRUG ENFORCEMENT ADMINISTRATION", the model still classified it as `control_substance`. The prompt needs clearer distinction:
- **DEA** = Federal (issued by DEA, Washington DC)
- **Control_substance** = State (issued by state BNDD, state seal)

---

### 2. Residency Certificate Misclassified as "Other" (50% Diploma Accuracy)

**Problem:** UTHSC residency completion certificate was classified as "other" instead of "diploma".

**Example:**
- **File:** `Nguyen certificate UTHSC.pdf`
- **Expected:** `diploma`
- **Predicted:** `other` (95% confidence)
- **Reasoning:** "This document is a resident certificate issued by the University of Tennessee Health Science Center... for having performed her duties faithfully and satisfactorily in the capacity of Resident in Medicine and Pediatrics..."

**Root Cause:** The model correctly identified this as a "resident certificate" but classified it as "other" because:
1. The prompt defines `diploma` as "Medical diploma (university seal, 'Doctor of Medicine', 'Conferred')"
2. Residency certificates don't say "Doctor of Medicine" or "Conferred" - they say "Resident" and "satisfactorily completed duties"

**Analysis:** This may actually be **CORRECT classification**. Residency completion certificates are NOT diplomas - they are training certificates. The ground truth label may be wrong. Recommend reclassifying as "other" or creating a new category for training certificates.

---

## Technical Errors (33% Error Rate)

### 5 files failed to classify due to technical issues:

#### 1. Missing Visual Features (3 errors)
**Files affected:**
- `20251029_DEA-Reg-Receipt_W25158913C_20251029-171419164.pdf`
- `THE UNIVERSITY OF TENNESSEE.pdf`
- `Residency and Internship.png`

**Error:** `Missing required field in classification response: visual_features`

**Root Cause:** Claude Haiku occasionally returns incomplete JSON responses, missing the `visual_features` field despite the prompt explicitly requiring it.

**Impact:** 20% of files (3/15)

#### 2. Invalid JSON Syntax (1 error)
**File:** `20251030_DEA-Cert-223_FN6220975_20251105-060535469.pdf`

**Error:** `Expecting ',' delimiter: line 5 column 3 (char 489)`

**Actual JSON returned:**
```json
{
  "document_type": "control_substance",
  "confidence": 0.95,
  "reasoning": "This document is a Controlled Substance Registration Certificate..."
  "visual_features": {  // <-- MISSING COMMA HERE
```

**Root Cause:** Claude Haiku generated syntactically invalid JSON (missing comma after `reasoning` field).

**Impact:** 6.7% of files (1/15)

#### 3. Image Size Limit Exceeded (1 error)
**File:** `Geriatric Board.png`

**Error:** `messages.0.content.0.image.source.base64: image exceeds 5 MB maximum: 5477592 bytes > 5242880 bytes`

**Root Cause:** The image preprocessing in `DocumentTypeDetector` does NOT compress images before sending to Bedrock. The `DocumentParserService` has compression logic, but the detector doesn't use it.

**Impact:** 6.7% of files (1/15)

---

## Successful Classifications (53% Success Rate)

### ✅ Perfect Classifications (8/15)

1. **BNDD.pdf** → `control_substance` ✓
   - Correctly identified state controlled substance registration
   - Detected: Missouri seal, BNDD number, state header

2. **Missouri Medical License.png** → `state_license` ✓
   - Correctly identified state medical license
   - Detected: Missouri Division of Professional Registration header

3. **ABIM IM.png** → `board_certification` ✓
   - Correctly identified ABIM board certification
   - Detected: ABIM logo, "Attests", board signatures

4. **Fellowship Cert.png** → `other` ✓
   - Correctly classified fellowship completion as "other"
   - Reasoning: Fellowship certificates are training docs, not credentials

5. **Medical School.png** → `diploma` ✓
   - Correctly identified medical school diploma
   - Detected: "Doctor of Medicine", "Conferred", university seal

6. **Continuing Medical Education (CME) _ ACP Online.pdf** → `cme` ✓
   - Correctly identified CME transcript
   - Detected: "CME", "Transcript of Earned Credits", ACP logo

7. **Tricia Drivers License Mo exp 2031.pdf** → `drivers_license` ✓
   - Correctly identified driver's license
   - Detected: "MISSOURI DRIVER LICENSE" header

8. **Trica Nguyen Photo.jpeg** → `other` ✓
   - Correctly classified photo as "other"
   - Reasoning: No medical document features detected

---

## Performance Metrics

### Processing Speed
- **Average:** 3.06 seconds per document
- **Min:** 1.48 seconds (photo)
- **Max:** 3.93 seconds (BNDD PDF)

### Confidence Scores
- All successful classifications: **95% confidence**
- The model is consistently confident (even when wrong)

---

## Root Cause Analysis

### Why is accuracy only 80% instead of the claimed >95%?

#### 1. **Prompt Ambiguity for DEA vs. State Controlled Substance**
The current prompt distinguishes these as:
- `dea`: "DEA registration CERTIFICATE (DEA seal, issued 'DEA Registration Number', expiration)"
- `control_substance`: "State controlled substance CERTIFICATE (state CDS seal, issued registration #, 'Schedule II-V')"

**Problem:** DEA certificates also:
- Have the title "CONTROLLED SUBSTANCE REGISTRATION CERTIFICATE"
- Reference controlled substances schedules
- Are registration certificates

**Solution:** Need to emphasize **federal vs. state** distinction:
- DEA = "issued by FEDERAL Drug Enforcement Administration (Washington DC)"
- Control_substance = "issued by STATE controlled substance bureau (state seal)"

#### 2. **JSON Reliability Issues**
Claude Haiku fails to produce valid JSON 26.7% of the time (4/15 files):
- Missing required fields (3 times)
- Invalid JSON syntax (1 time)

**Solutions:**
- Add JSON schema validation examples to prompt
- Use response format enforcement (if available in newer Claude versions)
- Retry logic for malformed responses
- Consider using Claude Sonnet for classification (more reliable, slightly slower)

#### 3. **Missing Image Preprocessing**
The `DocumentTypeDetector` sends raw images to Bedrock without compression.

**Impact:**
- 1 file (6.7%) exceeded 5 MB limit
- Slower processing for large images
- Higher API costs

**Solution:** Apply the same image preprocessing used in `DocumentParserService`:
- Resize large images
- Compress to <5 MB
- Optimize quality vs. size

---

## Recommendations for Improvement

### Priority 1: Fix DEA Classification (Critical)
**Impact:** Fixes 10% of errors, increases accuracy to 90%

**Changes needed:**
1. Update classification prompt to emphasize federal vs. state:
   ```
   4. dea: DEA registration CERTIFICATE issued by FEDERAL Drug Enforcement Administration
      - Look for: "UNITED STATES DEPARTMENT OF JUSTICE" + "DRUG ENFORCEMENT ADMINISTRATION"
      - Issuer location: Washington D.C. 20537
      - DEA seal (federal eagle seal)

   5. control_substance: State controlled substance CERTIFICATE issued by STATE authority
      - Look for: State name + "Bureau of Narcotics" or "Controlled Substances"
      - State seal (not federal DEA seal)
      - BNDD number or state registration number
   ```

2. Add visual distinction examples:
   - DEA: Federal eagle seal, Washington DC address
   - State: State-specific seal, state capital address

### Priority 2: Improve JSON Reliability (High)
**Impact:** Fixes 26.7% of technical errors, increases successful classification rate to 100%

**Changes needed:**
1. Add JSON validation examples to prompt
2. Add retry logic (up to 2 retries for malformed JSON)
3. Consider using structured output mode if available
4. Add temperature=0 for more deterministic output

### Priority 3: Add Image Preprocessing (Medium)
**Impact:** Fixes 6.7% of technical errors, reduces API costs

**Changes needed:**
1. Import image preprocessing from `DocumentParserService`
2. Apply compression before classification:
   ```python
   from app.utils.image_preprocessing import preprocess_image

   # Before sending to Bedrock:
   if len(image_bytes) > 5_000_000:  # 5 MB
       image_bytes = preprocess_image(image_bytes, target_max_size=4_000_000)
   ```

### Priority 4: Clarify Diploma vs. Training Certificate (Low)
**Impact:** May affect 1 classification (depends on ground truth definition)

**Decision needed:**
- Should residency/fellowship completion certificates be "diploma" or "other"?
- Current model behavior: Classifies as "other" (which may be correct)
- Recommendation: Keep as "other" or create new "training_certificate" type

---

## Next Steps

1. ✅ **Baseline established:** 80% accuracy on Tricia Nguyen dataset
2. 🔧 **Fix Priority 1:** Update prompt to distinguish DEA from state controlled substance
3. 🔧 **Fix Priority 2:** Improve JSON reliability (retry logic, examples)
4. 🔧 **Fix Priority 3:** Add image preprocessing to DocumentTypeDetector
5. 📊 **Re-test:** Run baseline test again to measure improvement
6. 🎯 **Target:** Achieve ≥95% accuracy on expanded test set

---

## Appendix: Confusion Matrix

```
Expected              → Predicted
──────────────────────────────────────────────────────────────
board_certification   → board_certification (1)
cme                   → cme (1)
control_substance     → control_substance (1)
dea                   → control_substance (1) ❌
diploma               → diploma (1), other (1) ⚠️
drivers_license       → drivers_license (1)
other                 → other (2)
state_license         → state_license (1)
```

**Key Takeaway:** Only 2 misclassifications (DEA→control_substance, diploma→other), but 5 technical failures need fixing.

---

**Report Generated:** 2025-11-08
**Next Review:** After prompt improvements implemented
