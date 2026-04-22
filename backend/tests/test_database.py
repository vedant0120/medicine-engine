from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy.orm import DeclarativeBase

from app.models.database import Base


def test_base_is_declarative():
    assert issubclass(Base, DeclarativeBase)


@pytest.mark.anyio
async def test_get_db_yields_session():
    mock_session = AsyncMock()
    with patch("app.dependencies.async_session_factory") as mock_factory:
        mock_factory.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_factory.return_value.__aexit__ = AsyncMock(return_value=False)
        from app.dependencies import get_db

        gen = get_db()
        session = await gen.__anext__()
        assert session is mock_session
