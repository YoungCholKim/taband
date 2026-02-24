@echo off
:: Windows 환경에서 파이썬 설치 직후 PATH가 갱신되지 않는 문제를 해결하기 위해
:: 시스템과 사용자의 PATH 레지스트리를 읽어와서 임시로 합친 뒤 실행합니다.

FOR /F "tokens=2* delims= " %%A IN ('REG QUERY "HKLM\System\CurrentControlSet\Control\Session Manager\Environment" /v PATH') DO SET "MachinePath=%%B"
FOR /F "tokens=2* delims= " %%A IN ('REG QUERY "HKCU\Environment" /v PATH 2^>nul') DO SET "UserPath=%%B"

:: PATH 갱신
set PATH=%MachinePath%;%UserPath%

:: python main.py 실행 (뒤에 전달되는 파라미터 %* 포함)
python main.py %*
