"""SQLAlchemy ORM model for the Contact table."""

from datetime import datetime, timezone

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Contact(Base):
    __tablename__ = "contact"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    phone_number: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text)
    linked_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("contact.id"))
    link_precedence: Mapped[str] = mapped_column(Text, nullable=False, default="primary")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint("link_precedence IN ('primary', 'secondary')", name="ck_link_precedence"),
        Index("ix_contact_email", "email", postgresql_where="email IS NOT NULL"),
        Index("ix_contact_phone", "phone_number", postgresql_where="phone_number IS NOT NULL"),
        Index("ix_contact_linked_id", "linked_id", postgresql_where="linked_id IS NOT NULL"),
    )

    def __repr__(self) -> str:
        return f"<Contact id={self.id} email={self.email} phone={self.phone_number} {self.link_precedence}>"
