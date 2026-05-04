# QQQ 투자판단기

QQQ 투자판단기는 QQQ의 단기 조정 가능성, 현재 시장 위험도, 조정 후 매수 관심도를 한 화면에서 확인하는 Streamlit 대시보드입니다.

이 앱은 투자 추천 앱이 아닙니다. 무료 일봉 데이터를 바탕으로 판단을 보조하는 도구이며, 최종 투자 판단과 책임은 사용자에게 있습니다.

## 사용하는 데이터

- Yahoo Finance: QQQ, VIX, WTI, DXY, HYG, SMH
- FRED: 미국 10년물 금리, 미국 2년물 금리, 10년 실질금리, 10년 기대인플레이션, HY 스프레드

무료 데이터는 지연되거나 누락될 수 있습니다. Yahoo Finance 또는 FRED가 일시적으로 불안정하면 앱 안에 경고 메시지가 표시됩니다.

## 설치 전 준비사항

Windows 기준으로 설명합니다.

먼저 Python이 설치되어 있어야 합니다.

명령 프롬프트를 열고 아래 명령어를 입력해 보세요.

```bat
python --version
```

버전이 보이면 Python이 설치된 것입니다.

만약 `python은 내부 또는 외부 명령...` 같은 메시지가 나오면 Python이 설치되어 있지 않거나 PATH 설정이 빠진 상태입니다.

Python 설치 방법:

1. https://www.python.org/downloads/ 에 접속합니다.
2. Python 3.11 또는 3.12 버전을 설치합니다.
3. 설치 첫 화면에서 **Add python.exe to PATH**를 꼭 체크합니다.
4. 설치 후 명령 프롬프트를 새로 열고 `python --version`을 다시 확인합니다.

## 설치 방법

아래 예시는 현재 프로젝트가 다음 위치에 있다고 가정합니다.

```bat
C:\Users\이종혁\Documents\New project\investment_dashboard
```

명령 프롬프트를 열고 아래 순서대로 입력하세요.

```bat
cd /d "C:\Users\이종혁\Documents\New project\investment_dashboard"
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

설치가 끝나면 같은 창에서 앱을 실행합니다.

```bat
.venv\Scripts\python.exe -m streamlit run app.py
```

브라우저가 자동으로 열리면 성공입니다.

## 다음부터 더블클릭으로 실행하는 방법

한 번 설치를 끝낸 뒤에는 `run_dashboard.bat` 파일을 더블클릭하면 됩니다.

중요:

- `run_dashboard.bat`은 `app.py`와 같은 폴더 안에 있어야 합니다.
- `.venv` 가상환경을 만든 뒤에 더블클릭 실행이 가능합니다.
- 폴더를 옮긴 경우에도 보통은 그대로 실행됩니다.

## 화면에서 보는 방법

- **Risk Score**: 높을수록 단기 조정 위험이 높다는 뜻입니다.
- **Opportunity Score**: 높을수록 조정 후 매수 관심도가 높다는 뜻입니다.
- **Action Score**: Risk와 Opportunity를 합친 최종 보조 판단추입니다.

Risk가 80 이상이면 Opportunity가 높아도 무리한 매수 신호로 보지 않습니다.

## 자주 발생하는 문제

### 1. streamlit 명령어를 찾을 수 없음

가상환경이 켜지지 않았거나 패키지 설치가 안 된 상태입니다.

아래 명령어를 다시 실행하세요.

```bat
cd /d "C:\Users\이종혁\Documents\New project\investment_dashboard"
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

### 2. ModuleNotFoundError 발생

필요한 패키지가 설치되지 않은 상태입니다.

```bat
pip install -r requirements.txt
```

를 다시 실행하세요.

### 3. yfinance 데이터 다운로드 실패

Yahoo Finance가 일시적으로 불안정하거나 인터넷 연결 문제가 있을 수 있습니다.

해결 방법:

- 인터넷 연결 확인
- 몇 분 뒤 다시 실행
- 사이드바의 데이터 새로고침 버튼 클릭

### 4. FRED 데이터가 안 나옴

FRED 데이터는 업데이트 시간이 늦거나 서버가 일시적으로 불안정할 수 있습니다.

이 앱은 FRED가 실패해도 Yahoo Finance 데이터만으로 가능한 범위에서 실행되도록 만들어졌습니다.

### 5. 브라우저가 자동으로 안 열림

명령 프롬프트에 표시되는 주소를 복사해 브라우저에 붙여 넣으세요.

보통 아래와 비슷합니다.

```text
http://localhost:8501
```

### 6. Python이 설치되어 있지 않음

`python --version`을 입력했을 때 오류가 나오면 Python을 설치해야 합니다.

설치할 때 **Add python.exe to PATH**를 체크하는 것이 가장 중요합니다.

## 투자 유의사항

이 앱은 투자 보조 판단 도구입니다.

이 앱의 점수와 라벨은 매수/매도 추천이 아니며, 수익을 보장하지 않습니다.

무료 데이터는 지연, 누락, 오류가 있을 수 있습니다.

실제 투자 판단은 반드시 본인이 직접 해야 합니다.
