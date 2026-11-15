from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # extra="ignore" : le .env contient aussi POSTGRES_*, lues par le service db, pas par l'API.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    # Pas de valeur par défaut : le backend refuse de démarrer si JWT_SECRET est absent.
    jwt_secret: str
    jwt_expire_minutes: int = 60
    # Base dédiée aux tests (jamais la base de développement) : optionnelle, lue par conftest.py.
    test_database_url: str | None = None
    sql_echo: bool = False


settings = Settings()
