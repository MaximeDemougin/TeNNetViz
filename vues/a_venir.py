"""Les matchs a venir, et ce que le modele en pense."""

from __future__ import annotations

import pandas as pd
import streamlit as st

import data
from affichage import circuit, cote, nombre, pourcent, tour
from apparence.composants import e, mesure, mesures, poser, signe, vide
from apparence.tableaux import tableau
from occasions import AVANTAGE_MIN, avantage, occasions, preparer  # noqa: F401
from regles import quand
from session import maintenant
from vues import fiche

HORIZONS = {"3 h": 3, "12 h": 12, "24 h": 24, "Tout": None}
_CARTES_MAX = 60


def _duel(r: dict, m) -> str:
    rangs = "".join(
        f"<div class='rang{' occasion' if c['occasion'] else ''}'><span>{e(c['nom'])}</span>"
        f"<span>{cote(c['prix'])}</span><span>{cote(c['juste'])}</span>"
        f"<span>{signe(c['avantage'], pourcent(c['avantage'], 1, True))}</span></div>"
        for c in (r["a"], r["b"]))
    source = "prix OrbitX" if r["a"]["exchange"] else "prix bookmakers"
    maj = pd.to_datetime(r["maj"], errors="coerce")
    vu = "" if pd.isna(maj) else f" à {maj:%H:%M}"
    return (f"<div class='tn-fiche'><div class='ligne'><span>{e(tour(r['Round']).lower())}</span>"
            f"<span>{e(quand(r['Date'], m))}</span></div><div class='tn-duel'>"
            "<div class='rang tete'><span></span><span>cote</span><span>juste</span>"
            f"<span>avantage</span></div>{rangs}</div>"
            f"<div class='ligne'><span>{source}{vu}</span></div></div>")


def afficher() -> None:
    try:
        brut = data.load_future_matchs()
    except Exception:
        st.error("Base de données injoignable. Réessaie dans un instant.")
        return
    if brut is None or brut.empty:
        vide("Aucun match à venir",
             "Les matchs apparaissent dès qu'ils ont des cotes et une prédiction.")
        return
    t, m = preparer(brut), maintenant()
    with st.container(horizontal=True, vertical_alignment="center"):
        st.session_state.setdefault("pref_av_quoi", "Occasions")
        quoi = st.segmented_control("Quoi", ["Occasions", "Tous les matchs"], key="pref_av_quoi",
                                    label_visibility="collapsed") or "Occasions"
        st.session_state.setdefault("pref_av_horizon", "Tout")
        horizon = HORIZONS.get(st.segmented_control(
            "Dans les", list(HORIZONS), key="pref_av_horizon", label_visibility="collapsed"))
        presents = [c for c in ("Atp", "Wta", "Doubles") if c in set(t["Compétition"])]
        choix = st.pills("Circuit", presents, selection_mode="multi", key="pref_av_circuit",
                         format_func=circuit, label_visibility="collapsed") if len(presents) > 1 else []
        st.session_state.setdefault("pref_av_mode", "Cartes")
        mode = st.segmented_control("Affichage", ["Cartes", "Tableau"], key="pref_av_mode",
                                    label_visibility="collapsed") or "Cartes"
    if horizon:
        t = t[t["Date"] <= m + pd.Timedelta(hours=horizon)]
    if choix:
        t = t[t["Compétition"].isin(choix)]
    n_occ = int(t["occasion"].sum()) if len(t) else 0
    mesures(
        mesure("Matchs à venir", nombre(len(t))),
        mesure("Avec une occasion", nombre(n_occ),
               f"avantage de plus de {nombre(AVANTAGE_MIN)} %, commission payée"),
        mesure("Meilleur avantage", pourcent(t.loc[t["occasion"], "meilleur"].max(), 1, True)
               if n_occ else "—"),
        mesure("Prochain match", quand(t["Date"].min(), m) if len(t) else "—"),
    )
    vus = t[t["occasion"]] if quoi == "Occasions" else t
    if vus.empty:
        vide("Aucune occasion en ce moment" if quoi == "Occasions" else "Aucun match ne correspond",
             "Passe sur « Tous les matchs » pour voir les prix et l'avis du modèle."
             if quoi == "Occasions" else "Élargis l'horizon ou les circuits.")
        return
    if mode == "Tableau":
        _tableau(vus)
        return
    # Un tournoi se place a l'heure de son premier match et ne s'annonce
    # qu'une fois : on lit les cartes dans l'ordre ou on va jouer.
    montres = vus.head(_CARTES_MAX)
    # Hommes, femmes et doubles d'un meme tournoi restent separes.
    cles = ["Tournoi", "Compétition"]
    ordre = montres.groupby(cles, sort=False)["Date"].min().sort_values(kind="stable").index
    for tournoi, compet in ordre:
        lot = montres[(montres["Tournoi"] == tournoi) & (montres["Compétition"] == compet)]
        r0 = lot.iloc[0]
        st.markdown(f"#### {tournoi}, {circuit(compet)}, {r0['Surface'].lower()}")
        colonnes = st.columns(3, gap="small")
        for k, (i, r) in enumerate(lot.iterrows()):
            with colonnes[k % 3], st.container(key=f"carte_avenir_{i}", gap="small"):
                poser(_duel(r.to_dict(), m))
                with st.container(horizontal=True):
                    if st.button("Voir le détail", key=f"av_{r['ID_MATCH']}_{i}", type="tertiary"):
                        fiche.demander(r.drop(["a", "b"]))
                    if r["lien"]:
                        st.link_button("Cotes", r["lien"], type="tertiary")
    if len(vus) > _CARTES_MAX:
        st.caption(f"{_CARTES_MAX} matchs montrés sur {len(vus)} : passe en tableau pour tout voir.")


def _tableau(vus: pd.DataFrame) -> None:
    """Du plus recent au plus ancien, comme tous les tableaux dates du site."""
    v = vus.sort_values("Date", ascending=False, kind="stable", na_position="last")
    t = pd.DataFrame({
        "Date": v["Date"], "Match": v["Match"], "Circuit": v["Compétition"].map(circuit),
        "Tournoi": v["Tournoi"], "Tour": v["Round"].map(tour), "Surface": v["Surface"],
        **{f"{libelle} {n}": [c[cle] for c in v[camp]]
           for n, camp in ((1, "a"), (2, "b"))
           for libelle, cle in (("Cote", "prix"), ("Juste", "juste"), ("Avantage", "avantage"))},
        "Occasion": ["oui" if o else "" for o in v["occasion"]],
    }).reset_index(drop=True)
    i = tableau(t, "t_a_venir", {
        **{f"{c} {n}": "cote" for c in ("Cote", "Juste") for n in (1, 2)},
        "Avantage 1": "pourcent", "Avantage 2": "pourcent"},
        colorer=("Avantage 1", "Avantage 2"), selection=True, export="matchs_a_venir.csv",
        colonnes={"Date": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm")})
    fiche.au_choix(None if i is None else v.iloc[i].drop(["a", "b"]), "a_venir", i)
