"""
Hybrid retriever: combines ChromaDB vector search with BM25 keyword search
using Reciprocal Rank Fusion (RRF).
"""
import logging

from src.vectordb.store import get_store

logger = logging.getLogger(__name__)


class HybridRetriever:
    """
    Retrieves documents using a blend of semantic (vector) and keyword (BM25) search.
    Results are merged via Reciprocal Rank Fusion.
    """

    def __init__(self, store=None):
        self.store = store or get_store()

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        alpha: float = 0.5,
        category_filter: str | None = None,
    ) -> list[dict]:
        """
        Retrieve relevant documents for a query.

        Args:
            query: Search query.
            top_k: Number of top results.
            alpha: Balance between vector (1.0) and BM25 (0.0).
            category_filter: Optional metadata filter for category.

        Returns:
            List of result dicts with id, text, metadata, score.
        """
        # Build metadata filter
        where = None
        if category_filter:
            where = {"category": category_filter}

        results = self.store.hybrid_search(
            query=query,
            top_k=top_k,
            alpha=alpha,
            where=where,
        )

        return results

    def retrieve_with_scores(
        self,
        query: str,
        top_k: int = 5,
        min_score: float = 0.0,
    ) -> list[dict]:
        """
        Retrieve and filter by minimum score threshold.

        Args:
            query: Search query.
            top_k: Number of results.
            min_score: Minimum RRF score to include.

        Returns:
            Filtered and sorted result list.
        """
        results = self.retrieve(query, top_k=top_k)
        return [r for r in results if r.get("score", 0) >= min_score]

    def get_context(
        self,
        query: str,
        top_k: int = 5,
        max_chars: int = 3000,
    ) -> str:
        """
        Get formatted context string for LLM prompt injection.

        Args:
            query: Search query.
            top_k: Number of results.
            max_chars: Max total characters for context.

        Returns:
            Formatted context string with source references.
        """
        results = self.retrieve(query, top_k=top_k)
        if not results:
            return ""

        context_parts = []
        total_chars = 0

        for i, r in enumerate(results):
            source = r.get("metadata", {}).get("source", "未知来源")
            category = r.get("metadata", {}).get("category", "")
            cat_str = f" [{category}]" if category else ""
            text = r.get("text", "")

            header = f"【参考资料 {i + 1}】来源: {source}{cat_str} (相关度: {r.get('score', 0):.2f})"
            chunk = f"{header}\n{text}"

            if total_chars + len(chunk) > max_chars:
                # Truncate last chunk to fit
                remaining = max_chars - total_chars
                if remaining > 200:
                    context_parts.append(f"{header}\n{text[:remaining]}...")
                break

            context_parts.append(chunk)
            total_chars += len(chunk)

        return "\n\n---\n\n".join(context_parts)


# Module-level singleton
_retriever: HybridRetriever | None = None


def get_retriever() -> HybridRetriever:
    """Get or create the HybridRetriever singleton."""
    global _retriever
    if _retriever is None:
        _retriever = HybridRetriever()
    return _retriever
