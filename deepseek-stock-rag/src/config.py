"""
Centralized configuration loader for DeepSeek Stock RAG System.
Loads settings from .env file and provides typed access.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")


class Config:
    """Typed configuration container with validation."""

    # ==========================================
    # DeepSeek API
    # ==========================================
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
    DEEPSEEK_CHAT_MODEL: str = os.getenv("DEEPSEEK_CHAT_MODEL", "deepseek-chat")
    DEEPSEEK_EMBEDDING_MODEL: str = os.getenv("DEEPSEEK_EMBEDDING_MODEL", "text-embedding-3-small")

    # ==========================================
    # Embedding
    # ==========================================
    EMBEDDING_MODE: str = os.getenv("EMBEDDING_MODE", "local")  # "local" or "deepseek"
    LOCAL_EMBEDDING_MODEL: str = os.getenv("LOCAL_EMBEDDING_MODEL", "BAAI/bge-m3")

    # ==========================================
    # ChromaDB
    # ==========================================
    CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", str(PROJECT_ROOT / "vectordb"))
    CHROMA_COLLECTION_NAME: str = os.getenv("CHROMA_COLLECTION_NAME", "stock_knowledge")

    # ==========================================
    # Text Splitting
    # ==========================================
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "512"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "50"))

    # ==========================================
    # Retrieval
    # ==========================================
    TOP_K: int = int(os.getenv("TOP_K", "5"))
    SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.3"))

    # ==========================================
    # Data
    # ==========================================
    DATA_DIR: str = os.getenv("DATA_DIR", str(PROJECT_ROOT / "data"))
    RAW_DATA_DIR: str = str(Path(DATA_DIR) / "raw")
    PROCESSED_DATA_DIR: str = str(Path(DATA_DIR) / "processed")
    UPLOADS_DIR: str = str(Path(DATA_DIR) / "uploads")

    @classmethod
    def validate(cls) -> list[str]:
        """Validate required configuration. Returns list of missing/warning items."""
        issues = []
        if not cls.DEEPSEEK_API_KEY or cls.DEEPSEEK_API_KEY.startswith("sk-your-"):
            issues.append("⚠️  DEEPSEEK_API_KEY 未设置或仍为示例值")
        if cls.EMBEDDING_MODE not in ("local", "deepseek"):
            issues.append("⚠️  EMBEDDING_MODE 必须为 'local' 或 'deepseek'")
        return issues

    @classmethod
    def ensure_dirs(cls):
        """Create required directories if they don't exist."""
        for d in [cls.DATA_DIR, cls.RAW_DATA_DIR, cls.PROCESSED_DATA_DIR,
                   cls.UPLOADS_DIR, cls.CHROMA_PERSIST_DIR]:
            Path(d).mkdir(parents=True, exist_ok=True)

    @classmethod
    def summary(cls) -> str:
        """Return a readable configuration summary."""
        return f"""
        🔧 系统配置:
        - LLM 模型: {cls.DEEPSEEK_CHAT_MODEL}
        - API 地址: {cls.DEEPSEEK_BASE_URL}
        - 嵌入模式: {cls.EMBEDDING_MODE}
        - 向量库: ChromaDB @ {cls.CHROMA_PERSIST_DIR}
        - 分块大小: {cls.CHUNK_SIZE} (重叠: {cls.CHUNK_OVERLAP})
        - 检索数量: {cls.TOP_K}
        - 数据目录: {cls.DATA_DIR}
        """


# Singleton instance
config = Config()
