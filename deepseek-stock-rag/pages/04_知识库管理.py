"""
Page 4: 知识库管理 (Knowledge Base Management)
Manage stock knowledge entries, upload documents, and test retrieval.
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st
import pandas as pd
import time

from src.vectordb.store import get_store
from src.ingestion.doc_loader import ingest_file
from src.ingestion.stock_knowledge import seed_knowledge_base, get_knowledge_stats
from src.rag.retriever import get_retriever

# ==========================================
# Page Config
# ==========================================
st.set_page_config(page_title="知识库管理", page_icon="📚", layout="wide")

st.title("📚 股票知识库管理")
st.caption("管理内置知识 · 上传文档 · 测试检索效果")

# ==========================================
# Knowledge Base Stats
# ==========================================

store = get_store()
stats = store.get_stats()
kb_stats = get_knowledge_stats()

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("向量库文档数", stats["document_count"])
with col2:
    st.metric("内置知识条数", kb_stats["total_entries"])
with col3:
    st.metric("知识类别数", len(kb_stats["categories"]))
with col4:
    total_chars = kb_stats["total_chars"]
    st.metric("总字符数", f"{total_chars/1000:.0f}K")

# Category breakdown
with st.expander("📊 知识库分类统计"):
    cat_df = pd.DataFrame(
        {"类别": list(kb_stats["categories"].keys()),
         "条数": list(kb_stats["categories"].values())}
    ).sort_values("条数", ascending=False)

    st.dataframe(cat_df, use_container_width=True, hide_index=True)

    st.markdown("""
    ### 📖 内置知识涵盖

    | 类别 | 内容概述 |
    |------|---------|
    | **K线形态** | 十字星、锤子线、吞没形态、三只乌鸦、红三兵等经典形态识别和应用 |
    | **技术指标** | MACD、KDJ、RSI、布林带、均线系统、ADX、成交量分析等 |
    | **基本面分析** | PE、PB、ROE、PEG等估值和盈利指标详解 |
    | **投资策略** | 价值投资、成长投资、趋势跟踪、均值回归、网格交易等 |
    | **A股规则** | 交易制度、行业分类、打新策略等 |
    | **风险管理** | 止损策略、仓位管理、投资心理学等 |
    """)

st.divider()

# ==========================================
# Tabs
# ==========================================
tab1, tab2, tab3 = st.tabs([
    "🔧 知识库操作", "📤 上传文档", "🔍 检索测试"
])

# ---- Tab 1: Knowledge Base Operations ----
with tab1:
    st.subheader("知识库初始化与管理")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔄 重新初始化内置知识库", type="primary", use_container_width=True):
            with st.spinner("正在重新初始化知识库..."):
                store.reset_collection()
                count = seed_knowledge_base(store)
                st.success(f"✅ 知识库已重新初始化！添加了 {count} 条知识")
                st.rerun()

    with col2:
        if st.button("🗑️ 清空知识库", type="secondary", use_container_width=True):
            confirm = st.warning("⚠️ 确认清空所有知识库数据？此操作不可撤销！")
            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("✅ 确认清空", use_container_width=True):
                    store.reset_collection()
                    st.success("知识库已清空")
                    st.rerun()
            with col_b:
                if st.button("❌ 取消", use_container_width=True):
                    st.rerun()

    # Browse knowledge entries
    st.subheader("📖 浏览知识库内容")

    docs = store.list_documents(limit=50)
    if docs:
        st.caption(f"显示最近 {len(docs)} 条记录")

        for doc in docs[:20]:
            meta = doc.get("metadata", {})
            with st.expander(
                f"[{meta.get('category', '未分类')}] {meta.get('title', doc['id'])}"
            ):
                # Try to get full text from the store
                st.markdown(doc.get("text", "内容不可用"))
                st.caption(f"标签: {meta.get('tags', '')}")
    else:
        st.info("知识库为空，请先初始化内置知识库")

# ---- Tab 2: Upload Documents ----
with tab2:
    st.subheader("上传自有文档")
    st.caption("支持 PDF、DOCX、TXT 格式。上传后自动分块、向量化并存入知识库。")

    uploaded_files = st.file_uploader(
        "选择文件上传",
        type=["pdf", "docx", "txt", "md"],
        accept_multiple_files=True,
        help="上传后将自动处理并加入知识库",
    )

    if uploaded_files:
        if st.button("📤 处理上传文件", type="primary"):
            progress = st.progress(0)
            status_text = st.empty()

            success_count = 0
            fail_count = 0

            for i, uploaded_file in enumerate(uploaded_files):
                status_text.text(f"正在处理: {uploaded_file.name} ({i+1}/{len(uploaded_files)})")
                progress.progress((i) / len(uploaded_files))

                # Save to uploads dir
                from src.config import config
                file_path = Path(config.UPLOADS_DIR) / uploaded_file.name

                try:
                    file_path.write_bytes(uploaded_file.getvalue())

                    # Ingest into vector store
                    chunk_count = ingest_file(file_path, store)

                    if chunk_count > 0:
                        success_count += 1
                        st.success(f"✅ {uploaded_file.name} → {chunk_count} 个文本块")
                    else:
                        fail_count += 1
                        st.warning(f"⚠️ {uploaded_file.name} → 未提取到文本")

                except Exception as e:
                    fail_count += 1
                    st.error(f"❌ {uploaded_file.name} → {str(e)}")

                progress.progress((i + 1) / len(uploaded_files))

            progress.progress(100)
            status_text.text(f"处理完成: {success_count} 成功, {fail_count} 失败")
            st.rerun()

    # Show uploaded documents
    st.divider()
    st.subheader("📂 已上传文档")

    # Find docs not from built-in knowledge
    all_docs = store.list_documents(limit=200)
    uploaded_docs = [
        d for d in all_docs
        if d.get("metadata", {}).get("source", "") != "内置知识库"
    ]

    if uploaded_docs:
        # Group by source file
        from collections import Counter
        source_counts = Counter(
            d.get("metadata", {}).get("source", "未知")
            for d in uploaded_docs
        )

        for source, count in source_counts.most_common():
            st.caption(f"📄 {source} — {count} 个文本块")
    else:
        st.info("暂无上传文档")

# ---- Tab 3: Retrieval Test ----
with tab3:
    st.subheader("检索效果测试")
    st.caption("测试知识库的检索质量，查看相关文档和相似度分数")

    test_query = st.text_input(
        "输入测试查询",
        value="什么是MACD金叉？",
        placeholder="输入要检索的问题...",
    )

    col1, col2 = st.columns(2)
    with col1:
        test_top_k = st.slider("返回数量", 1, 10, 5, key="test_k")
    with col2:
        test_method = st.selectbox(
            "检索方式",
            ["hybrid", "vector"],
            format_func=lambda x: "混合检索(向量+关键词)" if x == "hybrid" else "纯向量检索",
        )

    if st.button("🔍 测试检索", type="primary"):
        if test_query:
            with st.spinner("检索中..."):
                t0 = time.time()
                retriever = get_retriever()

                if test_method == "hybrid":
                    results = retriever.retrieve(test_query, top_k=test_top_k)
                else:
                    results = store.search(test_query, top_k=test_top_k)

                elapsed = time.time() - t0

                if results:
                    st.success(f"检索完成，返回 {len(results)} 条结果，耗时 {elapsed:.2f}秒")

                    for i, r in enumerate(results):
                        meta = r.get("metadata", {})
                        score = r.get("score", 0)
                        score_color = (
                            "🟢" if score > 0.5 else
                            "🟡" if score > 0.3 else "🔴"
                        )

                        with st.expander(
                            f"{score_color} #{i+1} [{meta.get('category', '未知')}] "
                            f"{meta.get('title', r['id'])} — 相关度: {score:.4f}"
                        ):
                            st.markdown(r.get("text", "内容不可用"))
                            st.caption(
                                f"来源: {meta.get('source', '未知')} | "
                                f"标签: {meta.get('tags', '')}"
                            )
                else:
                    st.warning("未找到相关结果，请尝试调整查询或初始化知识库")
        else:
            st.warning("请输入测试查询")

# ==========================================
# Footer
# ==========================================
st.divider()
st.caption("💡 提示：知识库初始化仅需执行一次。上传的文档会自动分块并向量化存储。")
