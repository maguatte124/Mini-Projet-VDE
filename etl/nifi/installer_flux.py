"""Importe les trois flux dans NiFi, règle leurs paramètres et les démarre.

    python etl/nifi/installer_flux.py               (lit le fichier .env du projet)
    python etl/nifi/installer_flux.py --sans-demarrer

Aucune bibliothèque à installer : Python 3.9 ou plus suffit.
"""
import argparse
import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent.parent
CONTEXTE = "projet-seismes"


class Nifi:
    def __init__(self, url: str, utilisateur: str, mot_de_passe: str):
        self.url = url.rstrip("/") + "/nifi-api"
        # Certificat auto-signé du NiFi local : à ne jamais faire sur un vrai serveur.
        contexte = ssl._create_unverified_context()
        self.client = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=contexte))
        self.jeton = None
        corps = urllib.parse.urlencode({"username": utilisateur, "password": mot_de_passe}).encode()
        self.jeton = self.appel("POST", "/access/token", corps, "application/x-www-form-urlencoded")

    def appel(self, methode, chemin, corps=None, type_corps="application/json"):
        if corps is not None and not isinstance(corps, bytes):
            corps = json.dumps(corps).encode()
        requete = urllib.request.Request(self.url + chemin, data=corps, method=methode)
        requete.add_header("Content-Type", type_corps)
        if self.jeton:
            requete.add_header("Authorization", f"Bearer {self.jeton}")
        try:
            with self.client.open(requete, timeout=60) as reponse:
                texte = reponse.read().decode()
        except urllib.error.HTTPError as e:
            raise SystemExit(f"{methode} {chemin} -> {e.code} : {e.read().decode()}") from e
        except OSError as e:
            raise SystemExit(f"NiFi ne répond pas sur {self.url} ({e}). "
                             "Au démarrage, il lui faut une à deux minutes.") from e
        return json.loads(texte) if texte.startswith(("{", "[")) else texte

    def importer(self, fichier: Path, x: int, y: int) -> str:
        limite = uuid.uuid4().hex
        champs = {"groupName": json.loads(fichier.read_text(encoding="utf-8"))["flowContents"]["name"],
                  "positionX": x, "positionY": y, "clientId": str(uuid.uuid4())}
        corps = "".join(
            f'--{limite}\r\nContent-Disposition: form-data; name="{nom}"\r\n'
            f"Content-Type: text/plain; charset=UTF-8\r\n\r\n{valeur}\r\n"
            for nom, valeur in champs.items()).encode()
        corps += (f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="flux.json"\r\n'
                  "Content-Type: application/json\r\n\r\n").encode()
        corps += fichier.read_bytes() + f"\r\n--{limite}--\r\n".encode()
        return self.appel("POST", "/process-groups/root/process-groups/upload", corps,
                          f"multipart/form-data; boundary={limite}")["id"]

    def regler_parametres(self, valeurs: dict, sensibles: set):
        contextes = self.appel("GET", "/flow/parameter-contexts")["parameterContexts"]
        ident = next(c["id"] for c in contextes if c["component"]["name"] == CONTEXTE)
        contexte = self.appel("GET", f"/parameter-contexts/{ident}")
        demande = self.appel("POST", f"/parameter-contexts/{ident}/update-requests", {
            "revision": contexte["revision"], "id": ident,
            "component": {"id": ident, "name": CONTEXTE, "parameters": [
                {"parameter": {"name": n, "value": v, "sensitive": n in sensibles}}
                for n, v in valeurs.items()]}})["request"]
        chemin = f"/parameter-contexts/{ident}/update-requests/{demande['requestId']}"
        while not demande["complete"]:
            time.sleep(0.5)
            demande = self.appel("GET", chemin)["request"]
        self.appel("DELETE", chemin)
        if demande.get("failureReason"):
            raise SystemExit(f"Paramètres refusés : {demande['failureReason']}")

    def demarrer(self, groupe: str):
        self.appel("PUT", f"/flow/process-groups/{groupe}/controller-services",
                   {"id": groupe, "state": "ENABLED"})
        for _ in range(60):
            services = self.appel("GET", f"/flow/process-groups/{groupe}/controller-services"
                                         "?includeAncestorGroups=false")["controllerServices"]
            if all(s["component"]["state"] == "ENABLED" for s in services):
                break
            time.sleep(1)
        else:
            raise SystemExit("Un service NiFi ne s'active pas : ouvrez l'interface pour voir son erreur.")
        self.appel("PUT", f"/flow/process-groups/{groupe}", {"id": groupe, "state": "RUNNING"})
        time.sleep(1)
        etat = self.appel("GET", f"/process-groups/{groupe}")
        if etat["invalidCount"] or etat["stoppedCount"]:
            raise SystemExit(f"{etat['component']['name']} : un processeur n'a pas démarré. "
                             "Ouvrez l'interface, il porte un triangle jaune.")


def lire_env(chemin: Path) -> dict:
    if not chemin.exists():
        raise SystemExit(f"{chemin} est introuvable : copiez modele-env.txt sous le nom .env.")
    lignes = (l.strip() for l in chemin.read_text(encoding="utf-8").splitlines())
    return dict(l.split("=", 1) for l in lignes if l and not l.startswith("#"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--url", default="https://localhost:8443")
    ap.add_argument("--sans-demarrer", action="store_true")
    args = ap.parse_args()

    env = lire_env(RACINE / ".env")
    nifi = Nifi(args.url, env["NIFI_UTILISATEUR"], env["NIFI_MOT_DE_PASSE"])

    fichiers = sorted((ICI / "flux").glob("*.json"))
    noms = {json.loads(f.read_text(encoding="utf-8"))["flowContents"]["name"] for f in fichiers}
    presents = nifi.appel("GET", "/flow/process-groups/root")["processGroupFlow"]["flow"]["processGroups"]
    deja = noms & {g["component"]["name"] for g in presents}
    if deja:
        raise SystemExit(f"Déjà installé dans NiFi : {', '.join(sorted(deja))}. "
                         "Supprimez ces groupes dans l'interface pour les réimporter.")

    groupes = [nifi.importer(f, i * 450, 0) for i, f in enumerate(fichiers)]
    nifi.regler_parametres(
        {"base_mot_de_passe": env["NIFI_DB_PASSWORD"], "api_cle": env["API_CLE"]},
        sensibles={"base_mot_de_passe", "api_cle"})
    print(f"{len(groupes)} flux importés.")
    if not args.sans_demarrer:
        for groupe in groupes:
            nifi.demarrer(groupe)
        print("Les flux tournent. Interface : " + args.url + "/nifi")
