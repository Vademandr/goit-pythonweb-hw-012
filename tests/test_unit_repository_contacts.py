"""Unit tests for src.repository.contacts."""

from datetime import date
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.repository import contacts as repo
from src.schemas.contacts import ContactCreate, ContactUpdate
from tests.conftest import make_contact


@pytest.mark.asyncio
async def test_get_contacts_no_filters(mock_db):
    contacts = [make_contact(id=1), make_contact(id=2)]
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = contacts
    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.get_contacts(mock_db, user_id=1)

    assert result == contacts


@pytest.mark.asyncio
async def test_get_contacts_with_filters(mock_db):
    contacts = [make_contact(first_name="Alice")]
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = contacts
    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.get_contacts(
        mock_db, user_id=1, first_name="Ali", last_name=None, email=None
    )

    assert result == contacts


@pytest.mark.asyncio
async def test_get_contact_found(mock_db):
    contact = make_contact()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = contact
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.get_contact(mock_db, contact_id=1, user_id=1)

    assert result is contact


@pytest.mark.asyncio
async def test_get_contact_not_found(mock_db):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.get_contact(mock_db, contact_id=999, user_id=1)

    assert result is None


@pytest.mark.asyncio
async def test_create_contact(mock_db):
    body = ContactCreate(
        first_name="Jane",
        last_name="Smith",
        email="jane@example.com",
        phone="+1234567890",
        birthday=date(1995, 3, 20),
        additional_data=None,
    )
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    contact = await repo.create_contact(mock_db, body, user_id=1)

    mock_db.add.assert_called_once()
    mock_db.commit.assert_awaited_once()
    assert contact.first_name == "Jane"
    assert contact.user_id == 1


@pytest.mark.asyncio
async def test_update_contact_success(mock_db):
    existing = make_contact()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = existing
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    body = ContactUpdate(
        first_name="Updated",
        last_name="Name",
        email="updated@example.com",
        phone="+9999999999",
        birthday=date(1990, 1, 1),
        additional_data="note",
    )

    result = await repo.update_contact(mock_db, contact_id=1, body=body, user_id=1)

    assert result is existing
    assert existing.first_name == "Updated"


@pytest.mark.asyncio
async def test_update_contact_not_found(mock_db):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    body = ContactUpdate(
        first_name="X",
        last_name="Y",
        email="xy@example.com",
        phone="+1111111111",
        birthday=date(2000, 1, 1),
    )

    result = await repo.update_contact(mock_db, contact_id=999, body=body, user_id=1)

    assert result is None


@pytest.mark.asyncio
async def test_remove_contact_success(mock_db):
    contact = make_contact()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = contact
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.delete = AsyncMock()
    mock_db.commit = AsyncMock()

    result = await repo.remove_contact(mock_db, contact_id=1, user_id=1)

    assert result is contact
    mock_db.delete.assert_awaited_once_with(contact)


@pytest.mark.asyncio
async def test_remove_contact_not_found(mock_db):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.remove_contact(mock_db, contact_id=999, user_id=1)

    assert result is None


@pytest.mark.asyncio
async def test_get_upcoming_birthdays(mock_db):
    contacts = [make_contact()]
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = contacts
    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await repo.get_upcoming_birthdays(mock_db, user_id=1)

    assert isinstance(result, list)
