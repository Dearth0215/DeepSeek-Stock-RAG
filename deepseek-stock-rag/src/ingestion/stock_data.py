"""
Stock market data fetchers using AKShare, BaoStock, and yfinance.
All functions include retry logic and multi-source fallback.
"""
import logging
import time
from functools import wraps
from pathlib import Path

import pandas as pd

from src.config import config

logger = logging.getLogger(__name__)


# ==========================================
# Retry Decorator
# ==========================================

def retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """Retry decorator with exponential backoff."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        logger.warning(
                            f"{func.__name__} attempt {attempt + 1}/{max_attempts} failed: {e}. "
                            f"Retrying in {current_delay:.1f}s..."
                        )
                        time.sleep(current_delay)
                        current_delay *= backoff
            raise last_exception  # type: ignore
        return wrapper
    return decorator


# ==========================================
# Stock List & Basic Info
# ==========================================

@retry(max_attempts=3, delay=2.0)
def get_realtime_quotes() -> pd.DataFrame:
    """
    Get real-time quotes for all A-share stocks.

    Returns:
        DataFrame with columns: 代码, 名称, 最新价, 涨跌幅, 涨跌额,
        成交量, 成交额, 换手率, 量比, 市盈率, 市净率, etc.
    """
    try:
        import akshare as ak
        df = ak.stock_zh_a_spot_em()
        logger.info(f"Fetched {len(df)} stocks from AKShare real-time quotes")
        return df
    except ImportError:
        logger.warning("AKShare not available, trying baostock")
        return _get_stock_list_bs()


@retry(max_attempts=3, delay=2.0)
def get_stock_history(
    code: str,
    period: str = "daily",
    start_date: str = "20240101",
    end_date: str = "20261231",
    adjust: str = "qfq",
) -> pd.DataFrame:
    """
    Get historical K-line data for a single stock.

    Args:
        code: Stock code (e.g., '600519' or '000001').
        period: 'daily', 'weekly', or 'monthly'.
        start_date: Start date in 'YYYYMMDD' format.
        end_date: End date in 'YYYYMMDD' format.
        adjust: 'qfq' (前复权), 'hfq' (后复权), or '' (不复权).

    Returns:
        DataFrame with OHLCV columns.
    """
    try:
        import akshare as ak
        df = ak.stock_zh_a_hist(
            symbol=code,
            period=period,
            start_date=start_date,
            end_date=end_date,
            adjust=adjust,
        )
        if df is not None and not df.empty:
            logger.info(f"Fetched {len(df)} {period} bars for {code}")
            # Standardize column names
            col_map = {
                '日期': 'date', '开盘': 'open', '收盘': 'close',
                '最高': 'high', '最低': 'low', '成交量': 'volume',
                '成交额': 'amount', '振幅': 'amplitude', '涨跌幅': 'pct_change',
                '涨跌额': 'change', '换手率': 'turnover',
            }
            df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
            return df
    except Exception as e:
        logger.warning(f"AKShare history failed for {code}: {e}")

    # Fallback to baostock
    try:
        return _get_history_bs(code, period, start_date, end_date, adjust)
    except Exception as e:
        logger.error(f"All sources failed for {code}: {e}")
        return pd.DataFrame()


def _get_history_bs(
    code: str, period: str, start_date: str, end_date: str, adjust: str
) -> pd.DataFrame:
    """Fallback: get K-line data from baostock."""
    import baostock as bs
    bs.login()

    # Map code to baostock format (sh.600519 or sz.000001)
    if code.startswith(('6', '9')):
        bs_code = f"sh.{code}"
    else:
        bs_code = f"sz.{code}"

    freq_map = {'daily': 'd', 'weekly': 'w', 'monthly': 'm'}
    adjust_map = {'qfq': '1', 'hfq': '2', '': '3'}

    rs = bs.query_history_k_data_plus(
        bs_code,
        "date,open,high,low,close,volume,amount",
        start_date=start_date,
        end_date=end_date,
        frequency=freq_map.get(period, 'd'),
        adjustflag=adjust_map.get(adjust, '1'),
    )

    data_list = []
    while (rs.error_code == '0') & rs.next():
        data_list.append(rs.get_row_data())

    bs.logout()
    df = pd.DataFrame(data_list, columns=['date', 'open', 'high', 'low', 'close', 'volume', 'amount'])
    for col in ['open', 'high', 'low', 'close', 'volume', 'amount']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    return df


def _get_stock_list_bs() -> pd.DataFrame:
    """Fallback: get stock list from baostock."""
    import baostock as bs
    bs.login()
    rs = bs.query_stock_basic(code_name="")
    data = []
    while (rs.error_code == '0') & rs.next():
        data.append(rs.get_row_data())
    bs.logout()
    df = pd.DataFrame(data, columns=['代码', '名称', 'ipoDate', 'outDate', 'type', 'status'])
    return df


# ==========================================
# Fundamental Data
# ==========================================

@retry(max_attempts=3, delay=2.0)
def get_fundamentals(code: str) -> dict:
    """
    Get fundamental financial metrics for a stock.

    Args:
        code: Stock code (e.g., '600519').

    Returns:
        Dict with PE, PB, ROE, ROA, revenue_growth, profit_margin, etc.
    """
    result = {
        "股票代码": code,
        "市盈率(PE)": None,
        "市净率(PB)": None,
        "净资产收益率(ROE)": None,
        "总资产收益率(ROA)": None,
        "毛利率": None,
        "净利率": None,
        "营收增长率": None,
        "净利润增长率": None,
        "资产负债率": None,
        "流动比率": None,
        "总市值": None,
        "流通市值": None,
    }

    try:
        import akshare as ak

        # Get real-time data (has PE, PB, market cap)
        spot_df = ak.stock_zh_a_spot_em()
        stock_row = spot_df[spot_df['代码'] == code]
        if not stock_row.empty:
            row = stock_row.iloc[0]
            result["市盈率(PE)"] = _safe_float(row.get('市盈率-动态'))
            result["市净率(PB)"] = _safe_float(row.get('市净率'))
            result["总市值"] = _safe_float(row.get('总市值'))
            result["流通市值"] = _safe_float(row.get('流通市值'))

        # Get financial indicators
        try:
            fin_df = ak.stock_financial_analysis_indicator(symbol=code)
            if fin_df is not None and not fin_df.empty:
                latest = fin_df.iloc[0]
                result["净资产收益率(ROE)"] = _safe_float(latest.get('净资产收益率'))
                result["总资产收益率(ROA)"] = _safe_float(latest.get('总资产报酬率'))
                result["毛利率"] = _safe_float(latest.get('销售毛利率'))
                result["净利率"] = _safe_float(latest.get('销售净利率'))
                result["营收增长率"] = _safe_float(latest.get('营业收入增长率'))
                result["净利润增长率"] = _safe_float(latest.get('净利润增长率'))
                result["资产负债率"] = _safe_float(latest.get('资产负债率'))
                result["流动比率"] = _safe_float(latest.get('流动比率'))
        except Exception as e:
            logger.warning(f"Financial indicators fetch failed for {code}: {e}")

    except Exception as e:
        logger.warning(f"AKShare fundamentals failed for {code}: {e}")

    return result


@retry(max_attempts=3, delay=2.0)
def get_stock_name(code: str) -> str:
    """Get the Chinese name of a stock by its code."""
    try:
        import akshare as ak
        df = ak.stock_zh_a_spot_em()
        stock_row = df[df['代码'] == code]
        if not stock_row.empty:
            return str(stock_row.iloc[0]['名称'])
    except Exception:
        pass

    # Fallback to baostock
    try:
        import baostock as bs
        bs.login()
        if code.startswith(('6', '9')):
            bs_code = f"sh.{code}"
        else:
            bs_code = f"sz.{code}"
        rs = bs.query_stock_basic(code=bs_code)
        data = []
        while (rs.error_code == '0') & rs.next():
            data.append(rs.get_row_data())
        bs.logout()
        if data:
            return data[0][1]
    except Exception:
        pass

    return code  # Return code if name not found


# ==========================================
# Sector / Industry Data
# ==========================================

@retry(max_attempts=3, delay=2.0)
def get_industry_list() -> list[str]:
    """Get list of A-share industry/sector names."""
    try:
        import akshare as ak
        df = ak.stock_board_industry_name_em()
        if df is not None and not df.empty:
            return df['板块名称'].tolist()
    except Exception as e:
        logger.warning(f"Failed to get industry list: {e}")

    return [
        "银行", "保险", "证券", "房地产", "医药", "医疗保健",
        "白酒", "食品饮料", "家电", "汽车", "新能源", "光伏",
        "半导体", "芯片", "软件服务", "互联网", "通信设备",
        "航空航天", "军工", "机械", "化工", "钢铁", "有色",
        "煤炭", "石油", "电力", "环保", "传媒娱乐", "旅游",
        "农林牧渔", "纺织服饰", "商业连锁", "运输物流",
    ]


@retry(max_attempts=3, delay=2.0)
def get_industry_stocks(industry_name: str) -> pd.DataFrame:
    """
    Get all stocks in a specific industry.

    Args:
        industry_name: Name of the industry/sector.

    Returns:
        DataFrame with stock codes and names.
    """
    try:
        import akshare as ak
        df = ak.stock_board_industry_cons_em(symbol=industry_name)
        if df is not None and not df.empty:
            return df[['代码', '名称']]
    except Exception as e:
        logger.warning(f"Failed to get industry stocks for '{industry_name}': {e}")

    return pd.DataFrame(columns=['代码', '名称'])


# ==========================================
# Financial News
# ==========================================

@retry(max_attempts=3, delay=2.0)
def get_stock_news(code: str = "", keyword: str = "", limit: int = 20) -> list[dict]:
    """
    Get financial news related to a stock or keyword.

    Args:
        code: Stock code (optional).
        keyword: Search keyword (optional).
        limit: Max number of articles.

    Returns:
        List of dicts: {title, url, source, time, content}
    """
    news_list = []

    try:
        import akshare as ak

        # Try stock-specific news
        if code:
            try:
                df = ak.stock_news_em(symbol=code)
                if df is not None and not df.empty:
                    for _, row in df.head(limit).iterrows():
                        news_list.append({
                            "title": str(row.get('标题', '')),
                            "url": str(row.get('链接', '')),
                            "source": str(row.get('来源', '')),
                            "time": str(row.get('发布时间', '')),
                            "content": str(row.get('内容', ''))[:500] if '内容' in row else "",
                        })
                    return news_list
            except Exception:
                pass

        # Try keyword news search
        if keyword:
            try:
                df = ak.stock_info_global_em()
                if df is not None and not df.empty:
                    keyword_lower = keyword.lower()
                    filtered = df[
                        df.apply(
                            lambda row: keyword_lower in str(row.get('标题', '')).lower(),
                            axis=1
                        )
                    ]
                    for _, row in filtered.head(limit).iterrows():
                        news_list.append({
                            "title": str(row.get('标题', '')),
                            "url": "",
                            "source": "东方财富",
                            "time": str(row.get('发布时间', '')),
                            "content": "",
                        })
            except Exception:
                pass

    except Exception as e:
        logger.warning(f"AKShare news failed: {e}")

    return news_list


# ==========================================
# Market Index Data
# ==========================================

@retry(max_attempts=3, delay=2.0)
def get_market_index(index_code: str = "000300", start_date: str = "20240101",
                     end_date: str = "20261231") -> pd.DataFrame:
    """
    Get market index historical data.

    Args:
        index_code: Index code (000300=沪深300, 000001=上证指数, 399001=深证成指).
        start_date: Start date.
        end_date: End date.

    Returns:
        DataFrame with index OHLCV.
    """
    try:
        import akshare as ak
        df = ak.stock_zh_index_daily(symbol=f"sh{index_code}" if index_code.startswith('0')
                                     else f"sz{index_code}")
        if df is not None and not df.empty:
            df['date'] = pd.to_datetime(df['date'])
            mask = (df['date'] >= start_date) & (df['date'] <= end_date)
            return df[mask]
    except Exception as e:
        logger.warning(f"Failed to get index data for {index_code}: {e}")

    return pd.DataFrame()


# ==========================================
# Helpers
# ==========================================

def _safe_float(val) -> float | None:
    """Safely convert a value to float, returning None on failure."""
    if val is None:
        return None
    try:
        f = float(val)
        return None if pd.isna(f) else f
    except (ValueError, TypeError):
        return None


def get_stock_list() -> pd.DataFrame:
    """Get a simplified stock list with codes and names."""
    try:
        df = get_realtime_quotes()
        if df is not None and not df.empty and '名称' in df.columns:
            return df[['代码', '名称']].drop_duplicates()
    except Exception:
        pass

    # Fallback
    return pd.DataFrame(columns=['代码', '名称'])
