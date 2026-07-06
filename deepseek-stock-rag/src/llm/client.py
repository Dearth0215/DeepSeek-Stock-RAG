"""
DeepSeek Chat API client using OpenAI-compatible SDK.
Provides chat completion, streaming, and stock-specific analysis prompts.
"""
import logging
from typing import Generator
from openai import OpenAI

from src.config import config

logger = logging.getLogger(__name__)


class DeepSeekClient:
    """Wrapper around DeepSeek's OpenAI-compatible Chat Completion API."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key or config.DEEPSEEK_API_KEY
        self.base_url = base_url or config.DEEPSEEK_BASE_URL
        self.model = config.DEEPSEEK_CHAT_MODEL
        self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stream: bool = False,
    ) -> str:
        """
        Send a chat completion request and return the response text.

        Args:
            messages: List of {"role": "...", "content": "..."} dicts.
            temperature: Creativity level (0-2).
            max_tokens: Max tokens in response.
            stream: Whether to stream the response.

        Returns:
            The assistant's response text.
        """
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream,
            )
            if stream:
                # For non-streaming usage, the caller should use chat_stream()
                return "".join(chunk.choices[0].delta.content or ""
                               for chunk in response
                               if chunk.choices[0].delta.content)
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"DeepSeek API error: {e}")
            return f"❌ API 调用失败: {str(e)}"

    def chat_stream(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> Generator[str, None, None]:
        """
        Stream chat completion responses token by token.

        Yields:
            Content chunks as they arrive from the API.
        """
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"DeepSeek streaming error: {e}")
            yield f"\n❌ 流式输出中断: {str(e)}"

    def analyze_stock(
        self,
        stock_code: str,
        stock_name: str,
        technical_data: dict,
        fundamental_data: dict,
        news_summary: str = "",
    ) -> str:
        """
        Generate a comprehensive stock analysis report.

        Args:
            stock_code: Stock ticker code.
            stock_name: Company name.
            technical_data: Dict of technical indicator values.
            fundamental_data: Dict of fundamental metrics.
            news_summary: Optional recent news summary.

        Returns:
            Markdown-formatted analysis report from DeepSeek.
        """
        system_prompt = """你是一位专业的股票分析师，拥有20年A股投资经验。请基于提供的股票数据，
生成一份全面、客观的分析报告。报告需包含以下部分：

1. **技术面分析**: 基于提供的技术指标，判断当前趋势、支撑/阻力位、买卖信号
2. **基本面分析**: 基于财务数据，评估公司估值水平、盈利能力、成长性
3. **风险评估**: 识别当前面临的主要风险因素
4. **综合观点**: 给出短期（1-2周）、中期（1-3月）、长期（6-12月）的展望

要求：
- 使用专业但易懂的语言
- 数据引用需准确
- 观点需有理有据，避免模棱两可
- 最后附上免责声明
- 使用Markdown格式输出"""

        user_prompt = f"""请分析以下股票：

📊 **{stock_name}** ({stock_code})

## 技术指标数据
```json
{technical_data}
```

## 基本面数据
```json
{fundamental_data}
```

## 近期资讯
{news_summary if news_summary else "暂无相关新闻"}

请生成完整的分析报告。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return self.chat(messages, temperature=0.5, max_tokens=4096)

    def answer_question(
        self,
        question: str,
        context: str = "",
        chat_history: list[dict[str, str]] | None = None,
        enable_web: bool = False,
    ) -> str:
        """
        Answer a stock-related question, optionally with context.

        Args:
            question: User's question.
            context: Retrieved context from knowledge base or web.
            chat_history: Previous conversation turns.
            enable_web: Whether web search was used.

        Returns:
            Answer text from DeepSeek.
        """
        system_prompt = """你是一个专业的股票投资助手，精通A股市场分析和技术分析。
请基于提供的参考资料回答用户问题。如果参考资料不足以回答问题，请如实说明。

规则：
- 回答需准确、客观，不提供投资建议
- 引用资料时注明来源
- 涉及具体股票时，附上"仅供参考，不构成投资建议"的提示
- 使用Markdown格式使回答清晰易读"""

        messages = [{"role": "system", "content": system_prompt}]

        # Add chat history if provided
        if chat_history:
            messages.extend(chat_history[-6:])  # Keep last 6 turns

        # Build user message with context
        user_content = question
        if context:
            user_content = f"""参考以下资料回答问题：

---
{context}
---

用户问题: {question}

{'（注：以上资料包含联网搜索结果）' if enable_web else ''}"""

        messages.append({"role": "user", "content": user_content})
        return self.chat(messages, temperature=0.6, max_tokens=2048)


# Module-level singleton (lazy init)
_client: DeepSeekClient | None = None


def get_client() -> DeepSeekClient:
    """Get or create the DeepSeek client singleton."""
    global _client
    if _client is None:
        _client = DeepSeekClient()
    return _client
