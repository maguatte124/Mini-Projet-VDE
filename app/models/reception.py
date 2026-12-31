from datetime import datetime, timezone

from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db


class Reception(db.Model):
    """Un lot envoyé par NiFi. Une réception contient plusieurs séismes."""

    __tablename__ = "reception"

    id: Mapped[int] = mapped_column(primary_key=True)
    recue_le: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    nb_recus: Mapped[int]
    nb_crees: Mapped[int] = mapped_column(default=0)
    nb_mis_a_jour: Mapped[int] = mapped_column(default=0)

    seismes: Mapped[list["Seisme"]] = relationship(back_populates="reception")

    def to_dict(self) -> dict:
        return {
            "reception_id": self.id,
            "recus": self.nb_recus,
            "crees": self.nb_crees,
            "mis_a_jour": self.nb_mis_a_jour,
        }
