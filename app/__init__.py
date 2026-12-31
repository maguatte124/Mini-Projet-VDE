import os

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from .extensions import db
from .routes.seismes import bp as seismes_bp


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.json.ensure_ascii = False
    if config is None:
        config = {
            "SQLALCHEMY_DATABASE_URI": os.environ["DATABASE_URL"],
            "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
            "API_CLE": os.environ["API_CLE"],
        }
    app.config.from_mapping(config)

    db.init_app(app)
    app.register_blueprint(seismes_bp)

    @app.get("/sante")
    def sante():
        db.session.execute(db.select(1))
        return {"statut": "ok"}

    @app.errorhandler(HTTPException)
    def erreur_http(e):
        return jsonify(erreur=e.name, detail=e.description), e.code

    with app.app_context():
        db.create_all()
        db.engine.dispose()  # aucune connexion partagée entre les workers
    return app
