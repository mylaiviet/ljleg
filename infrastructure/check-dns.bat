@echo off
echo Checking DNS propagation for credentialmate.com...
echo.

echo Current nameservers:
nslookup -type=NS credentialmate.com
echo.

echo Expected nameservers:
echo   ns-1549.awsdns-01.co.uk
echo   ns-1230.awsdns-25.org
echo   ns-640.awsdns-16.net
echo   ns-234.awsdns-29.com
echo.

echo If the nameservers above match the expected ones, DNS has propagated!
echo If not, wait a few more hours and try again.
echo.

pause
