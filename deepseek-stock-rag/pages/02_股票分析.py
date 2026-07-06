"""
Page 2: 股票分析 (Stock Analysis)
Technical analysis, fundamental analysis, and AI-powered report generation.
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st
import pandas as pd
import time
from datetime import datetime, timedelta

from src.ingestion.stock_data import (
    get_stock_history, get_fundamentals, get_stock_name,
    get_stock_news, get_realtime_quotes,
)
from utils.factors import (
    calc_ma, calc_macd, calc_kdj, calc_rsi,
    calc_bollinger, calc_volume_indicators, calc_technical_score,
)
from utils.charts import (
    plot_kline, plot_macd, plot_rsi, plot_kdj,
    plot_score_breakdown, plot_performance_metrics,
)
from src.llm.client import get_client

# ==========================================
# Page Config
# ==========================================
st.set_page_config(page_title="股票分析", page_icon="📈", layout="wide")

st.title("📈 深度股票分析")
st.caption("技术面 · 基本面 · AI分析报告 — 三位一体全方位解读")

# ==========================================
# Sidebar
# ==========================================
with st.sidebar:
    st.header("🔍 股票查询")

    stock_code = st.text_input(
        "输入股票代码",
        value="600519",
        placeholder="例如: 600519, 000001",
        help="输入6位A股代码",
    )

    col1, col2 = st.columns(2)
    with col1:
        period = st.selectbox("K线周期", ["daily", "weekly", "monthly"],
                              format_func=lambda x: {"daily": "日线", "weekly": "周线", "monthly": "月线"}[x])
    with col2:
        days_back = st.selectbox("历史范围", [30, 90, 180, 365, 730],
                                 format_func=lambda x: f"{x}天", index=3)

    start_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y%m%d")
    end_date = datetime.now().strftime("%Y%m%d")

    st.divider()

    show_bollinger = st.checkbox("显示布林带", value=True)
    ma_periods = st.multiselect(
        "均线周期",
        options=[5, 10, 20, 60, 120, 250],
        default=[5, 10, 20, 60],
    )

    st.divider()

    analyze_btn = st.button("🔍 开始分析", type="primary", use_container_width=True)

# ==========================================
# Main Panel
# ==========================================

if analyze_btn and stock_code:
    with st.spinner(f"🔄 正在获取 {stock_code} 的数据..."):
        try:
            # Fetch stock name
            stock_name = get_stock_name(stock_code)

            # Fetch history
            df = get_stock_history(stock_code, period=period,
                                   start_date=start_date, end_date=end_date)

            if df is None or df.empty:
                st.error(f"❌ 无法获取 {stock_code} 的历史数据，请检查代码是否正确")
                st.stop()

            # Ensure numeric columns
            for col in ['open', 'high', 'low', 'close', 'volume']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')

            # Fetch fundamentals
            fundamentals = get_fundamentals(stock_code)

            # Store in session
            st.session_state.stock_code = stock_code
            st.session_state.stock_name = stock_name
            st.session_state.stock_df = df
            st.session_state.stock_fundamentals = fundamentals
            st.session_state.analysis_ready = True

        except Exception as e:
            st.error(f"❌ 数据获取失败: {str(e)}")
            st.stop()

# Display analysis if data is ready
if st.session_state.get("analysis_ready") and \
   st.session_state.get("stock_code") == stock_code:

    df = st.session_state.stock_df
    stock_name = st.session_state.stock_name
    fundamentals = st.session_state.stock_fundamentals

    # ==========================================
    # Header - Stock Overview
    # ==========================================
    st.header(f"📊 {stock_name} ({stock_code})")

    # Quick metrics
    if not df.empty:
        latest = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else latest
        change_pct = ((latest['close'] - prev['close']) / prev['close'] * 100) if prev['close'] != 0 else 0
        change = latest['close'] - prev['close']

        col1, col2, col3, col4, col5, col6 = st.columns(6)
        with col1:
            st.metric("最新价", f"¥{latest['close']:.2f}",
                      delta=f"{change:+.2f} ({change_pct:+.2f}%)")
        with col2:
            vol_str = f"{latest.get('volume', 0)/1e6:.1f}M"
            st.metric("成交量", vol_str)
        with col3:
            st.metric("最高", f"¥{latest['high']:.2f}")
        with col4:
            st.metric("最低", f"¥{latest['low']:.2f}")
        with col5:
            tech_score = calc_technical_score(df)
            st.metric("技术评分", f"{tech_score:.0f}/100",
                      delta=f"{tech_score-50:+.0f}" if abs(tech_score-50) > 1 else None)
        with col6:
            pe = fundamentals.get("市盈率(PE)")
            st.metric("市盈率(PE)", f"{pe:.1f}" if pe else "N/A")

    st.divider()

    # ==========================================
    # Tabs
    # ==========================================
    tab1, tab2, tab3, tab4 = st.tabs([
        "🕯️ K线图", "📉 技术指标", "💰 基本面分析", "🤖 AI分析报告"
    ])

    with tab1:
        st.subheader("K线图与均线系统")

        try:
            fig = plot_kline(
                df,
                title=f"{stock_name} ({stock_code}) - K线图",
                show_volume=True,
                ma_periods=ma_periods,
                show_bollinger=show_bollinger,
                height=600,
            )
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.warning(f"K线图生成失败: {e}")
            st.dataframe(df.tail(20), use_container_width=True)

    with tab2:
        st.subheader("技术指标分析")

        ind_tab1, ind_tab2, ind_tab3 = st.tabs(["MACD", "KDJ", "RSI"])

        with ind_tab1:
            try:
                macd_data = calc_macd(df)
                st.plotly_chart(plot_macd(df), use_container_width=True)

                # MACD interpretation
                dif_val = macd_data['DIF'].iloc[-1]
                dea_val = macd_data['DEA'].iloc[-1]
                macd_val = macd_data['MACD'].iloc[-1]

                signal = "🟢 金叉信号（DIF上穿DEA）" if dif_val > dea_val else "🔴 死叉信号（DIF下穿DEA）"
                st.info(f"""
                **MACD当前状态**: {signal}
                - DIF: {dif_val:.3f} | DEA: {dea_val:.3f} | MACD柱: {macd_val:.3f}
                - MACD柱 > 0 为多头市场，< 0 为空头市场
                """)
            except Exception as e:
                st.warning(f"MACD计算失败: {e}")

        with ind_tab2:
            try:
                kdj_data = calc_kdj(df)
                st.plotly_chart(plot_kdj(df), use_container_width=True)

                k_val = kdj_data['K'].iloc[-1]
                d_val = kdj_data['D'].iloc[-1]
                j_val = kdj_data['J'].iloc[-1]

                if k_val > 80:
                    status = "🔴 超买区域（K > 80）"
                elif k_val < 20:
                    status = "🟢 超卖区域（K < 20）"
                elif k_val > d_val:
                    status = "🟢 K线在D线上方，偏多"
                else:
                    status = "🔴 K线在D线下方，偏空"

                st.info(f"""
                **KDJ当前状态**: {status}
                - K: {k_val:.2f} | D: {d_val:.2f} | J: {j_val:.2f}
                """)
            except Exception as e:
                st.warning(f"KDJ计算失败: {e}")

        with ind_tab3:
            try:
                rsi_val = calc_rsi(df).iloc[-1]
                st.plotly_chart(plot_rsi(df), use_container_width=True)

                if rsi_val > 70:
                    status = "🔴 超买（RSI > 70）- 注意回调风险"
                elif rsi_val < 30:
                    status = "🟢 超卖（RSI < 30）- 关注反弹机会"
                elif 40 <= rsi_val <= 60:
                    status = "⚪ 中性（RSI 40-60）- 多空平衡"
                else:
                    status = f"📊 RSI = {rsi_val:.1f}"

                st.info(f"**RSI(14)**: {rsi_val:.1f} - {status}")
            except Exception as e:
                st.warning(f"RSI计算失败: {e}")

    with tab3:
        st.subheader("基本面数据")

        # Metric cards
        metrics = plot_performance_metrics(
            pe=fundamentals.get("市盈率(PE)"),
            pb=fundamentals.get("市净率(PB)"),
            roe=fundamentals.get("净资产收益率(ROE)"),
            market_cap=fundamentals.get("总市值"),
            revenue_growth=fundamentals.get("营收增长率"),
            profit_growth=fundamentals.get("净利润增长率"),
        )

        cols = st.columns(3)
        for i, m in enumerate(metrics):
            with cols[i % 3]:
                st.metric(
                    label=m["label"],
                    value=m["value"],
                    help=m.get("help", ""),
                )

        # Detailed fundamentals table
        st.divider()
        st.subheader("详细指标")

        # Filter out None values
        clean_fund = {k: v for k, v in fundamentals.items() if v is not None}
        fund_df = pd.DataFrame(
            {"指标": list(clean_fund.keys()), "数值": list(clean_fund.values())}
        )

        st.dataframe(fund_df, use_container_width=True, hide_index=True)

    with tab4:
        st.subheader("🤖 AI深度分析报告")

        if st.button("🚀 生成AI分析报告", type="primary"):
            with st.spinner("🤔 DeepSeek正在分析股票数据..."):
                try:
                    # Prepare data for AI
                    tech_data = {
                        "最新价": float(df['close'].iloc[-1]),
                        "涨跌幅": f"{change_pct:.2f}%" if 'change_pct' in dir() else "N/A",
                        "技术评分": f"{tech_score:.0f}/100",
                        "成交量": f"{latest.get('volume', 0)/1e6:.1f}M",
                        "最高价": float(latest['high']),
                        "最低价": float(latest['low']),
                        "数据周期": f"{period} - {days_back}天",
                    }

                    # Add MA info
                    mas = calc_ma(df, periods=[5, 10, 20, 60])
                    for name, series in mas.items():
                        if not series.empty and pd.notna(series.iloc[-1]):
                            tech_data[name] = f"{series.iloc[-1]:.2f}"

                    # Add indicator values
                    try:
                        macd_d = calc_macd(df)
                        tech_data["MACD_DIF"] = f"{macd_d['DIF'].iloc[-1]:.3f}"
                        tech_data["MACD_DEA"] = f"{macd_d['DEA'].iloc[-1]:.3f}"
                    except Exception:
                        pass

                    try:
                        rsi_v = calc_rsi(df)
                        tech_data["RSI(14)"] = f"{rsi_v.iloc[-1]:.1f}"
                    except Exception:
                        pass

                    try:
                        boll = calc_bollinger(df)
                        tech_data["布林上轨"] = f"{boll['BOLL_UP'].iloc[-1]:.2f}"
                        tech_data["布林中轨"] = f"{boll['BOLL_MID'].iloc[-1]:.2f}"
                        tech_data["布林下轨"] = f"{boll['BOLL_DN'].iloc[-1]:.2f}"
                    except Exception:
                        pass

                    # Clean fundamentals
                    clean_fund = {k: v for k, v in fundamentals.items()
                                  if v is not None and k != "股票代码"}

                    # Call DeepSeek
                    client = get_client()

                    # Stream the response
                    response_placeholder = st.empty()
                    full_response = ""

                    with st.spinner("生成中..."):
                        full_response = client.analyze_stock(
                            stock_code=stock_code,
                            stock_name=stock_name,
                            technical_data=tech_data,
                            fundamental_data=clean_fund,
                        )

                    st.markdown(full_response)

                    # Disclaimer
                    st.warning("""
                    ⚠️ **免责声明**：以上分析由AI模型生成，仅供参考和学习研究使用，
                    不构成任何投资建议。股市有风险，投资需谨慎。请结合自身情况做出独立判断。
                    """)

                except Exception as e:
                    st.error(f"❌ AI分析报告生成失败: {str(e)}")
                    st.info("💡 请确保已正确配置DeepSeek API Key")

else:
    st.info("👈 请在左侧输入股票代码并点击「开始分析」按钮")

    st.markdown("""
    ### 📖 使用说明

    1. 在左侧输入6位A股代码（如600519、000001）
    2. 选择K线周期和回看天数
    3. 自定义均线周期和是否显示布林带
    4. 点击「开始分析」加载数据
    5. 浏览各标签页查看分析结果：
       - **K线图**: 交互式蜡烛图 + 均线 + 成交量
       - **技术指标**: MACD、KDJ、RSI详解
       - **基本面**: PE/PB/ROE等财务指标
       - **AI分析报告**: DeepSeek生成专业分析（需API Key）
    """)
