import datetime as dt
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

try:
    from pandas_datareader import data as pdr
    PANDAS_DATAREADER_IMPORT_ERROR = None
except Exception as exc:
    # Python 3.14에서는 pandas-datareader가 distutils를 찾다가 실패할 수 있습니다.
    # 이 경우 앱이 시작부터 죽지 않도록 FRED CSV 직접 다운로드 방식으로 우회합니다.
    pdr = None
    PANDAS_DATAREADER_IMPORT_ERROR = str(exc)


# ------------------------------------------------------------
# QQQ 투자판단기
# - 무료 일봉 데이터를 사용한 투자 보조 판단 대시보드입니다.
# - 매수/매도 추천 앱이 아니며, 최종 투자 판단과 책임은 사용자에게 있습니다.
# ------------------------------------------------------------

st.set_page_config(
    page_title="QQQ 투자판단기",
    page_icon="Q",
    layout="wide",
    initial_sidebar_state="expanded",
)


PERIOD_OPTIONS = {
    "6개월": 183,
    "1년": 365,
    "2년": 365 * 2,
    "5년": 365 * 5,
}

LOOKBACK_BUFFER_DAYS = 280

YAHOO_CLOSE_TICKERS = {
    "VIX": "^VIX",
    "WTI": "CL=F",
    "DXY": "DX-Y.NYB",
    "HYG": "HYG",
    "SMH": "SMH",
}

FRED_SERIES = {
    "US10Y": "DGS10",
    "US2Y": "DGS2",
    "REAL10Y": "DFII10",
    "BREAKEVEN10Y": "T10YIE",
    "HY_SPREAD": "BAMLH0A0HYM2",
}

CORE_METRICS = [
    "QQQ",
    "VIX",
    "WTI",
    "DXY",
    "US10Y",
    "US2Y",
    "REAL10Y",
    "HY_SPREAD",
]

GAUGE_STEPS = [
    {"range": [0, 20], "color": "#d9f2df"},
    {"range": [20, 40], "color": "#edf4c8"},
    {"range": [40, 60], "color": "#fff2b8"},
    {"range": [60, 80], "color": "#ffd7a8"},
    {"range": [80, 100], "color": "#f8c7c7"},
]


def inject_custom_css() -> None:
    """화면 상단 구석의 책임 안내 문구와 작은 카드 스타일을 추가합니다."""
    st.markdown(
        """
        <style>
        @import url("https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css");
        .corner-disclaimer {
            position: fixed;
            top: 0.7rem;
            right: 1.15rem;
            z-index: 999999;
            padding: 0.36rem 0.68rem;
            border: 1px solid #e5e8eb;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.88);
            color: #6b7684;
            font-size: 0.76rem;
            box-shadow: 0 4px 18px rgba(0, 27, 55, 0.08);
            backdrop-filter: blur(10px);
        }
        html, body, [class*="css"] {
            font-family: "Pretendard", "Inter", "Segoe UI", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
        }
        .stApp {
            background: #f5f7fb;
        }
        .block-container {
            padding-top: 2rem;
            max-width: 1280px;
        }
        h1 {
            font-size: 1.8rem !important;
            letter-spacing: 0 !important;
            font-weight: 760 !important;
            color: #191f28 !important;
            margin-bottom: 0.25rem !important;
        }
        h2, h3 {
            letter-spacing: 0 !important;
            font-weight: 700 !important;
            color: #191f28 !important;
        }
        div[data-testid="stMetric"] {
            border: 1px solid #e5e8eb;
            border-radius: 16px;
            padding: 1rem 1.05rem;
            background: #ffffff;
            box-shadow: none;
        }
        div[data-testid="stDataFrame"], div[data-testid="stPlotlyChart"] {
            border: 1px solid #e5e8eb;
            border-radius: 16px;
            overflow: hidden;
            background: #ffffff;
        }
        div[data-testid="stMetric"] label {
            color: #64748b !important;
        }
        .small-note {
            color: #6b7280;
            font-size: 0.9rem;
            line-height: 1.45;
        }
        .decision-hero {
            display: grid;
            grid-template-columns: minmax(0, 1.18fr) minmax(360px, 0.82fr);
            gap: 18px;
            margin: 0.7rem 0 1.35rem;
        }
        .decision-main,
        .decision-side,
        .mini-score-card {
            background: #ffffff;
            border: 1px solid #e5e8eb;
            border-radius: 24px;
            box-shadow: 0 10px 30px rgba(0, 27, 55, 0.045);
        }
        .decision-main {
            padding: 28px 30px;
            min-height: 260px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .decision-side {
            padding: 22px;
        }
        .hero-eyebrow {
            color: #8b95a1;
            font-size: 0.88rem;
            font-weight: 650;
            margin-bottom: 10px;
        }
        .decision-status-row {
            display: flex;
            align-items: center;
            gap: 12px;
            flex-wrap: wrap;
        }
        .decision-status {
            font-size: 3.15rem;
            line-height: 1.05;
            font-weight: 800;
            letter-spacing: 0;
            color: #191f28;
        }
        .decision-pill {
            display: inline-flex;
            align-items: center;
            height: 34px;
            padding: 0 13px;
            border-radius: 999px;
            font-size: 0.88rem;
            font-weight: 720;
        }
        .decision-desc {
            margin-top: 12px;
            color: #4e5968;
            font-size: 1.02rem;
            line-height: 1.55;
        }
        .decision-score-row {
            margin-top: 24px;
        }
        .decision-score-label {
            display: flex;
            justify-content: space-between;
            color: #6b7684;
            font-size: 0.9rem;
            font-weight: 620;
            margin-bottom: 8px;
        }
        .decision-score-value {
            color: #191f28;
            font-size: 1.42rem;
            font-weight: 780;
        }
        .modern-track {
            width: 100%;
            height: 12px;
            border-radius: 999px;
            background: #eef1f5;
            overflow: hidden;
        }
        .modern-fill {
            height: 12px;
            border-radius: 999px;
        }
        .side-title {
            color: #191f28;
            font-size: 1.12rem;
            font-weight: 760;
            margin-bottom: 14px;
        }
        .mini-score-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
        }
        .mini-score-card {
            border-radius: 18px;
            padding: 16px;
            box-shadow: none;
        }
        .mini-score-title {
            color: #8b95a1;
            font-size: 0.82rem;
            font-weight: 650;
            margin-bottom: 8px;
        }
        .mini-score-value {
            color: #191f28;
            font-size: 1.75rem;
            font-weight: 800;
            line-height: 1.05;
            margin-bottom: 10px;
        }
        .mini-score-caption {
            margin-top: 8px;
            color: #6b7684;
            font-size: 0.78rem;
            line-height: 1.4;
        }
        .date-row {
            margin-top: 16px;
            color: #8b95a1;
            font-size: 0.86rem;
        }
        .data-metric-card {
            background: #ffffff;
            border: 1px solid #e5e8eb;
            border-radius: 16px;
            padding: 16px 17px;
            margin-bottom: 12px;
            min-height: 112px;
        }
        .data-metric-label {
            color: #8b95a1;
            font-size: 0.84rem;
            font-weight: 650;
            margin-bottom: 12px;
        }
        .data-metric-value {
            color: #191f28;
            font-size: 1.62rem;
            font-weight: 780;
            line-height: 1.05;
        }
        .data-metric-delta {
            color: #6b7684;
            font-size: 0.82rem;
            font-weight: 620;
            margin-top: 10px;
        }
        .notice-card {
            border: 1px solid #dbeafe;
            border-radius: 16px;
            background: #f0f6ff;
            color: #334155;
            padding: 14px 16px;
            margin: 0.75rem 0 1.1rem;
            font-size: 0.92rem;
            line-height: 1.55;
        }
        .basis-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
            margin: -0.55rem 0 1.4rem;
        }
        .basis-card {
            background: #ffffff;
            border: 1px solid #e5e8eb;
            border-radius: 16px;
            padding: 15px 16px;
        }
        .basis-label {
            color: #8b95a1;
            font-size: 0.8rem;
            font-weight: 650;
            margin-bottom: 8px;
        }
        .basis-value {
            color: #191f28;
            font-size: 1.08rem;
            font-weight: 760;
        }
        .basis-caption {
            color: #6b7684;
            font-size: 0.78rem;
            margin-top: 6px;
            line-height: 1.35;
        }
        @media (max-width: 900px) {
            .basis-grid {
                grid-template-columns: 1fr;
            }
        }
        .score-card {
            border: 1px solid #e5e8eb;
            border-radius: 12px;
            padding: 1rem 1.1rem;
            background: #ffffff;
            margin-bottom: 0.75rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        .score-card-title {
            color: #64748b;
            font-size: 0.88rem;
            margin-bottom: 0.25rem;
        }
        .score-card-value {
            color: #111827;
            font-size: 2rem;
            font-weight: 700;
            line-height: 1.1;
            margin-bottom: 0.55rem;
        }
        .score-bar-track {
            width: 100%;
            height: 10px;
            border-radius: 999px;
            background: #e5e7eb;
            overflow: hidden;
            margin-bottom: 0.45rem;
        }
        .score-bar-fill {
            height: 10px;
            border-radius: 999px;
        }
        .score-card-caption {
            color: #6b7280;
            font-size: 0.82rem;
            line-height: 1.35;
        }
        @media (max-width: 900px) {
            .decision-hero {
                grid-template-columns: 1fr;
            }
            .decision-status {
                font-size: 2.45rem;
            }
        }
        </style>
        <div class="corner-disclaimer">투자의 판단과 책임은 스스로에게 있습니다</div>
        """,
        unsafe_allow_html=True,
    )


def normalize_datetime_index(df: pd.DataFrame) -> pd.DataFrame:
    """Yahoo와 FRED의 날짜 인덱스를 같은 형태로 맞춥니다."""
    if df is None or df.empty:
        return pd.DataFrame()

    result = df.copy()
    result.index = pd.to_datetime(result.index)

    # yfinance가 시간대가 붙은 날짜를 줄 때가 있어, 비교하기 쉬운 날짜로 바꿉니다.
    if getattr(result.index, "tz", None) is not None:
        result.index = result.index.tz_convert(None)

    result.index = result.index.normalize()
    result = result[~result.index.duplicated(keep="last")]
    return result.sort_index()


def safe_float(value) -> float:
    """숫자로 바꿀 수 없거나 비어 있으면 NaN으로 처리합니다."""
    try:
        if pd.isna(value):
            return np.nan
        return float(value)
    except (TypeError, ValueError):
        return np.nan


def has_value(value) -> bool:
    """점수 계산에 사용할 수 있는 숫자인지 확인합니다."""
    return pd.notna(value) and np.isfinite(float(value))


def clamp_score(value: float) -> float:
    """점수는 항상 0~100 사이로 제한합니다."""
    if not has_value(value):
        return 0.0
    return float(np.clip(value, 0, 100))


def extract_yfinance_series(
    downloaded: pd.DataFrame,
    ticker: str,
    field: str,
) -> pd.Series:
    """
    yfinance는 여러 티커를 받을 때 MultiIndex 컬럼을 만들 수 있습니다.
    이 함수는 컬럼 구조가 달라도 원하는 티커의 원하는 필드를 안전하게 꺼냅니다.
    """
    if downloaded is None or downloaded.empty:
        return pd.Series(dtype=float)

    data = downloaded.copy()

    if isinstance(data.columns, pd.MultiIndex):
        candidates = [
            (field, ticker),
            (ticker, field),
        ]
        for candidate in candidates:
            if candidate in data.columns:
                return pd.to_numeric(data[candidate], errors="coerce")

        # level 이름이 예상과 다를 때를 대비해 xs 방식도 시도합니다.
        try:
            by_field = data.xs(field, axis=1, level=0)
            if isinstance(by_field, pd.DataFrame) and ticker in by_field.columns:
                return pd.to_numeric(by_field[ticker], errors="coerce")
        except (KeyError, ValueError):
            pass

        try:
            by_field = data.xs(field, axis=1, level=1)
            if isinstance(by_field, pd.DataFrame) and ticker in by_field.columns:
                return pd.to_numeric(by_field[ticker], errors="coerce")
        except (KeyError, ValueError):
            pass

        return pd.Series(dtype=float)

    if field in data.columns:
        return pd.to_numeric(data[field], errors="coerce")

    return pd.Series(dtype=float)


def download_yahoo_close_data(
    ticker_map: Dict[str, str],
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> Tuple[pd.DataFrame, List[str]]:
    """Yahoo Finance에서 주요 지표의 종가 데이터를 가져옵니다."""
    messages: List[str] = []
    if not ticker_map:
        return pd.DataFrame(), messages

    try:
        raw = yf.download(
            list(ticker_map.values()),
            start=start,
            end=end,
            auto_adjust=False,
            progress=False,
            threads=True,
            group_by="column",
        )
    except Exception as exc:
        return pd.DataFrame(), [
            f"Yahoo Finance 데이터를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요. 상세: {exc}"
        ]

    if raw is None or raw.empty:
        return pd.DataFrame(), ["Yahoo Finance 데이터가 비어 있습니다. 네트워크 또는 Yahoo 상태를 확인해 주세요."]

    result = pd.DataFrame()
    for name, ticker in ticker_map.items():
        series = extract_yfinance_series(raw, ticker, "Close")
        if series.empty or series.dropna().empty:
            messages.append(f"Yahoo Finance에서 {name}({ticker}) 데이터를 충분히 받지 못했습니다.")
            continue
        result[name] = series

    return normalize_datetime_index(result), messages


def download_qqq_ohlcv(
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> Tuple[pd.DataFrame, List[str]]:
    """QQQ 캔들 분석을 위해 OHLCV 데이터를 별도로 가져옵니다."""
    messages: List[str] = []

    try:
        raw = yf.download(
            "QQQ",
            start=start,
            end=end,
            auto_adjust=False,
            progress=False,
            threads=False,
            group_by="column",
        )
    except Exception as exc:
        return pd.DataFrame(), [
            f"QQQ 가격 데이터를 불러오지 못했습니다. 인터넷 연결 또는 Yahoo Finance 상태를 확인해 주세요. 상세: {exc}"
        ]

    if raw is None or raw.empty:
        return pd.DataFrame(), ["QQQ 가격 데이터가 비어 있습니다. 잠시 후 다시 실행해 주세요."]

    fields = ["Open", "High", "Low", "Close", "Volume"]
    result = pd.DataFrame()

    for field in fields:
        series = extract_yfinance_series(raw, "QQQ", field)
        if series.empty and field in raw.columns:
            series = pd.to_numeric(raw[field], errors="coerce")

        if series.empty:
            messages.append(f"QQQ {field} 데이터가 누락되었습니다.")
            result[field] = np.nan
        else:
            result[field] = series

    result = normalize_datetime_index(result)
    result = result.dropna(subset=["Close"])

    if result.empty:
        messages.append("QQQ 종가 데이터가 없어 캔들 분석을 진행할 수 없습니다.")

    return result, messages


def download_fred_data(
    series_map: Dict[str, str],
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> Tuple[pd.DataFrame, List[str]]:
    """FRED에서 금리, 실질금리, 기대인플레이션, HY 스프레드를 가져옵니다."""
    messages: List[str] = []
    result = pd.DataFrame()

    if pdr is None:
        messages.append(
            "FRED 데이터는 보조 방식으로 정상 조회 중입니다. "
            "현재 Python 버전과 pandas-datareader 호환 문제로 FRED 공식 CSV에서 가져왔습니다."
        )

    for name, series_id in series_map.items():
        raw = pd.DataFrame()

        # 1차 시도: pandas-datareader 사용
        if pdr is not None:
            try:
                raw = pdr.DataReader(series_id, "fred", start, end)
            except Exception as exc:
                messages.append(
                    f"FRED {name}({series_id})는 보조 CSV 방식으로 조회합니다. "
                    "일시적인 라이브러리 호환 문제이며 앱 계산은 계속 진행됩니다."
                )

        # 2차 시도: FRED 공식 CSV 직접 다운로드
        if raw is None or raw.empty:
            try:
                url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
                csv_raw = pd.read_csv(url)
                if "observation_date" not in csv_raw.columns or series_id not in csv_raw.columns:
                    messages.append(f"FRED {name}({series_id}) CSV 형식이 예상과 다릅니다.")
                    continue

                csv_raw["observation_date"] = pd.to_datetime(csv_raw["observation_date"], errors="coerce")
                csv_raw[series_id] = pd.to_numeric(csv_raw[series_id], errors="coerce")
                csv_raw = csv_raw.dropna(subset=["observation_date"])
                csv_raw = csv_raw.set_index("observation_date")[[series_id]]
                raw = csv_raw.loc[(csv_raw.index >= start) & (csv_raw.index <= end)]
            except Exception as exc:
                messages.append(
                    f"FRED {name}({series_id}) 데이터를 불러오지 못했습니다. "
                    f"FRED 서버가 늦게 업데이트되었거나 일시 장애일 수 있습니다. 상세: {exc}"
                )
                continue

        try:
            if raw is None or raw.empty or series_id not in raw.columns:
                messages.append(f"FRED {name}({series_id}) 데이터가 비어 있습니다.")
                continue
            result[name] = pd.to_numeric(raw[series_id], errors="coerce")
        except Exception as exc:
            messages.append(
                f"FRED {name}({series_id}) 데이터를 불러오지 못했습니다. "
                f"FRED 서버가 늦게 업데이트되었거나 일시 장애일 수 있습니다. 상세: {exc}"
            )

    return normalize_datetime_index(result), messages


@st.cache_data(ttl=60 * 60, show_spinner=False)
def load_all_data(
    period_label: str,
    refresh_token: int,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp, List[str]]:
    """
    전체 데이터를 한 번에 불러옵니다.
    refresh_token은 새로고침 버튼을 눌렀을 때 캐시를 우회하기 위한 값입니다.
    """
    _ = refresh_token
    selected_days = PERIOD_OPTIONS.get(period_label, 365)
    end = pd.Timestamp.today().normalize() + pd.Timedelta(days=1)
    start = end - pd.Timedelta(days=selected_days + LOOKBACK_BUFFER_DAYS)
    display_start = end - pd.Timedelta(days=selected_days)

    messages: List[str] = []

    qqq_ohlcv, qqq_messages = download_qqq_ohlcv(start, end)
    yahoo_close, yahoo_messages = download_yahoo_close_data(YAHOO_CLOSE_TICKERS, start, end)
    fred_data, fred_messages = download_fred_data(FRED_SERIES, start, end)

    messages.extend(qqq_messages)
    messages.extend(yahoo_messages)
    messages.extend(fred_messages)

    frames = []
    if not qqq_ohlcv.empty:
        frames.append(qqq_ohlcv[["Close"]].rename(columns={"Close": "QQQ"}))
    if not yahoo_close.empty:
        frames.append(yahoo_close)
    if not fred_data.empty:
        frames.append(fred_data)

    if frames:
        market_data = pd.concat(frames, axis=1).sort_index()
        market_data = market_data.loc[:, ~market_data.columns.duplicated()]
        market_data = market_data.ffill()
    else:
        market_data = pd.DataFrame()

    return market_data, qqq_ohlcv, display_start, messages


@st.cache_data(ttl=60, show_spinner=False)
def load_yahoo_realtime_snapshot(refresh_token: int) -> Tuple[Dict[str, object], List[str]]:
    """
    Yahoo Finance의 1분봉 데이터를 참고용 최신 가격으로 가져옵니다.
    점수 계산은 일봉 기준이고, 이 값은 화면 안내용입니다.
    """
    _ = refresh_token
    messages: List[str] = []
    snapshot: Dict[str, object] = {
        "price": np.nan,
        "timestamp": None,
        "source": "Yahoo Finance 1분봉 참고가",
    }

    try:
        raw = yf.download(
            "QQQ",
            period="1d",
            interval="1m",
            auto_adjust=False,
            progress=False,
            threads=False,
        )
        if raw is None or raw.empty:
            messages.append("Yahoo Finance 참고 현재가를 가져오지 못했습니다. 점수 계산은 일봉 데이터로 계속 진행됩니다.")
            return snapshot, messages

        close = extract_yfinance_series(raw, "QQQ", "Close")
        if close.empty and "Close" in raw.columns:
            close = pd.to_numeric(raw["Close"], errors="coerce")

        close = close.dropna()
        if close.empty:
            messages.append("Yahoo Finance 참고 현재가가 비어 있습니다. 점수 계산은 일봉 데이터로 계속 진행됩니다.")
            return snapshot, messages

        last_timestamp = pd.Timestamp(close.index[-1])
        if last_timestamp.tzinfo is not None:
            display_timestamp = last_timestamp.tz_convert("Asia/Seoul").strftime("%Y-%m-%d %H:%M KST")
        else:
            display_timestamp = last_timestamp.strftime("%Y-%m-%d %H:%M")

        snapshot["price"] = safe_float(close.iloc[-1])
        snapshot["timestamp"] = display_timestamp
        return snapshot, messages
    except Exception as exc:
        messages.append(f"Yahoo Finance 참고 현재가 조회에 실패했습니다. 점수 계산은 일봉 데이터로 계속 진행됩니다. 상세: {exc}")
        return snapshot, messages


def calculate_rsi(close: pd.Series, window: int = 14) -> pd.Series:
    """일반적인 RSI 계산식입니다. 값이 낮을수록 과매도 가능성이 커집니다."""
    close = pd.to_numeric(close, errors="coerce")
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(window=window, min_periods=window).mean()
    loss = (-delta.clip(upper=0)).rolling(window=window, min_periods=window).mean()

    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))

    rsi = rsi.where(~((loss == 0) & (gain > 0)), 100)
    rsi = rsi.where(~((gain == 0) & (loss > 0)), 0)
    rsi = rsi.where(~((gain == 0) & (loss == 0)), 50)
    return rsi


def calculate_candle_features(qqq: pd.DataFrame) -> pd.DataFrame:
    """QQQ OHLCV로 캔들 모양과 거래량 특징을 계산합니다."""
    df = qqq.copy()
    for column in ["Open", "High", "Low", "Close", "Volume"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    candle_range = (df["High"] - df["Low"]).replace(0, np.nan)
    body = (df["Close"] - df["Open"]).abs()
    upper_wick = df["High"] - df[["Open", "Close"]].max(axis=1)
    lower_wick = df[["Open", "Close"]].min(axis=1) - df["Low"]

    df["BODY"] = body
    df["RANGE"] = candle_range
    df["UPPER_WICK"] = upper_wick
    df["LOWER_WICK"] = lower_wick
    df["BODY_RATIO"] = body / candle_range
    df["UPPER_WICK_RATIO"] = upper_wick / candle_range
    df["LOWER_WICK_RATIO"] = lower_wick / candle_range
    df["BULLISH"] = df["Close"] > df["Open"]
    df["BEARISH"] = df["Close"] < df["Open"]
    df["AVG_BODY_20"] = body.rolling(window=20, min_periods=20).mean()
    df["AVG_VOLUME_20"] = df["Volume"].rolling(window=20, min_periods=20).mean()
    df["VOLUME_SPIKE"] = df["Volume"] >= df["AVG_VOLUME_20"] * 1.3

    prev_open = df["Open"].shift(1)
    prev_close = df["Close"].shift(1)
    prev_high = df["High"].shift(1)
    prev_low = df["Low"].shift(1)
    prev_bullish = prev_close > prev_open
    prev_bearish = prev_close < prev_open

    df["LONG_UPPER_WICK"] = df["UPPER_WICK_RATIO"] >= 0.45
    df["LONG_LOWER_WICK"] = df["LOWER_WICK_RATIO"] >= 0.45
    df["LARGE_BEARISH"] = df["BEARISH"] & (df["BODY"] >= df["AVG_BODY_20"] * 1.3)
    df["LARGE_BULLISH"] = df["BULLISH"] & (df["BODY"] >= df["AVG_BODY_20"] * 1.3)
    df["BEARISH_ENGULFING"] = (
        prev_bullish
        & df["BEARISH"]
        & (df["Open"] >= prev_close)
        & (df["Close"] <= prev_open)
    )
    df["BULLISH_ENGULFING"] = (
        prev_bearish
        & df["BULLISH"]
        & (df["Open"] <= prev_close)
        & (df["Close"] >= prev_open)
    )
    df["HAMMER"] = (
        (df["LOWER_WICK_RATIO"] >= 0.45)
        & (df["UPPER_WICK_RATIO"] <= 0.20)
        & (df["BODY_RATIO"] <= 0.40)
    )
    df["SHOOTING_STAR"] = (
        (df["UPPER_WICK_RATIO"] >= 0.45)
        & (df["LOWER_WICK_RATIO"] <= 0.20)
        & (df["BODY_RATIO"] <= 0.40)
    )
    df["GAP_DOWN"] = df["Open"] < prev_low
    df["GAP_UP"] = df["Open"] > prev_high

    bool_columns = [
        "BULLISH",
        "BEARISH",
        "VOLUME_SPIKE",
        "LONG_UPPER_WICK",
        "LONG_LOWER_WICK",
        "LARGE_BEARISH",
        "LARGE_BULLISH",
        "BEARISH_ENGULFING",
        "BULLISH_ENGULFING",
        "HAMMER",
        "SHOOTING_STAR",
        "GAP_DOWN",
        "GAP_UP",
    ]
    df[bool_columns] = df[bool_columns].fillna(False)
    return df


def calculate_qqq_indicators(qqq_ohlcv: pd.DataFrame) -> pd.DataFrame:
    """QQQ 이동평균, RSI, 조정폭, 캔들 패턴을 계산합니다."""
    df = qqq_ohlcv.copy()
    df["MA5"] = df["Close"].rolling(window=5, min_periods=5).mean()
    df["MA20"] = df["Close"].rolling(window=20, min_periods=20).mean()
    df["MA60"] = df["Close"].rolling(window=60, min_periods=60).mean()
    df["MA120"] = df["Close"].rolling(window=120, min_periods=120).mean()
    df["RSI"] = calculate_rsi(df["Close"], window=14)
    df["QQQ_20D_HIGH"] = df["Close"].rolling(window=20, min_periods=20).max()
    df["QQQ_DRAWDOWN_20D"] = df["Close"] / df["QQQ_20D_HIGH"] - 1
    return calculate_candle_features(df)


def build_analysis_market(market_data: pd.DataFrame, qqq: pd.DataFrame) -> pd.DataFrame:
    """가격 데이터와 기술적 지표를 하나의 표로 합쳐 점수 계산에 사용합니다."""
    if market_data.empty:
        return pd.DataFrame()

    technical = qqq[
        [
            "Close",
            "MA5",
            "MA20",
            "MA60",
            "MA120",
            "RSI",
            "QQQ_20D_HIGH",
            "QQQ_DRAWDOWN_20D",
        ]
    ].rename(
        columns={
            "Close": "QQQ",
            "MA5": "QQQ_MA5",
            "MA20": "QQQ_MA20",
            "MA60": "QQQ_MA60",
            "MA120": "QQQ_MA120",
        }
    )

    combined = market_data.drop(columns=list(technical.columns), errors="ignore").join(
        technical,
        how="outer",
    )
    combined = combined.sort_index().ffill()

    for symbol in ["HYG", "SMH"]:
        if symbol in combined.columns:
            combined[f"{symbol}_MA20"] = combined[symbol].rolling(window=20, min_periods=20).mean()
            combined[f"{symbol}_MA60"] = combined[symbol].rolling(window=60, min_periods=60).mean()

    return combined.ffill()


def latest_value(df: pd.DataFrame, column: str) -> float:
    """가장 최근의 유효한 값을 가져옵니다."""
    if column not in df.columns:
        return np.nan
    series = pd.to_numeric(df[column], errors="coerce").dropna()
    if series.empty:
        return np.nan
    return safe_float(series.iloc[-1])


def clean_series(df: pd.DataFrame, column: str) -> pd.Series:
    """변화율 계산에 사용할 수 있는 숫자 시리즈만 남깁니다."""
    if column not in df.columns:
        return pd.Series(dtype=float)
    return pd.to_numeric(df[column], errors="coerce").dropna()


def pct_change_over_period(df: pd.DataFrame, column: str, periods: int) -> float:
    """N거래일 전 대비 변화율을 계산합니다."""
    series = clean_series(df, column)
    if len(series) <= periods:
        return np.nan
    previous = safe_float(series.iloc[-periods - 1])
    current = safe_float(series.iloc[-1])
    if not has_value(previous) or previous == 0 or not has_value(current):
        return np.nan
    return current / previous - 1


def diff_over_period(df: pd.DataFrame, column: str, periods: int) -> float:
    """N거래일 전 대비 변화폭을 계산합니다. 금리처럼 %p 변화에 사용합니다."""
    series = clean_series(df, column)
    if len(series) <= periods:
        return np.nan
    previous = safe_float(series.iloc[-periods - 1])
    current = safe_float(series.iloc[-1])
    if not has_value(previous) or not has_value(current):
        return np.nan
    return current - previous


def add_reason(
    reasons: List[Dict[str, object]],
    category: str,
    participant: str,
    points: float,
    reason: str,
) -> None:
    """점수에 영향을 준 이유를 표로 보여주기 위해 저장합니다."""
    reasons.append(
        {
            "구분": category,
            "참여자": participant,
            "점수": round(float(points), 1),
            "근거": reason,
        }
    )


def calculate_risk_score(
    market: pd.DataFrame,
    qqq: pd.DataFrame,
) -> Tuple[float, List[Dict[str, object]]]:
    """요구사항의 기준에 따라 단기 조정 위험도를 계산합니다."""
    reasons: List[Dict[str, object]] = []
    score = 0.0

    vix = latest_value(market, "VIX")
    us10y = latest_value(market, "US10Y")
    us2y = latest_value(market, "US2Y")
    real10y = latest_value(market, "REAL10Y")
    dxy = latest_value(market, "DXY")
    wti = latest_value(market, "WTI")
    breakeven = latest_value(market, "BREAKEVEN10Y")
    hy_spread = latest_value(market, "HY_SPREAD")
    hyg = latest_value(market, "HYG")
    hyg_ma20 = latest_value(market, "HYG_MA20")
    hyg_ma60 = latest_value(market, "HYG_MA60")
    smh = latest_value(market, "SMH")
    smh_ma20 = latest_value(market, "SMH_MA20")
    smh_ma60 = latest_value(market, "SMH_MA60")
    qqq_close = latest_value(market, "QQQ")
    qqq_ma5 = latest_value(market, "QQQ_MA5")
    qqq_ma20 = latest_value(market, "QQQ_MA20")
    qqq_ma60 = latest_value(market, "QQQ_MA60")
    qqq_rsi = latest_value(market, "RSI")

    def add(points: float, category: str, participant: str, reason: str) -> None:
        nonlocal score
        score += points
        add_reason(reasons, category, participant, points, reason)

    # 7-1. VIX 점수
    if has_value(vix):
        if vix >= 25:
            add(25, "VIX", "시장 트레이더", "VIX 25 이상: 위험회피 강함")
        elif vix >= 20:
            add(15, "VIX", "시장 트레이더", "VIX 20 이상: 단기 조정 경계")
        elif vix >= 18:
            add(10, "VIX", "시장 트레이더", "VIX 18 이상: 변동성 상승 초기")
        elif vix >= 15:
            add(5, "VIX", "시장 트레이더", "VIX 15 이상: 정상 범위 내 경계")

        if pct_change_over_period(market, "VIX", 5) >= 0.20:
            add(10, "VIX", "시장 트레이더", "VIX 5거래일 20% 이상 상승")

    # 7-2. 미국 10년물 금리 점수
    if has_value(us10y):
        if us10y >= 4.7:
            add(15, "금리", "유명 애널리스트", "미국 10년물 4.7% 이상: 성장주 부담 확대")
        elif us10y >= 4.5:
            add(10, "금리", "유명 애널리스트", "미국 10년물 4.5% 이상: 금리 부담")
        elif us10y >= 4.2:
            add(5, "금리", "유명 애널리스트", "미국 10년물 4.2% 이상: 금리 경계")

        if diff_over_period(market, "US10Y", 10) >= 0.25:
            add(8, "금리", "유명 애널리스트", "10년물 금리 10거래일 25bp 이상 상승")

    # 7-3. 미국 2년물 금리 점수
    if has_value(us2y):
        if us2y >= 4.4:
            add(12, "금리", "유명 애널리스트", "미국 2년물 4.4% 이상: 정책금리 부담")
        elif us2y >= 4.2:
            add(8, "금리", "유명 애널리스트", "미국 2년물 4.2% 이상: 정책금리 경계")

    # 7-4. 실질금리 점수
    if has_value(real10y):
        if real10y >= 2.2:
            add(12, "실질금리", "보수적 가치투자자", "10년 실질금리 2.2% 이상: 고PER 성장주 부담")
        elif real10y >= 2.0:
            add(8, "실질금리", "보수적 가치투자자", "10년 실질금리 2.0% 이상: 밸류에이션 압박")

    # 7-5. DXY 점수
    if has_value(dxy):
        if dxy >= 107:
            add(15, "달러", "유명 애널리스트", "DXY 107 이상: 강한 달러 부담")
        elif dxy >= 105:
            add(10, "달러", "유명 애널리스트", "DXY 105 이상: 위험자산 부담")
        elif dxy >= 103:
            add(5, "달러", "유명 애널리스트", "DXY 103 이상: 달러 강세 경계")

        if pct_change_over_period(market, "DXY", 10) >= 0.02:
            add(5, "달러", "유명 애널리스트", "DXY 10거래일 2% 이상 상승")

    # 7-6. WTI 점수
    if has_value(wti):
        if wti >= 90:
            add(15, "유가", "유명 애널리스트", "WTI 90달러 이상: 인플레이션 재점화 우려")
        elif wti >= 85:
            add(10, "유가", "유명 애널리스트", "WTI 85달러 이상: 유가 부담")
        elif wti >= 80:
            add(5, "유가", "유명 애널리스트", "WTI 80달러 이상: 유가 경계")

        if pct_change_over_period(market, "WTI", 20) >= 0.10:
            add(5, "유가", "유명 애널리스트", "WTI 20거래일 10% 이상 상승")

    # 7-7. 기대인플레이션 점수
    if has_value(breakeven):
        if breakeven >= 2.5:
            add(10, "기대인플레이션", "유명 애널리스트", "10년 기대인플레이션 2.5% 이상")
        elif breakeven >= 2.4:
            add(6, "기대인플레이션", "유명 애널리스트", "10년 기대인플레이션 2.4% 이상")

    # 7-8. HY 스프레드 및 HYG 점수
    if has_value(hy_spread):
        if hy_spread >= 4.0:
            add(15, "신용", "보수적 가치투자자", "HY 스프레드 4.0% 이상: 신용 스트레스 확대")
        elif hy_spread >= 3.5:
            add(8, "신용", "보수적 가치투자자", "HY 스프레드 3.5% 이상: 위험선호 약화")

    if has_value(hyg) and has_value(hyg_ma60) and hyg < hyg_ma60:
        add(8, "신용", "시장 트레이더", "HYG 60일선 이탈: 하이일드 채권 약세")
    elif has_value(hyg) and has_value(hyg_ma20) and hyg < hyg_ma20:
        add(5, "신용", "시장 트레이더", "HYG 20일선 이탈: 신용시장 경계")

    # 7-9. SMH 반도체 주도력 점수
    if has_value(smh) and has_value(smh_ma60) and smh < smh_ma60:
        add(15, "반도체 주도력", "차트분석가", "SMH 60일선 이탈: 반도체 추세 훼손")
    elif has_value(smh) and has_value(smh_ma20) and smh < smh_ma20:
        add(10, "반도체 주도력", "차트분석가", "SMH 20일선 이탈: 반도체 주도력 약화")

    qqq_change_10 = pct_change_over_period(market, "QQQ", 10)
    smh_change_10 = pct_change_over_period(market, "SMH", 10)
    if has_value(qqq_change_10) and has_value(smh_change_10):
        if qqq_change_10 > 0 and smh_change_10 < 0:
            add(5, "반도체 주도력", "차트분석가", "QQQ 상승 중 SMH 약세: 주도력 분산")

    # 7-10. QQQ 자체 차트 점수
    if has_value(qqq_close) and has_value(qqq_ma60) and qqq_close < qqq_ma60:
        add(25, "QQQ 추세", "차트분석가", "QQQ 60일선 이탈: 중기 추세 훼손 가능")
    elif has_value(qqq_close) and has_value(qqq_ma20) and qqq_close < qqq_ma20:
        add(15, "QQQ 추세", "차트분석가", "QQQ 20일선 이탈: 단기 조정 가능")
    elif has_value(qqq_close) and has_value(qqq_ma5) and qqq_close < qqq_ma5:
        add(5, "QQQ 추세", "시장 트레이더", "QQQ 5일선 이탈: 단기 탄력 약화")

    if has_value(qqq_rsi):
        if qqq_rsi >= 75:
            add(10, "RSI", "차트분석가", "QQQ RSI 75 이상: 단기 과열")
        elif qqq_rsi >= 70:
            add(5, "RSI", "차트분석가", "QQQ RSI 70 이상: 과열 경계")
        elif qqq_rsi < 50:
            add(10, "RSI", "시장 트레이더", "QQQ RSI 50 이하: 상승 탄력 약화")

    # 7-11. 조합 위험 점수
    if has_value(vix) and has_value(qqq_close) and has_value(qqq_ma5):
        if vix > 20 and qqq_close < qqq_ma5:
            add(10, "조합 위험", "시장 트레이더", "조합 위험: VIX 20 이상 + QQQ 5일선 이탈")

    if has_value(vix) and has_value(qqq_close) and has_value(qqq_ma20):
        if vix > 25 and qqq_close < qqq_ma20:
            add(15, "조합 위험", "시장 트레이더", "조합 위험: VIX 25 이상 + QQQ 20일선 이탈")

    if has_value(us10y) and has_value(dxy):
        if us10y > 4.6 and dxy > 105:
            add(10, "조합 위험", "유명 애널리스트", "조합 위험: 10년물 4.6% 이상 + DXY 105 이상")

    if has_value(wti) and has_value(breakeven):
        if wti > 90 and breakeven > 2.45:
            add(10, "조합 위험", "유명 애널리스트", "조합 위험: WTI 90달러 이상 + 기대인플레이션 상승")

    if has_value(hy_spread) and has_value(vix):
        if hy_spread > 4.0 and vix > 20:
            add(12, "조합 위험", "보수적 가치투자자", "조합 위험: HY 스프레드 확대 + VIX 20 이상")

    if has_value(smh) and has_value(smh_ma20) and has_value(qqq_close) and has_value(qqq_ma20):
        if smh < smh_ma20 and qqq_close < qqq_ma20:
            add(10, "조합 위험", "차트분석가", "조합 위험: SMH 20일선 이탈 + QQQ 20일선 이탈")

    # 9-1. 캔들 위험 점수
    if not qqq.empty:
        latest = qqq.iloc[-1]
        close = safe_float(latest.get("Close"))
        high_60 = safe_float(qqq["Close"].dropna().tail(60).max())
        high_zone = has_value(close) and has_value(high_60) and close >= high_60 * 0.97

        if bool(latest.get("LONG_UPPER_WICK", False)) and high_zone:
            add(5, "캔들", "차트분석가", "고점권 긴 윗꼬리: 매도 압력 증가")

        if bool(latest.get("SHOOTING_STAR", False)) and high_zone:
            add(8, "캔들", "차트분석가", "고점권 유성형 캔들: 단기 피로 신호")

        if bool(latest.get("BEARISH_ENGULFING", False)):
            add(8, "캔들", "시장 트레이더", "음봉 장악형: 단기 반전 가능성")

        if bool(latest.get("LARGE_BEARISH", False)) and bool(latest.get("VOLUME_SPIKE", False)):
            add(10, "캔들", "시장 트레이더", "거래량 동반 장대음봉: 강한 매도 압력")

        if (
            bool(latest.get("GAP_DOWN", False))
            and has_value(close)
            and has_value(qqq_ma5)
            and close < qqq_ma5
        ):
            add(10, "캔들", "시장 트레이더", "갭하락 후 5일선 이탈: 단기 심리 악화")

        recent_3 = qqq.tail(3)
        if (
            int(recent_3["BEARISH"].fillna(False).sum()) >= 2
            and int(recent_3["VOLUME_SPIKE"].fillna(False).sum()) >= 1
        ):
            add(5, "캔들", "시장 트레이더", "최근 3일 중 음봉 다수 + 거래량 증가")

    return clamp_score(score), reasons


def calculate_opportunity_score(
    market: pd.DataFrame,
    qqq: pd.DataFrame,
    risk_score: float,
) -> Tuple[float, float, List[Dict[str, object]], Optional[str]]:
    """요구사항의 기준에 따라 조정 후 매수 관심도를 계산합니다."""
    reasons: List[Dict[str, object]] = []
    raw_score = 0.0
    adjustment_note: Optional[str] = None

    qqq_close = latest_value(market, "QQQ")
    qqq_ma20 = latest_value(market, "QQQ_MA20")
    qqq_ma60 = latest_value(market, "QQQ_MA60")
    qqq_rsi = latest_value(market, "RSI")
    drawdown = latest_value(market, "QQQ_DRAWDOWN_20D")
    vix = latest_value(market, "VIX")

    def add(points: float, category: str, participant: str, reason: str) -> None:
        nonlocal raw_score
        raw_score += points
        add_reason(reasons, category, participant, points, reason)

    # 8-1. 고점 대비 조정폭
    if has_value(drawdown):
        if drawdown <= -0.08:
            add(40, "조정폭", "보수적 가치투자자", "QQQ 20일 고점 대비 8% 이상 조정")
        elif drawdown <= -0.05:
            add(30, "조정폭", "보수적 가치투자자", "QQQ 20일 고점 대비 5% 이상 조정")
        elif drawdown <= -0.03:
            add(18, "조정폭", "보수적 가치투자자", "QQQ 20일 고점 대비 3% 이상 조정")

    # 8-2. 60일선 접근
    if has_value(qqq_close) and has_value(qqq_ma60):
        distance_to_ma60 = abs(qqq_close / qqq_ma60 - 1)
        if distance_to_ma60 <= 0.02:
            add(25, "이동평균", "차트분석가", "QQQ가 60일선 2% 이내 접근")

    # 8-3. RSI 과매도
    if has_value(qqq_rsi):
        if qqq_rsi <= 35:
            add(25, "RSI", "보수적 가치투자자", "QQQ RSI 35 이하: 과매도 가능성")
        elif qqq_rsi <= 45:
            add(15, "RSI", "보수적 가치투자자", "QQQ RSI 45 이하: 조정 후 관심 구간")

    # 9-2. 캔들 기회 점수
    if not qqq.empty:
        latest = qqq.iloc[-1]
        close = safe_float(latest.get("Close"))
        near_20ma = has_value(close) and has_value(qqq_ma20) and abs(close / qqq_ma20 - 1) <= 0.02
        near_60ma = has_value(close) and has_value(qqq_ma60) and abs(close / qqq_ma60 - 1) <= 0.02
        vix_high = has_value(vix) and vix >= 20

        if bool(latest.get("LONG_LOWER_WICK", False)) and near_20ma:
            add(8, "캔들", "차트분석가", "20일선 부근 긴 아랫꼬리: 단기 매수세 유입")

        if bool(latest.get("LONG_LOWER_WICK", False)) and near_60ma:
            add(12, "캔들", "차트분석가", "60일선 부근 긴 아랫꼬리: 중기 지지 확인 가능성")

        if bool(latest.get("HAMMER", False)) and has_value(qqq_rsi) and qqq_rsi <= 45:
            add(10, "캔들", "시장 트레이더", "RSI 45 이하 + 망치형 캔들: 반등 시도 가능성")

        if bool(latest.get("BULLISH_ENGULFING", False)):
            add(8, "캔들", "시장 트레이더", "양봉 장악형: 매수세 반전 가능성")

        if bool(latest.get("LARGE_BULLISH", False)) and bool(latest.get("VOLUME_SPIKE", False)):
            add(6, "캔들", "시장 트레이더", "거래량 동반 장대양봉: 매수세 확인")

        if bool(latest.get("LONG_LOWER_WICK", False)) and vix_high:
            add(8, "캔들", "시장 트레이더", "VIX 20 이상에서 긴 아랫꼬리: 공포 속 저가매수 유입")

    adjusted_score = raw_score
    if risk_score >= 80:
        adjusted_score = raw_score * 0.6
        adjustment_note = "Risk Score가 80 이상이라 Opportunity Score에 0.6배 보정을 적용했습니다."
    elif risk_score >= 60:
        adjusted_score = raw_score * 0.8
        adjustment_note = "Risk Score가 60 이상이라 Opportunity Score에 0.8배 보정을 적용했습니다."

    return clamp_score(adjusted_score), raw_score, reasons, adjustment_note


def calculate_action_score(risk_score: float, opportunity_score: float) -> float:
    """Risk와 Opportunity를 합쳐 최종 판단추 점수를 계산합니다."""
    if risk_score >= 80:
        action_score = max(risk_score - opportunity_score * 0.15, 70)
    elif risk_score >= 60:
        action_score = risk_score - opportunity_score * 0.20
    else:
        action_score = risk_score - opportunity_score * 0.35
    return clamp_score(action_score)


def get_action_label(action_score: float) -> Tuple[str, str]:
    """Action Score를 사람이 읽기 쉬운 보조 판단 라벨로 바꿉니다."""
    if action_score <= 20:
        return "매수 관심 높음", "위험 부담이 낮아 적극적인 관심 구간입니다."
    if action_score <= 40:
        return "분할 매수 관심", "상승 여지가 있어 나누어 접근을 검토할 수 있습니다."
    if action_score <= 60:
        return "관망", "방향성이 뚜렷하지 않아 추격매수는 신중한 구간입니다."
    if action_score <= 80:
        return "주의", "단기 조정 위험이 커져 신규 진입은 신중한 구간입니다."
    return "위험 회피", "변동성과 하락 위험이 커 리스크 관리가 우선인 구간입니다."


def format_value(value: float, suffix: str = "", decimals: int = 2) -> str:
    """화면에 보여줄 숫자 형식을 통일합니다."""
    if not has_value(value):
        return "N/A"
    return f"{value:,.{decimals}f}{suffix}"


def format_delta_pct(value: float) -> Optional[str]:
    """st.metric에 표시할 변화율 문자열입니다."""
    if not has_value(value):
        return None
    return f"{value * 100:+.2f}%"


def format_delta_point(value: float) -> Optional[str]:
    """금리처럼 %p 변화가 자연스러운 지표에 사용합니다."""
    if not has_value(value):
        return None
    return f"{value:+.2f}%p"


def reasons_to_dataframe(reasons: List[Dict[str, object]]) -> pd.DataFrame:
    """판단 근거 표를 항상 같은 컬럼 순서로 만듭니다."""
    columns = ["구분", "점수", "근거"]
    if not reasons:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(reasons)[columns].sort_values("점수", ascending=False)


def score_color(value: float) -> str:
    """점수대에 맞는 색상을 반환합니다."""
    if value >= 80:
        return "#dc2626"
    if value >= 60:
        return "#f97316"
    if value >= 40:
        return "#eab308"
    if value >= 20:
        return "#84cc16"
    return "#16a34a"


def action_color(action_score: float) -> str:
    """최종 판단 점수에 맞는 토스식 포인트 색상을 반환합니다."""
    if action_score <= 40:
        return "#3182f6"
    if action_score <= 60:
        return "#8b95a1"
    if action_score <= 80:
        return "#f59f00"
    return "#f03e3e"


def render_score_card(title: str, value: float, caption: str, color: Optional[str] = None) -> None:
    """게이지 대신 작은 가로 막대 카드로 보조 점수를 보여줍니다."""
    safe_value = clamp_score(value)
    color = color or score_color(safe_value)
    st.markdown(
        f"""
        <div class="score-card">
            <div class="score-card-title">{title}</div>
            <div class="score-card-value">{safe_value:.1f}점</div>
            <div class="score-bar-track">
                <div class="score-bar-fill" style="width: {safe_value:.1f}%; background: {color};"></div>
            </div>
            <div class="score-card-caption">{caption}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_modern_decision_summary(
    action_score: float,
    action_label: str,
    action_description: str,
    risk_score: float,
    opportunity_score: float,
    anchor_date: pd.Timestamp,
) -> None:
    """최상단 판단 영역을 토스식 요약 카드로 표시합니다."""
    action_score = clamp_score(action_score)
    risk_score = clamp_score(risk_score)
    opportunity_score = clamp_score(opportunity_score)
    accent = action_color(action_score)
    risk_color = score_color(risk_score)
    opportunity_color = "#3182f6" if opportunity_score > 0 else "#d1d6db"
    pill_bg = f"{accent}18"

    st.markdown(
        f"""
        <div class="decision-hero">
            <div class="decision-main">
                <div>
                    <div class="hero-eyebrow">오늘의 QQQ 판단</div>
                    <div class="decision-status-row">
                        <div class="decision-status">{action_label}</div>
                        <div class="decision-pill" style="color: {accent}; background: {pill_bg};">
                            {action_score:.1f}점
                        </div>
                    </div>
                    <div class="decision-desc">{action_description}</div>
                </div>
                <div class="decision-score-row">
                    <div class="decision-score-label">
                        <span>최종 판단 점수</span>
                        <span class="decision-score-value">{action_score:.1f}</span>
                    </div>
                    <div class="modern-track">
                        <div class="modern-fill" style="width: {action_score:.1f}%; background: {accent};"></div>
                    </div>
                </div>
            </div>
            <div class="decision-side">
                <div class="side-title">점수 구성</div>
                <div class="mini-score-grid">
                    <div class="mini-score-card">
                        <div class="mini-score-title">위험도</div>
                        <div class="mini-score-value">{risk_score:.1f}점</div>
                        <div class="modern-track">
                            <div class="modern-fill" style="width: {risk_score:.1f}%; background: {risk_color};"></div>
                        </div>
                        <div class="mini-score-caption">높을수록 조정 위험이 큽니다.</div>
                    </div>
                    <div class="mini-score-card">
                        <div class="mini-score-title">매수 관심도</div>
                        <div class="mini-score-value">{opportunity_score:.1f}점</div>
                        <div class="modern-track">
                            <div class="modern-fill" style="width: {opportunity_score:.1f}%; background: {opportunity_color};"></div>
                        </div>
                        <div class="mini-score-caption">높을수록 조정 후 관심도가 큽니다.</div>
                    </div>
                </div>
                <div class="date-row">기준일 {anchor_date.strftime('%Y-%m-%d')}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_data_basis(
    anchor_date: pd.Timestamp,
    realtime_snapshot: Dict[str, object],
) -> None:
    """데이터가 언제 기준인지 상단에 명시적으로 표시합니다."""
    app_checked_at = pd.Timestamp.now(tz="Asia/Seoul").strftime("%Y-%m-%d %H:%M KST")
    realtime_price = safe_float(realtime_snapshot.get("price"))
    realtime_timestamp = realtime_snapshot.get("timestamp") or "조회 실패"
    realtime_value = format_value(realtime_price, "$", 2) if has_value(realtime_price) else "N/A"

    st.markdown(
        f"""
        <div class="basis-grid">
            <div class="basis-card">
                <div class="basis-label">점수 계산 기준</div>
                <div class="basis-value">{anchor_date.strftime('%Y-%m-%d')} 일봉</div>
                <div class="basis-caption">Risk, Opportunity, Action Score는 이 날짜의 종가와 일봉 지표 기준입니다.</div>
            </div>
            <div class="basis-card">
                <div class="basis-label">Yahoo 참고 현재가</div>
                <div class="basis-value">{realtime_value}</div>
                <div class="basis-caption">{realtime_timestamp} 기준. 거래소/무료 데이터 특성상 지연될 수 있습니다.</div>
            </div>
            <div class="basis-card">
                <div class="basis-label">앱 조회 시각</div>
                <div class="basis-value">{app_checked_at}</div>
                <div class="basis-caption">새로고침 버튼을 누르면 캐시를 비우고 데이터를 다시 요청합니다.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def make_gauge(value: float, title: str) -> go.Figure:
    """0~100 점수용 게이지 차트를 만듭니다."""
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=round(value, 1),
            number={"suffix": "점", "font": {"size": 30}},
            title={"text": title, "font": {"size": 18}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#111827"},
                "bar": {"color": "rgba(17, 24, 39, 0.18)"},
                "steps": GAUGE_STEPS,
                "threshold": {
                    "line": {"color": "#111827", "width": 4},
                    "thickness": 0.78,
                    "value": value,
                },
            },
        )
    )
    fig.update_layout(
        height=260,
        margin=dict(l=18, r=18, t=48, b=8),
        paper_bgcolor="white",
        font={"family": "Pretendard, Segoe UI, sans-serif", "color": "#334155"},
    )
    return fig


def make_qqq_candlestick_chart(qqq: pd.DataFrame) -> Optional[go.Figure]:
    """QQQ 캔들차트와 주요 이동평균선을 표시합니다."""
    if qqq.empty:
        return None

    chart_df = qqq.dropna(subset=["Open", "High", "Low", "Close"]).tail(180)
    if chart_df.empty:
        return None

    fig = go.Figure()
    fig.add_trace(
        go.Candlestick(
            x=chart_df.index,
            open=chart_df["Open"],
            high=chart_df["High"],
            low=chart_df["Low"],
            close=chart_df["Close"],
            name="QQQ",
            increasing_line_color="#16a34a",
            decreasing_line_color="#dc2626",
        )
    )

    ma_settings = {
        "MA20": "#2563eb",
        "MA60": "#f59e0b",
        "MA120": "#7c3aed",
    }
    for ma_column, color in ma_settings.items():
        if ma_column in chart_df.columns and not chart_df[ma_column].dropna().empty:
            fig.add_trace(
                go.Scatter(
                    x=chart_df.index,
                    y=chart_df[ma_column],
                    mode="lines",
                    name=ma_column,
                    line=dict(color=color, width=1.8),
                )
            )

    fig.update_layout(
        title="QQQ 캔들차트와 이동평균선",
        height=540,
        margin=dict(l=20, r=20, t=55, b=20),
        xaxis_rangeslider_visible=False,
        yaxis_title="가격",
        legend=dict(orientation="h", y=1.02, x=0),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": "Pretendard, Segoe UI, sans-serif", "color": "#334155"},
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#edf2f7", zeroline=False)
    return fig


def make_line_chart(
    df: pd.DataFrame,
    columns: List[str],
    title: str,
    y_title: str = "",
) -> Optional[go.Figure]:
    """단일 축 라인차트를 만듭니다."""
    if df.empty:
        return None

    fig = go.Figure()
    added = False

    for column in columns:
        if column in df.columns and not df[column].dropna().empty:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df[column],
                    mode="lines",
                    name=column,
                    line=dict(width=2),
                )
            )
            added = True

    if not added:
        return None

    fig.update_layout(
        title=title,
        height=340,
        margin=dict(l=20, r=20, t=50, b=20),
        yaxis_title=y_title,
        legend=dict(orientation="h", y=1.02, x=0),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": "Pretendard, Segoe UI, sans-serif", "color": "#334155"},
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#edf2f7", zeroline=False)
    return fig


def make_wti_breakeven_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """WTI와 기대인플레이션은 단위가 달라 보조축으로 표시합니다."""
    if df.empty:
        return None

    has_wti = "WTI" in df.columns and not df["WTI"].dropna().empty
    has_breakeven = "BREAKEVEN10Y" in df.columns and not df["BREAKEVEN10Y"].dropna().empty

    if not has_wti and not has_breakeven:
        return None

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    if has_wti:
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df["WTI"],
                mode="lines",
                name="WTI",
                line=dict(color="#ea580c", width=2),
            ),
            secondary_y=False,
        )

    if has_breakeven:
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df["BREAKEVEN10Y"],
                mode="lines",
                name="BREAKEVEN10Y",
                line=dict(color="#2563eb", width=2),
            ),
            secondary_y=True,
        )

    fig.update_layout(
        title="WTI 유가와 10년 기대인플레이션",
        height=360,
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(orientation="h", y=1.02, x=0),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": "Pretendard, Segoe UI, sans-serif", "color": "#334155"},
    )
    fig.update_yaxes(title_text="WTI 가격", secondary_y=False)
    fig.update_yaxes(title_text="기대인플레이션(%)", secondary_y=True)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#edf2f7", zeroline=False)
    return fig


def render_metric(
    label: str,
    value: float,
    suffix: str = "",
    decimals: int = 2,
    delta: Optional[str] = None,
) -> None:
    """핵심 지표를 st.metric으로 표시합니다."""
    delta_html = f'<div class="data-metric-delta">{delta}</div>' if delta else ""
    st.markdown(
        f"""
        <div class="data-metric-card">
            <div class="data-metric-label">{label}</div>
            <div class="data-metric-value">{format_value(value, suffix, decimals)}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_reason_table(title: str, reasons: List[Dict[str, object]], show_details: bool) -> None:
    """위험 원인과 기회 원인을 표로 보여줍니다."""
    st.subheader(title)
    df = reasons_to_dataframe(reasons)

    if df.empty:
        st.info("현재 기준으로 큰 가점 요인이 없습니다.")
        return

    if not show_details:
        df = df.head(6)
        st.caption("상세 판단 근거 보기를 켜면 전체 항목을 볼 수 있습니다.")

    st.dataframe(df, use_container_width=True, hide_index=True)


def build_candle_analysis(qqq: pd.DataFrame) -> Tuple[str, pd.DataFrame, pd.DataFrame]:
    """최신 QQQ 캔들을 사용자가 읽기 쉬운 설명과 표로 정리합니다."""
    pattern_columns = [
        ("LONG_UPPER_WICK", "긴 윗꼬리", "장중 상승을 유지하지 못해 매도 압력이 있었는지 봅니다."),
        ("LONG_LOWER_WICK", "긴 아랫꼬리", "장중 하락 후 저가 매수세가 들어왔는지 봅니다."),
        ("LARGE_BEARISH", "장대음봉", "평소보다 큰 하락 몸통이 나왔는지 봅니다."),
        ("LARGE_BULLISH", "장대양봉", "평소보다 큰 상승 몸통이 나왔는지 봅니다."),
        ("BEARISH_ENGULFING", "음봉 장악형", "전일 상승 캔들을 하락 캔들이 덮었는지 봅니다."),
        ("BULLISH_ENGULFING", "양봉 장악형", "전일 하락 캔들을 상승 캔들이 덮었는지 봅니다."),
        ("HAMMER", "망치형", "아랫꼬리가 길고 몸통이 작아 반등 시도 가능성이 있는지 봅니다."),
        ("SHOOTING_STAR", "유성형", "윗꼬리가 길고 몸통이 작아 고점 피로가 있는지 봅니다."),
        ("GAP_DOWN", "갭하락", "전일 저가보다 낮게 출발했는지 봅니다."),
        ("GAP_UP", "갭상승", "전일 고가보다 높게 출발했는지 봅니다."),
        ("VOLUME_SPIKE", "거래량 급증", "20일 평균 대비 거래량이 30% 이상 늘었는지 봅니다."),
    ]
    risk_patterns = {"긴 윗꼬리", "장대음봉", "음봉 장악형", "유성형", "갭하락"}
    opportunity_patterns = {"긴 아랫꼬리", "장대양봉", "양봉 장악형", "망치형", "갭상승"}

    if qqq.empty:
        empty_context = pd.DataFrame(columns=["항목", "값"])
        empty_patterns = pd.DataFrame(columns=["캔들 신호", "상태", "해석"])
        return "QQQ 캔들 데이터가 부족해 캔들 분석을 표시할 수 없습니다.", empty_context, empty_patterns

    latest = qqq.iloc[-1]
    close = safe_float(latest.get("Close"))
    open_price = safe_float(latest.get("Open"))
    ma20 = safe_float(latest.get("MA20"))
    ma60 = safe_float(latest.get("MA60"))
    body_ratio = safe_float(latest.get("BODY_RATIO"))
    upper_ratio = safe_float(latest.get("UPPER_WICK_RATIO"))
    lower_ratio = safe_float(latest.get("LOWER_WICK_RATIO"))
    volume = safe_float(latest.get("Volume"))
    avg_volume = safe_float(latest.get("AVG_VOLUME_20"))
    volume_ratio = volume / avg_volume if has_value(volume) and has_value(avg_volume) and avg_volume != 0 else np.nan

    recent_3 = qqq.tail(3)
    recent_bearish_count = int(recent_3["BEARISH"].fillna(False).sum()) if "BEARISH" in recent_3 else 0
    recent_volume_spike_count = int(recent_3["VOLUME_SPIKE"].fillna(False).sum()) if "VOLUME_SPIKE" in recent_3 else 0

    if bool(latest.get("BULLISH", False)):
        candle_direction = "양봉"
    elif bool(latest.get("BEARISH", False)):
        candle_direction = "음봉"
    else:
        candle_direction = "보합형"

    context_rows = [
        {"항목": "기준일", "값": latest.name.strftime("%Y-%m-%d") if hasattr(latest.name, "strftime") else str(latest.name)},
        {"항목": "캔들 방향", "값": candle_direction},
        {"항목": "몸통 비율", "값": format_value(body_ratio * 100 if has_value(body_ratio) else np.nan, "%", 1)},
        {"항목": "윗꼬리 비율", "값": format_value(upper_ratio * 100 if has_value(upper_ratio) else np.nan, "%", 1)},
        {"항목": "아랫꼬리 비율", "값": format_value(lower_ratio * 100 if has_value(lower_ratio) else np.nan, "%", 1)},
        {"항목": "거래량 / 20일 평균", "값": format_value(volume_ratio, "배", 2)},
        {
            "항목": "MA20과 거리",
            "값": format_value((close / ma20 - 1) * 100 if has_value(close) and has_value(ma20) else np.nan, "%", 2),
        },
        {
            "항목": "MA60과 거리",
            "값": format_value((close / ma60 - 1) * 100 if has_value(close) and has_value(ma60) else np.nan, "%", 2),
        },
        {"항목": "최근 3일 음봉 수", "값": f"{recent_bearish_count}개"},
        {"항목": "최근 3일 거래량 급증 수", "값": f"{recent_volume_spike_count}개"},
    ]

    detected_pattern_rows = []
    active_patterns = []
    for column, label, interpretation in pattern_columns:
        active = bool(latest.get(column, False))
        if active:
            active_patterns.append(label)
            detected_pattern_rows.append(
                {
                    "감지된 신호": label,
                    "분류": "위험" if label in risk_patterns else "기회" if label in opportunity_patterns else "중립",
                    "해석": interpretation,
                }
            )

    active_risk = [name for name in active_patterns if name in risk_patterns]
    active_opportunity = [name for name in active_patterns if name in opportunity_patterns]

    if active_risk and active_opportunity:
        summary = "최근 캔들은 위험 신호와 반등 신호가 함께 감지되어 방향성 확인이 더 필요합니다."
    elif active_risk:
        summary = "최근 캔들은 매도 압력 또는 단기 피로 신호가 상대적으로 더 뚜렷합니다."
    elif active_opportunity:
        summary = "최근 캔들은 저가 매수세 또는 반등 시도 신호가 상대적으로 더 뚜렷합니다."
    else:
        summary = "최근 캔들에서는 뚜렷한 반전 패턴이 제한적입니다. 이동평균선과 거래량을 함께 확인하는 구간입니다."

    if not detected_pattern_rows:
        detected_pattern_rows.append(
            {
                "감지된 신호": "뚜렷한 패턴 없음",
                "분류": "중립",
                "해석": "이번 캔들은 미리 정한 패턴 조건을 충족하지 않았습니다.",
            }
        )

    return summary, pd.DataFrame(context_rows), pd.DataFrame(detected_pattern_rows)


def render_candle_analysis(qqq: pd.DataFrame) -> None:
    """캔들 분석 설명과 표를 화면에 표시합니다."""
    st.subheader("QQQ 캔들 분석")
    summary, context_df, pattern_df = build_candle_analysis(qqq)
    st.info(summary)

    context_col, pattern_col = st.columns([0.85, 1.15])
    with context_col:
        st.markdown("#### 최신 캔들 요약")
        st.dataframe(context_df, use_container_width=True, hide_index=True)
    with pattern_col:
        st.markdown("#### 감지된 패턴")
        st.dataframe(pattern_df, use_container_width=True, hide_index=True)


def build_opportunity_diagnostics(
    market: pd.DataFrame,
    qqq: pd.DataFrame,
    risk_score: float,
) -> pd.DataFrame:
    """Opportunity Score가 왜 낮거나 높은지 조건별로 보여줍니다."""
    qqq_close = latest_value(market, "QQQ")
    qqq_ma20 = latest_value(market, "QQQ_MA20")
    qqq_ma60 = latest_value(market, "QQQ_MA60")
    qqq_rsi = latest_value(market, "RSI")
    drawdown = latest_value(market, "QQQ_DRAWDOWN_20D")
    vix = latest_value(market, "VIX")
    latest = qqq.iloc[-1] if not qqq.empty else pd.Series(dtype=object)

    ma60_distance = abs(qqq_close / qqq_ma60 - 1) if has_value(qqq_close) and has_value(qqq_ma60) else np.nan
    ma20_distance = abs(qqq_close / qqq_ma20 - 1) if has_value(qqq_close) and has_value(qqq_ma20) else np.nan

    rows = [
        {
            "조건": "20일 고점 대비 조정",
            "현재 상태": format_value(drawdown * 100 if has_value(drawdown) else np.nan, "%", 2),
            "점수 발생 기준": "-3% 이하부터",
            "판정": "충족" if has_value(drawdown) and drawdown <= -0.03 else "미충족",
        },
        {
            "조건": "60일선 접근",
            "현재 상태": format_value(ma60_distance * 100 if has_value(ma60_distance) else np.nan, "%", 2),
            "점수 발생 기준": "2% 이내",
            "판정": "충족" if has_value(ma60_distance) and ma60_distance <= 0.02 else "미충족",
        },
        {
            "조건": "RSI 조정 구간",
            "현재 상태": format_value(qqq_rsi, "", 1),
            "점수 발생 기준": "45 이하부터",
            "판정": "충족" if has_value(qqq_rsi) and qqq_rsi <= 45 else "미충족",
        },
        {
            "조건": "20일선 부근 긴 아랫꼬리",
            "현재 상태": f"MA20 거리 {format_value(ma20_distance * 100 if has_value(ma20_distance) else np.nan, '%', 2)}",
            "점수 발생 기준": "긴 아랫꼬리 + MA20 2% 이내",
            "판정": "충족"
            if bool(latest.get("LONG_LOWER_WICK", False)) and has_value(ma20_distance) and ma20_distance <= 0.02
            else "미충족",
        },
        {
            "조건": "반등형 캔들",
            "현재 상태": "감지" if bool(latest.get("HAMMER", False)) or bool(latest.get("BULLISH_ENGULFING", False)) else "미감지",
            "점수 발생 기준": "망치형 또는 양봉 장악형",
            "판정": "충족" if bool(latest.get("HAMMER", False)) or bool(latest.get("BULLISH_ENGULFING", False)) else "미충족",
        },
        {
            "조건": "공포 속 저가매수",
            "현재 상태": f"VIX {format_value(vix, '', 2)}",
            "점수 발생 기준": "VIX 20 이상 + 긴 아랫꼬리",
            "판정": "충족" if has_value(vix) and vix >= 20 and bool(latest.get("LONG_LOWER_WICK", False)) else "미충족",
        },
        {
            "조건": "Risk 보정",
            "현재 상태": f"Risk {risk_score:.1f}점",
            "점수 발생 기준": "Risk 60 이상이면 Opportunity 감점",
            "판정": "보정 적용" if risk_score >= 60 else "보정 없음",
        },
    ]
    return pd.DataFrame(rows)


def render_opportunity_diagnostics(
    market: pd.DataFrame,
    qqq: pd.DataFrame,
    risk_score: float,
    opportunity_score: float,
    opportunity_reasons: List[Dict[str, object]],
) -> None:
    """Opportunity Score가 0점이거나 낮을 때 사용자가 이유를 이해하도록 돕습니다."""
    if opportunity_score > 0 or opportunity_reasons:
        return

    st.info(
        "Opportunity Score가 0점인 이유는 오류가 아니라, 현재 가격이 충분히 조정되었거나 "
        "60일선에 근접했거나 RSI가 과매도권에 들어온 조건이 아직 충족되지 않았기 때문입니다."
    )
    with st.expander("Opportunity 0점 조건 확인", expanded=False):
        st.dataframe(
            build_opportunity_diagnostics(market, qqq, risk_score),
            use_container_width=True,
            hide_index=True,
        )


def build_data_status_messages(market: pd.DataFrame) -> List[str]:
    """현재 계산에 부족한 핵심 데이터가 있는지 사용자에게 알려줍니다."""
    messages = []
    for column in CORE_METRICS:
        if column not in market.columns or market[column].dropna().empty:
            messages.append(f"{column} 데이터가 없어 해당 항목은 점수 계산에서 제외되었습니다.")
    return messages


def is_soft_data_notice(message: str) -> bool:
    """오류가 아니라 정상 우회나 참고 안내에 가까운 메시지인지 구분합니다."""
    soft_keywords = [
        "보조 방식으로 정상 조회",
        "보조 CSV 방식",
        "참고 현재가",
    ]
    return any(keyword in message for keyword in soft_keywords)


def build_participant_summary(
    market: pd.DataFrame,
    risk_score: float,
    opportunity_score: float,
    action_label: str,
    data_messages: List[str],
) -> pd.DataFrame:
    """6명 참여자의 관점으로 판단 요약을 구성합니다."""
    qqq = latest_value(market, "QQQ")
    qqq_ma20 = latest_value(market, "QQQ_MA20")
    qqq_ma60 = latest_value(market, "QQQ_MA60")
    qqq_rsi = latest_value(market, "RSI")
    smh = latest_value(market, "SMH")
    smh_ma20 = latest_value(market, "SMH_MA20")
    vix = latest_value(market, "VIX")
    us10y = latest_value(market, "US10Y")
    dxy = latest_value(market, "DXY")
    real10y = latest_value(market, "REAL10Y")
    hy_spread = latest_value(market, "HY_SPREAD")

    if has_value(qqq) and has_value(qqq_ma60) and qqq < qqq_ma60:
        chart_view = "QQQ가 60일선 아래에 있어 중기 추세 훼손 가능성을 우선 확인합니다."
    elif has_value(qqq) and has_value(qqq_ma20) and qqq < qqq_ma20:
        chart_view = "QQQ가 20일선 아래에 있어 단기 조정 흐름을 경계합니다."
    else:
        chart_view = "QQQ 추세는 이동평균선 기준으로 큰 훼손 신호가 제한적입니다."

    if has_value(smh) and has_value(smh_ma20) and smh < smh_ma20:
        chart_view += " SMH가 20일선 아래라 반도체 주도력은 약해졌습니다."

    macro_items = []
    if has_value(us10y):
        macro_items.append(f"10년물 {us10y:.2f}%")
    if has_value(dxy):
        macro_items.append(f"DXY {dxy:.2f}")
    macro_view = "금리, 달러, 유가, 기대인플레이션 조합을 함께 봅니다."
    if macro_items:
        macro_view += " 현재 핵심값: " + ", ".join(macro_items) + "."

    trader_view = "VIX와 단기 캔들, 5일선 이탈 여부를 중심으로 단기 심리를 점검합니다."
    if has_value(vix):
        trader_view += f" 현재 VIX는 {vix:.2f}입니다."

    value_view = "조정폭, 실질금리, HY 스프레드로 무리한 추격매수 위험을 확인합니다."
    if has_value(real10y) or has_value(hy_spread):
        value_view += f" 실질금리 {format_value(real10y, '%')}, HY 스프레드 {format_value(hy_spread, '%')}."

    developer_view = "Yahoo와 FRED 데이터를 outer join 후 ffill 처리해 계산했습니다."
    if data_messages:
        developer_view += " 일부 데이터는 누락되어 가능한 항목만 계산했습니다."

    ux_view = f"현재 보조 판단 라벨은 {action_label}이며, Risk {risk_score:.1f}점 / Opportunity {opportunity_score:.1f}점입니다."

    return pd.DataFrame(
        [
            {"참여자": "차트분석가", "판단 요약": chart_view},
            {"참여자": "유명 애널리스트", "판단 요약": macro_view},
            {"참여자": "시장 트레이더", "판단 요약": trader_view},
            {"참여자": "보수적 가치투자자", "판단 요약": value_view},
            {"참여자": "코딩 개발자", "판단 요약": developer_view},
            {"참여자": "금융 UX/UI 디자이너", "판단 요약": ux_view},
        ]
    )


def show_beginner_explanation() -> None:
    """초보자가 점수와 지표를 쉽게 이해할 수 있도록 설명합니다."""
    with st.expander("초보자용 설명", expanded=True):
        st.markdown(
            """
            - **Risk Score**가 높다는 것은 QQQ의 단기 조정 위험이 높다는 뜻입니다.
            - **Opportunity Score**가 높다는 것은 조정 후 매수 관심도가 높아졌다는 뜻입니다.
            - **Action Score**는 Risk와 Opportunity를 합친 최종 보조 판단추입니다.
            - Risk가 80 이상이면 Opportunity가 높아도 무리한 매수 신호로 보지 않습니다.
            - 이 도구는 무료 일봉 데이터를 사용하므로 데이터 지연, 누락, 휴장일 차이가 있을 수 있습니다.
            - 이 앱은 투자 보조용이며 매수/매도 추천이 아닙니다.
            """
        )


def show_header() -> None:
    """앱 상단 제목과 투자 유의 문구를 표시합니다."""
    st.title("QQQ 투자판단기")
    st.caption(
        "매크로, 변동성, 신용, 반도체 주도력, QQQ 추세, 캔들 패턴을 결합한 보조 판단 대시보드"
    )
    st.markdown(
        """
        <div class="notice-card">
            이 앱은 투자 보조 판단 도구이며 매수/매도 추천이 아닙니다.
            데이터는 지연되거나 누락될 수 있고, 최종 판단과 책임은 사용자에게 있습니다.
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    inject_custom_css()
    show_header()

    if "refresh_token" not in st.session_state:
        st.session_state.refresh_token = 0

    with st.sidebar:
        st.header("설정")
        period_label = st.radio("데이터 기간 선택", list(PERIOD_OPTIONS.keys()), index=1)
        if st.button("데이터 새로고침", use_container_width=True):
            st.session_state.refresh_token += 1
            st.cache_data.clear()
        show_beginner = st.checkbox("초보자용 설명 보기", value=True)
        show_details = st.checkbox("상세 판단 근거 보기", value=True)
        st.markdown("---")
        st.caption("무료 데이터는 Yahoo Finance와 FRED에서 가져옵니다.")

    if show_beginner:
        show_beginner_explanation()

    with st.spinner("Yahoo Finance와 FRED에서 무료 일봉 데이터를 불러오는 중입니다..."):
        market_data, qqq_raw, display_start, load_messages = load_all_data(
            period_label,
            st.session_state.refresh_token,
        )
        realtime_snapshot, realtime_messages = load_yahoo_realtime_snapshot(
            st.session_state.refresh_token,
        )

    if qqq_raw.empty:
        st.error(
            "QQQ 가격 데이터를 불러오지 못해 앱을 계속 실행할 수 없습니다. "
            "인터넷 연결을 확인하거나 잠시 후 다시 실행해 주세요."
        )
        st.stop()

    if market_data.empty:
        st.error(
            "시장 데이터를 불러오지 못했습니다. 인터넷 연결, Yahoo Finance, FRED 상태를 확인한 뒤 다시 실행해 주세요."
        )
        st.stop()

    qqq = calculate_qqq_indicators(qqq_raw)
    analysis_market = build_analysis_market(market_data, qqq)

    qqq_dates = qqq["Close"].dropna()
    if qqq_dates.empty:
        st.error("QQQ 종가 데이터가 없어 분석을 진행할 수 없습니다.")
        st.stop()

    anchor_date = qqq_dates.index.max()
    analysis_market = analysis_market.loc[analysis_market.index <= anchor_date].ffill()
    qqq = qqq.loc[qqq.index <= anchor_date]

    if len(qqq.dropna(subset=["Close"])) < 60:
        st.error("QQQ 데이터가 60거래일보다 적어 핵심 이동평균과 위험도를 안정적으로 계산하기 어렵습니다.")
        st.stop()

    data_status_messages = build_data_status_messages(analysis_market)
    all_messages = load_messages + realtime_messages + data_status_messages

    if all_messages:
        has_warning_message = any(not is_soft_data_notice(message) for message in all_messages)
        with st.expander("데이터 수집 안내", expanded=has_warning_message):
            st.write("점수 계산은 일봉 기준입니다. 일부 데이터가 늦게 업데이트되면 앱은 가능한 데이터만 사용해 계산합니다.")
            for message in all_messages:
                if is_soft_data_notice(message):
                    st.info(message)
                else:
                    st.warning(message)

    if qqq["MA120"].dropna().empty:
        st.info("현재 데이터 길이에서는 QQQ 120일선 계산이 제한적입니다. 1년 이상 기간을 선택하면 더 안정적입니다.")

    risk_score, risk_reasons = calculate_risk_score(analysis_market, qqq)
    opportunity_score, raw_opportunity_score, opportunity_reasons, adjustment_note = (
        calculate_opportunity_score(analysis_market, qqq, risk_score)
    )
    action_score = calculate_action_score(risk_score, opportunity_score)
    action_label, action_description = get_action_label(action_score)

    st.subheader("최종 판단 요약")
    render_modern_decision_summary(
        action_score,
        action_label,
        action_description,
        risk_score,
        opportunity_score,
        anchor_date,
    )
    render_data_basis(anchor_date, realtime_snapshot)

    st.subheader("핵심 지표 현황")
    metric_cols = st.columns(4)
    with metric_cols[0]:
        render_metric("QQQ", latest_value(analysis_market, "QQQ"), "$", 2, format_delta_pct(pct_change_over_period(analysis_market, "QQQ", 5)))
        render_metric("US10Y", latest_value(analysis_market, "US10Y"), "%", 2, format_delta_point(diff_over_period(analysis_market, "US10Y", 10)))
    with metric_cols[1]:
        render_metric("VIX", latest_value(analysis_market, "VIX"), "", 2, format_delta_pct(pct_change_over_period(analysis_market, "VIX", 5)))
        render_metric("US2Y", latest_value(analysis_market, "US2Y"), "%", 2, format_delta_point(diff_over_period(analysis_market, "US2Y", 10)))
    with metric_cols[2]:
        render_metric("WTI", latest_value(analysis_market, "WTI"), "$", 2, format_delta_pct(pct_change_over_period(analysis_market, "WTI", 20)))
        render_metric("REAL10Y", latest_value(analysis_market, "REAL10Y"), "%", 2, format_delta_point(diff_over_period(analysis_market, "REAL10Y", 10)))
    with metric_cols[3]:
        render_metric("DXY", latest_value(analysis_market, "DXY"), "", 2, format_delta_pct(pct_change_over_period(analysis_market, "DXY", 10)))
        render_metric("HY_SPREAD", latest_value(analysis_market, "HY_SPREAD"), "%", 2, format_delta_point(diff_over_period(analysis_market, "HY_SPREAD", 10)))

    reason_col_1, reason_col_2 = st.columns(2)
    with reason_col_1:
        render_reason_table("위험 원인 카드", risk_reasons, show_details)
    with reason_col_2:
        render_reason_table("매수 관심도 카드", opportunity_reasons, show_details)
        if adjustment_note:
            st.info(adjustment_note)
        elif raw_opportunity_score != opportunity_score:
            st.caption("Opportunity Score는 최종 0~100 범위로 제한되었습니다.")
        render_opportunity_diagnostics(
            analysis_market,
            qqq,
            risk_score,
            opportunity_score,
            opportunity_reasons,
        )

    render_candle_analysis(qqq)

    st.subheader("QQQ 캔들차트")
    candle_fig = make_qqq_candlestick_chart(qqq)
    if candle_fig is None:
        st.warning("QQQ 캔들차트를 그릴 수 있는 OHLC 데이터가 부족합니다.")
    else:
        st.plotly_chart(candle_fig, use_container_width=True)

    display_market = analysis_market.loc[analysis_market.index >= display_start].copy()

    st.subheader("핵심 매크로 차트")
    chart_col_1, chart_col_2 = st.columns(2)
    with chart_col_1:
        vix_fig = make_line_chart(display_market, ["VIX"], "VIX 라인차트", "VIX")
        if vix_fig:
            st.plotly_chart(vix_fig, use_container_width=True)
        else:
            st.warning("VIX 차트를 표시할 데이터가 부족합니다.")

        dxy_fig = make_line_chart(display_market, ["DXY"], "DXY 달러인덱스", "DXY")
        if dxy_fig:
            st.plotly_chart(dxy_fig, use_container_width=True)
        else:
            st.warning("DXY 차트를 표시할 데이터가 부족합니다.")

        hy_fig = make_line_chart(display_market, ["HY_SPREAD"], "HY 스프레드", "%")
        if hy_fig:
            st.plotly_chart(hy_fig, use_container_width=True)
        else:
            st.warning("HY 스프레드 차트를 표시할 데이터가 부족합니다.")

    with chart_col_2:
        rate_fig = make_line_chart(display_market, ["US10Y", "US2Y", "REAL10Y"], "금리: US10Y, US2Y, REAL10Y", "%")
        if rate_fig:
            st.plotly_chart(rate_fig, use_container_width=True)
        else:
            st.warning("금리 차트를 표시할 데이터가 부족합니다.")

        wti_fig = make_wti_breakeven_chart(display_market)
        if wti_fig:
            st.plotly_chart(wti_fig, use_container_width=True)
            st.caption("WTI와 기대인플레이션은 단위가 달라 좌우 축을 나누어 표시했습니다.")
        else:
            st.warning("WTI와 기대인플레이션 차트를 표시할 데이터가 부족합니다.")

    st.subheader("토론 참여자별 판단 요약")
    participant_summary = build_participant_summary(
        analysis_market,
        risk_score,
        opportunity_score,
        action_label,
        all_messages,
    )
    st.dataframe(participant_summary, use_container_width=True, hide_index=True)

    st.divider()
    st.caption(
        "투자 유의사항: 이 앱은 무료 일봉 데이터를 이용한 투자 보조 판단 도구입니다. "
        "매수/매도 추천이나 수익 보장을 의미하지 않습니다. 투자의 판단과 책임은 스스로에게 있습니다."
    )


if __name__ == "__main__":
    main()
