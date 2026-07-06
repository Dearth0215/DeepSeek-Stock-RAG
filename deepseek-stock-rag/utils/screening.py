"""
Multi-factor stock screening and ranking engine.
Provides preset strategies and custom weight configuration.
"""
import logging
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from src.ingestion.stock_data import get_realtime_quotes, get_industry_stocks
from utils.factors import normalize_factor

logger = logging.getLogger(__name__)


@dataclass
class ScreenConfig:
    """Configuration for a screening run."""
    name: str = "自定义策略"
    # Factor weights (percentage, will be normalized to sum=1)
    weights: dict[str, float] = field(default_factory=lambda: {
        "pe": 0.15,        # 市盈率 (lower better)
        "pb": 0.10,        # 市净率 (lower better)
        "roe": 0.15,       # ROE (higher better)
        "momentum_20": 0.20,  # 20-day momentum (higher better)
        "rsi_score": 0.15,    # RSI health (higher better)
        "volume_ratio": 0.10, # Volume increase (higher better)
        "market_cap": 0.15,   # Market cap stability
    })
    # Factors where lower raw value = better
    lower_is_better: set = field(default_factory=lambda: {"pe", "pb"})
    # Filters
    top_n: int = 20
    industry: str | None = None  # None = all stocks
    min_market_cap: float | None = None  # Minimum market cap filter
    # Cache
    stock_universe: pd.DataFrame | None = None


# ==========================================
# Preset Strategies
# ==========================================

PRESET_STRATEGIES: dict[str, dict] = {
    "value": {
        "name": "价值投资",
        "description": "低估值、低市净率，寻找被市场低估的股票",
        "weights": {
            "pe": 0.30,
            "pb": 0.25,
            "roe": 0.20,
            "momentum_20": 0.05,
            "rsi_score": 0.05,
            "volume_ratio": 0.05,
            "market_cap": 0.10,
        },
    },
    "growth": {
        "name": "成长投资",
        "description": "高ROE、高增长，寻找高速成长的公司",
        "weights": {
            "pe": 0.10,
            "pb": 0.10,
            "roe": 0.30,
            "momentum_20": 0.25,
            "rsi_score": 0.10,
            "volume_ratio": 0.10,
            "market_cap": 0.05,
        },
    },
    "momentum": {
        "name": "动量策略",
        "description": "追踪强势股票，强者恒强",
        "weights": {
            "pe": 0.05,
            "pb": 0.05,
            "roe": 0.10,
            "momentum_20": 0.40,
            "rsi_score": 0.15,
            "volume_ratio": 0.20,
            "market_cap": 0.05,
        },
    },
    "quality": {
        "name": "质量策略",
        "description": "高ROE、高盈利能力、低负债，寻找优质公司",
        "weights": {
            "pe": 0.15,
            "pb": 0.10,
            "roe": 0.35,
            "momentum_20": 0.10,
            "rsi_score": 0.10,
            "volume_ratio": 0.05,
            "market_cap": 0.15,
        },
    },
    "comprehensive": {
        "name": "综合策略",
        "description": "多因子均衡打分，全面评估股票",
        "weights": {
            "pe": 0.15,
            "pb": 0.10,
            "roe": 0.20,
            "momentum_20": 0.20,
            "rsi_score": 0.15,
            "volume_ratio": 0.10,
            "market_cap": 0.10,
        },
    },
}


# ==========================================
# Screening Engine
# ==========================================

def run_screening(config: ScreenConfig) -> pd.DataFrame:
    """
    Execute multi-factor stock screening.

    Pipeline:
    1. Fetch stock universe (all or industry-filtered)
    2. Calculate raw factors for each stock
    3. Normalize factors to [0, 1]
    4. Apply weighted scoring
    5. Rank and return top N

    Args:
        config: ScreenConfig with weights, filters, top_n.

    Returns:
        DataFrame with columns: 代码, 名称, 最新价, 涨跌幅, composite_score,
        and per-factor scores. Sorted by composite_score descending.
    """
    logger.info(f"Running screening: {config.name}")

    # Step 1: Get stock universe
    if config.stock_universe is not None and not config.stock_universe.empty:
        stocks = config.stock_universe.copy()
    else:
        stocks = _fetch_stock_universe(config.industry)

    if stocks.empty:
        logger.warning("No stocks in universe")
        return pd.DataFrame()

    # Step 2: Calculate raw factors
    factor_df = _calculate_raw_factors(stocks)

    # Step 3: Filter
    if config.min_market_cap is not None:
        factor_df = factor_df[factor_df['market_cap_raw'] >= config.min_market_cap]

    if factor_df.empty:
        return pd.DataFrame()

    # Step 4: Normalize factors
    weights = config.weights.copy()
    # Normalize weights to sum to 1
    weight_sum = sum(weights.values())
    if weight_sum > 0:
        weights = {k: v / weight_sum for k, v in weights.items()}

    lower_is_better = config.lower_is_better or set()

    # Step 5: Calculate composite score
    score_cols = []
    for factor, weight in weights.items():
        raw_col = f"{factor}_raw"
        norm_col = f"{factor}_norm"
        if raw_col in factor_df.columns:
            if factor in lower_is_better:
                # Invert: lower raw = higher norm
                factor_df[norm_col] = normalize_factor(
                    factor_df[raw_col].max() - factor_df[raw_col] + factor_df[raw_col].min()
                )
            else:
                factor_df[norm_col] = normalize_factor(factor_df[raw_col])
            factor_df[f"{factor}_score"] = factor_df[norm_col] * weight
            score_cols.append(f"{factor}_score")
        else:
            factor_df[f"{factor}_score"] = 0
            score_cols.append(f"{factor}_score")

    # Composite score
    factor_df["composite_score"] = factor_df[score_cols].sum(axis=1)
    factor_df["composite_score"] = normalize_factor(factor_df["composite_score"]) * 100

    # Step 6: Rank and return top N
    factor_df = factor_df.sort_values("composite_score", ascending=False)
    factor_df = factor_df.head(config.top_n)
    factor_df["rank"] = range(1, len(factor_df) + 1)

    # Build output columns
    output_cols = [
        "rank", "代码", "名称", "最新价", "涨跌幅", "composite_score",
    ] + [c for c in score_cols]

    available_cols = [c for c in output_cols if c in factor_df.columns]
    result = factor_df[available_cols].copy()

    # Round scores for display
    for col in result.columns:
        if "score" in col or "norm" in col:
            result[col] = result[col].round(1)

    logger.info(f"Screening complete: {len(result)} stocks ranked")
    return result


def _fetch_stock_universe(industry: str | None = None) -> pd.DataFrame:
    """Get the stock universe, optionally filtered by industry."""
    try:
        if industry:
            df = get_industry_stocks(industry)
            if df is not None and not df.empty:
                # Get real-time data for these stocks
                spot = get_realtime_quotes()
                if spot is not None and not spot.empty:
                    return spot[spot['代码'].isin(df['代码'].tolist())].copy()
            return df if df is not None else pd.DataFrame()
        else:
            df = get_realtime_quotes()
            return df if df is not None else pd.DataFrame()
    except Exception as e:
        logger.error(f"Failed to fetch stock universe: {e}")
        return pd.DataFrame()


def _calculate_raw_factors(stocks: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate raw factor values from real-time stock data.

    Uses real-time data columns available from AKShare:
    - 市盈率-动态 (PE)
    - 市净率 (PB)
    - 涨跌幅 (daily change)
    - 量比 (volume ratio)
    - 总市值 (market cap)
    - 换手率 (turnover rate)
    """
    df = stocks.copy()

    # Rename for convenience
    col_map = {
        '代码': '代码', '名称': '名称', '最新价': '最新价',
        '涨跌幅': '涨跌幅', '量比': '量比',
        '市盈率-动态': 'pe_raw', '市净率': 'pb_raw',
        '总市值': 'market_cap_raw', '换手率': 'turnover_raw',
    }

    for old, new in col_map.items():
        if old in df.columns and old != new:
            df[new] = pd.to_numeric(df[old], errors='coerce')

    # PE: handle negative values (negative PE means losses, set to very high)
    if 'pe_raw' in df.columns:
        df['pe_raw'] = df['pe_raw'].apply(lambda x: max(x, 0.1) if pd.notna(x) and x > 0 else 10000)

    # PB: ensure positive
    if 'pb_raw' in df.columns:
        df['pb_raw'] = df['pb_raw'].apply(lambda x: max(x, 0.1) if pd.notna(x) and x > 0 else 50)

    # ROE proxy: from PE and PB (ROE = PB / PE, rough estimate for scoring)
    if 'pe_raw' in df.columns and 'pb_raw' in df.columns:
        df['roe_raw'] = np.where(
            (df['pe_raw'] > 0) & (df['pe_raw'] < 10000),
            df['pb_raw'] / df['pe_raw'] * 100,
            0
        )

    # 20-day momentum proxy (use daily change as approximation)
    if '涨跌幅' in df.columns:
        df['momentum_20_raw'] = pd.to_numeric(df['涨跌幅'], errors='coerce')

    # RSI score proxy: based on recent change
    if '涨跌幅' in df.columns:
        pct = pd.to_numeric(df['涨跌幅'], errors='coerce')
        # Score higher for moderate positive (-2 to +5 range is healthy)
        df['rsi_score_raw'] = 50 + pct.clip(-5, 5) * 5

    # Volume ratio (量比)
    if '量比' in df.columns:
        df['volume_ratio_raw'] = pd.to_numeric(df['量比'], errors='coerce').fillna(1.0)

    # Market cap (keep for filtering, scores as log for stability)
    if 'market_cap_raw' in df.columns:
        df['market_cap_raw'] = pd.to_numeric(df['market_cap_raw'], errors='coerce')
        # Use log market cap for scoring (moderate size preference)
        df['market_cap_score_raw'] = np.log10(df['market_cap_raw'].fillna(1e9) + 1)

    # Fill NaN with median
    for col in df.columns:
        if 'raw' in col and df[col].dtype in ('float64', 'int64'):
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val if pd.notna(median_val) else 0)

    return df


def get_preset_config(strategy_key: str) -> ScreenConfig:
    """
    Get a ScreenConfig for a preset strategy.

    Args:
        strategy_key: One of 'value', 'growth', 'momentum', 'quality', 'comprehensive'.

    Returns:
        Configured ScreenConfig.
    """
    preset = PRESET_STRATEGIES.get(strategy_key)
    if preset is None:
        available = list(PRESET_STRATEGIES.keys())
        raise ValueError(f"Unknown strategy '{strategy_key}'. Available: {available}")

    return ScreenConfig(
        name=preset["name"],
        weights=preset["weights"].copy(),
        lower_is_better={"pe", "pb"},
    )


def export_results(df: pd.DataFrame, filepath: str) -> str:
    """Export screening results to CSV file."""
    df.to_csv(filepath, index=False, encoding='utf-8-sig')
    return filepath
