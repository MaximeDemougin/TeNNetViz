"""Les adresses du site.

    TENNETVIZ_DEMO=1 uvicorn web.serveur.app:app --port 8700     # base fictive
    uvicorn web.serveur.app:app --port 8700                      # la vraie, en lecture

Un seul processus : la memoire des requetes et le compte des essais de
connexion y vivent. La mise en service est decrite dans `web/MISE_EN_SERVICE.md`.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import threading
import time
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from web.serveur import acces, courriel

# AVANT les donnees : sans base, on s'arrete ici, avec une phrase claire.
acces.verifier_le_mode()

from demo import active as demo_active  # noqa: E402
from utils import now_paris  # noqa: E402
from web.serveur import caisse, donnees, supervision  # noqa: E402
from web.serveur.coffre import Occupe  # noqa: E402

logger = logging.getLogger(__name__)
# Une ligne par requete SQL, chaque minute : rien a en faire dans un journal.
logging.getLogger("db_utils").setLevel(logging.WARNING)
CLIENT = Path(__file__).resolve().parent.parent / "client" / "dist"



def _preparer_les_reponses() -> None:
    """Au demarrage, pour les comptes connectes quelque part : le premier a
    arriver ne paie pas la relecture de toute la saison."""
    try:
        for c in acces.comptes_ouverts():
            _saison[c] = donnees.saison_par_defaut(c)
            _repondre("paris", donnees.paris, c, _saison[c], vite=False)
            _repondre("suivi", donnees.suivi, c, vite=False)
    except Exception:
        logger.warning("les reponses d'avance attendront la premiere visite", exc_info=True)


@asynccontextmanager
async def _vie(_):
    threading.Thread(target=_preparer_les_reponses, daemon=True).start()
    if not demo_active():
        threading.Thread(target=caisse.surveiller, daemon=True).start()
    yield


app = FastAPI(title="TeNNet", docs_url=None, redoc_url=None, openapi_url=None, lifespan=_vie)
# Une saison de paris pese 200 Ko : quatre fois moins, compressee.
# Au niveau 5 : dix fois plus vite qu'au 9, pour un cinquieme de plus.
app.add_middleware(GZipMiddleware, minimum_size=2000, compresslevel=5)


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
    identifiant: str = Field(max_length=254)
    passe: str = Field(max_length=256)


class Demande(BaseModel):
    identifiant: str = Field(max_length=254)


class Code(BaseModel):
    code: str = Field(max_length=32)


class NouveauPasse(BaseModel):
    nouveau: str = Field(max_length=256)
    actuel: str = Field("", max_length=256)


class Appareil(BaseModel):
    id: str | None = Field(None, max_length=32)


def lire(quoi: str, f, *args):
    try:
        return f(*args)
    except acces.Refus as refus:
        raise HTTPException(refus.statut, str(refus)) from None
    except Occupe:
        raise HTTPException(503, "Trop de monde à la porte. Réessaie dans un instant.") from None
    except Exception:
        # « Aucun pari » et « base injoignable » ne doivent pas se ressembler.
        logger.exception("%s illisible", quoi)
        raise HTTPException(503, "Base de données injoignable. Réessaie dans un instant.") from None


# ── Entrer, sortir ────────────────────────────────────────────────────


def _poser(request: Request, reponse: Response, nom: str, valeur: str, duree: float) -> None:
    reponse.set_cookie(nom, valeur, max_age=int(duree), httponly=True, samesite="strict",
                       secure=request.url.scheme == "https", path=acces.CHEMIN)


def _adresse(request: Request) -> str:
    return request.client.host if request.client else "?"


def _machine(request: Request) -> str:
    return acces.machine(request.headers.get("user-agent", ""))


def _suite(request: Request, reponse: Response, fond: BackgroundTasks, x: acces.Suite) -> dict:
    if x.jeton is None:
        _poser(request, reponse, acces.COOKIE_CODE, x.demande, acces.CODE_S)
        # Apres la reponse : sa duree ne dit pas si un email est parti.
        fond.add_task(acces.code_par_email, x.envoi)
        return {"connecte": False, "etape": "code", "minutes": acces.CODE_S // 60, "panne": courriel.en_panne()}
    _poser(request, reponse, acces.COOKIE, x.jeton, acces.DUREE_S)
    _poser(request, reponse, acces.COOKIE_APPAREIL, x.appareil, acces.APPAREIL_S)
    reponse.delete_cookie(acces.COOKIE_CODE, path=acces.CHEMIN)
    return {"connecte": True, "nom": x.nom, "demo": demo_active(), "passe": demo_active() or acces.a_un_passe(x.compte),
            "superviseur": x.compte in supervision.superviseurs()}


def session(request: Request) -> dict:
    s = lire("session", acces.lire, request.cookies.get(acces.COOKIE))
    if s is None:
        raise HTTPException(401, "Connecte-toi pour voir cette page.")
    return s


@app.get("/api/session")
def qui(request: Request) -> dict:
    s = lire("session", acces.lire, request.cookies.get(acces.COOKIE))
    return {"connecte": s is not None, "nom": s["nom"] if s else None, "demo": demo_active(),
            "superviseur": s is not None and s["compte"] in supervision.superviseurs()}


@app.post("/api/connexion")
def connexion(corps: Connexion, request: Request, reponse: Response, fond: BackgroundTasks) -> dict:
    return _suite(request, reponse, fond, lire(
        "connexion", acces.connecter, corps.identifiant, corps.passe, _adresse(request),
        request.cookies.get(acces.COOKIE_APPAREIL), _machine(request)))


@app.post("/api/connexion/code")
def demander_un_code(corps: Demande, request: Request, reponse: Response, fond: BackgroundTasks) -> dict:
    return _suite(request, reponse, fond, lire(
        "code", acces.demander, corps.identifiant, _adresse(request), request.cookies.get(acces.COOKIE_APPAREIL)))


@app.post("/api/connexion/verifier")
def verifier_le_code(corps: Code, request: Request, reponse: Response, fond: BackgroundTasks) -> dict:
    return _suite(request, reponse, fond, lire(
        "code", acces.verifier, corps.code, request.cookies.get(acces.COOKIE_CODE), _adresse(request),
        request.cookies.get(acces.COOKIE_APPAREIL), _machine(request)))


@app.post("/api/deconnexion")
def deconnexion(request: Request, reponse: Response) -> dict:
    lire("deconnexion", acces.sortir, request.cookies.get(acces.COOKIE))
    reponse.delete_cookie(acces.COOKIE, path=acces.CHEMIN)
    return {"connecte": False}


# ── Mon compte ────────────────────────────────────────────────────────


@app.get("/api/compte")
def compte(s: dict = Depends(session)) -> dict:
    return lire("compte", acces.mon_compte, s)


@app.post("/api/compte/passe")
def changer_de_passe(corps: NouveauPasse, request: Request, fond: BackgroundTasks, s: dict = Depends(session)) -> dict:
    if demo_active():
        raise HTTPException(400, "La démonstration n'a pas de mot de passe à changer.")
    emails = lire("mot de passe", acces.changer_de_passe, s, corps.nouveau, corps.actuel, _adresse(request))
    if emails:
        fond.add_task(courriel.passe_change, ", ".join(emails), now_paris().strftime("%d/%m à %H:%M"))
    return acces.mon_compte(s)


@app.post("/api/compte/deconnecter")
def deconnecter(corps: Appareil, s: dict = Depends(session)) -> dict:
    lire("appareil", acces.deconnecter, s, corps.id)
    return acces.mon_compte(s)


# ── Les pages ─────────────────────────────────────────────────────────


#: Les dernieres reponses, par compte. En arrivant, on voit tout de suite ce que
#: le site savait ; il relit la base juste apres (`perime`). Attendre la base
#: d'abord, c'etait plusieurs secondes de page vide.
_dernieres: OrderedDict[tuple, tuple[float, bytes]] = OrderedDict()
_verrou = threading.Lock()
#: La saison de chaque compte quand il n'en demande aucune : la derniere connue.
_saison: dict[int, str | None] = {}
DERNIERE_S = 7 * 86400


def _repondre(quoi: str, f, compte: int, *reste, vite: bool, **a_jour) -> Response:
    cle = (quoi, compte, *reste)
    vue = _dernieres.get(cle)
    perime = vite and vue is not None and time.time() - vue[0] < DERNIERE_S
    if perime:
        corps = vue[1]
    else:
        corps = json.dumps(lire(quoi, f, compte, *reste), ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
        with _verrou:
            _dernieres[cle] = (time.time(), corps)
            _dernieres.move_to_end(cle)
            while len(_dernieres) > 24:
                _dernieres.popitem(last=False)
    # L'heure, elle, est toujours celle de maintenant : tout le site s'y regle.
    fin = json.dumps({"perime": perime, **a_jour}, separators=(",", ":")).encode()
    return Response(corps[:-1] + b"," + fin[1:], media_type="application/json")


@app.get("/api/suivi")
def suivi(vite: bool = False, s: dict = Depends(session)) -> Response:
    return _repondre("suivi", donnees.suivi, s["compte"], vite=vite,
                     maintenant=now_paris().strftime("%Y-%m-%dT%H:%M"))


@app.get("/api/paris")
def paris(saison: str | None = Query(None, max_length=10), vite: bool = False, s: dict = Depends(session)) -> Response:
    c = s["compte"]
    if saison is None and not vite:  # c'est ici que la saison suivante se decouvre
        _saison[c] = lire("saisons", donnees.saison_par_defaut, c)
    return _repondre("paris", donnees.paris, c, saison or _saison.get(c), vite=vite)


@app.get("/api/fiche")
def fiche(id: str = Query(max_length=64), tennet: str = Query("", max_length=32),
          circuit: str = Query("", max_length=16), match: str = Query("", max_length=160),
          s: dict = Depends(session)) -> dict:
    return lire("fiche", donnees.fiche, id, tennet, circuit, match)


@app.get("/api/direct")
def direct(s: dict = Depends(session)) -> dict:
    return lire("direct", donnees.direct, s["compte"])


@app.get("/api/direct/match")
def direct_match(ids: str = Query(max_length=400), s: dict = Depends(session)) -> dict:
    m = lire("match en direct", donnees.direct_match, s["compte"], ids)
    if m is None:
        raise HTTPException(404, "Ce match n'est plus publié.")
    return m


class Mouvement(BaseModel):
    t: str = Field(max_length=19)
    #: 0 : ce n'est pas un depot ni un retrait. Rien : la correction s'oublie.
    montant: float | None = Field(None, ge=-1e7, le=1e7, allow_inf_nan=False)


@app.get("/api/caisse")
def depots_et_retraits(s: dict = Depends(session)) -> dict:
    return lire("caisse", caisse.caisse, s["compte"])


@app.post("/api/caisse")
def corriger_un_mouvement(corps: Mouvement, s: dict = Depends(session)) -> dict:
    return lire("caisse", caisse.corriger, s["compte"], corps.t, corps.montant)


class Note(BaseModel):
    quoi: Literal["depot", "retrait", "recu", "envoye"]
    montant: float = Field(gt=0, le=1e7, allow_inf_nan=False)
    jour: dt.date = Field(ge=dt.date(2015, 1, 1))
    avec: int | None = None


class Repere(BaseModel):
    t: str = Field(max_length=19)


class UneNote(BaseModel):
    id: int


@app.post("/api/caisse/noter")
def noter_un_mouvement(corps: Note, s: dict = Depends(session)) -> dict:
    return lire("caisse", caisse.noter_un_mouvement, s["compte"], corps.quoi, corps.montant, corps.jour, corps.avec)


@app.post("/api/caisse/retirer")
def retirer_un_mouvement(corps: UneNote, s: dict = Depends(session)) -> dict:
    return lire("caisse", caisse.retirer_un_mouvement, s["compte"], corps.id)


@app.post("/api/caisse/separer")
def separer(corps: Repere, s: dict = Depends(session)) -> dict:
    return lire("caisse", caisse.separer, s["compte"], corps.t)


class Frais(BaseModel):
    id: int | None = None
    nom: str = Field(max_length=60)
    montant: float = Field(gt=0, le=1e6, allow_inf_nan=False)
    chaque: Literal["mois", "an", "fois"]
    debut: dt.date = Field(ge=dt.date(2015, 1, 1), le=dt.date(2100, 1, 1))
    fin: dt.date | None = Field(None, le=dt.date(2100, 1, 1))


class UnFrais(BaseModel):
    id: int


@app.post("/api/frais")
def noter_un_frais(corps: Frais, s: dict = Depends(session)) -> dict:
    return lire("frais", caisse.noter_un_frais, s["compte"], corps.model_dump())


@app.post("/api/frais/retirer")
def retirer_un_frais(corps: UnFrais, s: dict = Depends(session)) -> dict:
    return lire("frais", caisse.retirer_un_frais, s["compte"], corps.id)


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


# ── La supervision, pour un seul ──────────────────────────────────────


def superviseur(s: dict = Depends(session)) -> dict:
    """Aux autres, l'adresse n'existe pas."""
    if s["compte"] not in supervision.superviseurs():
        raise HTTPException(404, "Adresse inconnue.")
    return s


@app.get("/api/supervision")
def supervision_etat(s: dict = Depends(superviseur)) -> dict:
    return lire("supervision", supervision.etat)


@app.get("/api/supervision/ordres")
def supervision_ordres(s: dict = Depends(superviseur)) -> dict:
    return lire("ordres", supervision.ordres)


@app.get("/api/supervision/journal")
def supervision_journal(noeud: str = Query(max_length=32), quoi: str = Query(max_length=64), problemes: bool = False,
                        vu: str = Query("", max_length=32), s: dict = Depends(superviseur)) -> dict:
    try:
        return supervision.journal(noeud, quoi, problemes, vu)
    except KeyError:
        raise HTTPException(404, "Ce journal n'existe pas.") from None
    except supervision.Injoignable as x:
        raise HTTPException(503, str(x)) from None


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
