# Provider Credentialing Documents Reference

**Last Updated**: 2025-11-08
**Source**: Industry research + web search (Verisys, Neolytix, NAMSS 2024 standards)
**Purpose**: Complete reference of all documents required for healthcare provider credentialing

---

## Overview

This document serves as the authoritative reference for all document types required in healthcare provider credentialing. It is organized by implementation phase and priority.

**Credentialing Timeline**: 90-150 days (3-5 months) typical
**Verification Process**: Primary source verification, NPDB query, license checks, reference verification

---

## Phase 1: Core Credentialing Documents (Current Priority)

These document categories are the focus for initial implementation in CredentialMate.

### 1. Personal Information & Identification

**Priority**: High - Required for all providers

**Documents**:
- Government-issued photo ID (Driver's License or Passport)
- Current photograph (passport-style for credentialing files)
- Personal contact information verification
- Social Security Number verification
- Date of birth verification

**CredentialMate Support**:
- ✅ Currently supported: `drivers_license` document type
- 🔲 Not yet implemented: Passport, photo verification

**Data Fields to Extract**:
- Full legal name
- Date of birth
- License/ID number
- Issue date
- Expiration date
- Address
- Photo (image)

---

### 2. Professional Licenses & Registrations

**Priority**: Critical - Cannot practice without current licenses

**Documents**:
- **State Medical License** (MD/DO/NP/PA/RN/APRN)
  - All active state licenses (wallet card AND wall certificate)
  - License number, issue date, expiration date
  - License type and status (active/inactive)
  - State of licensure

- **DEA Registration** (Drug Enforcement Administration)
  - Federal DEA certificate
  - DEA registration number
  - Schedule authorization (I-V)
  - Expiration date

- **State Controlled Substance Registration**
  - State-specific CSR certificates
  - Registration numbers
  - Expiration dates

- **NPI (National Provider Identifier)**
  - NPI number documentation
  - NPI confirmation letter
  - Type 1 (individual) or Type 2 (organization)

- **Medicare/Medicaid Provider Numbers**
  - Medicare PTAN (Provider Transaction Access Number)
  - Medicaid provider ID (state-specific)
  - PECOS enrollment confirmation

- **CLIA Certificate** (if running lab tests)
  - Certificate number
  - Laboratory type
  - Expiration date

**CredentialMate Support**:
- ✅ Currently supported: `state_license`, `dea`, `control_substance`
- 🔲 Needs enhancement: NPI, Medicare/Medicaid, CLIA

**Data Fields to Extract**:
- License/registration number
- Issuing authority (state/federal)
- License type (MD, DO, NP, PA, RN, etc.)
- Issue date
- Expiration date
- Status (active, inactive, suspended)
- Jurisdiction/state
- Specialty (if listed)

---

### 3. Board Certifications

**Priority**: High - Required for most specialties and insurance credentialing

**Documents**:
- Board certification certificate(s)
- Specialty and subspecialty certifications
- Initial certification date
- Recertification documentation
- Maintenance of Certification (MOC) compliance proof

**Issuing Organizations**:
- American Board of Medical Specialties (ABMS) - 24 specialty boards
- American Osteopathic Association (AOA)
- American Board of Physician Specialties (ABPS)
- Nursing certification boards (ANCC, AANP, etc.)

**CredentialMate Support**:
- ⚠️ Partially implemented: `board_certification` document type
- 🔲 Needs: MOC tracking, recertification alerts

**Data Fields to Extract**:
- Board name (e.g., "American Board of Internal Medicine")
- Specialty (e.g., "Internal Medicine")
- Subspecialty (e.g., "Cardiology", "Oncology")
- Certification number
- Initial certification date
- Current certification expiration date
- Recertification cycle (years)
- MOC status and completion date

---

### 4. Education & Training Documents

**Priority**: High - Required for initial credentialing, verified once

**Documents**:

**Medical/Professional Degrees**:
- Medical School Diploma (MD/DO)
- Nursing Degree (BSN, MSN, DNP)
- Physician Assistant Degree (PA, MPA)
- Undergraduate Degree (Bachelor's)
- Medical school transcripts (sometimes required)

**Graduate Medical Education (GME)**:
- **Internship Completion Certificate**
  - Program name
  - Dates attended
  - Completion status

- **Residency Completion Certificate**
  - Program name and specialty
  - Dates attended (month/year)
  - Completion status
  - Program director verification

- **Fellowship Completion Certificate**
  - Program name and subspecialty
  - Dates attended
  - Completion status
  - Additional certifications earned

**Training Verification**:
- Program director verification letters
- ACGME (Accreditation Council for Graduate Medical Education) verification
- Training program accreditation documentation

**CredentialMate Support**:
- ⚠️ Partially implemented: `diploma` document type
- 🔲 Needs: Residency certificates, fellowship certificates, training verification letters
- ✅ Fellowship detection: Smart defaults for "Training/Education" category

**Data Fields to Extract**:
- Degree/certificate type (MD, DO, BSN, etc.)
- Institution name
- Specialty/program name
- Start date
- Completion/graduation date
- Honors/special recognition
- Program director name
- Accreditation status

---

### 5. Continuing Medical Education (CME)

**Priority**: High - Required annually for license renewal and credentialing

**Documents**:
- CME certificates (individual activities)
- CME tracking logs/summaries
- Category 1 CME documentation
- State-specific CME compliance proof
- MOC (Maintenance of Certification) activity documentation
- Conference attendance certificates
- Webinar completion certificates
- Journal club participation records
- Grand rounds attendance
- Self-directed learning documentation

**State Requirements**:
- Varies by state: 20-50 hours annually (typical 25-40 hours)
- Some states require specific topics (e.g., pain management, controlled substances, ethics)
- Category 1 vs. Category 2 distinctions
- AMA PRA (Physician Recognition Award) credits

**CredentialMate Support**:
- ✅ Fully implemented: `cme` document type with parsing
- ✅ State requirements tracking: All 50 states + DC
- ✅ CME tracking dashboard ready

**Data Fields to Extract**:
- Activity title
- Provider/sponsor name
- Activity type (conference, online, live, enduring)
- Category (Clinical, Professional Development, etc.)
- Credits/hours earned
- Completion date
- Certificate number
- State applicability
- Specialty relevance

---

### 6. Insurance Credentialing Documents

**Priority**: Critical - Required to bill insurance and get paid

**Documents**:

**Payer Applications**:
- Completed credentialing application (per insurance company)
- CAQH (Council for Affordable Quality Healthcare) profile
- Insurance company-specific credentialing forms
- Provider enrollment applications
- Fee schedule agreements
- Network participation agreements
- Credentialing ID assignments

**Government Programs**:
- **Medicare Enrollment**
  - PECOS (Provider Enrollment, Chain, and Ownership System) application
  - CMS-855 forms (I for individual, B for group)
  - Medicare provider number

- **Medicaid Enrollment**
  - State-specific Medicaid applications
  - State Medicaid provider ID
  - Managed Medicaid plan credentialing

**Commercial Insurance**:
- Blue Cross Blue Shield credentialing
- UnitedHealthcare credentialing
- Aetna credentialing
- Cigna credentialing
- Humana credentialing
- Local/regional payer credentialing

**CredentialMate Support**:
- 🔲 Not yet implemented: Insurance credentialing document types
- 🔲 Future feature: CAQH integration, payer status tracking

**Data Fields to Extract**:
- Insurance company name
- Application type (initial, re-credentialing)
- Application date
- Approval date
- Credentialing ID/provider number
- Network status (in-network, out-of-network)
- Effective date
- Termination date (if applicable)
- Fee schedule tier
- Panel status (open, closed, accepting)

---

### 7. Additional Supporting Documents

**Priority**: Medium-High - Required for complete credentialing packets

**Documents**:

**Professional Biography & CV**:
- Current Curriculum Vitae (CV) with:
  - Complete chronological work history
  - No gaps in employment (month/year required)
  - All positions held with dates
  - Reason for leaving each position
- Professional biography (narrative format)
- Practice brochure (if applicable)

**Signature & Verification**:
- Signature on file (scanned signature)
- Attestation of accuracy forms
- Authorization to release information
- Consent for background checks

**Practice Information**:
- Office hours and contact information
- Practice locations and addresses
- Call coverage arrangements
- Hospital affiliations list
- After-hours contact procedures

**Compliance Attestations**:
- HIPAA compliance acknowledgment
- Anti-kickback statute attestation
- Stark Law compliance certification
- Corporate compliance program attestation
- Conflict of interest disclosure
- Financial relationships disclosure
- Ownership interest disclosure

**CredentialMate Support**:
- 🔲 Not yet implemented: CV/biography parsing
- 🔲 Not yet implemented: Attestation form tracking
- ✅ Supported: Generic "other" document type for miscellaneous documents

**Data Fields to Extract**:
- Document type/category
- Effective date
- Expiration date (if applicable)
- Attestation checkboxes/confirmations
- Signature date
- Signatory name and title

---

## Phase 2: Additional Credentialing Documents (Future Implementation)

These document categories will be implemented in subsequent phases (3-12 months).

### 8. Professional Liability Insurance & Malpractice

**Documents**:
- Current malpractice insurance certificate
- Coverage limits verification (individual/aggregate)
- Policy type (occurrence vs. claims-made)
- Tail coverage documentation
- Claims history (past 10 years)
- Malpractice claim explanations with court documents

**Data Fields**:
- Insurance carrier name
- Policy number
- Coverage type
- Coverage limits
- Effective dates
- Retroactive date
- Claims history summary

---

### 9. Work History & Employment Verification

**Documents**:
- Employment verification letters from previous employers
- Gap explanations (if employment gaps exist)
- Military discharge records (Form DD-214) if applicable
- Voluntary separation letters

**Data Fields**:
- Employer name
- Position/title
- Dates of employment (start/end)
- Full-time vs. part-time
- Reason for leaving
- Verification contact information

---

### 10. Professional References & Peer Review

**Documents**:
- Three (3) peer reference letters from healthcare providers
- Direct observation of clinical work (within past 12 months)
- Assessment of clinical competence
- Peer review evaluation results
- Quality improvement participation documentation

**Data Fields**:
- Reference name and credentials
- Reference relationship to applicant
- Observation dates
- Clinical competence assessment
- Areas of excellence/concern
- Recommendation strength

---

### 11. Health & Immunization Records

**Documents**:
- Health clearance form or attestation of good health
- Immunization records:
  - TB test/clearance
  - Hepatitis B
  - MMR (Measles, Mumps, Rubella)
  - Varicella (Chickenpox)
  - Influenza (annual)
  - COVID-19 vaccination
  - Tdap (Tetanus, Diphtheria, Pertussis)
- Physical examination (if required by facility)

**Data Fields**:
- Vaccination name
- Date administered
- Lot number
- Administering provider
- Next dose due date
- Titer results (if applicable)

---

### 12. Background Checks & Verification

**Documents**:
- Authorization forms for background checks
- Criminal background check results
- Drug screening results
- FBI fingerprint clearance
- NPDB (National Practitioner Data Bank) query
- OIG (Office of Inspector General) exclusion check
- SAM (System for Award Management) exclusion check
- State medical board disciplinary history

**Data Fields**:
- Check type
- Date performed
- Result (clear/flagged)
- Agency/vendor name
- Case numbers (if applicable)
- Explanation of findings

---

### 13. Hospital/Facility Privileges

**Documents**:
- Current hospital privileges documentation
- Admitting privileges
- Surgery privileges (if applicable)
- Emergency room privileges
- Previous privileges at other facilities
- Credentialing committee approval letters

**Data Fields**:
- Facility name
- Privilege type
- Effective date
- Expiration/renewal date
- Restrictions or limitations
- Department/service line

---

### 14. Business & Tax Documents

**Documents**:
- W-9 Form (Tax ID information)
- Federal Tax ID (EIN) or SSN
- State Tax ID
- Business license (if self-employed)
- Articles of Incorporation (if applicable)
- Professional corporation documents

**Data Fields**:
- Business name
- Tax ID (EIN/SSN)
- Entity type
- Registration date
- State of incorporation

---

### 15. Specialty-Specific Requirements

**For Advanced Practice Nurses (NPs/APRNs)**:
- RN license (current and valid)
- Advanced practice license
- Prescriptive authority documentation
- National certification (ANCC, AANP, etc.)
- Collaborative practice agreements (state-dependent)

**For Physician Assistants (PAs)**:
- PA license
- National certification (NCCPA)
- Prescriptive authority
- Supervising physician agreement

**Specialty-Specific Certifications**:
- BLS (Basic Life Support)
- ACLS (Advanced Cardiac Life Support)
- PALS (Pediatric Advanced Life Support)
- ATLS (Advanced Trauma Life Support)
- NRP (Neonatal Resuscitation Program)
- TNCC (Trauma Nursing Core Course)

---

## Document Type Mapping to CredentialMate

### Currently Supported (8 types)
1. ✅ `state_license` - State Medical License
2. ✅ `board_certification` - Board Certification (partial)
3. ✅ `cme` - CME Certificates (fully functional)
4. ✅ `dea` - DEA Registration (partial)
5. ✅ `control_substance` - Controlled Substance Registration (partial)
6. ✅ `drivers_license` - Driver's License/Government ID
7. ✅ `diploma` - Medical Diploma (partial)
8. ✅ `other` - Other/Unclassified Documents (with smart defaults for training)

### Phase 1 Enhancements Needed
- 🔲 `training_certificate` - BLS, ACLS, PALS, ATLS, etc.
- 🔲 `residency_certificate` - Residency completion
- 🔲 `fellowship_certificate` - Fellowship completion
- 🔲 `npi_documentation` - NPI verification
- 🔲 `insurance_credentialing` - Payer applications and approvals
- 🔲 `cv_biography` - Professional CV/biography
- 🔲 `attestation_form` - Compliance attestations

### Phase 2 Enhancements
- 🔲 `malpractice_insurance` - Liability insurance certificates
- 🔲 `employment_verification` - Work history verification
- 🔲 `peer_reference` - Professional reference letters
- 🔲 `immunization_record` - Vaccination records
- 🔲 `background_check` - Criminal/drug screening results
- 🔲 `hospital_privileges` - Facility privileges documentation
- 🔲 `tax_documents` - W-9, EIN, business licenses

---

## Key Statistics

- **Total Document Categories**: 15 major categories
- **Phase 1 Priority**: 7 categories (Personal ID, Licenses, Board Cert, Education, CME, Insurance, Supporting Docs)
- **Phase 2 Priority**: 8 categories (Remaining compliance and verification documents)
- **Current Implementation**: 8 document types (2 fully functional, 4 partial, 2 generic)
- **Credentialing Timeline**: 90-150 days average
- **States with CME Tracking**: All 50 states + DC
- **CME Hours Range**: 20-50 hours annually (state-dependent)

---

## References

**Industry Standards**:
- NAMSS (National Association Medical Staff Services) - 2024 Ideal Credentialing Standards
- NCQA (National Committee for Quality Assurance) - Credentialing standards
- CMS (Centers for Medicare & Medicaid Services) - Provider enrollment requirements
- The Joint Commission - Medical staff credentialing standards

**Web Resources** (Researched 2025-11-08):
- Verisys Healthcare Credentialing Documents Checklist
- Neolytix Physician Credentialing Checklist
- MediBillMD Essential Physician Credentialing Checklist
- Ambula Healthcare Physician Credentialing Checklist
- HRSA Bureau of Primary Health Care Credentialing Protocol

---

## Version History

- **v1.0** (2025-11-08): Initial documentation based on industry research and web search
  - Comprehensive list of all credentialing documents
  - Phase 1 priorities identified
  - Current CredentialMate support mapped
  - Future enhancement roadmap created

---

**Next Steps**:
1. Implement Phase 1 document type enhancements (training certificates, residency, fellowship, NPI)
2. Enhance existing partial implementations (board certification, DEA, diploma)
3. Add insurance credentialing tracking
4. Develop CV/biography parsing capabilities
5. Plan Phase 2 document type implementations (malpractice, references, immunizations)
