from pydantic_settings import BaseSettings
from pydantic import Field


class DB_Config(BaseSettings):
    model_config = {"env_file": ".env", "extra": "ignore"}

    DB_DATABASE: str = Field(default="ragdb")
    DB_USER: str = Field(default="raguser")
    DB_PASSWORD: str = Field(default="ragpassword")
    DB_HOST: str = Field(default="localhost")
    DB_PORT: int = Field(default=5432)


class App_Config(BaseSettings):
    model_config = {"env_file": ".env", "extra": "ignore"}

    APP_HOST: str = Field(default="0.0.0.0")
    APP_PORT: int = Field(default=8000)
    LOG_LEVEL: str = Field(default="INFO")


class Pipeline_Config(BaseSettings):
    model_config = {"env_file": ".env", "extra": "ignore"}

    CHUNK_SIZE: int = Field(default=512)
    CHUNK_OVERLAP: int = Field(default=50)
    EMBEDDING_MODEL: str = Field(default="all-MiniLM-L6-v2")
    EMBEDDING_DIMENSION: int = Field(default=384)


class Data_Config(BaseSettings):
    model_config = {"env_file": ".env", "extra": "ignore"}

    DATA_INPUT_DIR: str = Field(default="/app/data/input")
    DATA_OUTPUT_DIR: str = Field(default="/app/data/output")


db_config = DB_Config()
app_config = App_Config()
pipeline_config = Pipeline_Config()
data_config = Data_Config()
