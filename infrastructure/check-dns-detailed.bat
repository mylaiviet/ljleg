@echo off
echo ============================================
echo  DNS Propagation Checker for credentialmate.com
echo ============================================
echo.

echo [1/3] Checking current nameservers...
echo.
nslookup -type=NS credentialmate.com
echo.
echo --------------------------------------------

echo [2/3] Expected AWS Route 53 nameservers:
echo   ✓ ns-1549.awsdns-01.co.uk
echo   ✓ ns-1230.awsdns-25.org
echo   ✓ ns-640.awsdns-16.net
echo   ✓ ns-234.awsdns-29.com
echo.
echo --------------------------------------------

echo [3/3] Checking SSL certificate validation status...
echo.
aws acm describe-certificate --certificate-arn arn:aws:acm:us-east-1:051826703172:certificate/ba7178ef-07ab-49c1-a2ce-f5ae69e1b88c --query "Certificate.Status" --output text
echo.
echo --------------------------------------------
echo.

echo STATUS GUIDE:
echo   • PENDING_VALIDATION = Waiting for DNS propagation
echo   • ISSUED = Certificate ready to use! ✓
echo.

echo NEXT STEPS:
echo   1. If nameservers don't match AWS Route 53 yet: Wait and check again in 1 hour
echo   2. If nameservers match but cert is PENDING_VALIDATION: Wait ~30 minutes
echo   3. If cert status is ISSUED: Ready to launch EC2 instance!
echo.

pause
