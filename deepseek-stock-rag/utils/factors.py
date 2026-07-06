"""
Technical and fundamental factor calculation for A-share stocks.
All functions accept DataFrames with OHLCV columns.
"""
import numpy as np
import pandas as pd

from src.ingestion.stock_data import get_fundamentals, get_stock_history


# ==========================================
# Moving Averages
# ==========================================

def calc_sma(series: pd.Series, period: int) -> pd.Series:
    """Simple Moving Average."""
    return series.rolling(window=period).mean()


def calc_ema(series: pd.Series, period: int) -> pd.Series:
    """Exponential Moving Average."""
    return series.ewm(span=period, adjust=False).mean()


def calc_ma(df: pd.DataFrame, periods: list[int] | None = None
            ) -> dict[str, pd.Series]:
    """
    Calculate multiple moving averages.
    Returns dict of {f'MA{period}': series, f'EMA{period}': series}
    """
    periods = periods or [5, 10, 20, 60, 120, 250]
    close = df['close'] if 'close' in df.columns else df['收盘']
    result = {}
    for p in periods:
        result[f'MA{p}'] = calc_sma(close, p)
        result[f'EMA{p}'] = calc_ema(close, p)
    return result


# ==========================================
# MACD
# ==========================================

def calc_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9
              ) -> dict[str, pd.Series]:
    """
    Calculate MACD indicator.
    Returns dict with 'DIF', 'DEA', 'MACD' (histogram).
    """
    close = df['close'] if 'close' in df.columns else df['收盘']
    ema_fast = calc_ema(close, fast)
    ema_slow = calc_ema(close, slow)

    dif = ema_fast - ema_slow
    dea = calc_ema(dif, signal)
    macd_hist = 2 * (dif - dea)

    return {'DIF': dif, 'DEA': dea, 'MACD': macd_hist}


# ==========================================
# KDJ
# ==========================================

def calc_kdj(df: pd.DataFrame, n: int = 9, m1: int = 3, m2: int = 3
             ) -> dict[str, pd.Series]:
    """
    Calculate KDJ stochastic oscillator.
    Returns dict with 'K', 'D', 'J'.
    """
    close = df['close'] if 'close' in df.columns else df['收盘']
    high = df['high'] if 'high' in df.columns else df['最高']
    low = df['low'] if 'low' in df.columns else df['最低']

    lowest_low = low.rolling(window=n).min()
    highest_high = high.rolling(window=n).max()

    rsv = ((close - lowest_low) / (highest_high - lowest_low + 1e-10)) * 100

    k = rsv.ewm(com=m1 - 1, adjust=False).mean()
    d = k.ewm(com=m2 - 1, adjust=False).mean()
    j = 3 * k - 2 * d

    return {'K': k, 'D': d, 'J': j}


# ==========================================
# RSI
# ==========================================

def calc_rsi(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Calculate Relative Strength Index.
    """
    close = df['close'] if 'close' in df.columns else df['收盘']
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)

    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()

    rs = avg_gain / (avg_loss + 1e-10)
    rsi = 100 - (100 / (1 + rs))
    return rsi


# ==========================================
# Bollinger Bands
# ==========================================

def calc_bollinger(df: pd.DataFrame, period: int = 20, num_std: float = 2.0
                   ) -> dict[str, pd.Series]:
    """
    Calculate Bollinger Bands.
    Returns dict with 'BOLL_UP', 'BOLL_MID', 'BOLL_DN', 'BOLL_WIDTH'.
    """
    close = df['close'] if 'close' in df.columns else df['收盘']
    mid = calc_sma(close, period)
    std = close.rolling(window=period).std()

    up = mid + num_std * std
    dn = mid - num_std * std
    width = (up - dn) / (mid + 1e-10) * 100

    return {'BOLL_UP': up, 'BOLL_MID': mid, 'BOLL_DN': dn, 'BOLL_WIDTH': width}


# ==========================================
# ATR (Average True Range)
# ==========================================

def calc_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Average True Range for volatility."""
    high = df['high'] if 'high' in df.columns else df['最高']
    low = df['low'] if 'low' in df.columns else df['最低']
    close = df['close'] if 'close' in df.columns else df['收盘']

    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = abs(high - prev_close)
    tr3 = abs(low - prev_close)
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    return true_range.ewm(alpha=1 / period, adjust=False).mean()


# ==========================================
# Volume Indicators
# ==========================================

def calc_volume_indicators(df: pd.DataFrame) -> dict[str, pd.Series]:
    """
    Calculate volume-based indicators.
    Returns dict with 'VOL_MA5', 'VOL_MA10', 'OBV'.
    """
    volume = df['volume'] if 'volume' in df.columns else df['成交量']
    close = df['close'] if 'close' in df.columns else df['收盘']

    vol_ma5 = volume.rolling(5).mean()
    vol_ma10 = volume.rolling(10).mean()

    # OBV (On-Balance Volume)
    direction = np.sign(close.diff())
    obv = (volume * direction).cumsum()

    return {'VOL_MA5': vol_ma5, 'VOL_MA10': vol_ma10, 'OBV': obv}


# ==========================================
# Momentum
# ==========================================

def calc_momentum(df: pd.DataFrame, periods: list[int] | None = None) -> dict[str, pd.Series]:
    """
    Calculate price momentum over multiple periods.
    Returns dict of {f'MOM{period}': series}
    """
    periods = periods or [5, 10, 20, 60, 120]
    close = df['close'] if 'close' in df.columns else df['收盘']
    return {f'MOM{p}': close.pct_change(p) * 100 for p in periods}


# ==========================================
# Composite Technical Score
# ==========================================

def calc_technical_score(df: pd.DataFrame) -> float:
    """
    Calculate a composite technical score (0-100) for a stock.
    Higher = more bullish signals.

    Factors considered:
    - Price vs MA20/MA60 (trend)
    - MACD signal
    - RSI position
    - Bollinger Band position
    - Volume trend
    """
    if df.empty or len(df) < 60:
        return 50.0

    close = df['close'] if 'close' in df.columns else df['收盘']
    score = 50.0

    try:
        # Trend: price above MA20 and MA60 = bullish
        ma20 = calc_sma(close, 20).iloc[-1]
        ma60 = calc_sma(close, 60).iloc[-1]
        current = close.iloc[-1]
        if current > ma20:
            score += 10
        if current > ma60:
            score += 10
        if ma20 > ma60:
            score += 5

        # MACD: DIF > DEA = bullish
        macd = calc_macd(df)
        if macd['DIF'].iloc[-1] > macd['DEA'].iloc[-1]:
            score += 10
        if macd['MACD'].iloc[-1] > 0:
            score += 5

        # RSI: 30-70 is healthy, below 30 oversold (potential bounce)
        rsi = calc_rsi(df).iloc[-1]
        if 40 <= rsi <= 70:
            score += 10
        elif rsi < 30:
            score += 5  # Oversold, potential reversal

        # Bollinger: near lower band = potential support
        boll = calc_bollinger(df)
        if current <= boll['BOLL_DN'].iloc[-1]:
            score += 5  # Near support

        # Volume: increasing volume = stronger signal
        vol = df['volume'] if 'volume' in df.columns else df['成交量']
        vol_ma5 = vol.rolling(5).mean()
        if vol.iloc[-1] > vol_ma5.iloc[-1] * 1.2:
            score += 5

    except Exception:
        pass

    return min(max(score, 0), 100)


# ==========================================
# Fundamental Factor Helpers
# ==========================================

def get_fundamental_factors(stock_code: str) -> dict:
    """
    Get fundamental factors for a stock and convert to scoring-friendly format.
    All values are normalized such that higher = better.
    """
    raw = get_fundamentals(stock_code)
    factors = {
        "code": stock_code,
        "pe": raw.get("市盈率(PE)"),
        "pb": raw.get("市净率(PB)"),
        "roe": raw.get("净资产收益率(ROE)"),
        "roa": raw.get("总资产收益率(ROA)"),
        "gross_margin": raw.get("毛利率"),
        "net_margin": raw.get("净利率"),
        "revenue_growth": raw.get("营收增长率"),
        "profit_growth": raw.get("净利润增长率"),
        "debt_ratio": raw.get("资产负债率"),
        "current_ratio": raw.get("流动比率"),
        "market_cap": raw.get("总市值"),
    }
    return factors


def normalize_factor(series: pd.Series, method: str = "minmax") -> pd.Series:
    """
    Normalize a factor series to [0, 1] range.

    Args:
        series: Raw factor values.
        method: 'minmax' or 'zscore'.

    Returns:
        Normalized series (higher = better).
    """
    if series.empty or series.nunique() <= 1:
        return pd.Series(0.5, index=series.index)

    if method == "minmax":
        min_val, max_val = series.min(), series.max()
        if max_val - min_val < 1e-10:
            return pd.Series(0.5, index=series.index)
        return (series - min_val) / (max_val - min_val)
    elif method == "zscore":
        mean, std = series.mean(), series.std()
        if std < 1e-10:
            return pd.Series(0.0, index=series.index)
        z = (series - mean) / std
        # Convert z-score to 0-1 via sigmoid
        return 1 / (1 + np.exp(-z))
    else:
        raise ValueError(f"Unknown normalization method: {method}")
