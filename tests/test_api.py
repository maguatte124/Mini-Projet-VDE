import pytest

from app import create_app

CLE = {"X-API-Key": "secret"}
SEISME = {"identifiant": "us1", "lieu": "Dakar", "magnitude": 4.5, "categorie": "léger",
          "profondeur_km": 10.0, "survenu_le": "2026-12-29T10:00:00+01:00"}


@pytest.fixture
def client(tmp_path):
    app = create_app({"SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path}/t.db", "API_CLE": "secret"})
    return app.test_client()


def test_cle_obligatoire(client):
    assert client.post("/api/seismes", json=[SEISME]).status_code == 401
    assert client.get("/api/seismes").json["total"] == 0


def test_creation_puis_mise_a_jour_sans_doublon(client):
    r = client.post("/api/seismes", json=[SEISME], headers=CLE)
    assert r.status_code == 201 and r.json["crees"] == 1
    r = client.post("/api/seismes", json=[{**SEISME, "magnitude": 4.7}], headers=CLE)
    assert (r.json["crees"], r.json["mis_a_jour"]) == (0, 1)
    assert client.get("/api/seismes").json["total"] == 1
    assert client.get("/api/seismes/us1").json["magnitude"] == 4.7


def test_date_convertie_en_utc(client):
    client.post("/api/seismes", json=[SEISME], headers=CLE)
    assert client.get("/api/seismes/us1").json["survenu_le"].startswith("2026-12-29T09:00:00")


@pytest.mark.parametrize("defaut", [
    {"identifiant": None}, {"magnitude": "4.5"}, {"magnitude": None}, {"categorie": "énorme"},
    {"survenu_le": "hier"}, {"survenu_le": "2026-12-29T10:00:00"}, {"profondeur_km": "x"},
])
def test_un_seul_seisme_invalide_refuse_tout_le_lot(client, defaut):
    r = client.post("/api/seismes", json=[SEISME, {**SEISME, "identifiant": "us2", **defaut}], headers=CLE)
    assert r.status_code == 422 and r.json["erreurs"][0]["position"] == 1
    assert client.get("/api/seismes").json["total"] == 0


@pytest.mark.parametrize("corps", [[], {}, SEISME])
def test_corps_qui_n_est_pas_une_liste(client, corps):
    assert client.post("/api/seismes", json=corps, headers=CLE).status_code == 400


def test_filtres_et_statistiques(client):
    fort = {**SEISME, "identifiant": "us2", "magnitude": 6.2, "categorie": "fort"}
    client.post("/api/seismes", json=[SEISME, fort], headers=CLE)
    assert [s["identifiant"] for s in client.get("/api/seismes?magnitude_min=5").json["seismes"]] == ["us2"]
    assert client.get("/api/seismes?categorie=léger").json["total"] == 1
    assert client.get("/api/seismes?magnitude_min=abc").status_code == 400
    assert {s["categorie"]: s["nombre"] for s in client.get("/api/statistiques").json} == {"léger": 1, "fort": 1}


def test_seisme_inconnu(client):
    assert client.get("/api/seismes/xxx").status_code == 404
