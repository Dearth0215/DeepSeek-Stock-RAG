"""
Page 3: 智能问答 (Smart Q&A)
RAG-powered chat with knowledge base retrieval and web search augmentation.
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st
import time

from src.rag.generator import get_generator
from src.rag.web_search import search_web, search_financial_news

# ==========================================
# Page Config
# ==========================================
st.set_page_config(page_title="智能问答", page_icon="💬", layout="wide")

st.title("💬 智能问答助手")
st.caption("RAG知识库检索 + 联网搜索 · 股票投资问题随时问")

# ==========================================
# Initialize chat history
# ==========================================
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "rag_enabled" not in st.session_state:
    st.session_state.rag_enabled = True
if "web_enabled" not in st.session_state:
    st.session_state.web_enabled = False

# ==========================================
# Sidebar
# ==========================================
with st.sidebar:
    st.header("⚙️ 搜索设置")

    st.session_state.rag_enabled = st.toggle(
        "📚 启用知识库检索 (RAG)",
        value=st.session_state.rag_enabled,
        help="从本地向量数据库中检索相关股票知识",
    )

    st.session_state.web_enabled = st.toggle(
        "🌐 启用联网搜索",
        value=st.session_state.web_enabled,
        help="搜索最新财经新闻和网络信息",
    )

    st.divider()

    top_k = st.slider("检索数量", min_value=1, max_value=10, value=5,
                      help="从知识库中检索的相关文档数量")

    st.divider()

    if st.button("🗑️ 清空对话历史", use_container_width=True):
        st.session_state.chat_history = []
        st.rerun()

    st.divider()

    # Knowledge base stats
    try:
        from src.vectordb.store import get_store
        stats = get_store().get_stats()
        st.metric("知识库文档数", stats["document_count"])
    except Exception:
        pass

    # Search tips
    with st.expander("💡 问答技巧"):
        st.markdown("""
        **推荐问题示例**：
        - "什么是MACD金叉？如何使用？"
        - "价值投资和成长投资有什么区别？"
        - "如何判断股票的支撑位和阻力位？"
        - "A股打新需要什么条件？"
        - "如何设置止损位？"
        - "最近XXX股票有什么新闻？"（需开启联网搜索）

        **提示**：
        - 开启知识库检索可获得专业解答
        - 开启联网搜索可获取最新资讯
        - 支持追问和深入探讨
        """)

# ==========================================
# Chat Interface
# ==========================================

# Display chat history
for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"], avatar=msg.get("avatar")):
        st.markdown(msg["content"])
        if "sources" in msg and msg["sources"]:
            with st.expander("📖 参考来源"):
                for i, src in enumerate(msg["sources"]):
                    meta = src.get("metadata", {})
                    st.caption(
                        f"**{i+1}.** [{meta.get('category', '知识库')}] "
                        f"{meta.get('title', '未知')} "
                        f"(相关度: {src.get('score', 0):.2f})"
                    )
        if "web_results" in msg and msg["web_results"]:
            with st.expander("🌐 网络搜索结果"):
                for i, wr in enumerate(msg["web_results"]):
                    st.caption(f"**{i+1}.** {wr['title']} - {wr['source']}")
                    if wr.get("url"):
                        st.caption(f"[{wr['url']}]({wr['url']})")

# Input area
if prompt := st.chat_input("输入你的股票投资问题..."):
    # Add user message
    st.session_state.chat_history.append({
        "role": "user",
        "content": prompt,
        "avatar": "👤",
    })

    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)

    # Generate response
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("🤔 思考中..."):
            try:
                generator = get_generator()

                if st.session_state.rag_enabled:
                    # Use RAG pipeline
                    result = generator.generate_with_sources(
                        query=prompt,
                        top_k=top_k,
                        enable_web=st.session_state.web_enabled,
                    )

                    answer = result["answer"]
                    sources = result.get("sources", [])
                    web_results = result.get("web_results", [])
                    timing = result.get("timing", {})

                    # Display answer
                    st.markdown(answer)

                    # Timing info
                    if timing:
                        st.caption(
                            f"检索: {timing.get('retrieval', 0)}s | "
                            f"生成: {timing.get('generation', 0)}s | "
                            f"总计: {timing.get('total', 0)}s"
                        )

                    # Show sources
                    if sources:
                        with st.expander("📖 参考来源"):
                            for i, src in enumerate(sources[:5]):
                                meta = src.get("metadata", {})
                                st.caption(
                                    f"**{i+1}.** [{meta.get('category', '知识库')}] "
                                    f"{meta.get('title', src.get('id', '未知'))} "
                                    f"(相关度: {src.get('score', 0):.2f})"
                                )
                                with st.expander(f"查看内容 #{i+1}"):
                                    st.text(src.get('text', '')[:500])

                    # Show web results
                    if web_results:
                        with st.expander("🌐 网络搜索结果"):
                            for i, wr in enumerate(web_results):
                                st.caption(f"**{i+1}.** {wr['title']}")
                                st.caption(f"来源: {wr['source']} | {wr.get('time', '')}")
                                if wr.get('snippet'):
                                    st.caption(wr['snippet'][:200])
                                if wr.get('url'):
                                    st.caption(f"🔗 {wr['url']}")

                else:
                    # Direct LLM query (no RAG)
                    from src.llm.client import get_client
                    client = get_client()

                    # Build message with chat history
                    messages = []
                    for h in st.session_state.chat_history[-6:]:
                        role = "assistant" if h["role"] == "assistant" else "user"
                        messages.append({"role": role, "content": h["content"]})

                    answer = client.chat(messages, temperature=0.7)
                    st.markdown(answer)
                    sources = []
                    web_results = []

                # Save to history
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": answer,
                    "avatar": "🤖",
                    "sources": sources,
                    "web_results": web_results,
                })

                # Add disclaimer
                st.caption("---\n⚠️ 以上回答仅供参考，不构成投资建议。")

            except Exception as e:
                error_msg = f"❌ 回答生成失败: {str(e)}"
                st.error(error_msg)
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": error_msg,
                    "avatar": "🤖",
                    "sources": [],
                    "web_results": [],
                })
