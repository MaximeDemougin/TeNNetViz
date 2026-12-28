"""Est-ce que la machine tourne ? Les points a verifier, et leurs listes."""

from __future__ import annotations

import pandas as pd
import streamlit as st

import data
from affichage import circuit, nombre
from apparence.composants import carte, e, note, poser, vide
from apparence.tableaux import tableau
from calculs import preparer
from regles import points, retards
from session import maintenant, paris_en_cours, paris_regles


def sans_marche_en_tableau(brut: pd.DataFrame) -> pd.DataFrame:
    """Les matchs de l'heure sans marche, du plus recent au plus ancien.

    Le tri porte sur la DATE, avant toute mise en forme : la requete est un
    `UNION ALL` sans `ORDER BY`, et trier du texte « jj/mm » donnerait l'ordre
    alphabetique. Une date absente part en fin de liste.
    """
    t = brut.copy()
    t["Date"] = pd.to_datetime(t["tourney_date"], errors="coerce")
    t = t.sort_values("Date", ascending=False, kind="stable", na_position="last")
    return pd.DataFrame({
        "Date": t["Date"], "Match": t["winner_name"].astype(str) + " - " + t["loser_name"].astype(str),
        "Circuit": t["compet"].astype(str).str.title().map(circuit),
        "Tournoi": t["tourney_name"], "Identifiant": t["ID_MATCH"]}).reset_index(drop=True)


def afficher() -> None:
    m, en_cours = maintenant(), paris_en_cours()
    try:
        orphelins = data.load_future_matchs_missing_betfair(within_minutes=60)
    except Exception:
        orphelins = None
    try:
        dates = pd.to_datetime(data.load_future_matchs().get("tourney_date"), errors="coerce")
        proches = int((dates <= m + pd.Timedelta(hours=3)).sum())
    except Exception:
        proches = 0
    tous = points(preparer(paris_regles()), en_cours, m, st.session_state.get("bankroll_cached"),
                  None if orphelins is None else len(orphelins),
                  data.load_odds_latest_maj_time(), proches)
    with carte("sante", "État général", f"vérifié à {m:%H:%M}"):
        poser("<div class='tn-liste tn-points'>" + "".join(
            f"<div><u class='{p.niveau}'></u><span><b>{e(p.titre)}</b><p>{e(p.detail)}</p></span></div>"
            for p in tous) + "</div>")
    g, dr = st.columns(2, gap="medium")
    date = {"Date": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm")}
    with g, carte("retards", "Matchs passés, pas encore réglés"):
        r = retards(en_cours, m)
        if r.empty:
            vide("Aucun match en retard")
        else:
            t = r.assign(Attente=[f"{nombre(h)} h" for h in r["heures"]],
                         Circuit=r["Compétition"].map(circuit))
            tableau(t[["Date", "Match", "Circuit", "Attente"]], "t_retards", {}, colonnes=date)
    with dr, carte("orphelins", "Matchs dans l'heure sans marché OrbitX"):
        if orphelins is None:
            st.error("Base de données injoignable. Réessaie dans un instant.")
        elif orphelins.empty:
            vide("Tous les matchs de l'heure ont leur marché")
        else:
            tableau(sans_marche_en_tableau(orphelins), "t_orphelins", {}, colonnes=date)
            note("Le lien se cherche tout seul ; un match qui reste ici jusqu'au coup d'envoi "
                 "n'aura pas pu être parié.")
