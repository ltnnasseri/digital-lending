"""
Unit tests for app.core.config.Settings.
"""
import pytest

from app.core.config import Settings


@pytest.mark.unit
class TestSettings:
    def test_default_app_env_is_development(self):
        s = Settings()
        assert s.APP_ENV == "development"

    def test_is_production_false_by_default(self):
        s = Settings()
        assert s.is_production is False

    def test_is_production_true_when_set(self):
        s = Settings(APP_ENV="production")
        assert s.is_production is True

    def test_is_testing_true_when_set(self):
        s = Settings(APP_ENV="testing")
        assert s.is_testing is True

    def test_cors_origins_parsed_from_json_string(self):
        s = Settings(CORS_ORIGINS='["http://example.com","http://api.example.com"]')
        assert "http://example.com" in s.CORS_ORIGINS
        assert len(s.CORS_ORIGINS) == 2

    def test_cors_origins_accepts_list(self):
        s = Settings(CORS_ORIGINS=["http://localhost:5173"])
        assert s.CORS_ORIGINS == ["http://localhost:5173"]

    def test_algorithm_defaults_to_hs256(self):
        s = Settings()
        assert s.ALGORITHM == "HS256"

    def test_access_token_expire_defaults(self):
        s = Settings()
        assert s.ACCESS_TOKEN_EXPIRE_MINUTES == 60

    def test_db_pool_size_defaults(self):
        s = Settings()
        assert s.DB_POOL_SIZE == 10
