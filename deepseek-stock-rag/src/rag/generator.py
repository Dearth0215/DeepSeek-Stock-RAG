"""
RAG generator: orchestrates retrieval and DeepSeek generation.
Provides question-answering, chat with memory, and stock analysis augmentation.
"""
import logging
import time
from typing import Generator

from src.config import config
from src.llm.client import get_client
from src.rag.retriever import get_retriever
from src.rag.web_search import search_web, enrich_query_with_web, search_financial_news

logger = logging.getLogger(__name__)


class RAGGenerator:
    """
    RAG-powered generator combining retrieval with DeepSeek generation.
    Supports knowledge base + web search augmentation.
    """

    def __init__(self):
        self.llm = get_client()
        self.retriever = get_retriever()

    def generate(
        self,
        query: str,
        context_docs: list[dict],
        temperature: float = 0.6,
    ) -> str:
        """
        Generate an answer from retrieved context documents.

        Args:
            query: User's question.
            context_docs: Retrieved documents.
            temperature: LLM creativity.

        Returns:
            Generated answer text.
        """
        # Build context string
        context = self._build_context(context_docs)

        system_prompt = """你是一个专业的股票投资助手，精通A股市场分析和技术分析。
请基于提供的参考资料回答用户问题。

规则：
- 回答需准确、客观，不提供具体的买卖建议
- 如果参考资料包含具体数据，请引用
- 涉及具体股票时，附上"仅供参考，不构成投资建议"
- 使用Markdown格式使回答清晰易读
- 如果参考资料不足以回答问题，请如实告知"""

        user_message = f"""参考以下资料回答问题：

---
{context if context else "（未找到相关资料，请基于你的专业知识回答）"}
---

用户问题: {query}

请提供详细、有帮助的回答。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        return self.llm.chat(messages, temperature=temperature, max_tokens=2048)

    def generate_with_sources(
        self,
        query: str,
        top_k: int = 5,
        enable_web: bool = False,
    ) -> dict:
        """
        Full RAG pipeline: retrieve → generate → return answer + sources.

        Args:
            query: User's question.
            top_k: Number of documents to retrieve.
            enable_web: Whether to also search the web.

        Returns:
            Dict with 'answer', 'sources', 'web_results', 'timing'.
        """
        t0 = time.time()

        # Knowledge base retrieval
        kb_results = self.retriever.retrieve(query, top_k=top_k)
        retrieval_time = time.time() - t0

        # Web search (if enabled)
        web_summary = ""
        web_results = []
        if enable_web:
            t_web_start = time.time()
            try:
                web_results = search_web(query, num_results=3)
                if web_results:
                    web_summary = "\n\n### 最新网络资讯\n"
                    for i, wr in enumerate(web_results):
                        web_summary += f"\n**{i + 1}. {wr['title']}**\n"
                        web_summary += f"来源: {wr['source']}\n"
                        web_summary += f"{wr['snippet']}\n"
            except Exception as e:
                logger.warning(f"Web search failed: {e}")
            retrieval_time += time.time() - t_web_start

        # Merge KB + web context
        kb_context = self._build_context(kb_results)

        # Generate
        t_gen_start = time.time()
        answer = self.generate(query, kb_results)
        generation_time = time.time() - t_gen_start

        return {
            "answer": answer,
            "sources": kb_results,
            "web_results": web_results,
            "web_summary": web_summary,
            "timing": {
                "retrieval": round(retrieval_time, 2),
                "generation": round(generation_time, 2),
                "total": round(time.time() - t0, 2),
            },
        }

    def chat_with_memory(
        self,
        query: str,
        chat_history: list[dict[str, str]],
        top_k: int = 5,
        enable_web: bool = False,
    ) -> str:
        """
        Multi-turn chat with RAG context injection.

        Args:
            query: User's current message.
            chat_history: Previous turns [{"role": "user/assistant", "content": "..."}].
            top_k: Retrieval top_k.
            enable_web: Enable web search.

        Returns:
            Assistant response text.
        """
        # Retrieve relevant context
        kb_context = self.retriever.get_context(query, top_k=top_k)

        # Web enrichment
        web_context = ""
        if enable_web:
            try:
                web_context = enrich_query_with_web(query, num_results=3)
            except Exception:
                pass

        # Build full context
        full_context = kb_context
        if web_context:
            full_context += f"\n\n### 🔍 联网搜索结果:\n{web_context}"

        # System prompt
        system_prompt = """你是一个专业的股票投资助手。请基于对话历史和参考资料回答问题。

规则：
- 回答需准确、客观
- 涉及具体数据时请引用来源
- 不提供具体的买卖建议
- 使用Markdown格式"""

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(chat_history[-6:])  # Last 6 turns

        user_content = query
        if full_context:
            user_content = f"参考资料:\n{full_context}\n\n用户问题: {query}"

        messages.append({"role": "user", "content": user_content})

        return self.llm.chat(messages, temperature=0.6, max_tokens=2048)

    def generate_stock_report(
        self,
        stock_code: str,
        stock_name: str,
        technical_data: dict,
        fundamental_data: dict,
    ) -> str:
        """
        Generate a comprehensive AI stock analysis report.

        Combines RAG-retrieved knowledge with technical/fundamental data.
        """
        # Retrieve relevant knowledge
        kb_context = self.retriever.get_context(
            f"{stock_name} 股票分析 技术分析 基本面分析",
            top_k=5,
        )

        return self.llm.analyze_stock(
            stock_code=stock_code,
            stock_name=stock_name,
            technical_data=technical_data,
            fundamental_data=fundamental_data,
            news_summary=kb_context[:1000] if kb_context else "",
        )

    def summarize_news(self, news_articles: list[dict]) -> str:
        """
        Summarize financial news articles using DeepSeek.

        Args:
            news_articles: List of news article dicts.

        Returns:
            Summarized analysis text.
        """
        if not news_articles:
            return "暂无相关新闻。"

        # Build news summary for the prompt
        news_text = "\n\n".join([
            f"**{i+1}. {a['title']}**\n来源: {a.get('source', '未知')}\n"
            f"时间: {a.get('time', '未知')}\n摘要: {a.get('snippet', a.get('content', ''))[:300]}"
            for i, a in enumerate(news_articles[:10])
        ])

        system_prompt = """你是一个金融新闻分析专家。请基于提供的新闻列表，生成一份简洁的新闻摘要分析。

要求：
1. 按主题归类（如：政策消息、行业动态、公司公告、市场情绪等）
2. 提取最重要的3-5条核心信息
3. 判断整体市场情绪偏向（积极/中性/谨慎）
4. 使用简洁的bullet points格式"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"请分析以下金融新闻：\n\n{news_text}"},
        ]

        return self.llm.chat(messages, temperature=0.4, max_tokens=1536)

    @staticmethod
    def _build_context(docs: list[dict], max_chars: int = 4000) -> str:
        """Build formatted context string from documents."""
        if not docs:
            return ""

        parts = []
        total = 0
        for i, d in enumerate(docs):
            meta = d.get("metadata", {})
            source = meta.get("source", "知识库")
            category = meta.get("category", "")
            cat_str = f" [{category}]" if category else ""

            chunk = (
                f"【资料 {i + 1}】来源: {source}{cat_str} "
                f"(相关度: {d.get('score', 0):.2f})\n"
                f"{d.get('text', '')}"
            )

            if total + len(chunk) > max_chars:
                remaining = max_chars - total
                if remaining > 200:
                    parts.append(f"【资料 {i + 1}】...\n{d.get('text', '')[:remaining]}...")
                break

            parts.append(chunk)
            total += len(chunk)

        return "\n\n---\n\n".join(parts)


# Module-level singleton
_generator: RAGGenerator | None = None


def get_generator() -> RAGGenerator:
    """Get or create the RAGGenerator singleton."""
    global _generator
    if _generator is None:
        _generator = RAGGenerator()
    return _generator
