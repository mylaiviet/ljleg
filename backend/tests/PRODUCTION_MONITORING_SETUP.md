# Production Monitoring Setup Guide

**Date**: 2025-11-10
**Status**: ✅ Ready to Implement
**Effort**: 2-3 hours for full implementation

---

## Overview

Set up production monitoring to track document classification accuracy, costs, and system health in real-time.

---

## Current Monitoring Infrastructure

### Already Available ✓
1. **QA Logger** (`qa_logger.py`)
   - Logs all classification results
   - Captures confidence, reasoning, visual features
   - Writes to `PARSING_LOG.csv`

2. **Dashboard**
   - Streamlit app available
   - Command: `streamlit run qa_dashboard.py --server.port 8505`
   - Shows real-time metrics

3. **Metrics Tracking**
   - Per-type accuracy tracking
   - Processing time tracking
   - Cost calculation support

---

## Key Metrics to Track

### 1. Accuracy Metrics
| Metric | Current | Target | Check Frequency |
|--------|---------|--------|-----------------|
| **Overall Accuracy** | 85-93% | 95%+ | Daily |
| **Per-Type Accuracy** | - | >95% all types | Daily |
| **state_license** | 100% | 100% | Daily |
| **dea** | 92% | 100% | Daily |
| **controlled_substance** | 100% | 100% | Daily |
| **cme** | 92% | 98%+ | Daily |
| **other** | 85% | 90%+ | Daily |

### 2. Escalation Metrics
| Metric | Current | Target | Note |
|--------|---------|--------|------|
| **Haiku Only Rate** | 60-70% | 60-70% | Keep stable |
| **Escalation to Sonnet** | 30-40% | 30-40% | Optimal balance |
| **Failed Escalations** | <1% | <1% | Monitor for failures |

### 3. Cost Metrics
| Component | Cost | Quantity | Total |
|-----------|------|----------|-------|
| **Haiku** | $0.00080 per K input | ~500 tokens | ~$0.0004 |
| **Sonnet** | $0.003 per K input | ~1200 tokens | ~$0.0036 |
| **Blended Average** | - | 35% escalation | ~$0.0012 |
| **Target** | - | - | <$0.015 per doc |

### 4. Performance Metrics
| Metric | Current | Target | Impact |
|--------|---------|--------|--------|
| **P50 Latency** | 3-4s | <5s | User experience |
| **P95 Latency** | 5-8s | <10s | Edge cases |
| **Pattern Match Hit Rate** | 15-20% | 20-30% | Cost savings |
| **OCR Availability** | 100% | 100% | Fallback safety |

---

## Implementation Plan

### Phase 1: Create Monitoring Dashboard (30 min)
**Task**: Update `qa_dashboard.py` to include production metrics

```python
# Add these sections to qa_dashboard.py:

1. Real-time Accuracy Summary
   - Overall accuracy (last 100 docs)
   - Per-type accuracy breakdown
   - Trend (yesterday, this week, this month)

2. Escalation Analysis
   - Haiku success rate
   - Escalation rate
   - Cost breakdown

3. Performance Trends
   - P50/P95 latency over time
   - Pattern match hit rate
   - Document type distribution

4. Alerts & Thresholds
   - Alert if accuracy drops below 90%
   - Alert if escalation rate >50%
   - Alert if latency increases >10%
```

### Phase 2: Add API Metrics Endpoint (45 min)
**Task**: Create new endpoint for production metrics

```python
# Add to app/api/metrics.py:

@router.get("/metrics/classification")
async def get_classification_metrics(period: str = "last_24h"):
    """
    Get classification metrics for monitoring.

    Returns:
    - Overall accuracy
    - Per-type accuracy
    - Escalation rate
    - Processing times
    - Cost metrics
    """
    # Query PARSING_LOG.csv
    # Calculate metrics
    # Return as JSON
```

### Phase 3: Set Up Alerting (45 min)
**Task**: Create alert conditions for key metrics

```python
# New module: app/monitoring/alert_manager.py

class AlertManager:
    def check_accuracy_alert(self):
        """Alert if accuracy drops below 90%"""

    def check_cost_alert(self):
        """Alert if cost per document exceeds $0.015"""

    def check_performance_alert(self):
        """Alert if P95 latency exceeds 10s"""

    def check_escalation_alert(self):
        """Alert if escalation rate exceeds 50%"""
```

### Phase 4: Create Grafana Dashboard (45 min - Optional)
**Task**: Build Grafana dashboard for DevOps team

```yaml
# Metrics to export to Prometheus:
- document_classification_accuracy (gauge)
- document_classification_latency (histogram)
- document_classification_cost (counter)
- api_escalations (counter)
- tesseract_pattern_matches (counter)
```

---

## Quick Start: Using Existing Dashboard

### 1. Start the QA Dashboard
```bash
cd backend
streamlit run tests/qa_dashboard.py --server.port 8505
```

### 2. View Real-Time Metrics
- Navigate to `http://localhost:8505`
- See live classification results
- Monitor accuracy trends

### 3. Export Data for Analysis
```python
# From Python shell:
import pandas as pd

# Load parsing log
df = pd.read_csv('.orchestration/PARSING_LOG.csv')

# Calculate metrics
overall_accuracy = (df['parsing_status'] == 'success').sum() / len(df)
print(f"Accuracy: {overall_accuracy:.1%}")
```

---

## Recommended KPIs for Production

### Customer-Facing KPIs
1. **Accuracy by Document Type**
   - State License: 100%
   - DEA Certificate: 100%
   - Controlled Substance: 100%
   - CME: 95%+
   - Other: 85%+

2. **Processing Time**
   - P50: <4 seconds
   - P95: <8 seconds
   - Pattern-matched: <1 second

3. **Human Review Rate**
   - Target: <10% (accuracy <90% or confidence <70%)

### Operations KPIs
1. **Cost Per Document**
   - Target: <$0.015
   - Breakdown: 65% Haiku, 35% Sonnet

2. **Escalation Rate**
   - Target: 30-40%
   - Too low: Model overconfident
   - Too high: Need cheaper inference option

3. **System Health**
   - Tesseract availability: 100%
   - API availability: 99.9%
   - Error rate: <0.5%

---

## Testing the Monitoring Setup

### Step 1: Run Classification with Logging
```bash
cd backend/tests
python test_baseline_hilliard_cme.py  # Generates logs
```

### Step 2: View Metrics in Dashboard
```bash
streamlit run qa_dashboard.py --server.port 8505
```

### Step 3: Verify Metrics Captured
- Check CSV file updated: `.orchestration/PARSING_LOG.csv`
- Verify columns: `document_id`, `confidence_score`, `processing_time`
- Confirm accuracy calculation working

---

## Maintenance Schedule

### Daily (Automated)
- [ ] Calculate overall accuracy
- [ ] Check for accuracy drops
- [ ] Monitor escalation rate
- [ ] Verify Tesseract availability

### Weekly (Manual Review)
- [ ] Review per-type accuracy
- [ ] Check cost trends
- [ ] Identify patterns in misclassifications
- [ ] Assess human review workload

### Monthly (Strategic)
- [ ] Review 30-day trends
- [ ] Compare to targets
- [ ] Plan improvements
- [ ] Cost optimization review

---

## Troubleshooting

### Dashboard Not Showing Data
1. Check if QA logger is enabled
2. Verify CSV file exists: `.orchestration/PARSING_LOG.csv`
3. Confirm Streamlit dependencies installed: `pip install streamlit pandas`

### Metrics Look Wrong
1. Check CSV for recent entries
2. Verify document types in logs
3. Confirm confidence scores are 0-1 range

### Cost Tracking Inaccurate
1. Verify API usage logs
2. Check Bedrock pricing for region
3. Confirm escalation ratio (should be ~35%)

---

## Phase 2+ Enhancements

### Post-Production (Future Sprints)
1. **Database Integration**
   - Move from CSV to PostgreSQL
   - Enable real-time queries
   - Support archival

2. **ML Model Improvements**
   - A/B test new prompts
   - Track accuracy improvements
   - Cost optimization experiments

3. **Advanced Analytics**
   - Confusion matrix tracking
   - Per-provider accuracy
   - Seasonal trend analysis

4. **Integration**
   - Slack alerts for issues
   - Email digests for stakeholders
   - API for external dashboards

---

## Success Criteria

✅ **Monitoring is effective when:**
1. Daily accuracy metric available in <5 seconds
2. Alerts trigger within 1 hour of issue
3. Cost tracking accurate within 5%
4. Dashboard loading in <2 seconds
5. Team uses data for decision-making

✅ **Phase 1 Complete When:**
- Dashboard displays real-time metrics
- Accuracy trending is available
- No manual calculation needed
- Team trained on usage

---

## Files to Create/Modify

### Create
- [ ] `app/monitoring/alert_manager.py` - Alert logic
- [ ] `app/api/metrics.py` - Metrics endpoint
- [ ] `dashboard/production_dashboard.py` - Enhanced UI

### Modify
- [ ] `tests/qa_dashboard.py` - Add production metrics
- [ ] `.env` - Add monitoring configuration
- [ ] `docker-compose.yml` - Add Prometheus (optional)

---

**Status**: Ready for implementation
**Priority**: High (essential for production deployment)
**Next**: Review and approve implementation plan

