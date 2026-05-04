@echo off
chcp 65001 >nul
REM QQQ 투자판단기 실행 파일입니다.
REM 이 bat 파일은 app.py와 같은 investment_dashboard 폴더 안에 두고 실행하세요.
REM 폴더를 다른 위치로 옮겨도 "%~dp0" 덕분에 현재 bat 파일 위치로 이동합니다.
REM PowerShell 보안 정책 때문에 activate가 막히는 경우가 있어,
REM 가상환경을 활성화하지 않고 .venv 안의 python.exe를 직접 사용합니다.

cd /d "%~dp0"

IF NOT EXIST ".venv\Scripts\python.exe" (
    echo.
    echo [안내] .venv 가상환경을 찾을 수 없습니다.
    echo README.md의 설치 방법을 먼저 따라 해 주세요.
    echo.
    echo 예시:
    echo python -m venv .venv
    echo .venv\Scripts\activate
    echo pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m streamlit run app.py
pause
