# LLM Training and Test Data

This directory contains real-world physician credentialing documents for training and testing the document parsing LLM.

## Data Sources

Copied from: `G:\My Drive\BlueShift (1)`
Date copied: 2025-11-05

## Directory Structure

### Dalawari_MD
**Dr. Dalawari's credentialing documents**
- **zCME/**: CME (Continuing Medical Education) certificates
  - Organized by year (2020, 2021, 2022)
  - Various state-specific CME requirements:
    - Pennsylvania Child Abuse CME
    - Opioid prescribing CME
    - Medical error reduction CME
  - General CME topics (Coronavirus, Diabetes, Exercise, Sleep, etc.)
- **License List - Dalawari.gsheet**: Google Sheets link to license list (not copied)

### Hilliard_MD
**Dr. Hilliard's credentialing documents**
- **CME info/**: Comprehensive CME certificate collection
  - Organized by year (2020, 2021-2022, 2023, 2024)
  - State-specific requirements:
    - Florida controlled substances CME
    - Nebraska medical licensure CME
    - Pennsylvania child abuse CME
  - Opioid crisis and pain management CME series
  - Human trafficking CME
  - Implicit bias CME
  - UpToDate CME certificates (25+ hours)
- **License List - Hilliard.gsheet**: Google Sheets link to license list (not copied)

### Sehgal_MD
**Dr. Sehgal's credentialing documents**
- **AshokSehgalCME2.pdf**: CME certificate (4.97 MB)
- **License List - Sehgal.gsheet**: Google Sheets link to license list (not copied)

### Perla
**Additional documents**
- **BlueShift-article list.docx**: List of articles/publications

## Document Types for LLM Training

### 1. CME Certificates
**Use cases**: Extract CME hours, completion dates, course titles, accrediting bodies

**Variations observed**:
- Different certificate formats (state boards, UpToDate, Medspoke, etc.)
- Different date formats
- Different CME hour formats (decimal, whole numbers)
- State-specific requirements (PA, FL, NE)
- Topic categories (opioids, child abuse, implicit bias, general medical)

**Example files**:
- `Dalawari_MD/zCME/Child_Abuse_ A Pennsylvania Requirement-PA-Certificate.pdf`
- `Hilliard_MD/CME info/CME 25hrs June 2025.pdf`
- `Hilliard_MD/CME info/2020/UpToDate CME (1).pdf`
- `Sehgal_MD/AshokSehgalCME2.pdf`

### 2. License Lists
**Note**: Google Sheets links (`.gsheet` files) were not copied. These contain structured license data.

**Action needed**: Export these Google Sheets to CSV/Excel for LLM training
- Dalawari license list
- Hilliard license list
- Sehgal license list

### 3. Publication Lists
**Use case**: Extract publications for CV/credentials

**Example files**:
- `Perla/BlueShift-article list.docx`

## LLM Training Strategy

### Phase 1: CME Certificate Parsing
**Priority**: High (most documents available)

**Training approach**:
1. Use diverse certificate formats from all 3 physicians
2. Train on different accrediting bodies
3. Handle different date/hour formats
4. Extract key fields:
   - Physician name
   - CME hours (total, by category)
   - Completion date
   - Course title
   - Accrediting body
   - Certificate number
   - Expiration date (if applicable)

**Test set**:
- Dalawari: ~13 certificates (2020-2022)
- Hilliard: ~25+ certificates (2020-2024)
- Sehgal: 1 certificate

### Phase 2: License Document Parsing
**Priority**: Medium (need to export Google Sheets first)

**Action required**:
1. Export license lists from Google Sheets
2. Add actual license PDFs/images
3. Train on license number extraction
4. Train on expiration date extraction
5. Train on state/board identification

### Phase 3: Publication/CV Parsing
**Priority**: Low

**Training approach**:
1. Use Perla's article list as example
2. Extract publication details (title, journal, date, authors)

## Document Statistics

### Dalawari_MD
- CME certificates: ~25 files
- Years covered: 2020-2022
- States: Pennsylvania, Florida, Illinois

### Hilliard_MD
- CME certificates: ~30 files
- Years covered: 2020-2024
- States: Pennsylvania, Florida, Nebraska
- Largest collection with most variety

### Sehgal_MD
- CME certificates: 1 large file (4.97 MB)
- Limited sample for training

### Perla
- Publication list: 1 Word document

## Next Steps

### 1. Data Preparation
- [ ] Export license lists from Google Sheets to CSV
- [ ] Organize documents by type (CME, license, publication)
- [ ] Create ground truth labels for supervised learning
- [ ] Split into train/validation/test sets (70/15/15)

### 2. LLM Training
- [ ] Fine-tune AWS Bedrock Claude model on CME certificates
- [ ] Test extraction accuracy on validation set
- [ ] Iterate on prompts and training data
- [ ] Achieve >95% accuracy on key field extraction

### 3. Testing
- [ ] Test on Dalawari documents
- [ ] Test on Hilliard documents
- [ ] Test on Sehgal documents
- [ ] Measure precision/recall for each field type

### 4. Integration
- [ ] Integrate trained model into `/api/upload` endpoint
- [ ] Add confidence scores to parsed data
- [ ] Implement human review for low-confidence extractions
- [ ] Add audit logging for all parsing operations

## Usage in CredentialMate

### Backend Endpoint
The document parser is called from:
- `backend/app/routers/upload.py` - `/api/upload` endpoint
- `backend/app/services/document_parser.py` - Document parsing service

### Test Documents
Use these files to test the upload endpoint:
```bash
# Test CME certificate parsing
curl -X POST http://localhost:8000/api/upload \
  -F "file=@.test_files/training_data/Hilliard_MD/CME info/CME 25hrs June 2025.pdf" \
  -F "document_type=cme_certificate" \
  -H "Authorization: Bearer $TOKEN"

# Test multiple CME formats
python backend/test_upload_endpoint.py --directory .test_files/training_data/Hilliard_MD/CME\ info/2024
```

## Privacy and Security

**⚠️ IMPORTANT**: These are REAL physician credentialing documents containing PHI (Protected Health Information).

### HIPAA Compliance
- [ ] Ensure `.test_files/` is in `.gitignore` (already done)
- [ ] Never commit these files to GitHub
- [ ] Limit access to authorized personnel only
- [ ] Use only in secure development environments
- [ ] Delete after testing if not needed
- [ ] Follow HIPAA minimum necessary principle
- [ ] Audit all access to these files

### Data Retention
- Keep only as long as needed for development/testing
- Consider de-identifying data for long-term retention
- Document retention policy in compliance docs

## File Count Summary

```
Dalawari_MD:    ~25 PDF files (CME certificates)
Hilliard_MD:    ~30 PDF files (CME certificates, most diverse)
Sehgal_MD:      1 PDF file (CME certificate)
Perla:          1 DOCX file (publication list)

Total:          ~57 documents for LLM training
```

## Contact

For questions about this data:
- User (project owner)
- Claude Code (backend/LLM integration)

---

**Last updated**: 2025-11-05
**Data freshness**: Current as of 2025-11-05
