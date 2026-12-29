"""Un MySQL a soi, le temps d'un test, rempli du circuit invente.

Il demarre son PROPRE serveur, dans un dossier temporaire et sur un port libre :
il ne se connecte jamais a un MySQL deja la. C'est voulu -- ce fichier cree des
schemas qui portent les noms de la production.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import socket
import subprocess
import tempfile
import time

import pandas as pd
import sqlalchemy as sa
from sqlalchemy.types import CHAR, DATE, DATETIME, DECIMAL, DOUBLE, INTEGER, TEXT, VARCHAR

SCHEMAS = ("TeNNet", "TeNNet_test", "FootNet")
#: nom, ANCIEN mot de passe (MD5 en base, il n'ouvre plus rien), adresse.
COMPTES = {1: ("camille", "raquette et volants", "camille.essai@exemple.fr"), 2: ("dominique", "filet-12", "dom@exemple.fr")}
_PARI = ("ID_BET", "ID_USER", "ID_MATCH", "ID_MARKET", "side_back_lay", "bet", "bet_libelle", "odds", "stake",
         "created_at", "delta_time_min", "status", "pred")


def disponible() -> bool:
    return shutil.which("mysqld") is not None


def _types(df: pd.DataFrame) -> dict:
    """Les types de la vraie base : des DECIMAL, des DATETIME, des codes courts."""
    t = {}
    for c, d in df.dtypes.items():
        if c == "saison":
            t[c] = CHAR(4)
        elif c == "day":
            t[c] = DATE()
        elif c in ("ts", "recv_ts", "updated_ts", "start_ts", "start_timestamp"):
            t[c] = DOUBLE()
        elif c in ("chronologie",):
            t[c] = TEXT()
        elif c == "ID_MATCH":
            t[c] = VARCHAR(10)
        elif c == "ID_TENNET":
            t[c] = INTEGER()
        elif str(d).startswith("datetime"):
            t[c] = DATETIME()
        elif "float" in str(d):
            t[c] = DECIMAL(12, 3)
        elif "int" in str(d).lower():
            t[c] = INTEGER()
        else:
            t[c] = VARCHAR(120)
    return t


def _tables() -> dict[str, dict[str, pd.DataFrame]]:
    """Le monde invente de `demo/base.py`, eclate comme la vraie base."""
    from demo import base

    w = base.monde()
    regles, en_cours = w["regles"], w["en_cours"]
    ws = base._suivi_ws()
    futurs = pd.DataFrame([{**m, "score": None, "saison": None} for m in [*w["a_venir"], *w["direct"]]])
    joues = regles.drop_duplicates("ID_MATCH")
    matchs = pd.concat([joues[["ID_MATCH", "ID_TENNET", "tourney_name", "tourney_level", "round", "surface",
                               "tourney_date", "compet", "match_settled", "winner_name", "loser_name", "score",
                               "saison"]],
                        futurs[["ID_MATCH", "ID_TENNET", "tourney_name", "tourney_level", "round", "surface",
                                "tourney_date", "compet", "match_settled", "winner_name", "loser_name", "score",
                                "saison"]]], ignore_index=True).drop_duplicates("ID_MATCH")
    doubles = matchs[matchs["compet"] == "doubles"].copy()
    for cote in ("winner", "loser"):
        deux = doubles[f"{cote}_name"].str.split("/", n=1, expand=True)
        doubles[f"{cote}_name1"], doubles[f"{cote}_name2"] = deux[0], deux[1]
    avis = pd.concat([
        joues.rename(columns={"winner_pred": "pred_w_used", "loser_pred": "pred_l_used"})[
            ["ID_MATCH", "pred_w_used", "pred_l_used", "is_ratio_odds_W", "is_ratio_odds_L"]],
        pd.DataFrame([{"ID_MATCH": m["ID_MATCH"], "pred_w_used": round(1 / m["p_modele"], 3),
                       "pred_l_used": round(1 / (1 - m["p_modele"]), 3), "is_ratio_odds_W": 1, "is_ratio_odds_L": 1}
                      for m in [*w["a_venir"], *w["direct"]]])], ignore_index=True)
    # Les vrais drapeaux des paris en cours, quand le monde les donne.
    drapeaux = en_cours.drop_duplicates("ID_MATCH").set_index("ID_MATCH")
    for c in ("is_ratio_odds_W", "is_ratio_odds_L"):
        avis[c] = avis["ID_MATCH"].map(drapeaux[c]).fillna(avis[c]).astype(int)
    avis["pred_w"], avis["pred_l"] = avis["pred_w_used"], avis["pred_l_used"]
    prix = pd.DataFrame([{"id": m["ID_MATCH"], "AvgW": 0.95 / m["p_marche"], "AvgL": 0.95 / (1 - m["p_marche"]),
                          "MaxW": 0.985 / m["p_marche"], "MaxL": 0.985 / (1 - m["p_marche"]), "liens": "",
                          "maj": w["maintenant"]} for m in [*w["a_venir"], *w["direct"]]])
    prix = pd.concat([prix, pd.DataFrame({"id": joues["ID_MATCH"], "maj": joues["tourney_date"]})], ignore_index=True)
    paris = pd.concat([regles[list(_PARI)], en_cours[list(_PARI)]], ignore_index=True)
    paris["ID_BET"] = range(1, len(paris) + 1)
    # L'autre compte : dix paris a lui, et rien des autres.
    autre = regles[list(_PARI)].tail(10).assign(ID_USER=2, stake=7.0)
    autre["ID_BET"] = range(len(paris) + 1, len(paris) + 11)
    paris = pd.concat([paris, autre], ignore_index=True)
    paris["liability"], paris["potential_profit"] = 0.0, 0.0
    carnet = ws.drop(columns=["pred_w_used", "pred_l_used", "compet", "tourney_name", "round", "surface",
                              "tourney_date", "match_settled", "winner_name", "loser_name"]).rename(
        columns={"ws_winner_name": "winner_name", "ws_loser_name": "loser_name"})
    # Les stats du resultat, pour les matchs collectes ; NULL ailleurs, comme en vrai.
    lu = {i: base.lire("", "SELECT minutes, score, surface", {"id": i}) for i in base._matchs_collectes()["ID_MATCH"]}
    suivis = {i: d.iloc[0].to_dict() for i, d in lu.items() if len(d)}
    colonnes = ["minutes", *(f"{c}_{s}" for c in "wl" for s in ("ace", "df", "svpt", "1stIn", "1stWon", "2ndWon", "SvGms", "bpSaved", "bpFaced"))]
    for t in (matchs, doubles):
        for c in colonnes:
            t[c] = pd.array([(suivis.get(i) or {}).get(c) for i in t["ID_MATCH"]], dtype="Int64")
    simples = matchs.drop(columns="compet")
    attributs = [c for c in base._features({"match_id": "x"}).columns if c != "ID_MATCH"]
    mesures = pd.DataFrame([{"ID_MATCH": m["ID_MATCH"], "ID_TENNET": m["ID_TENNET"], **{c: 50.0 for c in attributs}}
                            for m in w["a_venir"]])
    direct = base._direct_maintenant()
    idents = [str(i) for i in direct["event_id"]]
    serie = pd.concat([base._series_live([i]) for i in idents], ignore_index=True)
    evenements = ", ".join(f"'{e}'" for e in base._matchs_collectes()["event_id"])
    points = base.lire("", f"SELECT * FROM live_points WHERE event_id IN ({evenements}) ORDER BY recv_ts")
    return {
        "TeNNet": {
            "Bet": paris, "men_matchs": simples[matchs["compet"] == "atp"],
            "women_matchs": simples[matchs["compet"] == "wta"],
            "double_matchs": doubles.drop(columns=["compet", "winner_name", "loser_name", "ID_TENNET"]),
            "predictions": avis, "odds": prix, "WS_odds": carnet,
            "Betfair_links": pd.DataFrame({"ID_BETFAIR": range(1, len(matchs)), "ID_MATCH": [
                i for i in matchs["ID_MATCH"] if i != w["a_venir"][1]["ID_MATCH"]]}),
            "men_features": mesures, "women_features": mesures, "double_features": mesures},
        "FootNet": {"Users": pd.DataFrame([{"ID_USER": i, "username": n, "bankroll": 5480.0 if i == 1 else 300.0,
                                            "password_st": hashlib.md5(p.encode()).hexdigest(), "email": e}
                                           for i, (n, p, e) in COMPTES.items()])},
        "TeNNet_test": {
            "live_now": direct, "live_series": serie, "live_points": points,
            "live_qa_daily": base._bilan_collecte(), "live_matches": base._matchs_collectes()},
    }


class Serveur:
    """`with Serveur() as s:` -> `s.url`, l'adresse a donner a TENNETVIZ_DB_URL."""

    def __enter__(self):
        self.dossier = tempfile.mkdtemp(prefix="tennetviz-mysql-")
        with socket.socket() as so:
            so.bind(("127.0.0.1", 0))
            self.port = so.getsockname()[1]
        commun = ["mysqld", "--no-defaults", f"--datadir={self.dossier}/d"]
        if os.geteuid() == 0:
            commun.append("--user=root")
        subprocess.run([*commun, "--initialize-insecure"], check=True, capture_output=True, timeout=90)
        # L'heure de Paris, comme le serveur de production : `NOW()` en depend.
        self.p = subprocess.Popen(
            [*commun, f"--port={self.port}", "--bind-address=127.0.0.1", f"--socket={self.dossier}/s", "--mysqlx=OFF",
             "--skip-log-bin", "--innodb-buffer-pool-size=64M"],
            env={**os.environ, "TZ": "Europe/Paris"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.maitre = sa.create_engine(f"mysql+pymysql://root@127.0.0.1:{self.port}/")
        for _ in range(120):
            try:
                self.executer("SELECT 1")
                break
            except sa.exc.OperationalError:
                time.sleep(0.25)
        for schema, tables in _tables().items():
            self.executer(f"CREATE DATABASE {schema}")
            m = sa.create_engine(f"mysql+pymysql://root@127.0.0.1:{self.port}/{schema}")
            for nom, df in tables.items():
                df.to_sql(nom, m, index=False, dtype=_types(df), chunksize=1000, method="multi")
            m.dispose()
        for table in ("Bet", "men_matchs", "women_matchs", "double_matchs", "predictions", "WS_odds"):
            self.executer(f"CREATE INDEX i ON TeNNet.{table} (ID_MATCH)")
        self.executer("CREATE INDEX i ON TeNNet.odds (id)")
        # Le compte du site a TOUS les droits, expres : c'est le site qui doit
        # s'interdire d'ecrire, pas la chance d'avoir un compte limite.
        self.executer("CREATE USER 'site'@'127.0.0.1' IDENTIFIED BY 'factice'")
        for schema in SCHEMAS:
            self.executer(f"GRANT ALL ON {schema}.* TO 'site'@'127.0.0.1'")
        self.url = f"mysql+pymysql://site:factice@127.0.0.1:{self.port}/"
        return self

    def executer(self, sql: str, **p):
        with self.maitre.begin() as c:
            r = c.execute(sa.text(sql), p)
            return r.fetchall() if r.returns_rows else None

    def __exit__(self, *_):
        self.maitre.dispose()
        self.p.terminate()
        try:
            self.p.wait(20)
        except subprocess.TimeoutExpired:
            self.p.kill()
        shutil.rmtree(self.dossier, ignore_errors=True)
