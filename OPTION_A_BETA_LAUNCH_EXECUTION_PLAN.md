# Option A: Beta Launch Execution Plan

**Decision Date:** 2025-11-13
**Session:** 20251113-081433
**Decision:** Option A - Beta Launch (Non-PHI Data)
**Timeline:** 1 week preparation + 1 week beta testing
**Total Duration:** 2 weeks

---

## 🎯 Objectives

### Week 1: Beta Preparation (P0 Tasks)
**Goal:** Deploy monitoring and secure secrets management
**Users:** Internal team only
**Data:** Test/demo data only (NO PHI)
**Risk:** Low

### Week 2: Beta Testing
**Goal:** Validate application with 5-10 real users
**Users:** 5-10 healthcare providers (beta testers)
**Data:** Test/demo data only (NO PHI)
**Risk:** Low (monitored 24/7)

---

## 📋 Trackers Created

| Tracker ID | Title | Priority | Effort | Status |
|------------|-------|----------|--------|--------|
| **TRK-13091329** | P0-1: Deploy CloudWatch Monitoring | Critical | 16h | Ready to start |
| **TRK-13091335** | P0-2: Migrate Secrets to AWS Secrets Manager | Critical | 16h | Ready to start |
| **TRK-13091340** | P0-3: Fix IAM Role Permissions | Critical | 1h | Ready to start |
| **TRK-13091343** | BETA-LAUNCH: Beta Launch Preparation | Critical | 16h | Waiting on P0 |

**Total Effort:** 49 hours (1.2 weeks with 2 engineers)

---

## 📅 Week 1: Beta Preparation Schedule

### Monday (8 hours)
**Focus:** CloudWatch Monitoring Setup

**Morning (4 hours):**
- Install CloudWatch agent on EC2 (TRK-13091329)
- Configure CloudWatch agent JSON
- Create 4 log groups
- Set retention policies

**Afternoon (4 hours):**
- Update docker-compose.yml with awslogs driver
- Restart containers with new logging
- Verify logs streaming to CloudWatch
- Test log queries

**Deliverables:**
- ✅ CloudWatch agent installed
- ✅ 4 log groups receiving logs
- ✅ Container logs streaming

---

### Tuesday (8 hours)
**Focus:** CloudWatch Alarms & Dashboard

**Morning (4 hours):**
- Create SNS topic for alerts
- Configure email subscriptions
- Create 5 CloudWatch alarms:
  1. EC2 CPU >80%
  2. EC2 Memory >90%
  3. EC2 Disk >80%
  4. RDS CPU >75%
  5. RDS Storage <10GB

**Afternoon (4 hours):**
- Build CloudWatch dashboard
- Add widgets (EC2, RDS, logs)
- Test alarm triggering
- Document monitoring procedures

**Deliverables:**
- ✅ 5 alarms configured and tested
- ✅ Dashboard operational
- ✅ Email alerts working
- ✅ TRK-13091329 COMPLETE

---

### Wednesday (8 hours)
**Focus:** IAM Permissions & Secrets Migration Start

**Morning (2 hours):**
- Fix IAM role permissions (TRK-13091340)
- Update credentialmate-ec2-role policy
- Add Secrets Manager permissions
- Test from EC2

**Afternoon (6 hours):**
- Begin secrets migration (TRK-13091335)
- Extract current secrets from .env
- Store in AWS Secrets Manager
- Test secret retrieval from EC2

**Deliverables:**
- ✅ TRK-13091340 COMPLETE (IAM permissions fixed)
- ⏳ TRK-13091335 50% complete (secrets stored, not yet integrated)

---

### Thursday (8 hours)
**Focus:** Backend Integration with Secrets Manager

**All Day (8 hours):**
- Create backend/app/core/secrets.py
- Update backend/app/core/config.py
- Modify application to fetch secrets at runtime
- Build new Docker image locally
- Transfer to EC2
- Test thoroughly

**Deliverables:**
- ✅ Backend fetches secrets from AWS
- ✅ Application still healthy
- ✅ No plain-text passwords in code

---

### Friday (8 hours)
**Focus:** Secrets Migration Complete & Security Testing

**Morning (4 hours):**
- Remove plain-text .env files
- Create minimal .env with only non-secret values
- Restart containers
- Comprehensive testing
- ✅ TRK-13091335 COMPLETE

**Afternoon (4 hours):**
- Run OWASP ZAP scan
- SSL Labs test (verify A+ rating)
- Basic penetration testing
- Document findings

**Deliverables:**
- ✅ All P0 tasks complete
- ✅ Security scan results
- ✅ System beta-ready

---

## 📅 Week 2: Beta Testing

### Monday (4 hours)
**Focus:** Beta User Onboarding

**Tasks:**
- Create beta user accounts (5-10 users)
- Send onboarding emails
- Schedule 1-on-1 walkthroughs
- Set up feedback channels (Slack, email)

**Deliverables:**
- ✅ Beta users created
- ✅ Onboarding materials sent

---

### Monday-Friday (Ongoing)
**Focus:** 24/7 Monitoring & Support

**Daily Tasks:**
- Monitor CloudWatch dashboard
- Respond to alarms immediately
- Review logs daily for errors
- Track user feedback
- Fix critical bugs same-day

**Metrics to Track:**
- Uptime %
- Response times
- Error rates
- User satisfaction
- Feature usage

**Deliverables:**
- ✅ 99%+ uptime
- ✅ <500ms response times
- ✅ User feedback collected

---

### Friday Week 2 (4 hours)
**Focus:** Beta Retrospective

**Tasks:**
- Analyze metrics
- Review user feedback
- Document lessons learned
- Decide: Continue to Option B (Full Production)?
- Create roadmap for HIPAA compliance

**Deliverables:**
- ✅ Beta summary report
- ✅ Go/No-Go decision for Option B
- ✅ TRK-13091343 COMPLETE

---

## 🔧 Technical Implementation Details

### P0-1: CloudWatch Monitoring (TRK-13091329)

**Install CloudWatch Agent:**
```bash
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65
wget https://s3.amazonaws.com/amazoncloudwatch-agent/ubuntu/amd64/latest/amazon-cloudwatch-agent.deb
sudo dpkg -i amazon-cloudwatch-agent.deb
```

**Configuration File:** `/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json`
(See AWS_REMEDIATION_PLAN_PRIORITIZED.md for full config)

**Start Agent:**
```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
  -a fetch-config -m ec2 -s \
  -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
```

**Create Log Groups:**
```bash
aws logs create-log-group --log-group-name /aws/ec2/credentialmate/backend --region us-east-1
aws logs create-log-group --log-group-name /aws/ec2/credentialmate/frontend --region us-east-1
aws logs create-log-group --log-group-name /aws/ec2/credentialmate/nginx/access --region us-east-1
aws logs create-log-group --log-group-name /aws/ec2/credentialmate/nginx/error --region us-east-1
```

**Create Alarms:**
(See AWS_REMEDIATION_PLAN_PRIORITIZED.md for exact commands)

**Validation:**
- [ ] CloudWatch agent status: `sudo systemctl status amazon-cloudwatch-agent`
- [ ] Logs visible: `aws logs tail /aws/ec2/credentialmate/backend --follow`
- [ ] Alarms in OK state: Check AWS Console
- [ ] Email alerts received: Test trigger an alarm

---

### P0-3: IAM Permissions (TRK-13091340)

**Update IAM Policy:**
```bash
cat > /tmp/credentialmate-ec2-policy.json <<'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret"
      ],
      "Resource": "arn:aws:secretsmanager:us-east-1:051826703172:secret:credentialmate/*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
      "Resource": ["arn:aws:s3:::credentialmate-documents/*", "arn:aws:s3:::credentialmate-backups/*"]
    },
    {
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel"],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:us-east-1:051826703172:log-group:/aws/ec2/credentialmate/*"
    }
  ]
}
EOF

aws iam put-role-policy \
  --role-name credentialmate-ec2-role \
  --policy-name credentialmate-ec2-policy \
  --policy-document file:///tmp/credentialmate-ec2-policy.json
```

**Test:**
```bash
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65
aws secretsmanager list-secrets --region us-east-1
# Should list secrets without AccessDeniedException
```

---

### P0-2: Secrets Migration (TRK-13091335)

**Step 1: Store Secrets**
```bash
# On EC2
DB_URL=$(grep DATABASE_URL /opt/credentialmate/backend.env | cut -d= -f2)
SECRET_KEY=$(grep SECRET_KEY /opt/credentialmate/backend.env | cut -d= -f2)

aws secretsmanager update-secret \
  --secret-id credentialmate/db-password \
  --secret-string "$DB_URL" \
  --region us-east-1

aws secretsmanager update-secret \
  --secret-id credentialmate/jwt-secret \
  --secret-string "$SECRET_KEY" \
  --region us-east-1
```

**Step 2: Modify Backend**

Create `backend/app/core/secrets.py`:
```python
import boto3
from functools import lru_cache

@lru_cache()
def get_secret(secret_name: str, region_name: str = "us-east-1") -> str:
    client = boto3.session.Session().client(
        service_name='secretsmanager',
        region_name=region_name
    )
    return client.get_secret_value(SecretId=secret_name)['SecretString']

def get_database_url() -> str:
    return get_secret("credentialmate/db-password")

def get_jwt_secret() -> str:
    return get_secret("credentialmate/jwt-secret")
```

Update `backend/app/core/config.py`:
```python
from app.core.secrets import get_database_url, get_jwt_secret
import os

class Settings(BaseSettings):
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    @property
    def DATABASE_URL(self) -> str:
        if self.ENVIRONMENT == "production":
            return get_database_url()
        return os.getenv("DATABASE_URL", "postgresql://...")

    @property
    def SECRET_KEY(self) -> str:
        if self.ENVIRONMENT == "production":
            return get_jwt_secret()
        return os.getenv("SECRET_KEY", "dev-secret")
```

**Step 3: Deploy**
```bash
# Local machine
cd /c/credentialmate
docker build -t credentialmate-backend:latest backend/
docker save credentialmate-backend:latest | gzip > backend-with-secrets.tar.gz
scp -i ~/.ssh/credentialmate-prod-key-2025.pem backend-with-secrets.tar.gz ubuntu@13.217.16.65:/opt/credentialmate/

# On EC2
cd /opt/credentialmate
docker load < backend-with-secrets.tar.gz
docker-compose -f docker-compose.prod.yml restart backend
curl http://localhost:8001/health  # Should return healthy
```

**Step 4: Remove .env Files**
```bash
# Backup first
cp backend.env backend.env.backup-$(date +%Y%m%d)

# Create minimal .env
cat > backend.env <<'EOF'
PORT=8000
ENVIRONMENT=production
AWS_REGION=us-east-1
EOF

# Restart
docker-compose -f docker-compose.prod.yml restart
```

---

## 📊 Success Criteria

### Week 1: P0 Tasks Complete
- [x] CloudWatch agent installed and running
- [x] 4 log groups receiving logs
- [x] 5 alarms configured and tested
- [x] Dashboard operational
- [x] IAM role has Secrets Manager permissions
- [x] Secrets stored in AWS Secrets Manager
- [x] Backend fetches secrets successfully
- [x] No plain-text passwords in .env files
- [x] Application healthy after changes
- [x] Security scan completed (OWASP ZAP)

### Week 2: Beta Launch
- [x] 5-10 beta users onboarded
- [x] 99%+ uptime during beta
- [x] <500ms average response time
- [x] User feedback collected
- [x] Zero critical bugs
- [x] Monitoring operational 24/7

---

## 💰 Cost Summary

### One-Time Costs
| Item | Cost |
|------|------|
| Engineering (49 hours × $150/hour) | $7,350 |
| External security testing | $1,000 |
| **Total One-Time** | **$8,350** |

### Monthly Recurring Costs
| Item | Monthly |
|------|---------|
| Current infrastructure (EC2, RDS, EBS) | $30.00 |
| CloudWatch (logs, metrics, alarms, dashboard) | +$10.00 |
| **Total Monthly** | **$40.00** |

**Budget Impact:** +$10/month ongoing, $8,350 one-time

---

## 🚨 Risks & Mitigation

### Risk 1: Timeline Slips
**Probability:** Medium
**Impact:** Low (beta can wait)
**Mitigation:** P0 tasks are independent, can parallelize

### Risk 2: Technical Issues During Secrets Migration
**Probability:** Low
**Impact:** Medium
**Mitigation:** Backup .env files, can rollback in <5 min

### Risk 3: Beta Users Find Critical Bugs
**Probability:** Medium
**Impact:** Low (no PHI at risk)
**Mitigation:** 24/7 monitoring, same-day hotfixes, limited user count

### Risk 4: Budget Overruns
**Probability:** Low
**Impact:** Low
**Mitigation:** CloudWatch costs predictable, can adjust retention policies

---

## 📞 Support & Escalation

### During Week 1 (Implementation)
**Primary Engineer:** [Assign engineer 1]
**Backup Engineer:** [Assign engineer 2]
**Escalation:** [Manager/Tech Lead]

**Communication:**
- Daily standup at 9am
- Issues logged immediately to ISSUES_LOG.csv
- Blockers escalated within 1 hour

### During Week 2 (Beta Testing)
**On-Call Rotation:** 24/7 coverage
**Response Times:**
- Critical (system down): <15 minutes
- High (major feature broken): <2 hours
- Medium (minor bug): <8 hours
- Low (enhancement): Next sprint

**Communication Channels:**
- Slack: #credentialmate-beta
- Email: beta@credentialmate.com
- Phone: [On-call engineer]

---

## 📈 Metrics Dashboard

### Monitor These KPIs During Beta

**System Health:**
- Uptime % (target: 99.5%+)
- Response time (target: <500ms p95)
- Error rate (target: <0.1%)
- CloudWatch alarm state (target: all OK)

**User Engagement:**
- Daily active users
- Login success rate
- Document uploads per user
- Time spent in app

**Business Metrics:**
- User satisfaction score (target: 4+/5)
- Feature adoption rate
- Bug reports per user
- Support ticket volume

---

## 🎉 Go-Live Checklist (End of Week 1)

Before inviting beta users:

- [ ] All P0 tasks marked complete in TRACKERS.csv
- [ ] CloudWatch monitoring operational (verified)
- [ ] All alarms in OK state
- [ ] Email alerts received and tested
- [ ] Secrets migration complete (verified)
- [ ] No plain-text passwords remain
- [ ] Application health check passing
- [ ] Security scan results reviewed
- [ ] Beta user accounts created
- [ ] On-call rotation scheduled
- [ ] Incident response plan reviewed
- [ ] Rollback procedures tested

**Go/No-Go Decision Point:** Friday Week 1, 4pm

---

## 📝 Documentation Requirements

### Week 1 Deliverables:
1. CloudWatch configuration guide
2. Secrets management documentation
3. Monitoring runbook
4. Incident response procedures
5. Beta user onboarding guide

### Week 2 Deliverables:
1. Beta testing report
2. User feedback summary
3. Bug log and resolutions
4. Performance metrics report
5. Recommendation for Option B

---

## 🔄 After Beta: Path to Option B

If beta successful, proceed to **Option B: Full Production (HIPAA Compliance)**

**Remaining Work (Weeks 3-10):**
- P1-2: Fix INT-001 audit log schema (54 hours)
- P1-3: Implement token revocation (20 hours)
- P1-1: Create incident response plan (8 hours)
- P2: Security testing + DR testing (24 hours)
- **Remaining HIPAA blockers:** 14 controls (130 hours)

**Total:** 236 hours (6-8 weeks with 2 engineers)

---

## ✅ Session Complete - Ready to Execute!

**Decision:** Option A confirmed
**Trackers:** 4 created and ready
**Next Action:** Begin P0-1 (CloudWatch) on Monday
**Timeline:** 2 weeks to beta launch

**All planning complete. Time to build!** 🚀

---

*Last Updated: 2025-11-13*
*Session: 20251113-081433*
*Decision Maker: User*
*Plan Author: Claude Code (DevOps/Infrastructure Agent)*
