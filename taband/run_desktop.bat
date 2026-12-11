@echo off
:: TaBand desktop window (uses pywebview if installed, otherwise the browser).
FOR /F "tokens=2* delims= " %%A IN ('REG QUERY "HKLM\System\CurrentControlSet\Control\Session Manager\Environment" /v PATH') DO SET "MachinePath=%%B"
FOR /F "tokens=2* delims= " %%A IN ('REG QUERY "HKCU\Environment" /v PATH 2^>nul') DO SET "UserPath=%%B"
set PATH=%MachinePath%;%UserPath%
python desktop.py %*
