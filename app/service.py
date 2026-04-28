"""Identity reconciliation logic.

Rules enforced:
- Null-safe queries (only match non-null fields)
- SELECT FOR UPDATE for concurrency safety
- Oldest primary wins on merge (created_at, then id)
- Recursive re-linking of all transitive secondaries
- No duplicate secondary (exact email+phone check)
- Deduplicated response with primary values first
"""

from datetime import datetime, timezone

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Contact
from app.schemas import ContactPayload, IdentifyResponse

_now = lambda: datetime.now(timezone.utc)  # noqa: E731


async def identify(
    db: AsyncSession,
    email: str | None,
    phone_number: str | None,
) -> IdentifyResponse:
    """Reconcile a contact request and return consolidated info."""
    async with db.begin():
        # 1. Find matching contacts
        conditions = []
        if email:
            conditions.append(Contact.email == email)
        if phone_number:
            conditions.append(Contact.phone_number == phone_number)

        matched = list(
            (await db.execute(
                select(Contact)
                .where(or_(*conditions))
                .where(Contact.deleted_at.is_(None))
                .with_for_update()
            )).scalars().all()
        )

        # 2. No matches → new primary
        if not matched:
            contact = Contact(phone_number=phone_number, email=email)
            db.add(contact)
            await db.flush()
            return _response(contact, [])

        # 3. Resolve each match to its primary
        primary_ids = {
            c.linked_id if c.link_precedence == "secondary" else c.id
            for c in matched
        }
        primaries = {
            p.id: p
            for p in (await db.execute(
                select(Contact).where(Contact.id.in_(primary_ids)).with_for_update()
            )).scalars().all()
        }

        # 4. Merge if multiple primaries (oldest survives)
        if len(primaries) > 1:
            ordered = sorted(primaries.values(), key=lambda c: (c.created_at, c.id))
            primary = ordered[0]
            demoted_ids = [c.id for c in ordered[1:]]

            await db.execute(
                update(Contact)
                .where(Contact.linked_id.in_(demoted_ids))
                .values(linked_id=primary.id, updated_at=_now())
            )
            await db.execute(
                update(Contact)
                .where(Contact.id.in_(demoted_ids))
                .values(linked_id=primary.id, link_precedence="secondary", updated_at=_now())
            )
        else:
            primary = next(iter(primaries.values()))

        # 5. Fetch full group, maybe create secondary
        group = list(
            (await db.execute(
                select(Contact)
                .where(or_(Contact.id == primary.id, Contact.linked_id == primary.id))
                .where(Contact.deleted_at.is_(None))
                .with_for_update()
            )).scalars().all()
        )

        existing_emails = {c.email for c in group if c.email}
        existing_phones = {c.phone_number for c in group if c.phone_number}
        has_new = (email and email not in existing_emails) or \
                  (phone_number and phone_number not in existing_phones)

        if has_new:
            dupe = any(c.email == email and c.phone_number == phone_number for c in group)
            if not dupe:
                sec = Contact(
                    phone_number=phone_number,
                    email=email,
                    linked_id=primary.id,
                    link_precedence="secondary",
                )
                db.add(sec)
                await db.flush()
                group.append(sec)

        # 6. Build response
        secondaries = [c for c in group if c.id != primary.id]
        return _response(primary, secondaries)


def _response(primary: Contact, secondaries: list[Contact]) -> IdentifyResponse:
    """Build deduplicated, primary-first response."""
    secs = sorted(secondaries, key=lambda c: c.id)
    return IdentifyResponse(
        contact=ContactPayload(
            primaryContactId=primary.id,
            emails=list(dict.fromkeys(
                e for e in [primary.email] + [s.email for s in secs] if e
            )),
            phoneNumbers=list(dict.fromkeys(
                p for p in [primary.phone_number] + [s.phone_number for s in secs] if p
            )),
            secondaryContactIds=[s.id for s in secs],
        )
    )
