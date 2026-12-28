"""Les adresses du site.

    TENNETVIZ_DEMO=1 uvicorn web.serveur.app:app --port 8700
"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from web.serveur import acces

# AVANT les donnees : sur la vraie base, on s'arrete sans avoir rien ouvert.
acces.verifier_le_mode()

from web.serveur.accueil import accueil  # noqa: E402

logger = logging.getLogger(__name__)
CLIENT = Path(__file__).resolve().parent.parent / "client" / "dist"

app = FastAPI(title="TeNNet", docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def proteger(request: Request, suite):
    reponse = await suite(request)
    reponse.headers["X-Content-Type-Options"] = "nosniff"
    reponse.headers["X-Frame-Options"] = "DENY"
    reponse.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        # Des montants : rien ne doit rester dans un cache partage.
        reponse.headers["Cache-Control"] = "no-store"
    return reponse


class Connexion(BaseModel):
    identifiant: str = Field(max_length=64)
    passe: str = Field(max_length=256)


def session(request: Request) -> dict:
    s = acces.lire(request.cookies.get(acces.COOKIE))
    if s is None:
        raise HTTPException(401, "Connecte-toi pour voir cette page.")
    return s


@app.get("/api/session")
def qui(request: Request) -> dict:
    s = acces.lire(request.cookies.get(acces.COOKIE))
    return {"connecte": s is not None, "nom": s["nom"] if s else None, "demo": True}


@app.post("/api/connexion")
def connexion(corps: Connexion, request: Request, reponse: Response) -> dict:
    try:
        jeton = acces.entrer(corps.identifiant, corps.passe,
                             request.client.host if request.client else "?")
    except acces.Refus as refus:
        raise HTTPException(401, str(refus)) from None
    reponse.set_cookie(acces.COOKIE, jeton, max_age=acces.DUREE_S, httponly=True, samesite="strict",
                       secure=request.url.scheme == "https", path="/")
    return {"connecte": True, "nom": corps.identifiant.strip().lower(), "demo": True}


@app.post("/api/deconnexion")
def deconnexion(reponse: Response) -> dict:
    reponse.delete_cookie(acces.COOKIE, path="/")
    return {"connecte": False}


@app.get("/api/accueil")
def page_d_accueil(saison: str | None = None, unites: bool = False,
                   s: dict = Depends(session)) -> dict:
    try:
        return accueil(s["compte"], saison, unites)
    except Exception:
        # « Aucun pari » et « base injoignable » ne doivent pas se ressembler.
        logger.exception("accueil illisible")
        raise HTTPException(503, "Base de données injoignable. Réessaie dans un instant.") from None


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
