from datetime import date, timedelta

from sqlalchemy import and_, extract, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import Contact
from src.schemas.contacts import ContactCreate, ContactUpdate


async def get_contacts(
    db: AsyncSession,
    user_id: int,
    skip: int = 0,
    limit: int = 100,
    first_name: str | None = None,
    last_name: str | None = None,
    email: str | None = None,
) -> list[Contact]:
    """Return a filtered, paginated list of contacts owned by *user_id*.

    Optional filters *first_name*, *last_name*, *email* perform case-insensitive
    partial matching.
    """
    stmt = select(Contact).where(Contact.user_id == user_id)
    if first_name:
        stmt = stmt.where(Contact.first_name.ilike(f"%{first_name}%"))
    if last_name:
        stmt = stmt.where(Contact.last_name.ilike(f"%{last_name}%"))
    if email:
        stmt = stmt.where(Contact.email.ilike(f"%{email}%"))
    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_contact(db: AsyncSession, contact_id: int, user_id: int) -> Contact | None:
    """Fetch a single contact by *contact_id* that belongs to *user_id*.

    Returns ``None`` if not found or the contact belongs to another user.
    """
    result = await db.execute(
        select(Contact).where(Contact.id == contact_id, Contact.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def create_contact(db: AsyncSession, body: ContactCreate, user_id: int) -> Contact:
    """Persist a new contact from *body* linked to *user_id* and return it."""
    contact = Contact(**body.model_dump(), user_id=user_id)
    db.add(contact)
    await db.commit()
    await db.refresh(contact)
    return contact


async def update_contact(
    db: AsyncSession, contact_id: int, body: ContactUpdate, user_id: int
) -> Contact | None:
    """Replace all fields of contact *contact_id* with values from *body*.

    Returns the updated :class:`Contact` or ``None`` if the contact was not found.
    """
    contact = await get_contact(db, contact_id, user_id)
    if contact is None:
        return None
    for field, value in body.model_dump().items():
        setattr(contact, field, value)
    await db.commit()
    await db.refresh(contact)
    return contact


async def remove_contact(db: AsyncSession, contact_id: int, user_id: int) -> Contact | None:
    """Delete contact *contact_id* owned by *user_id*.

    Returns the deleted :class:`Contact` or ``None`` if not found.
    """
    contact = await get_contact(db, contact_id, user_id)
    if contact is None:
        return None
    await db.delete(contact)
    await db.commit()
    return contact


async def get_upcoming_birthdays(db: AsyncSession, user_id: int) -> list[Contact]:
    """Return contacts of *user_id* whose birthday falls within the next 7 days."""
    today = date.today()
    upcoming = [(today + timedelta(days=i)) for i in range(7)]
    conditions = [
        and_(
            extract("month", Contact.birthday) == d.month,
            extract("day", Contact.birthday) == d.day,
        )
        for d in upcoming
    ]
    stmt = select(Contact).where(Contact.user_id == user_id, or_(*conditions))
    result = await db.execute(stmt)
    return list(result.scalars().all())
