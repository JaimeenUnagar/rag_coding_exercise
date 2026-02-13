from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # API Keys
    openai_api_key: str
    anthropic_api_key: str
    cohere_api_key: str

    # Database
    database_url: str
    supabase_url: str
    supabase_service_role_key: str

    # AWS
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_region: str = "us-east-1"
    s3_bucket_name: str

    # App
    environment: str = "development"
    log_level: str = "INFO"
    admin_key: str

    # Retrieval constants — fixed, not overridable via env
    chunk_size_tokens: int = Field(default=512, frozen=True)
    chunk_overlap_tokens: int = Field(default=50, frozen=True)
    dense_top_k: int = Field(default=15, frozen=True)
    sparse_top_k: int = Field(default=15, frozen=True)
    rrf_k: int = Field(default=60, frozen=True)
    rerank_top_n: int = Field(default=5, frozen=True)
    retrieval_gate_threshold: float = Field(default=0.02, frozen=True)
    max_query_length: int = Field(default=500, frozen=True)
    max_llm_tokens: int = Field(default=1024, frozen=True)

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
