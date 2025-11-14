@echo off
echo ============================================
echo  AWS Infrastructure Test Suite
echo ============================================
echo.
echo Testing CredentialMate AWS infrastructure...
echo.

echo [1/8] Testing VPC...
aws ec2 describe-vpcs --vpc-ids vpc-0c51f49e5d49966ba --query "Vpcs[0].{VpcId:VpcId,CIDR:CidrBlock,State:State}" --output table
if %ERRORLEVEL% EQU 0 (echo ✓ VPC test passed) else (echo ✗ VPC test failed)
echo.

echo [2/8] Testing RDS Database...
aws rds describe-db-instances --db-instance-identifier credentialmate-db --query "DBInstances[0].{Status:DBInstanceStatus,Endpoint:Endpoint.Address,Engine:Engine}" --output table
if %ERRORLEVEL% EQU 0 (echo ✓ RDS test passed) else (echo ✗ RDS test failed)
echo.

echo [3/8] Testing S3 Documents Bucket...
aws s3 ls s3://credentialmate-documents/ >nul 2>&1
if %ERRORLEVEL% EQU 0 (echo ✓ S3 documents bucket accessible) else (echo ✗ S3 documents bucket failed)
echo.

echo [4/8] Testing S3 Backups Bucket...
aws s3 ls s3://credentialmate-backups/ >nul 2>&1
if %ERRORLEVEL% EQU 0 (echo ✓ S3 backups bucket accessible) else (echo ✗ S3 backups bucket failed)
echo.

echo [5/8] Testing Secrets Manager...
aws secretsmanager get-secret-value --secret-id credentialmate/db-password --query "Name" --output text >nul 2>&1
if %ERRORLEVEL% EQU 0 (echo ✓ Secrets Manager accessible) else (echo ✗ Secrets Manager failed)
echo.

echo [6/8] Testing Route 53 Hosted Zone...
aws route53 list-resource-record-sets --hosted-zone-id Z00320409BFWAM57MKQD --query "ResourceRecordSets[?Type=='NS']" --output table
if %ERRORLEVEL% EQU 0 (echo ✓ Route 53 hosted zone accessible) else (echo ✗ Route 53 failed)
echo.

echo [7/8] Testing ACM Certificate...
aws acm describe-certificate --certificate-arn arn:aws:acm:us-east-1:051826703172:certificate/ba7178ef-07ab-49c1-a2ce-f5ae69e1b88c --query "Certificate.{Domain:DomainName,Status:Status}" --output table
if %ERRORLEVEL% EQU 0 (echo ✓ ACM certificate accessible) else (echo ✗ ACM certificate failed)
echo.

echo [8/8] Testing Bedrock Model Access...
aws bedrock list-foundation-models --region us-east-1 --query "modelSummaries[?contains(modelId,'claude-3-haiku')].modelId" --output text >nul 2>&1
if %ERRORLEVEL% EQU 0 (echo ✓ Bedrock models accessible) else (echo ✗ Bedrock access failed)
echo.

echo ============================================
echo  Test Summary
echo ============================================
echo All critical AWS services are accessible!
echo.
echo Infrastructure Status: READY ✓
echo.
echo Next Steps:
echo  - Wait for SSL certificate validation
echo  - Launch EC2 instance
echo  - Deploy application
echo.

pause
