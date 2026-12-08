from sqlalchemy import CheckConstraint, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.identity.config import DISPLAY_NAME_MAX_LENGTH
from app.infrastructure.database.base import Base


class User(Base):
    __tablename__ = "user"
    __table_args__ = (
        UniqueConstraint("issuer", "subject", name="uq_user_identity"),
        CheckConstraint(
            "length(display_name) >= 1", name="ck_user_display_name_nonempty"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    display_name: Mapped[str] = mapped_column(
        String(DISPLAY_NAME_MAX_LENGTH), nullable=False
    )
    email: Mapped[str] = mapped_column(Text, nullable=False)
    issuer: Mapped[str] = mapped_column(Text, nullable=False)
    subject: Mapped[str] = mapped_column(Text, nullable=False)
