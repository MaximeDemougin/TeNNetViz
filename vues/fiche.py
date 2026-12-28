"""La fenetre d'un pari : le pari, l'avis du modele, les cotes, les features."""

from __future__ import annotations

import pandas as pd
import streamlit as st

import data
from affichage import argent, circuit, cote, date_courte, en_unites, pourcent, presentation, tour
from apparence.composants import e, lien_flashscore, mesure, mesures, note, poser, signe
from apparence.tableaux import tableau
from utils import to_csv_bytes


def _identifiant(valeur):
    """505311.0 -> « 505311 » ; None, NaN et vide -> None."""
    if valeur is None or (isinstance(valeur, float) and valeur != valeur):
        return None
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)
    texte = str(valeur).strip()
    return None if texte.lower() in {"", "nan", "none", "<na>"} else texte


def cle_features(ligne) -> str | None:
    """Les doubles se cherchent par ID_MATCH, les simples par ID_TENNET."""
    double = str(ligne.get("Compétition") or "").strip().lower() == "doubles"
    return _identifiant(ligne.get("ID_MATCH" if double else "ID_TENNET"))


def paires(ligne: pd.Series) -> pd.DataFrame:
    """Les colonnes `winner_x` / `loser_x` mises face a face."""
    par_nom = {str(c).lower(): c for c in ligne.index}
    out = []
    for bas, col in par_nom.items():
        if bas.startswith("winner_") and f"loser_{bas[7:]}" in par_nom:
            a = pd.to_numeric(ligne[col], errors="coerce")
            b = pd.to_numeric(ligne[par_nom[f"loser_{bas[7:]}"]], errors="coerce")
            out.append({"Mesure": bas[7:], "Joueur 1": a, "Joueur 2": b, "Écart": a - b})
    return pd.DataFrame(out, columns=["Mesure", "Joueur 1", "Joueur 2", "Écart"])


def _face_a_face(titre: str, df, colonnes) -> None:
    if df is None or df.empty:
        return
    ligne = df.iloc[0]
    rangs = [(nom, ligne.get(a), ligne.get(b)) for nom, a, b in colonnes
             if a in ligne.index and b in ligne.index]
    if not rangs:
        return
    corps = "".join(f"<div class='rang'><span>{e(n)}</span><b></b><b>{cote(a)}</b>"
                    f"<b>{cote(b)}</b></div>" for n, a, b in rangs)
    poser(f"<div class='tn-titre'><b>{e(titre)}</b></div><div class='tn-duel'>{corps}</div>")


@st.dialog("Détail du match", width="large")
def ouvrir(ligne: pd.Series) -> None:
    ident = _identifiant(ligne.get("ID_MATCH"))
    match = str(ligne.get("Match") or "")
    notre = str(ligne.get("player_bet") or "")
    noms = " <span class='contre'>contre</span> ".join(
        ("<i class='balle'></i>" if n == notre else "") + e(n) for n in match.split(" - "))
    poser(f"<div class='tn-duo' role='heading' aria-level='3'>{noms}</div>")
    note(", ".join(str(v) for v in (
        circuit(ligne.get("Compétition")), ligne.get("Tournoi"), tour(ligne.get("Round")),
        ligne.get("Surface"), date_courte(ligne.get("Date"), annee=True)) if v))
    if "player_bet" in ligne.index and pd.notna(ligne.get("Cote")):
        u = en_unites()
        base = ligne["Mise"] if u and ligne["Mise"] else 1.0
        d = 1 if u else 2
        av = (ligne["Cote"] / ligne["Prédiction"] - 1) * 100
        regle = bool(ligne.get("Score"))
        gain = ligne["Gains net"] / base if regle else ligne["Mise"] * (ligne["Cote"] - 1) / base
        mesures(
            *([mesure("Score", str(ligne["Score"]))] if regle else []),
            mesure("Mise", argent(ligne["Mise"] / base, d)),
            mesure("Cote", cote(ligne["Cote"]), f"juste : {cote(ligne['Prédiction'])}"),
            mesure("Résultat" if regle else "Gain possible", argent(gain, d, True),
                   f"avantage estimé {signe(av, pourcent(av, 1, True))}",
                   ("gain" if gain > 0 else "perte") if regle else ""),
        )
    if ident:
        st.link_button("Voir sur Flashscore", lien_flashscore(ident))
    predictions, cotes = data.load_match_predictions(ident), data.load_match_odds(ident)
    g, dr = st.columns(2, gap="large")
    with g:
        _face_a_face("Cote juste selon le modèle", predictions,
                     [("Retenue", "pred_w_used", "pred_l_used"), ("Brute", "pred_w", "pred_l")])
    with dr:
        _face_a_face("Cotes du marché", cotes, [("Moyenne", "AvgW", "AvgL"),
                                                ("Meilleure", "MaxW", "MaxL")])
    cle = cle_features(ligne)
    f = data.load_match_features(cle, str(ligne.get("Compétition") or "")) if cle else None
    if f is None or f.empty:
        note("Le modèle n'a rien enregistré pour ce match.")
        return
    t = paires(f.iloc[0])
    st.markdown("#### Ce que le modèle a regardé")
    cherche = st.text_input("Chercher une mesure", key=f"cherche_{ident}")
    if cherche:
        t = t[t["Mesure"].str.contains(cherche, case=False, regex=False)]
    tableau(t, f"features_{ident}", dict.fromkeys(("Joueur 1", "Joueur 2", "Écart"), "libre"),
            colorer=("Écart",), hauteur=360)
    if not presentation():
        st.download_button("Exporter en CSV", to_csv_bytes(t), f"features_{ident}.csv",
                           "text/csv", key=f"features_csv_{ident}", icon=":material/download:")


# ── Qui ouvre la fenetre, et quand ────────────────────────────────────
#
# Une fenetre ouverte DEPUIS une zone qui s'actualise toute seule se referme a
# l'actualisation suivante : la zone se redessine, et ne redemande pas la
# fenetre. On note donc la demande, et c'est la page entiere qui ouvre.


def demander(ligne: pd.Series) -> None:
    st.session_state["fiche_demandee"] = ligne
    st.rerun()


def ouvrir_si_demandee() -> None:
    """A appeler en FIN de page, hors de toute zone actualisee."""
    ligne = st.session_state.pop("fiche_demandee", None)
    if ligne is not None:
        ouvrir(ligne)


def au_choix(ligne: pd.Series | None, source: str, choix) -> None:
    """Ouvre la fiche d'une ligne cochee ou d'un point clique, UNE fois.

    La case reste cochee une fois la fenetre refermee : sans cette memoire,
    le moindre reglage change ensuite la rouvrirait.
    """
    choix = None if ligne is None else choix
    if choix == st.session_state.get(f"fiche_{source}"):
        return
    st.session_state[f"fiche_{source}"] = choix
    if ligne is not None:
        demander(ligne)
