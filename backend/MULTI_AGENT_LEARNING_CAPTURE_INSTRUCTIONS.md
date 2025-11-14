# Multi-Agent Learning Capture Instructions

## Purpose
This document provides instructions for **Cursor AI** and **ChatGPT Codex** to run the learning capture system in parallel with Claude Code, building a comprehensive knowledge base of document parsing edge cases.

## Baseline Fixes (Claude Code - 2025-11-06)

Before running learning capture, these three critical fixes have been implemented:

1. **field_confidence None → 0.0 conversion** (document_parser.py lines 895-906)
   - AI sometimes returns None for field_confidence values
   - Fixed by converting None to 0.0 in data cleaning layer

2. **Image preprocessing for files > 5MB** (image_preprocessing.py)
   - AWS Bedrock has 5MB limit
   - Comprehensive pipeline: denoise, sharpen, contrast, brightness, smart compression
   - Handles phone photos, WhatsApp compression, OneNote exports

3. **Multiple JSON objects handling** (document_parser.py lines 845-903)
   - CME PDFs may contain multiple activities
   - AI returns multiple JSON objects instead of one
   - Fixed by extracting all objects and returning first with warning

## Learning Capture Script

Location: `backend/capture_parsing_learnings.py`

### Features:
- Processes documents and captures structured learnings
- Detects edge cases, data quality issues, parsing challenges
- Outputs JSON for sharing between agents
- Supports multiple agents (claude_code, cursor_ai, codex)
- Rate limiting (3-second delays to avoid throttling)

### What it captures:
1. **Edge Cases**:
   - Multiple activities in one document
   - Sparse optional fields
   - Low field confidence (<0.7)
   - Document type mismatches

2. **Data Quality Issues**:
   - Very short titles (<10 chars)
   - Zero credits (likely missing data)
   - Missing or generic providers

3. **Parsing Challenges**:
   - Multiple JSON objects
   - field_confidence validation errors
   - Image size limits
   - Schema validation errors
   - Unknown errors

4. **AI Analysis**:
   - Reasoning from AI
   - Field confidence scores
   - Parsed data summary

---

## Instructions for Cursor AI

### Task: Process frontend-related documents
These are documents that might have UI/UX implications or require frontend adjustments.

### Command:
```bash
cd backend
python capture_parsing_learnings.py \
    --documents-dir "C:\Users\mylai\OneDrive - Delightful Healthcare\CredentialMate\.test_files" \
    --output learnings_cursor.json \
    --agent-name cursor_ai
```

### What to focus on:
- UI/UX implications of edge cases
- How parsing failures affect user experience
- What error messages should be shown to users
- What preview/validation UI is needed
- Document upload workflow improvements

### Output File:
`backend/learnings_cursor.json`

### Expected Format:
```json
{
  "metadata": {
    "agent_name": "cursor_ai",
    "timestamp": "2025-11-06T...",
    "total_documents": 15,
    "successful_parses": 14,
    "failed_parses": 1
  },
  "learnings": [
    {
      "filename": "example.pdf",
      "parsing_result": {
        "success": true,
        "confidence_score": 0.95
      },
      "learnings": {
        "edge_cases": [...],
        "data_quality_issues": [...],
        "parsing_challenges": [...]
      }
    }
  ]
}
```

---

## Instructions for ChatGPT Codex

### Task: Process training data documents (3 providers, ~57 documents)

These documents are for training data and testing at scale across multiple providers.

### Provider 1: Dalawari MD
```bash
cd backend
python capture_parsing_learnings.py \
    --documents-dir "C:\Users\mylai\OneDrive - Delightful Healthcare\CredentialMate\.test_files\training_data\dalawari" \
    --output learnings_codex_dalawari.json \
    --agent-name codex \
    --file-pattern "*.pdf"
```

### Provider 2: Hilliard MD
```bash
cd backend
python capture_parsing_learnings.py \
    --documents-dir "C:\Users\mylai\OneDrive - Delightful Healthcare\CredentialMate\.test_files\training_data\hilliard" \
    --output learnings_codex_hilliard.json \
    --agent-name codex \
    --file-pattern "*.pdf"
```

### Provider 3: Sehgal MD
```bash
cd backend
python capture_parsing_learnings.py \
    --documents-dir "C:\Users\mylai\OneDrive - Delightful Healthcare\CredentialMate\.test_files\training_data\sehgal" \
    --output learnings_codex_sehgal.json \
    --agent-name codex \
    --file-pattern "*.pdf"
```

### What to focus on:
- Patterns across multiple providers
- Statistical analysis of edge cases
- Common failure modes
- Data normalization needs
- Provider-specific quirks

### Output Files:
- `backend/learnings_codex_dalawari.json`
- `backend/learnings_codex_hilliard.json`
- `backend/learnings_codex_sehgal.json`

---

## Parallel Execution Strategy

### Timing (to avoid rate limits):
1. **Claude Code**: Start immediately (already running)
2. **Cursor AI**: Start 5 minutes after Claude Code starts
3. **Codex - Dalawari**: Start 10 minutes after Claude Code
4. **Codex - Hilliard**: Start immediately after Dalawari completes
5. **Codex - Sehgal**: Start immediately after Hilliard completes

### Rate Limiting:
- Each document has 3-second delay
- AWS Bedrock limits: ~10 requests/minute per agent
- Stagger agent starts to avoid conflicts

---

## After Learning Capture Completes

### 1. Aggregate Learnings
Collect all JSON outputs:
- `learnings_baseline_claude.json` (Claude Code)
- `learnings_cursor.json` (Cursor AI)
- `learnings_codex_dalawari.json` (Codex)
- `learnings_codex_hilliard.json` (Codex)
- `learnings_codex_sehgal.json` (Codex)

### 2. Analyze Patterns
Look for:
- Most common edge cases
- Most common data quality issues
- Most common parsing challenges
- Patterns across providers
- Document type distributions

### 3. Prioritize Fixes
Based on:
- Frequency (how often does this occur?)
- Impact (how badly does it affect users?)
- Complexity (how hard is it to fix?)

### 4. Document Long-Term Improvements
Update these files:
- `.orchestration/ISSUES_LOG.md` - Known issues
- `.orchestration/KNOWLEDGE_BASE.md` - Patterns learned
- `docs/planning/PARSER_IMPROVEMENTS.md` - Roadmap

---

## Expected Timeline

### Claude Code (15 files):
- Start: Immediately
- Duration: ~60 seconds (15 files × 3 sec + processing)
- Output: `learnings_baseline_claude.json`

### Cursor AI (15 files):
- Start: After 5-minute wait
- Duration: ~60 seconds
- Output: `learnings_cursor.json`

### Codex (57 files across 3 providers):
- Start: After 10-minute wait
- Duration: ~180 seconds per provider (20 files × 3 sec + processing)
- Total: ~9 minutes
- Outputs: 3 JSON files

### Total Time: ~15 minutes for all agents in parallel

---

## Success Criteria

✅ All agents complete without throttling errors
✅ All JSON outputs generated
✅ Learnings captured for all documents (success and failure)
✅ Edge cases categorized consistently
✅ Data ready for aggregation and analysis

---

## Notes

- **DO NOT FIX ISSUES**: The goal is to capture learnings, not fix problems
- **USE BASELINE FIXES**: All three critical fixes should be in place
- **RATE LIMITING**: Respect 3-second delays to avoid throttling
- **STAGGER STARTS**: Wait appropriate time before starting to avoid conflicts
- **COMPLETE LOGS**: Capture full stdout/stderr for debugging

---

## Contact

If you encounter issues:
1. Check AWS credentials (`.env` file)
2. Check rate limiting (add longer delays if needed)
3. Check file paths (Windows vs Linux)
4. Ask Claude Code for help

**Claude Code created this system on 2025-11-06**
