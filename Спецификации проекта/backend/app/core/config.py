from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://warehouse_user:warehouse_secret@localhost:5432/warehouse"
    jwt_secret_key: str = "dev_super_secret_jwt_key_change_in_prod"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480


settings = Settings()


