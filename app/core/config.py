"""
Configuration settings for the workflow engine.
"""
from pydantic import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # API settings
    api_title: str = "Workflow Engine API"
    api_version: str = "1.0.0"
    api_description: str = "A minimal workflow/graph engine"
    
    # Execution settings
    max_loop_iterations: int = 1000
    execution_timeout: int = 300  # seconds
    
    # Storage settings
    storage_type: str = "memory"  # memory, file, database
    
    class Config:
        env_file = ".env"


settings = Settings()