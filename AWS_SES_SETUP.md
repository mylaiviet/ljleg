# AWS SES Setup Guide for CredentialMate

**Initiative:** NOTIF-001 - Email & Notification Infrastructure
**Task:** P1-T2 - AWS SES Configuration & Verification
**HIPAA Compliance:** 45 CFR 164.312(e)(1) - Transmission Security (TLS 1.2+)
**Last Updated:** 2025-11-11

---

## Overview

This guide walks through configuring AWS Simple Email Service (SES) for CredentialMate's notification system. AWS SES provides reliable, scalable, and HIPAA-compliant email delivery with built-in bounce and complaint handling.

### Why AWS SES?

- **HIPAA Compliance**: TLS 1.2+ encryption in transit, BAA available
- **Reliability**: 99.9% SLA, automatic retry and bounce handling
- **Scalability**: 14 emails/second default (can be increased)
- **Cost-Effective**: $0.10 per 1,000 emails
- **Integration**: Native boto3 SDK support for Python

---

## Prerequisites

Before starting, ensure you have:

1. ✅ AWS account with IAM user access
2. ✅ Domain name (e.g., `credentialmate.com`)
3. ✅ DNS management access (Route 53, Cloudflare, etc.)
4. ✅ AWS CLI installed and configured (optional but recommended)
5. ✅ Backend environment variables access (`.env` file)

---

## Step 1: AWS SES Account Setup

### 1.1 Create IAM User for SES

Create a dedicated IAM user with SES permissions to follow principle of least privilege:

1. **Log into AWS Console** → IAM → Users → Add users
2. **User name**: `credentialmate-ses-user`
3. **Access type**: Programmatic access (Access key ID + Secret access key)
4. **Attach policies**:
   - `AmazonSESFullAccess` (for initial setup)
   - Custom policy for production (see below)

**Production IAM Policy (Recommended):**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ses:SendEmail",
        "ses:SendRawEmail",
        "ses:GetSendQuota",
        "ses:GetSendStatistics",
        "ses:ListIdentities",
        "ses:GetIdentityVerificationAttributes"
      ],
      "Resource": "*"
    }
  ]
}
```

5. **Download credentials**: Save the Access Key ID and Secret Access Key securely
6. **Add to `.env`**:
   ```bash
   AWS_ACCESS_KEY_ID=AKIA...
   AWS_SECRET_ACCESS_KEY=...
   AWS_SES_REGION=us-east-1
   ```

---

## Step 2: Domain Verification

AWS SES requires domain verification to prove you own the sending domain.

### 2.1 Add Domain Identity

1. **AWS Console** → Amazon SES → Configuration → Verified identities
2. **Create identity** → Domain
3. **Domain**: `credentialmate.com`
4. **DKIM signing**: ✅ Enable (provides email authentication)
5. **Custom MAIL FROM domain**: (Optional) `mail.credentialmate.com`
6. **Click "Create identity"**

### 2.2 Add DNS Records

AWS will provide DNS records to add to your domain. You must add these records to verify ownership:

#### DKIM Records (3 CNAME records)

Example records (your actual values will differ):

```
Type: CNAME
Name: abc123._domainkey.credentialmate.com
Value: abc123.dkim.amazonses.com
```

```
Type: CNAME
Name: def456._domainkey.credentialmate.com
Value: def456.dkim.amazonses.com
```

```
Type: CNAME
Name: ghi789._domainkey.credentialmate.com
Value: ghi789.dkim.amazonses.com
```

#### SPF Record (TXT record)

```
Type: TXT
Name: credentialmate.com
Value: v=spf1 include:amazonses.com ~all
```

**Note:** If you already have an SPF record, merge it:
```
v=spf1 include:existing-spf.com include:amazonses.com ~all
```

#### DMARC Record (TXT record - recommended)

```
Type: TXT
Name: _dmarc.credentialmate.com
Value: v=DMARC1; p=quarantine; rua=mailto:dmarc-reports@credentialmate.com
```

**DMARC Policy Levels:**
- `p=none` - Monitor only (good for testing)
- `p=quarantine` - Send to spam if DMARC fails (recommended)
- `p=reject` - Reject emails if DMARC fails (most strict)

### 2.3 Verify DNS Propagation

DNS records can take **15 minutes to 48 hours** to propagate. Check status:

**AWS Console:**
- Go to SES → Verified identities → `credentialmate.com`
- Status should show: ✅ **Verified** (green checkmark)

**Command Line:**
```bash
# Check DKIM records
nslookup -type=CNAME abc123._domainkey.credentialmate.com

# Check SPF record
nslookup -type=TXT credentialmate.com

# Check DMARC record
nslookup -type=TXT _dmarc.credentialmate.com
```

---

## Step 3: Exit Sandbox Mode (Production Access)

By default, AWS SES starts in **Sandbox Mode** with limitations:
- ❌ Can only send to verified email addresses
- ❌ Maximum 200 emails per 24 hours
- ❌ Maximum 1 email per second

### 3.1 Request Production Access

1. **AWS Console** → Amazon SES → Account dashboard
2. **Click "Request production access"**
3. **Fill out the form:**

   **Use case description (example):**
   ```
   CredentialMate is a healthcare provider credentialing management platform that
   helps physicians track medical license expirations and CME requirements. We need
   to send transactional email notifications for:

   - License expiration alerts (30-90 days before expiration)
   - CME deadline reminders (60-90 days before state deadlines)
   - Compliance status changes

   All emails are opt-in and include unsubscribe links. Expected volume: 1,000-5,000
   emails/month. We have implemented bounce and complaint handling per AWS best practices.

   This is a HIPAA-compliant application with PHI protection (no PHI in email subject
   lines or preview text).
   ```

   **Mailing list information:**
   - Email address: `noreply@credentialmate.com`
   - Website URL: `https://credentialmate.com`
   - Use case type: **Transactional**

   **Bounce and complaint handling:**
   ```
   We have implemented:
   - Automated bounce handling (mark emails as undeliverable)
   - Complaint handling (unsubscribe on first complaint)
   - SNS notifications for bounces and complaints
   - Audit logging for all email events
   ```

4. **Submit request**

### 3.2 Wait for Approval

- **Typical approval time**: 24-48 hours (can be up to 5 business days)
- **Check status**: SES → Account dashboard → Sending statistics
- **Approval notification**: You'll receive an email when approved

### 3.3 Production Limits

Once approved, your limits will increase:
- ✅ Send to any email address
- ✅ 50,000 emails per 24 hours (can request increase)
- ✅ 14 emails per second (can request increase)

---

## Step 4: Configuration Set (Optional but Recommended)

Configuration sets provide detailed tracking of email delivery, bounces, and complaints.

### 4.1 Create Configuration Set

1. **AWS Console** → Amazon SES → Configuration sets → Create set
2. **Configuration set name**: `credentialmate-production`
3. **Event destinations**:
   - ✅ **Sends** - Track successful sends
   - ✅ **Deliveries** - Track successful deliveries
   - ✅ **Bounces** - Track bounced emails
   - ✅ **Complaints** - Track spam complaints
   - ✅ **Opens** - Track email opens (optional)
   - ✅ **Clicks** - Track link clicks (optional)

4. **Destination type**:
   - **CloudWatch** (for metrics and dashboards)
   - **SNS** (for real-time notifications)
   - **Kinesis Firehose** (for long-term storage)

### 4.2 Recommended Setup: SNS + CloudWatch

**SNS Topics for Real-Time Alerts:**

Create SNS topics for critical events:
```bash
# Bounces
aws sns create-topic --name ses-bounces-credentialmate

# Complaints
aws sns create-topic --name ses-complaints-credentialmate
```

Subscribe your backend webhook endpoint:
```bash
aws sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:123456789:ses-bounces-credentialmate \
  --protocol https \
  --notification-endpoint https://api.credentialmate.com/webhooks/ses/bounce
```

**CloudWatch for Metrics:**
- Automatic dashboards for send rate, bounce rate, complaint rate
- Set alarms for high bounce rates (>5%) or complaint rates (>0.1%)

### 4.3 Update Environment Variables

```bash
AWS_SES_CONFIGURATION_SET=credentialmate-production
```

---

## Step 5: Verify Email Address (for Testing)

While in Sandbox Mode, add individual email addresses for testing:

1. **AWS Console** → Amazon SES → Verified identities → Create identity
2. **Identity type**: Email address
3. **Email address**: `your-test-email@example.com`
4. **Click "Create identity"**
5. **Check inbox** for verification email from AWS
6. **Click verification link**

---

## Step 6: Test Email Sending

### 6.1 Test via AWS Console

1. **AWS Console** → Amazon SES → Verified identities → `credentialmate.com`
2. **Send test email** tab
3. **From address**: `noreply@credentialmate.com`
4. **To address**: (verified email if in Sandbox)
5. **Subject**: `Test Email from CredentialMate`
6. **Body**: `This is a test email to verify SES configuration.`
7. **Click "Send test email"**

### 6.2 Test via AWS CLI

```bash
aws ses send-email \
  --from noreply@credentialmate.com \
  --destination ToAddresses=your-email@example.com \
  --message Subject={Data="Test Email",Charset=utf8},Body={Text={Data="Test content",Charset=utf8}} \
  --region us-east-1
```

### 6.3 Test via Python (boto3)

```python
import boto3
from botocore.exceptions import ClientError

ses_client = boto3.client('ses', region_name='us-east-1')

try:
    response = ses_client.send_email(
        Source='noreply@credentialmate.com',
        Destination={'ToAddresses': ['your-email@example.com']},
        Message={
            'Subject': {'Data': 'Test Email from CredentialMate'},
            'Body': {'Text': {'Data': 'This is a test email.'}}
        }
    )
    print(f"Email sent! Message ID: {response['MessageId']}")
except ClientError as e:
    print(f"Error: {e.response['Error']['Message']}")
```

---

## Step 7: Environment Configuration

Update `backend/.env` with your SES configuration:

```bash
# AWS SES Configuration
AWS_SES_REGION=us-east-1
AWS_SES_FROM_EMAIL=noreply@credentialmate.com
AWS_SES_FROM_NAME=CredentialMate
AWS_SES_REPLY_TO=support@credentialmate.com
AWS_SES_CONFIGURATION_SET=credentialmate-production
AWS_SES_RATE_LIMIT=14

# Email Feature Flags
EMAIL_ENABLED=true
EMAIL_PROVIDER=aws_ses
EMAIL_RETRY_ATTEMPTS=3
EMAIL_RETRY_DELAY_SECONDS=60
EMAIL_MAX_SIZE_MB=10
```

**Configuration Options Explained:**

- `AWS_SES_REGION` - AWS region where SES is configured (us-east-1, us-west-2, etc.)
- `AWS_SES_FROM_EMAIL` - Default sender email address (must be verified)
- `AWS_SES_FROM_NAME` - Friendly "From" name shown in email clients
- `AWS_SES_REPLY_TO` - Reply-to address for user responses
- `AWS_SES_CONFIGURATION_SET` - Tracking and monitoring configuration
- `AWS_SES_RATE_LIMIT` - Max emails per second (14 is SES default)
- `EMAIL_ENABLED` - Feature flag to enable/disable email sending
- `EMAIL_PROVIDER` - Provider type (aws_ses, sendgrid, mock)
- `EMAIL_RETRY_ATTEMPTS` - Number of retry attempts on transient failures
- `EMAIL_RETRY_DELAY_SECONDS` - Base delay for exponential backoff
- `EMAIL_MAX_SIZE_MB` - Maximum email size (10MB is SES limit)

---

## Step 8: Bounce and Complaint Handling

### 8.1 Configure SNS Notifications

Create webhook endpoints in your backend to handle bounce and complaint notifications:

**Backend Routes:**
- `POST /webhooks/ses/bounce` - Handle bounce notifications
- `POST /webhooks/ses/complaint` - Handle spam complaints
- `POST /webhooks/ses/delivery` - Handle successful deliveries (optional)

**AWS Console Setup:**
1. **SES** → Configuration sets → `credentialmate-production`
2. **Event destinations** → Add destination
3. **Event types**: Select Bounces, Complaints
4. **Destination**: SNS topic
5. **SNS topic**: Select/create topic
6. **Subscribe endpoint** to SNS topic (HTTPS webhook URL)

### 8.2 Bounce Types

AWS SES categorizes bounces:

- **Hard Bounce** (Permanent)
  - Email address doesn't exist
  - Domain doesn't exist
  - **Action**: Remove email from mailing list immediately

- **Soft Bounce** (Transient)
  - Mailbox full
  - Server temporarily unavailable
  - **Action**: Retry 2-3 times, then mark as bounced

### 8.3 Complaint Handling

When a user marks your email as spam:
1. AWS SES sends complaint notification via SNS
2. Backend receives webhook
3. **Action**: Immediately unsubscribe user and mark as complained
4. **Never send to complained addresses** (can result in SES suspension)

---

## Step 9: Monitoring and Alerting

### 9.1 CloudWatch Metrics

Monitor these key SES metrics:

- **Send Rate** - Emails sent per minute
- **Bounce Rate** - Should be <5% (industry standard)
- **Complaint Rate** - Should be <0.1% (AWS threshold)
- **Delivery Rate** - Should be >95%

**Create CloudWatch Alarms:**

```bash
# High bounce rate alarm (>5%)
aws cloudwatch put-metric-alarm \
  --alarm-name ses-high-bounce-rate \
  --alarm-description "SES bounce rate above 5%" \
  --metric-name Reputation.BounceRate \
  --namespace AWS/SES \
  --statistic Average \
  --period 300 \
  --threshold 0.05 \
  --comparison-operator GreaterThanThreshold

# High complaint rate alarm (>0.1%)
aws cloudwatch put-metric-alarm \
  --alarm-name ses-high-complaint-rate \
  --alarm-description "SES complaint rate above 0.1%" \
  --metric-name Reputation.ComplaintRate \
  --namespace AWS/SES \
  --statistic Average \
  --period 300 \
  --threshold 0.001 \
  --comparison-operator GreaterThanThreshold
```

### 9.2 Reputation Dashboard

Check your sending reputation regularly:
- **AWS Console** → Amazon SES → Reputation metrics
- **Status**: Should be "Healthy"
- **Bounce rate**: <5%
- **Complaint rate**: <0.1%

**Warning Signs:**
- ⚠️ Bounce rate >5% - Review email list quality
- ⚠️ Complaint rate >0.1% - Review email content and frequency
- 🔴 Account under review - Immediate action required

---

## Step 10: HIPAA Compliance Verification

### 10.1 Sign AWS BAA (Business Associate Agreement)

1. **AWS Artifact** → Agreements
2. **Search**: "Business Associate Addendum"
3. **Download and review** BAA
4. **Accept agreement** online or via AWS support
5. **Save documentation** for HIPAA audits

### 10.2 Ensure PHI Protection

**HIPAA-Compliant Email Practices:**

✅ **DO:**
- Use TLS 1.2+ encryption (SES default)
- Log all email events to audit_logs table
- Avoid PHI in subject lines and preview text
- Include unsubscribe links
- Obtain user consent for notifications
- Use generic language in emails (e.g., "license expiring soon")

❌ **DON'T:**
- Include SSN, license numbers, patient names in subject lines
- Send PHI to unverified email addresses
- Use non-encrypted SMTP (always use SES API)
- Store email content with PHI beyond retention policy

**Example HIPAA-Compliant Subject Lines:**

✅ Good: "License Expiration Reminder - Action Required"
❌ Bad: "Dr. Smith's CA Medical License #A12345 Expiring"

✅ Good: "CME Deadline Approaching - View Details"
❌ Bad: "60 CME Credits Due for NPI 1234567890"

### 10.3 Audit Trail Requirements

Per 45 CFR 164.312(b) - Audit Controls:

**Log these events:**
- `email_sent` - Every email sent (recipient, template, timestamp)
- `email_failed` - Failed send attempts (error, retry count)
- `email_bounced` - Bounce notifications
- `email_complaint` - Spam complaints
- `preference_changed` - User notification preference updates

**Log to**: `backend/app/services/audit_service.py` (existing service)

---

## Troubleshooting

### Issue: Domain verification stuck on "Pending"

**Solution:**
1. Verify DNS records are correct (check for typos)
2. Wait 24-48 hours for DNS propagation
3. Use `nslookup` to verify records are visible
4. Check with your DNS provider for propagation status

### Issue: "Email address not verified" error

**Solution:**
- In **Sandbox Mode**: Verify recipient email address first
- In **Production Mode**: Ensure domain is verified
- Check sender email domain matches verified domain

### Issue: High bounce rate

**Solution:**
1. Review email list quality (remove invalid addresses)
2. Implement double opt-in for new subscribers
3. Monitor bounce notifications and remove bounced emails
4. Check for typos in email addresses

### Issue: Account under review / Sending paused

**Solution:**
1. **Immediate**: Check AWS SES console for notification
2. **Respond**: AWS will send email with required actions
3. **Fix**: Address bounce/complaint rate issues
4. **Prevent**: Monitor metrics closely, maintain <5% bounce rate

### Issue: Rate limiting errors

**Solution:**
1. Check current sending rate: `aws ses get-send-quota`
2. Implement batch processing with delays (14 msgs/sec)
3. Request rate limit increase via AWS Support
4. Use exponential backoff on throttling errors

---

## Testing Checklist

Before deploying to production, verify:

- [ ] Domain verified in AWS SES
- [ ] All DNS records added and propagated (DKIM, SPF, DMARC)
- [ ] Production access approved (out of Sandbox)
- [ ] Configuration set created and configured
- [ ] SNS topics created for bounces and complaints
- [ ] Webhook endpoints tested and working
- [ ] Test email sent successfully
- [ ] Bounce handling tested (send to `bounce@simulator.amazonses.com`)
- [ ] Complaint handling tested (send to `complaint@simulator.amazonses.com`)
- [ ] CloudWatch alarms configured
- [ ] BAA signed with AWS (HIPAA compliance)
- [ ] Environment variables configured in `.env`
- [ ] Audit logging verified
- [ ] Rate limiting tested

---

## Additional Resources

- **AWS SES Documentation**: https://docs.aws.amazon.com/ses/
- **boto3 SES API Reference**: https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ses.html
- **SES Sending Limits**: https://docs.aws.amazon.com/ses/latest/dg/quotas.html
- **SES Best Practices**: https://docs.aws.amazon.com/ses/latest/dg/best-practices.html
- **HIPAA on AWS**: https://aws.amazon.com/compliance/hipaa-compliance/
- **Email Deliverability Best Practices**: https://aws.amazon.com/blogs/messaging-and-targeting/email-deliverability-best-practices/

---

## Support

For issues or questions:
- **Internal**: Contact DevOps team
- **AWS Support**: https://console.aws.amazon.com/support/
- **Email Team**: backend-team@credentialmate.com

---

**Document Status:** ✅ Complete
**Last Reviewed:** 2025-11-11
**Next Review:** 2025-12-11 (monthly)
**Owner:** Backend Team (Agent 1)
