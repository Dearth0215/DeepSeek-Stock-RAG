"""
Page 1: 量化选股 (Quantitative Stock Selection)
Multi-factor screening with preset strategies and custom weights.
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st
import pandas as pd
import time

from utils.screening import run_screening, ScreenConfig, PRESET_STRATEGIES, get_preset_config
from src.ingestion.stock_data import get_industry_list

# ==========================================
# Page Config
# ==========================================
st.set_page_config(page_title="量化选股", page_icon="📊", layout="wide")

st.title("📊 量化选股策略")
st.caption("基于多因子模型的A股量化筛选与排名系统")

# ==========================================
# Sidebar - Strategy Configuration
# ==========================================
with st.sidebar:
    st.header("⚙️ 策略配置")

    # Strategy preset
    strategy_key = st.selectbox(
        "选择策略模板",
        options=list(PRESET_STRATEGIES.keys()),
        format_func=lambda x: f"{PRESET_STRATEGIES[x]['name']} - {PRESET_STRATEGIES[x]['description'][:20]}...",
        help="预设策略提供默认因子权重配置",
    )

    preset = PRESET_STRATEGIES[strategy_key]

    st.divider()

    # Industry filter
    try:
        industries = get_industry_list()
        selected_industry = st.selectbox(
            "行业筛选（可选）",
            options=["全部行业"] + industries,
            help="仅对选中行业的股票进行评分",
        )
        if selected_industry == "全部行业":
            selected_industry = None
    except Exception:
        st.warning("⚠️ 无法加载行业列表，将使用全部股票")
        selected_industry = None

    st.divider()

    # Factor weights
    st.subheader("📐 因子权重调整")
    st.caption("拖动滑块调整各因子权重（百分比）")

    default_weights = preset["weights"]
    factor_labels = {
        "pe": "市盈率 (PE) - 估值因子",
        "pb": "市净率 (PB) - 资产因子",
        "roe": "净资产收益率 (ROE) - 盈利因子",
        "momentum_20": "动量因子 - 近期涨势",
        "rsi_score": "RSI评分 - 技术健康度",
        "volume_ratio": "量比 - 资金关注度",
        "market_cap": "市值 - 规模因子",
    }

    weights = {}
    for key, default in default_weights.items():
        label = factor_labels.get(key, key)
        weights[key] = st.slider(
            label,
            min_value=0,
            max_value=100,
            value=int(default * 100),
            step=5,
            help=f"调整{label}在综合评分中的权重",
        )

    # Normalize weights display
    weight_sum = sum(weights.values())
    if weight_sum > 0:
        st.caption(f"权重总和: {weight_sum}% (将自动归一化为100%)")
    else:
        st.warning("⚠️ 请至少设置一个因子权重大于0")

    st.divider()

    # TOP-N and filters
    top_n = st.selectbox("返回股票数量 (TOP-N)", options=[10, 20, 30, 50], index=1)

    min_market_cap = st.number_input(
        "最低市值过滤 (亿元，0=不过滤)",
        min_value=0.0,
        value=0.0,
        step=10.0,
        help="过滤掉市值低于此值的股票",
    )

    st.divider()

    # Run button
    run_btn = st.button("🚀 运行选股", type="primary", use_container_width=True)

# ==========================================
# Main Panel
# ==========================================

if "screening_results" not in st.session_state:
    st.session_state.screening_results = None
if "screening_config" not in st.session_state:
    st.session_state.screening_config = None

# Strategy info card
st.subheader(f"📌 当前策略: {preset['name']}")
st.markdown(f"**策略说明**: {preset['description']}")

if run_btn:
    with st.spinner("🔄 正在获取A股实时数据并进行多因子评分..."):
        start_time = time.time()

        # Build config
        normalized_weights = {k: v / 100 for k, v in weights.items()}
        config = ScreenConfig(
            name=preset["name"],
            weights=normalized_weights,
            top_n=top_n,
            industry=selected_industry,
            min_market_cap=min_market_cap * 1e8 if min_market_cap > 0 else None,
        )

        try:
            results = run_screening(config)
            elapsed = time.time() - start_time

            if results is not None and not results.empty:
                st.session_state.screening_results = results
                st.session_state.screening_config = config
                st.success(f"✅ 筛选完成！共评估股票，返回 TOP {len(results)}，耗时 {elapsed:.1f}秒")

                # Export button
                csv = results.to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    label="📥 导出CSV",
                    data=csv,
                    file_name=f"选股结果_{config.name}_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                )
            else:
                st.error("❌ 未获取到有效数据，请检查网络连接或稍后重试")

        except Exception as e:
            st.error(f"❌ 选股过程出错: {str(e)}")
            st.info("💡 提示：请确保网络连接正常，AKShare数据源可能在非交易时段数据较少")

# Display results
if st.session_state.screening_results is not None:
    results = st.session_state.screening_results

    st.divider()
    st.subheader("📊 选股结果")

    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("筛选股票数", len(results))
    with col2:
        st.metric("最高综合得分", f"{results['composite_score'].max():.1f}")
    with col3:
        st.metric("平均综合得分", f"{results['composite_score'].mean():.1f}")
    with col4:
        st.metric("得分中位数", f"{results['composite_score'].median():.1f}")

    # Formatted table
    st.subheader("📋 排名列表")

    # Select display columns
    display_cols = ["rank", "代码", "名称", "最新价", "涨跌幅", "composite_score"]
    score_cols = [c for c in results.columns if c.endswith("_score") and c != "composite_score"]
    display_cols += score_cols

    available = [c for c in display_cols if c in results.columns]
    display_df = results[available].copy()

    # Rename columns for display
    rename_map = {
        "rank": "排名", "代码": "代码", "名称": "名称",
        "最新价": "最新价", "涨跌幅": "涨跌幅(%)",
        "composite_score": "综合得分",
        "pe_score": "估值得分", "pb_score": "资产得分",
        "roe_score": "盈利得分", "momentum_20_score": "动量得分",
        "rsi_score_score": "技术得分", "volume_ratio_score": "量比得分",
        "market_cap_score": "市值得分",
    }
    display_df = display_df.rename(columns={k: v for k, v in rename_map.items() if k in display_df.columns})

    # Color-code the composite score
    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "综合得分": st.column_config.ProgressColumn(
                "综合得分",
                format="%.1f",
                min_value=0,
                max_value=100,
            ),
        },
    )

    # Factor Score Chart for top stock
    st.divider()
    st.subheader("🏆 TOP5 综合得分对比")

    try:
        from utils.charts import plot_sector_comparison
        top5 = results.head(5)
        fig = plot_sector_comparison(top5, value_col="composite_score", label_col="名称", top_n=5, height=350)
        st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.warning(f"图表生成失败: {e}")

    # Score distribution explanation
    with st.expander("📖 评分说明"):
        st.markdown("""
        **综合得分 = 各因子归一化得分 × 权重之和**

        评分步骤：
        1. **获取实时数据**：通过AKShare获取全市场A股实时行情
        2. **计算原始因子**：PE、PB、ROE推算、动量、量比等
        3. **归一化处理**：Min-Max归一化至[0, 1]区间
        4. **加权求和**：按用户设定权重计算综合得分
        5. **排序输出**：按综合得分降序排列

        **注意**：
        - PE/PB为反向指标（越低得分越高）
        - 数据来源于东方财富实时行情接口
        - 评分仅供研究参考，不构成投资建议
        """)

else:
    # Default display when no results
    st.info("👈 请在左侧配置策略参数后，点击「运行选股」按钮开始筛选")
    st.markdown("""
    ### 📖 使用说明

    1. **选择策略模板**：价值投资、成长投资、动量策略、质量策略或综合策略
    2. **可选行业筛选**：限制在特定行业内选股
    3. **调整因子权重**：根据偏好调整各因子的重要性
    4. **设置返回数量**：选择要查看的TOP-N股票
    5. **点击运行选股**：系统将自动获取数据并计算排名

    ### ⚠️ 注意事项
    - 数据来源于免费API（AKShare），非交易时段数据可能滞后
    - 评分模型为简化版本，实际投资需综合更多因素判断
    - 本系统仅用于研究学习，不构成投资建议
    """)
