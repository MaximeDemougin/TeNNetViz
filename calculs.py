"""Les calculs du site, sans une ligne d'affichage.

Tout part du tableau que rend `data.prepare_bets_data` : une ligne par
(match, joueur parie). Les fonctions prennent et rendent des tableaux ; elles
ne lisent ni la session ni la base, et se testent telles quelles.

DEUX REGLES tenues ici, reprises de celles du projet :

- une fourchette se calcule par MATCH, jamais par pari : deux paris sur la
  meme rencontre gagnent ou perdent ensemble, les compter comme deux
  epreuves independantes rendrait la fourchette trop etroite ;
- un decoupage des gains ne fonde pas une regle. `segments()` dit donc, pour
  chaque ligne, si l'ecart sort de ce que le hasard produit tout seul.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

#: Neuf fois sur dix : la fourchette montree partout sur le site.
NIVEAU = 0.90
_Z90 = 1.6449

#: En dessous, un ROI ne veut rien dire et aucune fourchette n'est montree.
MATCHS_MIN = 30

COLONNES_CALCUL = ("quand", "gain", "attendu", "mise")


def preparer(paris: pd.DataFrame, unites: bool = False) -> pd.DataFrame:
    """Le tableau trie dans le temps, avec `gain`, `attendu` et `mise` dans
    l'unite demandee.

    En unites, chaque pari vaut 1 : on divise par SA mise, avant toute somme.
    Un tri STABLE : a heure egale, l'ordre de la base reste -- sans quoi le
    point clique sur la courbe ouvrirait le match du voisin.
    """
    if paris is None or paris.empty or "Date" not in paris.columns:
        return pd.DataFrame(columns=[*getattr(paris, "columns", []), *COLONNES_CALCUL])
    d = paris.copy()
    d["quand"] = pd.to_datetime(d["Date"], errors="coerce")
    d = d.dropna(subset=["quand"]).sort_values("quand", kind="stable")
    for c in ("Mise", "Cote", "Prédiction", "Gains net", "Marge attendue"):
        d[c] = pd.to_numeric(d.get(c), errors="coerce")
    d["gain"] = d["Gains net"].fillna(0.0)
    d["attendu"] = d["Marge attendue"].fillna(0.0)
    d["mise"] = d["Mise"].fillna(0.0)
    if unites:
        base = d["mise"].replace(0, np.nan)
        d["gain"] = (d["gain"] / base).fillna(0.0)
        d["attendu"] = (d["attendu"] / base).fillna(0.0)
        d["mise"] = 1.0
    return d.reset_index(drop=True)


def avantage(d: pd.DataFrame) -> pd.Series:
    """L'avantage estime a la prise du pari, en % : cote / cote juste - 1."""
    return (d["Cote"] / d["Prédiction"] - 1) * 100


def synthese(d: pd.DataFrame) -> dict:
    n = len(d)
    mise = float(d["mise"].sum()) if n else 0.0
    gain = float(d["gain"].sum()) if n else 0.0
    attendu = float(d["attendu"].sum()) if n else 0.0
    gagnes = int((d["gain"] > 0).sum()) if n else 0
    return {
        "paris": n,
        "mise": mise,
        "gain": gain,
        "attendu": attendu,
        "gagnes": gagnes,
        "perdus": n - gagnes,
        "taux": gagnes / n * 100 if n else None,
        "roi": gain / mise * 100 if mise > 0 else None,
        "roi_attendu": attendu / mise * 100 if mise > 0 else None,
    }


def depuis(d: pd.DataFrame, debut) -> pd.DataFrame:
    return d[d["quand"] >= pd.Timestamp(debut)] if len(d) else d


# ── La part du hasard ─────────────────────────────────────────────────


def _variance_par_pari(d: pd.DataFrame) -> np.ndarray:
    """La variance du gain, portee par la PREMIERE ligne de chaque match.

    Un match parie des deux cotes n'a que deux issues : ses deux lignes se
    compensent. On raisonne donc sur l'ecart entre les deux issues du match,
    pas sur la somme de deux paris qu'on ferait semblant de croire
    independants.
    """
    n = len(d)
    if not n:
        return np.zeros(0)
    match = d["ID_MATCH"].astype(str).to_numpy()
    codes, premier = np.unique(match, return_index=True)
    rang = np.searchsorted(codes, match)
    joueur = d["player_bet"].astype(str).to_numpy()
    meme_camp = joueur == joueur[premier][rang]
    retour = (d["mise"] * d["Cote"]).fillna(0.0).to_numpy()
    ecart = np.bincount(rang, np.where(meme_camp, retour, -retour), len(codes))
    juste = d["Prédiction"].where(d["Prédiction"] > 1, d["Cote"]).to_numpy()[premier]
    with np.errstate(divide="ignore", invalid="ignore"):
        p = np.clip(np.nan_to_num(1.0 / juste, nan=0.5, posinf=0.5), 0.0, 1.0)
    out = np.zeros(n)
    out[premier] = ecart**2 * p * (1 - p)
    return out


def bande_du_hasard(d: pd.DataFrame) -> pd.DataFrame:
    """L'attendu cumule et, autour, la zone ou le resultat tombe neuf fois
    sur dix SI LE MODELE VOIT JUSTE.

    Ce n'est pas une prevision : c'est la question « l'ecart que je vois
    est-il plus grand que ce que la malchance suffit a produire ? ».
    """
    centre = d["attendu"].cumsum().to_numpy() if len(d) else np.zeros(0)
    demi = _Z90 * np.sqrt(np.cumsum(_variance_par_pari(d)))
    return pd.DataFrame({"centre": centre, "bas": centre - demi, "haut": centre + demi})


def lecture_du_hasard(d: pd.DataFrame) -> dict | None:
    """Ou tombe le resultat par rapport a l'attendu, en une phrase.

    `chances` est la probabilite d'un resultat AU MOINS aussi eloigne, du
    meme cote, si le modele voit juste.
    """
    if d["ID_MATCH"].nunique() < MATCHS_MIN if len(d) else True:
        return None
    ecart_type = float(np.sqrt(_variance_par_pari(d).sum()))
    if ecart_type <= 0:
        return None
    ecart = float(d["gain"].sum() - d["attendu"].sum())
    z = ecart / ecart_type
    chances = 0.5 * math.erfc(abs(z) / math.sqrt(2))
    if chances >= 0.10:
        etat, phrase = "normal", (
            "L'écart avec l'attendu reste dans ce que le hasard produit tout seul."
        )
    else:
        frequence = (
            "moins d'une fois sur 1000" if chances < 0.001
            else f"environ {max(1, round(chances * 1000))} fois sur 1000"
            if chances < 0.01
            else f"environ {round(chances * 100)} fois sur 100"
        )
        if ecart < 0:
            etat = "bas"
            phrase = (
                f"Si le modèle voyait juste, un résultat aussi bas n'arriverait que "
                f"{frequence}. La malchance seule l'explique mal : l'avantage "
                "estimé est sans doute trop optimiste."
            )
        else:
            etat = "haut"
            phrase = (
                f"Si le modèle voyait juste, un résultat aussi haut n'arriverait que "
                f"{frequence}. Une part de chance est probable : ne compte pas dessus "
                "pour la suite."
            )
    return {"ecart": ecart, "z": z, "chances": chances, "etat": etat, "phrase": phrase}


# ── Les decoupages ────────────────────────────────────────────────────

TRANCHES_COTE = ((0, 1.5, "moins de 1.50"), (1.5, 2.0, "1.50 à 2.00"),
                 (2.0, 2.5, "2.00 à 2.50"), (2.5, 3.0, "2.50 à 3.00"),
                 (3.0, 5.0, "3.00 à 5.00"), (5.0, np.inf, "5.00 et plus"))
TRANCHES_AVANTAGE = ((-np.inf, 0, "négatif"), (0, 2, "0 à 2 %"), (2, 5, "2 à 5 %"),
                     (5, 10, "5 à 10 %"), (10, 20, "10 à 20 %"),
                     (20, np.inf, "20 % et plus"))
_JOURS = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")

#: Libelle montre -> colonne du tableau, ou None quand elle se calcule.
DIMENSIONS = {
    "Circuit": "Compétition",
    "Surface": "Surface",
    "Niveau": "Type de tournoi",
    "Tour": "Round",
    "Cote": None,
    "Avantage estimé": None,
    "Tournoi": "Tournoi",
    "Jour de la semaine": None,
}

_ORDRES = {
    "Circuit": ["ATP", "WTA", "Doubles"],
    "Tour": ["Round Robin", "64es de finale", "32es de finale",
             "16es de finale", "8es de finale", "Quart de finale",
             "Demi-finale", "Finale"],
    "Cote": [t[2] for t in TRANCHES_COTE],
    "Avantage estimé": [t[2] for t in TRANCHES_AVANTAGE],
    "Jour de la semaine": list(_JOURS),
}


def _en_tranches(valeurs: pd.Series, tranches) -> pd.Series:
    out = pd.Series(pd.NA, index=valeurs.index, dtype="object")
    for bas, haut, nom in tranches:
        out[(valeurs >= bas) & (valeurs < haut)] = nom
    return out


def etiquette(d: pd.DataFrame, dimension: str) -> pd.Series:
    """La categorie de chaque pari dans une dimension."""
    if dimension == "Cote":
        return _en_tranches(d["Cote"], TRANCHES_COTE)
    if dimension == "Avantage estimé":
        return _en_tranches(avantage(d), TRANCHES_AVANTAGE)
    if dimension == "Jour de la semaine":
        return d["quand"].dt.weekday.map(lambda i: _JOURS[int(i)])
    colonne = DIMENSIONS[dimension]
    if colonne not in d.columns:
        return pd.Series(pd.NA, index=d.index, dtype="object")
    valeurs = d[colonne]
    if dimension in ("Circuit", "Niveau"):
        valeurs = valeurs.astype(str).str.replace(r"^Atp\b", "ATP", regex=True)
        valeurs = valeurs.str.replace(r"^Wta\b", "WTA", regex=True)
        # « ATP - ATP 250/500 » : le circuit n'est dit qu'une fois.
        valeurs = valeurs.str.replace(r"^(ATP|WTA) - (?=\1 )", "", regex=True)
        valeurs = valeurs.str.replace(" - ", ", ", regex=False)
    if dimension == "Tour":
        valeurs = valeurs.astype(str).str.replace("emes de finale", "es de finale")
    return valeurs


def fourchette_roi(gains: np.ndarray, mises: np.ndarray, tirages: int = 1000,
                   graine: int = 7) -> tuple[float, float]:
    """La fourchette du ROI, en % : on retire les MATCHS au sort, avec
    remise, et on regarde ou tombe le ROI neuf fois sur dix."""
    n = len(gains)
    if n < MATCHS_MIN:
        return (math.nan, math.nan)
    rng = np.random.default_rng(graine)
    rois = np.empty(tirages)
    # Par paquets : dix mille matchs fois mille tirages tiendraient mal en
    # memoire d'un seul coup.
    pas = max(1, int(2_000_000 // n))
    for i in range(0, tirages, pas):
        k = min(pas, tirages - i)
        idx = rng.integers(0, n, (k, n))
        rois[i:i + k] = gains[idx].sum(1) / np.maximum(mises[idx].sum(1), 1e-9)
    marge = (1 - NIVEAU) / 2 * 100
    bas, haut = np.percentile(rois * 100, [marge, 100 - marge])
    return float(bas), float(haut)


def verdict(matchs: int, bas: float, haut: float) -> str:
    if matchs < MATCHS_MIN or bas != bas:
        return "trop peu"
    if bas > 0:
        return "gagnant"
    if haut < 0:
        return "perdant"
    return "hasard"


def segments(d: pd.DataFrame, dimension: str, tirages: int = 1000) -> pd.DataFrame:
    """Une ligne par categorie : volumes, ROI, fourchette, verdict."""
    colonnes = ["categorie", "paris", "matchs", "mise", "gain", "attendu", "taux",
                "cote", "roi", "roi_attendu", "bas", "haut", "verdict"]
    if d.empty:
        return pd.DataFrame(columns=colonnes)
    t = d.assign(categorie=etiquette(d, dimension)).dropna(subset=["categorie"])
    if t.empty:
        return pd.DataFrame(columns=colonnes)
    lignes = []
    for nom, g in t.groupby("categorie", sort=False):
        par_match = g.groupby("ID_MATCH")[["gain", "mise"]].sum()
        s = synthese(g)
        bas, haut = fourchette_roi(par_match["gain"].to_numpy(),
                                   par_match["mise"].to_numpy(), tirages)
        lignes.append({
            "categorie": str(nom), "paris": s["paris"], "matchs": len(par_match),
            "mise": s["mise"], "gain": s["gain"], "attendu": s["attendu"],
            "taux": s["taux"], "cote": float(g["Cote"].mean()), "roi": s["roi"],
            "roi_attendu": s["roi_attendu"], "bas": bas, "haut": haut,
            "verdict": verdict(len(par_match), bas, haut),
        })
    out = pd.DataFrame(lignes, columns=colonnes)
    ordre = _ORDRES.get(dimension)
    if ordre:
        rang = {c: i for i, c in enumerate(ordre)}
        return out.sort_values("categorie", key=lambda s: s.map(rang).fillna(99),
                               kind="stable").reset_index(drop=True)
    return out.sort_values("paris", ascending=False, kind="stable").reset_index(drop=True)


# ── Le temps ──────────────────────────────────────────────────────────


def par_jour(d: pd.DataFrame) -> pd.DataFrame:
    """Un jour par ligne : paris, mise, gain, attendu. Jours vides absents."""
    if d.empty:
        return pd.DataFrame(columns=["jour", "paris", "mise", "gain", "attendu"])
    g = d.groupby(d["quand"].dt.normalize())
    return g.agg(paris=("gain", "size"), mise=("mise", "sum"), gain=("gain", "sum"),
                 attendu=("attendu", "sum")).rename_axis("jour").reset_index()


def par_semaine(d: pd.DataFrame) -> pd.DataFrame:
    """Une semaine par ligne, du lundi au dimanche, semaines VIDES comprises :
    une periode sans pari doit se voir comme un trou, pas disparaitre."""
    if d.empty:
        return pd.DataFrame(columns=["semaine", "paris", "mise", "gain", "attendu"])
    debut = d["quand"].dt.normalize() - pd.to_timedelta(d["quand"].dt.weekday, unit="D")
    g = d.groupby(debut).agg(paris=("gain", "size"), mise=("mise", "sum"),
                             gain=("gain", "sum"), attendu=("attendu", "sum"))
    toutes = pd.date_range(g.index.min(), g.index.max(), freq="7D")
    return g.reindex(toutes, fill_value=0).rename_axis("semaine").reset_index()


def par_mois(d: pd.DataFrame) -> pd.DataFrame:
    if d.empty:
        return pd.DataFrame(columns=["mois", "paris", "mise", "gain", "attendu",
                                     "gagnes", "roi", "taux"])
    mois = d["quand"].dt.to_period("M").dt.to_timestamp()
    g = d.assign(gagne=d["gain"] > 0).groupby(mois).agg(
        paris=("gain", "size"), mise=("mise", "sum"), gain=("gain", "sum"),
        attendu=("attendu", "sum"), gagnes=("gagne", "sum"))
    g["roi"] = np.where(g["mise"] > 0, g["gain"] / g["mise"].replace(0, np.nan) * 100, np.nan)
    g["taux"] = g["gagnes"] / g["paris"] * 100
    return g.rename_axis("mois").reset_index()


def ruban_des_surfaces(d: pd.DataFrame) -> list[dict]:
    """La surface qui domine chaque semaine, les semaines voisines reunies.

    Le tennis se decoupe en surfaces, pas en trimestres : ce ruban dit OU
    dans la saison un gain ou une perte s'est fait. On prend la semaine et
    non le pari -- en juin, terre et gazon se jouent le meme jour, et un
    ruban pari par pari ne serait qu'un code-barres.
    """
    if d.empty or "Surface" not in d.columns:
        return []
    semaine = d["quand"].dt.normalize() - pd.to_timedelta(d["quand"].dt.weekday, unit="D")
    dominante = d.groupby(semaine)["Surface"].agg(lambda s: s.value_counts().index[0])
    rang = np.arange(len(d))
    bornes = pd.Series(rang).groupby(semaine.to_numpy()).agg(["min", "max"])
    morceaux: list[dict] = []
    for sem, surface in dominante.items():
        i0, i1 = int(bornes.loc[sem, "min"]), int(bornes.loc[sem, "max"])
        if morceaux and morceaux[-1]["surface"] == surface:
            morceaux[-1].update(i1=i1, fin=d["quand"].iloc[i1])
        else:
            morceaux.append({"surface": str(surface), "i0": i0, "i1": i1,
                             "debut": d["quand"].iloc[i0], "fin": d["quand"].iloc[i1]})
    return morceaux


def jour_de_saison(quand: pd.Series, saison) -> pd.Series:
    """Le nombre de jours depuis le 1er janvier de la saison.

    Negatif fin decembre : la base range les derniers jours de l'annee dans
    la saison suivante, et c'est bien la qu'elle commence.
    """
    return (quand - pd.Timestamp(int(saison), 1, 1)).dt.total_seconds() / 86400


# ── Le risque ─────────────────────────────────────────────────────────


def creux(d: pd.DataFrame) -> dict | None:
    """La pire baisse depuis un sommet, et celle d'aujourd'hui.

    Le sommet de depart est ZERO, pas le premier pari : une saison qui
    commence par perdre est deja en baisse.
    """
    if d.empty:
        return None
    cumul = d["gain"].cumsum().to_numpy()
    sommet = np.maximum.accumulate(np.maximum(cumul, 0.0))
    baisse = cumul - sommet
    i = int(np.argmin(baisse))
    if baisse[i] >= 0:
        return {"serie": baisse, "pire": 0.0, "actuel": float(baisse[-1]),
                "debut": None, "fond": None, "retour": None}
    avant = np.flatnonzero(baisse[:i] == 0)
    debut = d["quand"].iloc[int(avant[-1])] if len(avant) else d["quand"].iloc[0]
    apres = np.flatnonzero(baisse[i:] == 0)
    return {
        "serie": baisse, "pire": float(baisse[i]), "actuel": float(baisse[-1]),
        "debut": debut, "fond": d["quand"].iloc[i],
        "retour": d["quand"].iloc[i + int(apres[0])] if len(apres) else None,
    }


def suites(d: pd.DataFrame) -> pd.DataFrame:
    """Les suites de paris gagnes ou perdus, dans l'ordre."""
    if d.empty:
        return pd.DataFrame(columns=["gagnee", "longueur", "debut", "fin", "gain"])
    gagne = (d["gain"] > 0).to_numpy()
    numero = np.concatenate([[0], np.cumsum(gagne[1:] != gagne[:-1])])
    g = d.assign(_g=gagne).groupby(numero)
    return g.agg(gagnee=("_g", "first"), longueur=("_g", "size"),
                 debut=("quand", "first"), fin=("quand", "last"),
                 gain=("gain", "sum")).reset_index(drop=True)


def projection(d: pd.DataFrame, capital: float, mode: str, reglage, trajectoires: int,
               horizon: int, plancher: float = 0.0, plafond: float = 0.0,
               perte_max: float = 80.0, graine: int = 42) -> dict:
    """Rejoue au hasard les paris passes pour dessiner des suites possibles.

    `mode` : « fixe » (reglage = % du capital), « variable » (reglage =
    (min, max) en %), « kelly » (reglage = (fraction, plafond en %)).

    Les paris sont tires avec remise dans `d`. C'est donc l'avenir TEL QUE LE
    PASSE : si l'avantage disparait, la projection ne le saura pas.
    """
    t = d[d["Mise"] > 0]
    if mode == "kelly":
        t = t[(t["Cote"] > 1) & (t["Prédiction"] > 1)]
    if t.empty:
        return {}
    rng = np.random.default_rng(int(graine))
    rendement = (t["Gains net"] / t["Mise"]).to_numpy()
    if mode == "kelly":
        b = (t["Cote"] - 1).to_numpy()
        p = 1 / t["Prédiction"].to_numpy()
        fraction, borne = reglage
        part_pari = np.minimum(np.maximum((b * p - (1 - p)) / b, 0) * fraction, borne / 100)
    trajets = np.empty((trajectoires, horizon + 1))
    trajets[:, 0] = capital
    solde = np.full(trajectoires, float(capital))
    for k in range(1, horizon + 1):
        tirage = rng.integers(0, len(rendement), trajectoires)
        if mode == "kelly":
            part = part_pari[tirage]
        elif mode == "variable":
            part = rng.uniform(reglage[0], reglage[1], trajectoires) / 100
        else:
            part = reglage / 100
        mise = solde * part
        if plancher > 0:
            mise = np.maximum(mise, plancher)
        if plafond > 0:
            mise = np.minimum(mise, plafond)
        solde = solde + np.clip(mise, 0, solde) * rendement[tirage]
        trajets[:, k] = solde
    sommet = np.maximum.accumulate(trajets, axis=1)
    pire = ((sommet - trajets) / np.maximum(sommet, 1e-9)).max(axis=1) * 100
    seuil = capital * (1 - perte_max / 100)
    return {
        "trajets": trajets,
        "p5": np.percentile(trajets, 5, axis=0),
        "p50": np.percentile(trajets, 50, axis=0),
        "p95": np.percentile(trajets, 95, axis=0),
        "ruine": float((trajets.min(axis=1) <= seuil).mean() * 100),
        "baisse_mediane": float(np.median(pire)),
        "en_perte": float((trajets[:, -1] < capital).mean() * 100),
    }


# ── Le modele ─────────────────────────────────────────────────────────


def pour_le_modele(d: pd.DataFrame) -> pd.DataFrame:
    """Les paris dont on connait la cote et la prediction, avec les
    probabilites du modele et du marche."""
    t = d[(d["Cote"] > 1) & (d["Prédiction"] > 1)].copy()
    t["p_modele"] = 1 / t["Prédiction"]
    t["p_marche"] = 1 / t["Cote"]
    t["gagne"] = (t["gain"] > 0).astype(int)
    return t


def fiabilite(t: pd.DataFrame, paliers: int = 8) -> pd.DataFrame:
    """Par palier de probabilite annoncee : ce qui etait dit, ce qui est
    arrive, et la fourchette de ce qui est arrive."""
    colonnes = ["annonce", "observe", "bas", "haut", "paris"]
    if len(t) < paliers * 5:
        paliers = max(1, len(t) // 5)
    if t.empty or paliers < 2:
        return pd.DataFrame(columns=colonnes)
    groupes = pd.qcut(t["p_modele"], q=paliers, duplicates="drop")
    g = t.groupby(groupes, observed=True).agg(
        annonce=("p_modele", "mean"), observe=("gagne", "mean"), paris=("gagne", "size"))
    n, p, z = g["paris"], g["observe"], _Z90
    # Fourchette de Wilson : elle reste dans [0 ; 1] meme pour dix paris.
    centre = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    demi = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    g["bas"], g["haut"] = centre - demi, centre + demi
    return g.reset_index(drop=True)[colonnes]


def notes_du_modele(t: pd.DataFrame, paliers: int = 8) -> dict | None:
    """Brier, log loss et ECE du modele ; Brier et log loss du marche."""
    if t.empty:
        return None
    y = t["gagne"].to_numpy(float)

    def _brier(p):
        return float(np.mean((p - y) ** 2))

    def _logloss(p):
        p = np.clip(p, 1e-12, 1 - 1e-12)
        return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))

    pm, pk = t["p_modele"].to_numpy(), t["p_marche"].to_numpy()
    bacs = np.clip((pm * paliers).astype(int), 0, paliers - 1)
    ece = sum((bacs == b).mean() * abs(y[bacs == b].mean() - pm[bacs == b].mean())
              for b in np.unique(bacs))
    # Le modele contre le marche, pari par pari : l'ecart moyen, rapporte a ce
    # qu'il bougerait tout seul. En dessous de 1,64, on ne departage pas.
    ecarts = (pk - y) ** 2 - (pm - y) ** 2
    dispersion = float(ecarts.std(ddof=1)) / math.sqrt(len(t)) if len(t) > 1 else 0.0
    z = float(ecarts.mean()) / dispersion if dispersion > 0 else 0.0
    z_annonce = (y.mean() - pm.mean()) / max(math.sqrt((pm * (1 - pm)).mean() / len(t)), 1e-9)
    return {"contre_marche": "mieux" if z > _Z90 else "moins bien" if z < -_Z90 else "egal",
            "annonce_juste": bool(abs(z_annonce) < _Z90),
            "brier": _brier(pm), "brier_marche": _brier(pk),
            "logloss": _logloss(pm), "logloss_marche": _logloss(pk),
            "ece": float(ece), "annonce": float(pm.mean() * 100),
            "observe": float(y.mean() * 100), "paris": len(t)}


# ── Les joueurs ───────────────────────────────────────────────────────


def joueurs(d: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par joueur sur lequel on a parie, du plus joue au moins joue."""
    if d.empty:
        return pd.DataFrame(columns=["joueur", "circuit", "paris", "gagnes", "mise",
                                     "gain", "attendu", "roi", "taux", "cote", "dernier"])
    g = d.assign(gagne=d["gain"] > 0).groupby("player_bet").agg(
        circuit=("Compétition", "first"), paris=("gain", "size"),
        gagnes=("gagne", "sum"), mise=("mise", "sum"), gain=("gain", "sum"),
        attendu=("attendu", "sum"), cote=("Cote", "mean"), dernier=("quand", "max"))
    g["roi"] = g["gain"] / g["mise"].replace(0, np.nan) * 100
    g["taux"] = g["gagnes"] / g["paris"] * 100
    return (g.rename_axis("joueur").reset_index()
            .sort_values(["paris", "gain"], ascending=False, kind="stable")
            .reset_index(drop=True))
