"""Les adresses du site.

    TENNETVIZ_DEMO=1 uvicorn web.serveur.app:app --port 8700     # base fictive
    uvicorn web.serveur.app:app --port 8700                      # la vraie, en lecture

Un seul processus : la memoire des requetes et le compte des essais de
connexion y vivent. La mise en service est decrite dans `web/MISE_EN_SERVICE.md`.
"""

from __future__ import annotations

import datetime as dt
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from web.serveur import acces

# AVANT les donnees : sans base, on s'arrete ici, avec une phrase claire.
acces.verifier_le_mode()

from demo import active as demo_active  # noqa: E402
from web.serveur import donnees  # noqa: E402

logger = logging.getLogger(__name__)
# Une ligne par requete SQL, chaque minute : rien a en faire dans un journal.
logging.getLogger("db_utils").setLevel(logging.WARNING)
CLIENT = Path(__file__).resolve().parent.parent / "client" / "dist"

app = FastAPI(title="TeNNet", docs_url=None, redoc_url=None, openapi_url=None)
# Une saison de paris pese 200 Ko : quatre fois moins, compressee.
app.add_middleware(GZipMiddleware, minimum_size=2000)


@app.middleware("http")
async def proteger(request: Request, suite):
    reponse = await suite(request)
    reponse.headers["X-Content-Type-Options"] = "nosniff"
    reponse.headers["X-Frame-Options"] = "DENY"
    reponse.headers["Referrer-Policy"] = "same-origin"
    # Le site ne charge rien d'ailleurs, et rien d'ailleurs ne s'y execute.
    reponse.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
    # Un site prive a une adresse publique : aucun moteur n'a a le montrer.
    reponse.headers["X-Robots-Tag"] = "noindex, nofollow"
    chemin = request.url.path
    if chemin.startswith("/api/"):
        # Des montants : rien ne doit rester dans un cache partage.
        reponse.headers["Cache-Control"] = "no-store"
    elif chemin.startswith("/assets/") and reponse.status_code == 200:
        # Leur nom change avec leur contenu : on les garde pour de bon.
        reponse.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif chemin.startswith("/polices/"):
        reponse.headers["Cache-Control"] = "public, max-age=604800"
    else:
        # La page, elle, se redemande : gardee, elle appellerait apres une mise
        # a jour des fichiers qui n'existent plus, et resterait blanche.
        reponse.headers["Cache-Control"] = "no-cache"
    return reponse


class Connexion(BaseModel):
    identifiant: str = Field(max_length=64)
    passe: str = Field(max_length=256)


def session(request: Request) -> dict:
    s = lire("session", acces.lire, request.cookies.get(acces.COOKIE))
    if s is None:
        raise HTTPException(401, "Connecte-toi pour voir cette page.")
    return s


@app.get("/api/session")
def qui(request: Request) -> dict:
    s = lire("session", acces.lire, request.cookies.get(acces.COOKIE))
    return {"connecte": s is not None, "nom": s["nom"] if s else None, "demo": demo_active()}


@app.post("/api/connexion")
def connexion(corps: Connexion, request: Request, reponse: Response) -> dict:
    try:
        jeton, nom = lire("connexion", acces.entrer, corps.identifiant, corps.passe,
                          request.client.host if request.client else "?")
    except acces.Refus as refus:
        raise HTTPException(401, str(refus)) from None
    reponse.set_cookie(acces.COOKIE, jeton, max_age=acces.DUREE_S, httponly=True, samesite="strict",
                       secure=request.url.scheme == "https", path=acces.CHEMIN)
    return {"connecte": True, "nom": nom, "demo": demo_active()}


@app.post("/api/deconnexion")
def deconnexion(reponse: Response) -> dict:
    reponse.delete_cookie(acces.COOKIE, path=acces.CHEMIN)
    return {"connecte": False}


def lire(quoi: str, f, *args):
    try:
        return f(*args)
    except acces.Refus:
        raise
    except Exception:
        # « Aucun pari » et « base injoignable » ne doivent pas se ressembler.
        logger.exception("%s illisible", quoi)
        raise HTTPException(503, "Base de données injoignable. Réessaie dans un instant.") from None


@app.get("/api/suivi")
def suivi(s: dict = Depends(session)) -> dict:
    return lire("suivi", donnees.suivi, s["compte"])


@app.get("/api/paris")
def paris(saison: str | None = Query(None, max_length=10), s: dict = Depends(session)) -> dict:
    return lire("paris", donnees.paris, s["compte"], saison)


@app.get("/api/fiche")
def fiche(id: str = Query(max_length=64), tennet: str = Query("", max_length=32),
          circuit: str = Query("", max_length=16), s: dict = Depends(session)) -> dict:
    return lire("fiche", donnees.fiche, id, tennet, circuit)


@app.get("/api/direct")
def direct(s: dict = Depends(session)) -> dict:
    return lire("direct", donnees.direct, s["compte"])


@app.get("/api/direct/match")
def direct_match(ids: str = Query(max_length=400), s: dict = Depends(session)) -> dict:
    m = lire("match en direct", donnees.direct_match, s["compte"], ids)
    if m is None:
        raise HTTPException(404, "Ce match n'est plus publié.")
    return m


@app.get("/api/sante")
def sante(s: dict = Depends(session)) -> dict:
    return lire("sante", donnees.sante, s["compte"])


@app.get("/api/couverture")
def couverture(debut: dt.date, s: dict = Depends(session)) -> dict:
    return lire("couverture", donnees.couverture, debut)


@app.get("/api/cotes")
def cotes(s: dict = Depends(session)) -> dict:
    return lire("cotes", donnees.cotes)


@app.get("/api/collecte")
def collecte(s: dict = Depends(session)) -> dict:
    return lire("collecte", donnees.collecte)


@app.get("/api/collecte/match")
def match_collecte(ids: str = Query(max_length=400), s: dict = Depends(session)) -> dict:
    return lire("match collecte", donnees.match_collecte, ids)


@app.get("/api/{reste:path}")
def inconnue(reste: str) -> JSONResponse:
    return JSONResponse({"detail": "Adresse inconnue."}, status_code=404)


if CLIENT.is_dir():
    app.mount("/assets", StaticFiles(directory=CLIENT / "assets"), name="assets")

    @app.get("/{chemin:path}")
    def client(chemin: str) -> FileResponse:
        fichier = (CLIENT / chemin).resolve()
        if chemin and fichier.is_file() and fichier.is_relative_to(CLIENT):
            return FileResponse(fichier)
        return FileResponse(CLIENT / "index.html")
