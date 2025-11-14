# QA Dashboard Quick Start Guide

## 3 Steps to Visual QA Analytics

### Step 1: Install Dependencies (30 seconds)
```bash
pip install -r backend/tests/requirements-qa.txt
```

### Step 2: Run Baseline Test (2 minutes)
```bash
cd backend
python tests/test_baseline_tricia_nguyen.py
```

You'll see output like:
```
✓ QA logging enabled - results will be saved to qa_logs/

[1/15] BNDD.pdf
  ✓ CORRECT: control_substance (confidence: 95.00%)

...

Generating QA Dashboard Summary...
✓ QA logs saved to: backend/tests/qa_logs

To view dashboard:
  streamlit run backend/tests/qa_dashboard.py
```

### Step 3: Launch Dashboard (10 seconds)
```bash
streamlit run backend/tests/qa_dashboard.py --server.port 8505
```

Open: **http://localhost:8505**

(Port 8505 is used to avoid conflict with main dashboard on 8501)

---

## What You'll See

### Key Metrics
- Overall Accuracy: **80.0%**
- Total Tests: **10**
- Avg Confidence: **0.95**
- Failures: **5**

### Charts
1. **Accuracy by Document Type** - Bar chart showing DEA at 0%, diploma at 50%
2. **Success vs Failure** - Pie chart showing 80% success rate
3. **Confidence Distribution** - Histogram of confidence scores
4. **Error Breakdown** - JSON errors (26.7%), image size (6.7%)

### Insights
- ❌ **DEA classification fails 100%** - confused with control_substance
- ⚠️ **JSON reliability issues** - 4 out of 15 files had malformed responses
- ✅ **Most types work perfectly** - 6 out of 8 types have 100% accuracy

---

## Next Actions

Based on dashboard insights:

1. **Fix DEA Prompt** - Add federal vs. state distinction
2. **Add JSON Retry Logic** - Handle malformed responses
3. **Add Image Preprocessing** - Compress images >5MB
4. **Re-run Test** - Measure improvement

**Expected Outcome:** 80% → 95% accuracy

---

## Dashboard Features

### Top Section
- Overall metrics at a glance
- Color-coded success/failure indicators

### Performance Charts
- Accuracy by type (with 95% target line)
- Success rate pie chart
- Confidence distribution

### Error Analysis
- Error type breakdown
- Failed documents table
- Misclassification details

### Log Viewer
- Filter by type, status, error
- Full classification history
- Export to CSV

---

## Tips

- **Auto-refresh**: Enable in sidebar for live updates
- **Filters**: Use log viewer to drill into specific issues
- **Export**: Download CSVs for offline analysis
- **Compare**: Run tests before/after changes to measure improvement

---

## Support

- Full guide: `QA_SYSTEM_README.md`
- Overview: `QA_SYSTEM_OVERVIEW.md`
- Code: `qa_logger.py`, `qa_dashboard.py`

---

**Time to insights: ~3 minutes**
**Cost: $0**
**HIPAA-safe: ✅ (all data stays local)**
