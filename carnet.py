"""Le carnet OrbitX : ce que rapporte un lay, et quels marches le meritent.

Sans une ligne d'affichage : la page Streamlit (`vues/cotes.py`) et le nouveau
site (`web/serveur/donnees.py`) lisent ici le MEME calcul.
"""

from __future__ import annotations

import pandas as pd

from config import BOOKMAKER_MARGIN_FACTOR, MAX_PRED_BETABLE, MIN_PRED_BETABLE

AVANTAGE_MIN = 2.0
NIVEAUX = ("", "_1", "_2")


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
        prix = t[[f"{cote_}_lay{n}" for n in NIVEAUX]].apply(pd.to_numeric, errors="coerce")
        t[f"{cote_}_meilleur_lay"] = prix.min(axis=1)
        t[f"{cote_}_av"] = [avantage_du_lay(p, q) for p, q in
                            zip(t[f"{cote_}_meilleur_lay"], t[adverse])]
        adv = pd.to_numeric(t[adverse], errors="coerce")
        t[f"{cote_}_occasion"] = (pd.to_numeric(t[f"{cote_}_av"], errors="coerce") > AVANTAGE_MIN) \
            & adv.between(MIN_PRED_BETABLE, MAX_PRED_BETABLE)
    t["occasion"] = t["home_occasion"] | t["away_occasion"]
    return t.reset_index(drop=True)
