from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Groq Configuration
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # Embedding Model
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_cache_enabled: bool = True
    embedding_cache_size: int = 10000

    # Database
    database_url: str = "sqlite:///./debugger.db"

    # Paths
    clone_dir: str = "./cloned_repos"
    docs_dir: str = "./uploaded_docs"
    faiss_index_dir: str = "./faiss_index"

    # Processing
    max_file_size_mb: int = 50
    batch_size: int = 32
    top_k_retrieval: int = 10
    similarity_threshold: float = 0.7

    # Parser Configuration
    use_universal_parser: bool = True
    max_workers: int = 8
    skip_large_files: bool = True

    # LLM
    temperature: float = 0.2
    max_tokens: int = 4000

    # Jira / Atlassian configuration
    atlassian_api_token: Optional[str] = None
    atlassian_base_url: Optional[str] = None
    atlassian_email: Optional[str] = None
    project_key: Optional[str] = None

    # Webhook Configuration
    webhook_base_url: Optional[str] = "http://localhost:8002"
    github_webhook_secret: Optional[str] = None
    github_token: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
