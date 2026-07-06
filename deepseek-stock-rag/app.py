"""
DeepSeek 智能股票分析系统 - Streamlit App Entry Point.
Multi-page app with quantitative selection, stock analysis,
smart Q&A, and knowledge base management.
"""
import sys
from pathlib import Path

# Ensure project root is in sys.path
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st

# ==========================================
# Page Configuration
# ==========================================

st.set_page_config(
    page_title="DeepSeek 智能股票分析系统",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# Initialize Session State (once)
# ==========================================

if "initialized" not in st.session_state:

    with st.spinner("🚀 正在初始化系统，请稍候..."):
        from src.config import config, Config

        # Validate config
        config_warnings = Config.validate()

        # Ensure directories
        Config.ensure_dirs()

        # Initialize core components with lazy loading
        init_status = []

        try:
            from src.llm.client import get_client
            llm = get_client()
            init_status.append("✅ DeepSeek API 连接成功")
        except Exception as e:
            init_status.append(f"⚠️ DeepSeek API 初始化失败: {e}")

        try:
            from src.embedding.embedder import get_embedder
            embedder = get_embedder()
            init_status.append(f"✅ 嵌入模型就绪 (模式: {config.EMBEDDING_MODE})")
        except Exception as e:
            init_status.append(f"⚠️ 嵌入模型初始化失败: {e}")

        try:
            from src.vectordb.store import get_store
            store = get_store()
            stats = store.get_stats()
            init_status.append(f"✅ 向量数据库就绪 (文档数: {stats['document_count']})")
        except Exception as e:
            init_status.append(f"⚠️ 向量数据库初始化失败: {e}")
            store = None

        # Auto-seed knowledge base if empty
        if store and store.get_stats().get("document_count", 0) == 0:
            try:
                from src.ingestion.stock_knowledge import seed_knowledge_base
                count = seed_knowledge_base(store)
                init_status.append(f"✅ 知识库已初始化 ({count} 条知识)")
            except Exception as e:
                init_status.append(f"⚠️ 知识库初始化跳过: {e}")

        from src.rag.retriever import get_retriever
        from src.rag.generator import get_generator

        st.session_state.config = config
        st.session_state.config_warnings = config_warnings
        st.session_state.init_status = init_status
        st.session_state.initialized = True

# ==========================================
# Sidebar - Navigation & Status
# ==========================================

with st.sidebar:
    st.title("📈 DeepSeek 智能股票分析")
    st.caption("Powered by DeepSeek + RAG")

    st.divider()

    # Navigation
    st.subheader("📋 功能导航")

    # Using built-in page navigation with st.Page
    st.markdown("""
    | 页面 | 功能 |
    |------|------|
    | 📊 选股策略 | 多因子量化选股 |
    | 📈 股票分析 | 技术面+基本面+AI报告 |
    | 💬 智能问答 | RAG知识库+联网搜索 |
    | 📚 知识库管理 | 知识管理+文档上传 |
    """)

    st.divider()

    # System Status
    st.subheader("🔧 系统状态")
    if "init_status" in st.session_state:
        for status in st.session_state.init_status:
            st.caption(status)

    # Config Warnings
    if "config_warnings" in st.session_state and st.session_state.config_warnings:
        for warning in st.session_state.config_warnings:
            st.warning(warning)

    st.divider()

    # Quick Stats
    try:
        from src.vectordb.store import get_store
        store = get_store()
        stats = store.get_stats()
        st.metric("知识库文档数", stats["document_count"])
    except Exception:
        st.metric("知识库文档数", "未连接")

    st.caption(f"嵌入模式: {st.session_state.config.EMBEDDING_MODE}")
    st.caption(f"LLM 模型: {st.session_state.config.DEEPSEEK_CHAT_MODEL}")


# ==========================================
# Main Page - Dashboard
# ==========================================

st.title("🏠 DeepSeek 智能股票分析系统")
st.caption("量化选股 · 技术分析 · AI报告 · 知识问答 — 一站式A股投资研究平台")

st.divider()

# Quick Access Cards
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                border-radius: 12px; padding: 20px; color: white; height: 160px;">
        <h3>📊 量化选股</h3>
        <p style="font-size: 13px; opacity: 0.9;">多因子模型 · 价值/成长/动量<br>行业筛选 · 评分排名 · 导出CSV</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                border-radius: 12px; padding: 20px; color: white; height: 160px;">
        <h3>📈 股票分析</h3>
        <p style="font-size: 13px; opacity: 0.9;">K线图 · MACD/KDJ/RSI<br>基本面评估 · AI深度分析报告</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                border-radius: 12px; padding: 20px; color: white; height: 160px;">
        <h3>💬 智能问答</h3>
        <p style="font-size: 13px; opacity: 0.9;">RAG知识库检索<br>联网搜索 · AI实时回答</p>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
                border-radius: 12px; padding: 20px; color: white; height: 160px;">
        <h3>📚 知识库管理</h3>
        <p style="font-size: 13px; opacity: 0.9;">K线形态 · 技术指标<br>投资策略 · 风险控制</p>
    </div>
    """, unsafe_allow_html=True)

st.divider()

# Features Overview
st.subheader("✨ 核心功能")

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 量化选股", "📈 股票分析", "💬 智能问答", "📚 知识库"
])

with tab1:
    st.markdown("""
    ### 多因子量化选股模型

    **5种预设策略**：
    - 💰 **价值投资**：低PE、低PB、高股息率 — 寻找被低估的优质公司
    - 🚀 **成长投资**：高ROE、高增长率 — 挖掘高速成长的企业
    - 📈 **动量策略**：强者恒强 — 追踪市场强势股
    - 🏆 **质量策略**：高ROE、高毛利 — 筛选盈利能力强的公司
    - ⚖️ **综合策略**：多因子均衡打分评估

    **自定义配置**：支持调整各因子权重、行业筛选、市值过滤

    **使用方法**：左侧导航 → 选股策略 → 选择策略 → 点击运行 → 查看排名结果
    """)

with tab2:
    st.markdown("""
    ### 深度股票分析

    **技术分析**：
    - 🕯️ 交互式K线图（Plotly，支持缩放/悬停）
    - 📊 均线系统（MA5/10/20/60/120）
    - 📉 MACD金叉死叉、KDJ超买超卖、RSI强弱
    - 📈 布林带通道、成交量分析

    **基本面分析**：
    - PE/PB估值、ROE盈利能力
    - 营收/利润增长率、市值分析

    **AI分析报告**：
    - DeepSeek大模型生成专业分析
    - 技术面总结 + 基本面评估 + 风险评估 + 多周期展望
    - RAG增强：提取知识库相关内容辅助分析
    """)

with tab3:
    st.markdown("""
    ### RAG智能问答

    **知识库检索增强生成 (RAG)**：
    - 🧠 内置20+条专业知识（K线形态、技术指标、投资策略等）
    - 📄 支持上传自有文档（PDF、DOCX、TXT）
    - 🔍 混合检索：语义向量 + 关键词BM25

    **联网搜索**：
    - 🌐 实时获取最新财经新闻
    - 📰 股票相关资讯聚合
    - 🤖 AI自动摘要市场情绪

    **多轮对话**：
    - 支持上下文记忆
    - 追问和深入探讨
    """)

with tab4:
    st.markdown("""
    ### 股票知识库

    **内置知识涵盖**：
    | 类别 | 内容 |
    |------|------|
    | K线形态 | 十字星、锤子线、吞没形态、三只乌鸦等 |
    | 技术指标 | MACD、KDJ、RSI、布林带、均线理论 |
    | 基本面 | PE、PB、ROE、PEG、杜邦分析 |
    | 投资策略 | 价值投资、成长投资、趋势跟踪、均值回归 |
    | A股规则 | 交易制度、行业分类、打新策略 |
    | 风险管理 | 止损策略、仓位管理、投资心理学 |

    **管理功能**：
    - 📤 上传PDF/DOCX/TXT文档自动入库
    - 🔍 测试检索效果
    - 📊 知识库统计信息
    """)

st.divider()

# Get Started
st.subheader("🚀 快速开始")

st.markdown("""
1. **配置API Key**：复制 `.env.example` 为 `.env`，填入 [DeepSeek API Key](https://platform.deepseek.com/)
2. **安装依赖**：`pip install -r requirements.txt`
3. **启动应用**：`streamlit run app.py`
4. **开始使用**：从左侧导航选择功能模块
""")

# Footer
st.divider()
st.caption("⚠️ 免责声明：本系统仅供学习和研究使用，不构成任何投资建议。投资有风险，入市需谨慎。")
