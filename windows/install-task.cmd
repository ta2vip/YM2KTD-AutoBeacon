@echo off
if not exist C:\Beacon mkdir C:\Beacon
copy /Y "%~dp0update-beacon.ps1" C:\Beacon\update-beacon.ps1
schtasks /Create /F /TN "YM2KTD Beacon" /SC MINUTE /MO 5 /TR "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File C:\Beacon\update-beacon.ps1" /RU SYSTEM
schtasks /Run /TN "YM2KTD Beacon"
pause
