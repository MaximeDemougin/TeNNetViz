"""Le carnet OrbitX des matchs suivis, tel que le flux le recoit."""

from __future__ import annotations

import pandas as pd
import streamlit as st

import data
from affichage import circuit, cote, nombre, pourcent
from apparence.composants import e, mesure, mesures, poser, signe, vide
from apparence.tableaux import tableau
from config import BOOKMAKER_MARGIN_FACTOR, CADENCE, MAX_PRED_BETABLE, MIN_PRED_BETABLE
from regles import quand
from session import maintenant

ORBITX = "https://www.orbitxch.com/customer/sport/2/market/{}"
AVANTAGE_MIN = 2.0
_NIVEAUX = ("", "_1", "_2")


def avantage_du_lay(prix, juste_adverse) -> float | None:
    """Ce que rapporte un lay a `prix`, en % de la somme risquee.

    La formule est celle du robot (`ev_lay_liab`, TeNNetPy,
    `Prod/Bet_auto/utils/bet_candidates.py`) : `juste_adverse` est la cote
    juste de l'ADVERSAIRE du joueur laye, car layer un joueur revient a
    parier sur l'autre.

    L'ancienne page affichait « EV Lay » a partir du prix BACK et de la cote
    du joueur lui-meme : un autre calcul, et un voyant « BET » qui ne disait
    pas ce que le robot ferait.
    """
    o, q = pd.to_numeric(prix, errors="coerce"), pd.to_numeric(juste_adverse, errors="coerce")
    if not (o > 1 and q > 1):
        return None
    p = 1 - 1 / q
    return float(((1 - p) * BOOKMAKER_MARGIN_FACTOR - p * (o - 1)) / (o - 1) * 100)


def preparer(brut: pd.DataFrame, m) -> pd.DataFrame:
    t = brut.copy()
    if "match_settled" in t.columns:
        t = t[pd.to_numeric(t["match_settled"], errors="coerce").fillna(0) == 0]
    t["tourney_date"] = pd.to_datetime(t["tourney_date"], errors="coerce")
    t["updated_at"] = pd.to_datetime(t["updated_at"], errors="coerce")
    en_jeu = pd.to_numeric(t.get("inplay"), errors="coerce").fillna(0) == 1
    t["commence"] = en_jeu | (t["tourney_date"].notna() & (t["tourney_date"] <= m))
    for cote_, adverse in (("home", "pred_l_used"), ("away", "pred_w_used")):
        prix = t[[f"{cote_}_lay{n}" for n in _NIVEAUX]].apply(pd.to_numeric, errors="coerce")
        t[f"{cote_}_meilleur_lay"] = prix.min(axis=1)
        t[f"{cote_}_av"] = [avantage_du_lay(p, q) for p, q in
                            zip(t[f"{cote_}_meilleur_lay"], t[adverse])]
        adv = pd.to_numeric(t[adverse], errors="coerce")
        t[f"{cote_}_occasion"] = (pd.to_numeric(t[f"{cote_}_av"], errors="coerce") > AVANTAGE_MIN) \
            & adv.between(MIN_PRED_BETABLE, MAX_PRED_BETABLE)
    t["occasion"] = t["home_occasion"] | t["away_occasion"]
    return t.reset_index(drop=True)


def _taille(v) -> str:
    v = pd.to_numeric(v, errors="coerce")
    if not v > 0:
        return ""
    return f"{nombre(v / 1000, 1)} k" if v >= 1000 else nombre(v)


def _case(r, camp, sens, n) -> str:
    loin = " loin" if n else ""
    return (f"<span class='prix {sens}{loin}'>{cote(r.get(f'{camp}_{sens}{n}'))}"
            f"<i>{_taille(r.get(f'{camp}_{sens}{n}_size'))}&nbsp;</i></span>")


def _carnet(r: dict, m) -> str:
    rangs = ""
    for camp, nom in (("home", r["winner_name"]), ("away", r["loser_name"])):
        cases = "".join(_case(r, camp, "back", n) for n in reversed(_NIVEAUX))
        cases += "".join(_case(r, camp, "lay", n) for n in _NIVEAUX)
        av = r[f"{camp}_av"]
        rangs += (f"<div class='rang'><b>{e(nom)}</b>{cases}"
                  f"<span class='ev'>{signe(av, pourcent(av, 1, True))}</span></div>")
    maj = r["updated_at"]
    age = "" if pd.isna(maj) else f"mis à jour à {maj:%H:%M:%S}"
    lien = f"<a href='{ORBITX.format(e(r['ID_MARKET']))}' target='_blank' rel='noopener' " \
           "style='color:inherit'>OrbitX</a>" if r.get("ID_MARKET") else ""
    return (f"<div class='tn-fiche'><div class='ligne'><span>{e(circuit(str(r['compet']).title()))}, "
            f"{e(r['tourney_name'])}</span><span>{e(quand(r['tourney_date'], m))}</span></div>"
            "<div class='tn-carnet'><div class='rang tete'><span></span>"
            "<span class='loin'>back</span><span class='loin'>back</span><span>back</span>"
            "<span>lay</span><span class='loin'>lay</span><span class='loin'>lay</span>"
            f"<span>si lay</span></div>{rangs}</div>"
            f"<div class='ligne'><span>juste : {cote(r['pred_w_used'])} et {cote(r['pred_l_used'])}"
            f"</span><span>{age} {lien}</span></div></div>")


@st.fragment(run_every=CADENCE)
def afficher() -> None:
    m = maintenant()
    try:
        brut = data.load_ws_odds_monitor()
    except Exception:
        st.error("Base de données injoignable. Réessaie dans un instant.")
        return
    if brut is None or brut.empty:
        vide("Aucun marché suivi", "Le flux OrbitX n'a aucun match à venir ou en cours.")
        return
    t = preparer(brut, m)
    with st.container(horizontal=True, vertical_alignment="center"):
        st.session_state.setdefault("pref_ws_quoi", "Avant match")
        quoi = st.segmented_control("Quoi", ["Avant match", "Commencés", "Tous"],
                                    key="pref_ws_quoi", label_visibility="collapsed")
        seules = st.toggle("Occasions seulement", key="pref_ws_occasions")
        st.session_state.setdefault("pref_ws_mode", "Carnets")
        mode = st.segmented_control("Affichage", ["Carnets", "Tableau"], key="pref_ws_mode",
                                    label_visibility="collapsed")
        cherche = st.text_input("Chercher", placeholder="Joueur, tournoi ou marché", width=260,
                                label_visibility="collapsed")
    if quoi in ("Avant match", "Commencés"):
        t = t[t["commence"] == (quoi == "Commencés")]
    if seules:
        t = t[t["occasion"]]
    if cherche:
        texte = t[["winner_name", "loser_name", "tourney_name", "ID_MARKET"]].astype(str).agg(
            " ".join, axis=1)
        t = t[texte.str.contains(cherche.strip(), case=False, regex=False)]
    age = (m - t["updated_at"].max()).total_seconds() if len(t) else None
    mesures(
        mesure("Marchés suivis", nombre(len(t))),
        mesure("Avec une occasion au lay", nombre(int(t["occasion"].sum()) if len(t) else 0),
               f"plus de {nombre(AVANTAGE_MIN)} %, commission payée"),
        mesure("Dernier prix reçu", "—" if age is None or age != age else
               f"il y a {nombre(max(age, 0))} s" if age < 120 else f"il y a {nombre(age // 60)} min"),
    )
    if t.empty:
        vide("Aucun marché ne correspond", "Change le filtre ou efface la recherche.")
        return
    if mode == "Tableau":
        v = pd.DataFrame({
            "Mis à jour": t["updated_at"], "Début": t["tourney_date"],
            "Match": t["winner_name"].astype(str) + " - " + t["loser_name"].astype(str),
            "Circuit": [circuit(str(c).title()) for c in t["compet"]], "Tournoi": t["tourney_name"],
            "Back 1": t["home_back"], "Lay 1": t["home_lay"], "Si lay 1": t["home_av"],
            "Back 2": t["away_back"], "Lay 2": t["away_lay"], "Si lay 2": t["away_av"],
            "Mises à jour": t["n_updates"], "Marché": t["ID_MARKET"]})
        v = v.sort_values("Mis à jour", ascending=False, kind="stable", na_position="last")
        tableau(v, "t_ws", {**{f"{c} {n}": "cote" for c in ("Back", "Lay") for n in (1, 2)},
                            "Si lay 1": "pourcent", "Si lay 2": "pourcent",
                            "Mises à jour": "nombre"}, colorer=("Si lay 1", "Si lay 2"),
                export="cotes_orbitx.csv",
                colonnes={"Mis à jour": st.column_config.DatetimeColumn(format="HH:mm:ss"),
                          "Début": st.column_config.DatetimeColumn(format="DD/MM HH:mm")})
        return
    colonnes = st.columns(2, gap="small")
    for k, r in enumerate(t.sort_values("tourney_date", kind="stable").to_dict("records")[:40]):
        with colonnes[k % 2], st.container(key=f"carte_ws_{k}"):
            poser(_carnet(r, m))
    if len(t) > 40:
        st.caption(f"40 carnets montrés sur {len(t)} : passe en tableau pour tout voir.")
