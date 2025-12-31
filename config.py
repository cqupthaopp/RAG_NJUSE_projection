"""
Configuration for NJU SE Process Agent
"""
import os
from typing import Dict, Any
from pydantic import BaseSettings


class Settings(BaseSettings):
    # API Keys
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    cohere_api_key: str = ""

    # Huawei Cloud
    huawei_access_key: str = ""
    huawei_secret_key: str = ""
    huawei_region: str = "cn-north-4"

    # Alibaba Cloud
    alibaba_access_key_id: str = ""
    alibaba_access_key_secret: str = ""
    alibaba_region: str = "cn-hangzhou"

    # Vector Databases
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    qdrant_url: str = "http://localhost:6333"

    # Redis for memory
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""

    # Application settings
    app_env: str = "development"
    log_level: str = "INFO"
    debug: bool = True

    # RAG Configuration
    embedding_model: str = "text-embedding-3-large"
    vector_db: str = "milvus"  # milvus, qdrant, chroma, faiss
    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k: int = 10

    # SE Process Knowledge Base
    se_kb_path: str = "./data/se_knowledge"
    se_documents: Dict[str, str] = {
        "requirements": "./data/se_docs/requirements_engineering.pdf",
        "design": "./data/se_docs/software_design.pdf",
        "testing": "./data/se_docs/software_testing.pdf",
        "maintenance": "./data/se_docs/software_maintenance.pdf",
        "agile": "./data/se_docs/agile_methodology.pdf",
        "uml": "./data/se_docs/uml_diagrams.pdf"
    }

    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()

# RAG Configuration Details
RAG_CONFIG = {
    "indexing": {
        "mode": "hybrid",  # dense, sparse, hybrid
        "dense_model": "text-embedding-3-large",
        "sparse_model": "bm25",
        "chunk_strategy": "recursive_text_splitter",
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap
    },
    "retrieval": {
        "top_k": settings.top_k,
        "reranking": True,
        "rerank_model": "cohere",
        "filtering": {
            "score_threshold": 0.7,
            "diversity_filter": True,
            "temporal_filter": False
        }
    },
    "memory": {
        "type": "redis",  # redis, chroma, memory
        "ttl_days": 30,
        "max_conversations": 1000
    },
    "tools": {
        "enabled": ["web_search", "code_analysis", "document_reader", "calculator"],
        "mcp_servers": ["github", "filesystem", "database"]
    }
}
