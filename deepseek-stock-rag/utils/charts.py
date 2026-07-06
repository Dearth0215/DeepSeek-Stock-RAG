"""
Plotly chart builders for stock analysis visualization.
Provides K-line charts, technical indicator sub-charts, and factor visualizations.
"""
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np


def plot_kline(
    df: pd.DataFrame,
    title: str = "K线图",
    show_volume: bool = True,
    ma_periods: list[int] | None = None,
    show_bollinger: bool = False,
    height: int = 600,
) -> go.Figure:
    """
    Build an interactive candlestick chart with MA overlays and volume.

    Args:
        df: OHLCV DataFrame with columns: date, open, high, low, close, volume.
        title: Chart title.
        show_volume: Show volume subplot.
        ma_periods: List of MA periods to overlay (e.g., [5, 10, 20, 60]).
        show_bollinger: Show Bollinger Bands.
        height: Chart height in pixels.

    Returns:
        Plotly Figure object.
    """
    ma_periods = ma_periods or [5, 10, 20, 60]

    # Determine subplot layout
    if show_volume:
        fig = make_subplots(
            rows=2, cols=1, shared_xaxes=True,
            row_heights=[0.7, 0.3],
            vertical_spacing=0.03,
        )
        kline_row, vol_row = 1, 2
    else:
        fig = make_subplots(rows=1, cols=1)
        kline_row = 1

    # Candlestick
    fig.add_trace(
        go.Candlestick(
            x=df['date'],
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name="K线",
            increasing_line_color='#ef5350',  # Red for up (A-share convention)
            decreasing_line_color='#26a69a',  # Green for down
            increasing_fillcolor='#ef5350',
            decreasing_fillcolor='#26a69a',
        ),
        row=kline_row, col=1,
    )

    # Moving Averages
    ma_colors = {5: '#FFD700', 10: '#FF8C00', 20: '#FF69B4', 60: '#00CED1', 120: '#9370DB', 250: '#FF6347'}
    close = df['close']
    for p in ma_periods:
        if len(close) >= p:
            ma = close.rolling(p).mean()
            fig.add_trace(
                go.Scatter(
                    x=df['date'], y=ma,
                    mode='lines',
                    name=f'MA{p}',
                    line=dict(color=ma_colors.get(p, '#888'), width=1.5),
                    opacity=0.8,
                ),
                row=kline_row, col=1,
            )

    # Bollinger Bands
    if show_bollinger and len(close) >= 20:
        mid = close.rolling(20).mean()
        std = close.rolling(20).std()
        up = mid + 2 * std
        dn = mid - 2 * std
        fig.add_trace(
            go.Scatter(
                x=df['date'], y=up,
                mode='lines', name='BOLL上轨',
                line=dict(color='rgba(128,128,128,0.5)', width=1, dash='dash'),
            ),
            row=kline_row, col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=df['date'], y=mid,
                mode='lines', name='BOLL中轨',
                line=dict(color='rgba(128,128,128,0.7)', width=1),
            ),
            row=kline_row, col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=df['date'], y=dn,
                mode='lines', name='BOLL下轨',
                line=dict(color='rgba(128,128,128,0.5)', width=1, dash='dash'),
                fill='tonexty', fillcolor='rgba(128,128,128,0.05)',
            ),
            row=kline_row, col=1,
        )

    # Volume
    if show_volume and 'volume' in df.columns:
        colors = ['#ef5350' if c >= o else '#26a69a'
                  for c, o in zip(df['close'], df['open'])]
        fig.add_trace(
            go.Bar(
                x=df['date'], y=df['volume'],
                name="成交量",
                marker_color=colors,
                opacity=0.5,
            ),
            row=vol_row, col=1,
        )
        # Volume MA
        if len(df['volume']) >= 5:
            vol_ma = df['volume'].rolling(5).mean()
            fig.add_trace(
                go.Scatter(
                    x=df['date'], y=vol_ma,
                    mode='lines', name='VOL MA5',
                    line=dict(color='#FFD700', width=1),
                ),
                row=vol_row, col=1,
            )

    # Layout
    fig.update_layout(
        title=dict(text=title, x=0.5, font=dict(size=18)),
        xaxis_rangeslider_visible=False,
        template='plotly_dark',
        height=height,
        hovermode='x unified',
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1,
        ),
        margin=dict(l=10, r=10, t=50, b=10),
    )

    fig.update_xaxes(title_text="日期", row=kline_row, col=1)
    fig.update_yaxes(title_text="价格", row=kline_row, col=1)
    if show_volume:
        fig.update_yaxes(title_text="成交量", row=vol_row, col=1)

    return fig


def plot_macd(df: pd.DataFrame, height: int = 300) -> go.Figure:
    """Plot MACD indicator with histogram."""
    close = df['close'] if 'close' in df.columns else df['收盘']
    ema_fast = close.ewm(span=12).mean()
    ema_slow = close.ewm(span=26).mean()
    dif = ema_fast - ema_slow
    dea = dif.ewm(span=9).mean()
    macd = 2 * (dif - dea)

    colors = ['#ef5350' if v >= 0 else '#26a69a' for v in macd]

    fig = make_subplots(rows=1, cols=1)
    fig.add_trace(go.Bar(
        x=df['date'], y=macd, name='MACD',
        marker_color=colors, opacity=0.7,
    ))
    fig.add_trace(go.Scatter(
        x=df['date'], y=dif, mode='lines',
        name='DIF', line=dict(color='#FFD700', width=1.5),
    ))
    fig.add_trace(go.Scatter(
        x=df['date'], y=dea, mode='lines',
        name='DEA', line=dict(color='#FF69B4', width=1.5),
    ))
    fig.add_hline(y=0, line=dict(color='rgba(255,255,255,0.3)', width=1))

    fig.update_layout(
        title="MACD (12, 26, 9)",
        template='plotly_dark',
        height=height,
        hovermode='x unified',
        margin=dict(l=10, r=10, t=40, b=10),
    )
    return fig


def plot_rsi(df: pd.DataFrame, period: int = 14, height: int = 300) -> go.Figure:
    """Plot RSI indicator with overbought/oversold lines."""
    close = df['close'] if 'close' in df.columns else df['收盘']
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / (avg_loss + 1e-10)
    rsi = 100 - (100 / (1 + rs))

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df['date'], y=rsi, mode='lines',
        name=f'RSI({period})', line=dict(color='#00CED1', width=2),
        fill='tozeroy', fillcolor='rgba(0,206,209,0.05)',
    ))
    fig.add_hline(y=70, line=dict(color='#ef5350', width=1, dash='dash'),
                  annotation_text='超买 70')
    fig.add_hline(y=30, line=dict(color='#26a69a', width=1, dash='dash'),
                  annotation_text='超卖 30')
    fig.add_hline(y=50, line=dict(color='rgba(255,255,255,0.2)', width=1))

    fig.update_layout(
        title=f"RSI ({period})",
        template='plotly_dark',
        height=height,
        hovermode='x unified',
        margin=dict(l=10, r=10, t=40, b=10),
        yaxis=dict(range=[0, 100]),
    )
    return fig


def plot_kdj(df: pd.DataFrame, n: int = 9, height: int = 300) -> go.Figure:
    """Plot KDJ indicator."""
    close = df['close'] if 'close' in df.columns else df['收盘']
    high = df['high'] if 'high' in df.columns else df['最高']
    low = df['low'] if 'low' in df.columns else df['最低']

    low_n = low.rolling(n).min()
    high_n = high.rolling(n).max()
    rsv = ((close - low_n) / (high_n - low_n + 1e-10)) * 100
    k = rsv.ewm(com=2, adjust=False).mean()
    d = k.ewm(com=2, adjust=False).mean()
    j = 3 * k - 2 * d

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df['date'], y=k, mode='lines',
        name='K', line=dict(color='#FFD700', width=1.5),
    ))
    fig.add_trace(go.Scatter(
        x=df['date'], y=d, mode='lines',
        name='D', line=dict(color='#FF69B4', width=1.5),
    ))
    fig.add_trace(go.Scatter(
        x=df['date'], y=j, mode='lines',
        name='J', line=dict(color='#9370DB', width=1),
        opacity=0.6,
    ))
    fig.add_hline(y=80, line=dict(color='#ef5350', width=1, dash='dash'))
    fig.add_hline(y=20, line=dict(color='#26a69a', width=1, dash='dash'))

    fig.update_layout(
        title="KDJ (9, 3, 3)",
        template='plotly_dark',
        height=height,
        hovermode='x unified',
        margin=dict(l=10, r=10, t=40, b=10),
        yaxis=dict(range=[-10, 110]),
    )
    return fig


def plot_score_breakdown(
    stock_name: str,
    scores: dict[str, float],
    height: int = 350,
) -> go.Figure:
    """
    Plot a radar/polar chart showing factor score breakdown.

    Args:
        stock_name: Stock name for title.
        scores: Dict of {factor_name: score} (0-100 range).
        height: Chart height.

    Returns:
        Plotly Figure.
    """
    categories = list(scores.keys())
    values = list(scores.values())

    # Close the polygon
    categories_closed = categories + [categories[0]]
    values_closed = values + [values[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values_closed,
        theta=categories_closed,
        fill='toself',
        name=stock_name,
        line=dict(color='#00CED1', width=2),
        fillcolor='rgba(0, 206, 209, 0.2)',
    ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                showticklabels=True,
                ticks='',
                gridcolor='rgba(255,255,255,0.1)',
            ),
            angularaxis=dict(
                gridcolor='rgba(255,255,255,0.1)',
            ),
            bgcolor='rgba(0,0,0,0)',
        ),
        template='plotly_dark',
        height=height,
        title=dict(text=f"{stock_name} - 因子得分雷达图", x=0.5),
        margin=dict(l=10, r=10, t=50, b=10),
    )
    return fig


def plot_sector_comparison(
    data: pd.DataFrame,
    value_col: str = "composite_score",
    label_col: str = "名称",
    top_n: int = 15,
    height: int = 500,
) -> go.Figure:
    """
    Horizontal bar chart for comparing stocks within a sector.

    Args:
        data: DataFrame with stock data.
        value_col: Column name for the comparison value.
        label_col: Column name for labels.
        top_n: Show top N stocks.
        height: Chart height.

    Returns:
        Plotly Figure.
    """
    df = data.head(top_n).copy()
    df = df.sort_values(value_col)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=df[label_col],
        x=df[value_col],
        orientation='h',
        marker=dict(
            color=df[value_col],
            colorscale='RdYlGn',
            showscale=True,
            colorbar=dict(title="得分"),
        ),
        text=df[value_col].round(1),
        textposition='outside',
    ))

    fig.update_layout(
        title=f"TOP {top_n} 股票评分对比",
        template='plotly_dark',
        height=height,
        margin=dict(l=10, r=30, t=40, b=10),
        xaxis=dict(title="综合得分"),
    )
    return fig


def plot_performance_metrics(
    pe: float | None = None,
    pb: float | None = None,
    roe: float | None = None,
    market_cap: float | None = None,
    revenue_growth: float | None = None,
    profit_growth: float | None = None,
) -> list[dict]:
    """
    Build metric display data for Streamlit st.metric() components.

    Returns list of dicts with label, value, delta (if applicable).
    """
    def fmt(val, suffix="") -> str:
        if val is None:
            return "N/A"
        if abs(val) >= 1e8:
            return f"{val/1e8:.2f}亿{suffix}"
        elif abs(val) >= 1e4:
            return f"{val/1e4:.2f}万{suffix}"
        return f"{val:.2f}{suffix}"

    metrics = [
        {"label": "市盈率(PE)", "value": f"{pe:.2f}" if pe else "N/A",
         "help": "股价/每股收益，越低估值越低"},
        {"label": "市净率(PB)", "value": f"{pb:.2f}" if pb else "N/A",
         "help": "股价/每股净资产，越低估值越低"},
        {"label": "ROE", "value": f"{roe:.2f}%" if roe else "N/A",
         "help": "净资产收益率，越高盈利能力越强"},
        {"label": "总市值", "value": fmt(market_cap),
         "help": "公司总市场价值"},
        {"label": "营收增长率", "value": f"{revenue_growth:.2f}%" if revenue_growth else "N/A",
         "help": "营业收入同比增长率"},
        {"label": "利润增长率", "value": f"{profit_growth:.2f}%" if profit_growth else "N/A",
         "help": "净利润同比增长率"},
    ]

    return metrics
