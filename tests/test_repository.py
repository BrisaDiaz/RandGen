"""Unit tests for the Redis sample repository."""

from unittest.mock import Mock

from app.repositories.generated_samples import RedisGeneratedSampleRepository


def test_repository_stores_json_with_expiration_and_reads_it_back() -> None:
    client = Mock()
    client.get.return_value = "[1, 2.5]"
    repository = RedisGeneratedSampleRepository(client)

    repository.save("request-id", [1, 2.5], expiration_seconds=60)

    client.set.assert_called_once_with("numbers:request-id", "[1, 2.5]", ex=60)
    assert repository.get("request-id") == [1, 2.5]


def test_repository_returns_none_for_expired_sample() -> None:
    client = Mock()
    client.get.return_value = None

    assert RedisGeneratedSampleRepository(client).get("missing") is None


def test_repository_checks_redis_health() -> None:
    client = Mock()
    client.ping.return_value = True

    assert RedisGeneratedSampleRepository(client).ping()
