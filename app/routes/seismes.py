import hmac

from flask import Blueprint, abort, current_app, jsonify, request

from ..extensions import db
from ..models import DonneeInvalide, Reception, Seisme

bp = Blueprint("seismes", __name__, url_prefix="/api")


@bp.post("/seismes")
def recevoir():
    """Reçoit un lot de séismes (liste JSON). Rejouer le même lot ne crée aucun doublon."""
    cle = request.headers.get("X-API-Key", "")
    if not hmac.compare_digest(cle.encode(), current_app.config["API_CLE"].encode()):
        abort(401, "clé d'API absente ou incorrecte")

    lot = request.get_json()
    if not isinstance(lot, list) or not lot:
        abort(400, "une liste JSON non vide est attendue")

    valides, erreurs = {}, []
    for position, donnees in enumerate(lot):
        try:
            seisme = Seisme.valider(donnees)
            valides[seisme["identifiant"]] = seisme
        except DonneeInvalide as e:
            erreurs.append({"position": position, "detail": str(e)})
    if erreurs:  # tout ou rien : NiFi met le lot refusé de côté
        return jsonify(erreur="lot refusé", erreurs=erreurs), 422

    existants = {
        s.identifiant: s
        for s in db.session.scalars(db.select(Seisme).where(Seisme.identifiant.in_(valides)))
    }
    reception = Reception(
        nb_recus=len(lot),
        nb_crees=len(valides) - len(existants),
        nb_mis_a_jour=len(existants),
    )
    db.session.add(reception)
    for identifiant, valeurs in valides.items():
        seisme = existants.get(identifiant)
        if seisme is None:
            db.session.add(Seisme(**valeurs, reception=reception))
        else:
            for champ, valeur in valeurs.items():
                setattr(seisme, champ, valeur)
            seisme.reception = reception
    db.session.commit()
    return jsonify(reception.to_dict()), 201


@bp.get("/seismes")
def lister():
    """Filtres : ?magnitude_min=4&categorie=fort&page=1&par_page=50"""
    requete = db.select(Seisme).order_by(Seisme.survenu_le.desc(), Seisme.identifiant)
    if "magnitude_min" in request.args:
        minimum = request.args.get("magnitude_min", type=float)
        if minimum is None:
            abort(400, "magnitude_min : nombre attendu")
        requete = requete.where(Seisme.magnitude >= minimum)
    if categorie := request.args.get("categorie"):
        requete = requete.where(Seisme.categorie == categorie)
    page = db.paginate(
        requete,
        page=request.args.get("page", 1, type=int),
        per_page=request.args.get("par_page", 50, type=int),
        max_per_page=200,
    )
    return jsonify(total=page.total, page=page.page, pages=page.pages,
                   seismes=[s.to_dict() for s in page])


@bp.get("/seismes/<identifiant>")
def detail(identifiant):
    return db.get_or_404(Seisme, identifiant, description="séisme inconnu").to_dict()


@bp.get("/statistiques")
def statistiques():
    lignes = db.session.execute(
        db.select(Seisme.categorie, db.func.count(), db.func.max(Seisme.magnitude))
        .group_by(Seisme.categorie)
        .order_by(db.func.max(Seisme.magnitude))
    )
    return jsonify([{"categorie": c, "nombre": n, "magnitude_max": m} for c, n, m in lignes])
