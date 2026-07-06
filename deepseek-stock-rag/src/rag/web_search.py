"""
Web search integration for real-time financial news and stock information.
Combines AKShare news APIs with DuckDuckGo-based web search as fallback.
"""
import logging
import re
import hashlib
from datetime import datetime, timedelta
from typing import Any

import requests

from src.ingestion.stock_data import get_stock_news

logger = logging.getLogger(__name__)

# DuckDuckGo HTML search (no API key needed)
DDG_SEARCH_URL = "https://html.duckduckgo.com/html/"


def search_web(
    query: str,
    num_results: int = 10,
    region: str = "cn-zh",
) -> list[dict[str, Any]]:
    """
    Search the web for stock/financial information.

    Tries multiple sources:
    1. AKShare financial news APIs
    2. DuckDuckGo HTML search
    3. Direct financial site searches

    Args:
        query: Search query.
        num_results: Number of results to return.
        region: Search region preference.

    Returns:
        List of result dicts with title, url, snippet, source.
    """
    results = []

    # Source 1: AKShare stock news
    try:
        ak_news = get_stock_news(keyword=query, limit=num_results)
        for news in ak_news:
            if news.get("title"):
                results.append({
                    "title": news["title"],
                    "url": news.get("url", ""),
                    "snippet": news.get("content", "")[:300],
                    "source": f"📰 {news.get('source', '财经新闻')}",
                    "time": news.get("time", ""),
                    "source_type": "akshare_news",
                })
    except Exception as e:
        logger.warning(f"AKShare news failed: {e}")

    # Source 2: DuckDuckGo HTML search
    if len(results) < num_results:
        try:
            ddg_results = _search_ddg(query, num_results - len(results))
            results.extend(ddg_results)
        except Exception as e:
            logger.warning(f"DuckDuckGo search failed: {e}")

    # Deduplicate by URL
    seen_urls = set()
    unique_results = []
    for r in results:
        url_hash = hashlib.md5(r["url"].encode()).hexdigest() if r["url"] else r["title"]
        if url_hash not in seen_urls:
            seen_urls.add(url_hash)
            unique_results.append(r)

    return unique_results[:num_results]


def _search_ddg(query: str, num: int) -> list[dict]:
    """Search DuckDuckGo HTML and parse results."""
    try:
        resp = requests.post(
            DDG_SEARCH_URL,
            data={"q": query, "kl": "cn-zh"},
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/120.0.0.0 Safari/537.36"
            },
            timeout=15,
        )
        if resp.status_code != 200:
            return []

        # Simple HTML result extraction
        results = []
        # Match DuckDuckGo result patterns
        link_pattern = re.compile(
            r'class="result__a"[^>]*href="([^"]*)"[^>]*>(.*?)</a>',
            re.DOTALL | re.IGNORECASE,
        )
        snippet_pattern = re.compile(
            r'class="result__snippet"[^>]*>(.*?)</a>',
            re.DOTALL | re.IGNORECASE,
        )

        links = link_pattern.findall(resp.text)
        snippets = snippet_pattern.findall(resp.text)

        for i, (url, title) in enumerate(links[:num]):
            clean_title = re.sub(r"<[^>]+>", "", title).strip()
            clean_url = url.strip()
            snippet = ""
            if i < len(snippets):
                snippet = re.sub(r"<[^>]+>", "", snippets[i]).strip()

            if clean_title and clean_url:
                results.append({
                    "title": clean_title,
                    "url": clean_url,
                    "snippet": snippet[:500],
                    "source": "🌐 网络搜索",
                    "time": datetime.now().strftime("%Y-%m-%d"),
                    "source_type": "web_search",
                })

        return results

    except Exception as e:
        logger.warning(f"DDG search error: {e}")
        return []


def search_financial_news(
    keywords: str | list[str],
    days_back: int = 7,
    limit: int = 15,
) -> list[dict]:
    """
    Search for financial news by keywords.

    Args:
        keywords: Single keyword string or list of keywords.
        days_back: How many days back to search.
        limit: Max articles to return.

    Returns:
        List of news article dicts.
    """
    if isinstance(keywords, list):
        keywords = " ".join(keywords)

    all_results = []

    # Try AKShare news APIs
    try:
        stock_news = get_stock_news(keyword=keywords, limit=limit)
        all_results.extend(stock_news)
    except Exception:
        pass

    # Supplement with web search
    try:
        query = f"{keywords} 股票 分析 {datetime.now().strftime('%Y年%m月')}"
        web_results = search_web(query, num_results=limit)
        all_results.extend(web_results)
    except Exception:
        pass

    # Filter by recency if possible
    if days_back:
        cutoff = datetime.now() - timedelta(days=days_back)
        # Only filter results that have parseable dates
        filtered = []
        for r in all_results:
            if r.get("time"):
                try:
                    # Try common date formats
                    for fmt in ["%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%m-%d %H:%M"]:
                        try:
                            dt = datetime.strptime(r["time"][:10], "%Y-%m-%d")
                            if dt >= cutoff:
                                filtered.append(r)
                            break
                        except ValueError:
                            continue
                    else:
                        filtered.append(r)  # Can't parse, keep it
                except Exception:
                    filtered.append(r)
            else:
                filtered.append(r)
        all_results = filtered

    return all_results[:limit]


def fetch_article_content(url: str, max_chars: int = 2000) -> str:
    """
    Fetch and extract text content from a URL.
    Basic extraction - removes scripts, styles, and HTML tags.

    Args:
        url: Article URL.
        max_chars: Max characters to return.

    Returns:
        Extracted text content.
    """
    if not url:
        return ""

    try:
        resp = requests.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                              "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
            },
            timeout=10,
        )
        if resp.status_code != 200:
            return ""

        # Simple extraction: remove scripts and styles
        text = resp.text
        text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        return text[:max_chars]

    except Exception as e:
        logger.warning(f"Failed to fetch article '{url}': {e}")
        return ""


def enrich_query_with_web(query: str, num_results: int = 5) -> str:
    """
    Search the web and return formatted context for RAG.

    Args:
        query: User's query.
        num_results: Number of web results to include.

    Returns:
        Formatted context string for LLM prompt.
    """
    results = search_web(query, num_results=num_results)
    if not results:
        return ""

    parts = []
    for i, r in enumerate(results):
        parts.append(
            f"【网络搜索结果 {i + 1}】\n"
            f"标题: {r['title']}\n"
            f"来源: {r['source']}\n"
            f"摘要: {r['snippet']}\n"
            f"链接: {r['url']}"
        )

    return "\n\n".join(parts)
