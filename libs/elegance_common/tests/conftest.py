import pytest

from elegance_common.testing import require_postgres, temporary_database


@pytest.fixture(scope="session")
def pg_url():
    require_postgres()
    with temporary_database("elegance_common") as url:
        yield url
