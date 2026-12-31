import math
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db
from .reception import Reception

CATEGORIES = ("micro", "mineur", "léger", "modéré", "fort", "majeur")


class DonneeInvalide(ValueError):
    pass


def _nombre(donnees: dict, champ: str, obligatoire: bool) -> float | None:
    valeur = donnees.get(champ)
    if valeur is None and not obligatoire:
        return None
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)) or not math.isfinite(valeur):
        raise DonneeInvalide(f"{champ} : nombre attendu")
    return float(valeur)


class Seisme(db.Model):
    """Les quelques colonnes de raw.seismes.evenement que le flux 2 envoie."""

    __tablename__ = "seisme"

    identifiant: Mapped[str] = mapped_column(String(64), primary_key=True)
    lieu: Mapped[str | None]
    magnitude: Mapped[float] = mapped_column(index=True)
    categorie: Mapped[str] = mapped_column(String(10), index=True)
    profondeur_km: Mapped[float | None]
    survenu_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    reception_id: Mapped[int] = mapped_column(ForeignKey("reception.id"))

    reception: Mapped[Reception] = relationship(back_populates="seismes")

    @staticmethod
    def valider(donnees) -> dict:
        """Contrôle un objet JSON reçu et renvoie les valeurs prêtes pour le modèle."""
        if not isinstance(donnees, dict):
            raise DonneeInvalide("objet JSON attendu")
        identifiant = donnees.get("identifiant")
        if not isinstance(identifiant, str) or not 0 < len(identifiant) <= 64:
            raise DonneeInvalide("identifiant : texte de 1 à 64 caractères attendu")
        lieu = donnees.get("lieu")
        if lieu is not None and not isinstance(lieu, str):
            raise DonneeInvalide("lieu : texte attendu")
        if donnees.get("categorie") not in CATEGORIES:
            raise DonneeInvalide(f"categorie : une valeur parmi {', '.join(CATEGORIES)}")
        try:
            survenu_le = datetime.fromisoformat(donnees.get("survenu_le"))
        except (TypeError, ValueError):
            raise DonneeInvalide("survenu_le : date ISO 8601 attendue") from None
        if survenu_le.tzinfo is None:
            raise DonneeInvalide("survenu_le : fuseau horaire manquant")
        return {
            "identifiant": identifiant,
            "lieu": lieu,
            "magnitude": _nombre(donnees, "magnitude", obligatoire=True),
            "categorie": donnees["categorie"],
            "profondeur_km": _nombre(donnees, "profondeur_km", obligatoire=False),
            "survenu_le": survenu_le.astimezone(timezone.utc),
        }

    def to_dict(self) -> dict:
        return {
            "identifiant": self.identifiant,
            "lieu": self.lieu,
            "magnitude": self.magnitude,
            "categorie": self.categorie,
            "profondeur_km": self.profondeur_km,
            "survenu_le": self.survenu_le.isoformat(),
        }
