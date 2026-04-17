from __future__ import annotations
import os
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseModel):
    anthropic_api_key: str = Field(default="")
    claude_model: str = Field(default="claude-sonnet-4-6")
    chroma_persist_dir: str = Field(default=".chroma_store")
    embedding_model: str = Field(default="all-MiniLM-L6-v2")
    max_code_files: int = Field(default=50)
    max_tokens_per_call: int = Field(default=4096)

    @classmethod
    def load(cls) -> "Settings":
        return cls(
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
            claude_model=os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6"),
            chroma_persist_dir=os.getenv("CHROMA_PERSIST_DIR", ".chroma_store"),
        )
