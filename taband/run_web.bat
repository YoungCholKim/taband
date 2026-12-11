@echo off
:: TaBand web server. Add --lan to allow phones on the same Wi-Fi.
FOR /F "tokens=2* delims= " %%A IN ('REG QUERY "HKLM\System\CurrentControlSet\Control\Session Manager\Environment" /v PATH') DO SET "MachinePath=%%B"
FOR /F "tokens=2* delims= " %%A IN ('REG QUERY "HKCU\Environment" /v PATH 2^>nul') DO SET "UserPath=%%B"
set PATH=%MachinePath%;%UserPath%
python serve.py --open %*
