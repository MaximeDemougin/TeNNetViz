"""Ce que la lecture des donnees demande a son hote : se souvenir.

Deux hotes, un seul code. Sous Streamlit, ce sont ses propres outils, a
l'identique. Sous le serveur web (`TENNETVIZ_HOTE=web`), Streamlit n'est meme
pas importe : une memoire a duree de vie le remplace, et il n'y a PAS de
session -- le serveur sert plusieurs personnes a la fois, et un etat partage
montrerait a l'une les reglages de l'autre.
"""

import copy
import functools
import os
import threading
import time
import tomllib
from pathlib import Path

WEB = os.getenv("TENNETVIZ_HOTE", "").strip().lower() == "web"

if not WEB:
    from streamlit import cache_data, cache_resource, secrets, session_state  # noqa: F401
else:
    _VERROU = threading.Lock()
    _TOUTES: list = []

    class _SansSession(dict):
        """Toujours vide. Ecrire dedans ne fait rien, expres."""

        def __setitem__(self, cle, valeur):
            pass

        def setdefault(self, cle, defaut=None):
            return defaut

    session_state = _SansSession()

    class _Secrets:
        """`secrets["db_url"]` -> la variable d'environnement TENNETVIZ_DB_URL,
        sinon le `secrets.toml` que Streamlit lit deja (meme fichier, memes places)."""

        def __getitem__(self, cle):
            vu = os.getenv(f"TENNETVIZ_{cle.upper()}")
            if vu:
                return vu
            for dossier in (Path(__file__).resolve().parent, Path.home()):
                fichier = dossier / ".streamlit" / "secrets.toml"
                if fichier.is_file():
                    vu = tomllib.loads(fichier.read_text(encoding="utf-8")).get(cle)
                    if vu:
                        return vu
            raise KeyError(cle)

    secrets = _Secrets()

    def _memoriser(ttl, copier):
        def decorer(f):
            # Un verrou PAR fonction : deux personnes qui ouvrent la meme page
            # ne lancent pas deux fois la meme requete.
            garde, verrou = {}, threading.RLock()

            @functools.wraps(f)
            def appel(*args, **kwargs):
                cle = (args, tuple(sorted(kwargs.items())))
                with verrou:
                    vu = garde.get(cle)
                    if vu is None or (ttl is not None and time.monotonic() - vu[0] > ttl):
                        vu = (time.monotonic(), f(*args, **kwargs))
                        # Le serveur tourne des semaines : ce qui a expire s'en
                        # va, sinon chaque fiche ouverte resterait en memoire.
                        if ttl is not None:
                            for vieux in [c for c, (t, _) in garde.items() if vu[0] - t > ttl]:
                                del garde[vieux]
                        garde[cle] = vu
                # Une COPIE : l'appelant peut modifier son tableau sans abimer
                # celui du suivant.
                return copy.deepcopy(vu[1]) if copier else vu[1]

            appel.clear = garde.clear
            with _VERROU:
                _TOUTES.append(appel)
            return appel

        return decorer

    class _Cache:
        def __init__(self, copier):
            self._copier = copier

        def __call__(self, f=None, *, ttl=None, show_spinner=None, **_):
            decorer = _memoriser(ttl, self._copier)
            return decorer(f) if callable(f) else decorer

        def clear(self):
            if self._copier:
                for appel in list(_TOUTES):
                    appel.clear()

    cache_data, cache_resource = _Cache(True), _Cache(False)
