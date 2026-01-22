"""
Application configuration settings
"""
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "数字孪生仿真平台"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/db/simulation.db"
    
    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    UPLOAD_DIR: Path = DATA_DIR / "uploads"
    IMAGE_SOURCE_DIR: Path = DATA_DIR / "image_sources"
    SCENARIO_DIR: Path = DATA_DIR / "scenarios"
    RESULT_DIR: Path = DATA_DIR / "results"
    WORKSPACE_DIR: Path = DATA_DIR / "workspaces"
    PACKAGE_DIR: Path = DATA_DIR / "packages"
    COMPONENT_CONFIG_DIR: Path = BASE_DIR / "config" / "components"
    SIMULATION_CORE_TEMPLATE_DIR: Path = BASE_DIR / "packages" / "simulation-core"
    
    # Simulation
    DEFAULT_SIMULATION_DURATION: int = 86400  # 24 hours in seconds
    DEFAULT_STEP_SIZE: int = 1  # 1 second
    RESULT_SAVE_INTERVAL: int = 3600  # Save results every hour
    
    # Upload limits
    MAX_UPLOAD_SIZE: int = 50 * 1024 * 1024  # 50MB
    ALLOWED_IMAGE_TYPES: list = ["image/jpeg", "image/png", "image/gif"]
    ALLOWED_EXCEL_TYPES: list = [
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-excel",
        "text/csv"
    ]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

# Ensure directories exist
for dir_path in [
    settings.DATA_DIR,
    settings.UPLOAD_DIR,
    settings.IMAGE_SOURCE_DIR,
    settings.SCENARIO_DIR,
    settings.RESULT_DIR,
    settings.WORKSPACE_DIR,
    settings.PACKAGE_DIR,
    settings.DATA_DIR / "db"
]:
    dir_path.mkdir(parents=True, exist_ok=True)
