@echo off
echo ============================================
echo  SSL Certificate Validation Monitor
echo ============================================
echo.
echo Domain: credentialmate.com
echo DNS Status: ✓ PROPAGATED (AWS Route 53 nameservers active!)
echo.
echo Checking SSL certificate validation status every 2 minutes...
echo Press Ctrl+C to stop monitoring
echo.

:loop
echo [%date% %time%] Checking certificate status...
aws acm describe-certificate --certificate-arn arn:aws:acm:us-east-1:051826703172:certificate/ba7178ef-07ab-49c1-a2ce-f5ae69e1b88c --query "Certificate.Status" --output text

FOR /F "tokens=*" %%i IN ('aws acm describe-certificate --certificate-arn arn:aws:acm:us-east-1:051826703172:certificate/ba7178ef-07ab-49c1-a2ce-f5ae69e1b88c --query "Certificate.Status" --output text') DO SET SSL_STATUS=%%i

IF "%SSL_STATUS%"=="ISSUED" (
    echo.
    echo ============================================
    echo  🎉 SSL CERTIFICATE VALIDATED! 🎉
    echo ============================================
    echo.
    echo Status: ISSUED
    echo Certificate is ready to use!
    echo.
    echo NEXT STEP: Launch EC2 instance and deploy application
    echo.
    pause
    exit /b 0
)

echo Status: %SSL_STATUS% (still waiting...)
echo Next check in 2 minutes...
echo.

timeout /t 120 /nobreak >nul
goto loop
