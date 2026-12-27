"""Les options d'affichage, et la SEULE facon d'ecrire un montant.

Deux reglages valent pour tout le site :

- l'unite : euros, ou « unites » (chaque pari vaut 1, quelle que soit la
  mise). L'unite existait sur le seul tableau de bord ; elle vaut partout.
- la presentation : pour montrer le site a quelqu'un. Aucun montant en
  euros, ni nom de compte, ni bankroll, ni page technique. Elle impose
  l'unite : ce n'est pas une preference, c'est une garantie.

Un montant passe TOUJOURS par `argent()`. Un « € » ecrit a la main dans une
page echapperait au mode presentation -- `tests/test_presentation.py` ouvre
chaque vue et refuse d'y trouver un seul euro.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

CLE_UNITE = "pref_unite"
CLE_PRESENTATION = "pref_presentation"
EUROS, UNITES = "Euros", "Unités"

#: Espace insecable : separe les milliers et l'unite sans jamais couper la ligne.
#: Pas l'espace FINE (U+202F) : la police du site ne l'a pas, et le navigateur
#: la remplacait par une espace presque nulle -- « 141€ ».
FINE = "\u00a0"
MOINS = "\u2212"


def presentation() -> bool:
    return bool(st.session_state.get(CLE_PRESENTATION, False))


def en_unites() -> bool:
    return presentation() or st.session_state.get(CLE_UNITE) == UNITES


def _nombre(valeur) -> float | None:
    try:
        v = float(valeur)
    except (TypeError, ValueError):
        return None
    return None if v != v else v


def nombre(valeur, decimales: int = 0, signe: bool = False) -> str:
    """Un nombre a la francaise : « −1 234,5 ». « — » s'il n'y en a pas."""
    v = _nombre(valeur)
    if v is None:
        return "—"
    texte = f"{abs(v):,.{decimales}f}".replace(",", FINE).replace(".", ",")
    nul = not any(c in "123456789" for c in texte)
    if v < 0 and not nul:
        return MOINS + texte
    return ("+" + texte) if signe and not nul else texte


def argent(valeur, decimales: int | None = None, signe: bool = False,
           unites: bool | None = None) -> str:
    """Un montant dans l'unite choisie : « +1 234 € » ou « +12,3 u »."""
    if _nombre(valeur) is None:
        return "—"
    u = en_unites() if unites is None else unites
    if u:
        return f"{nombre(valeur, 1 if decimales is None else decimales, signe)}{FINE}u"
    return f"{nombre(valeur, 0 if decimales is None else decimales, signe)}{FINE}€"


def pourcent(valeur, decimales: int = 1, signe: bool = False) -> str:
    if _nombre(valeur) is None:
        return "—"
    return f"{nombre(valeur, decimales, signe)}{FINE}%"


def cote(valeur) -> str:
    """Une cote garde le POINT : c'est ainsi que l'exchange les ecrit."""
    v = _nombre(valeur)
    return "—" if v is None else f"{v:.2f}"


def sens(valeur) -> str:
    """La classe CSS d'un montant signe."""
    v = _nombre(valeur)
    return "" if v is None or v == 0 else ("gain" if v > 0 else "perte")


_JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
_MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
         "septembre", "octobre", "novembre", "décembre")
MOIS_COURTS = ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août",
               "sept.", "oct.", "nov.", "déc.")


def date_longue(instant) -> str:
    t = pd.Timestamp(instant)
    return f"{_JOURS[t.weekday()]} {t.day} {_MOIS[t.month - 1]}"


def date_courte(instant, annee: bool = False) -> str:
    t = pd.to_datetime(instant, errors="coerce")
    if pd.isna(t):
        return "—"
    return f"{t.day} {MOIS_COURTS[t.month - 1]}" + (f" {t.year}" if annee else "")


def nom_du_mois(mois: int) -> str:
    return _MOIS[mois - 1].capitalize()


def pluriel(n: int, mot: str, au_pluriel: str | None = None) -> str:
    """« 1 pari », « 12 paris »."""
    return f"{nombre(n)} {mot if abs(n) < 2 else (au_pluriel or mot + 's')}"


def tour(valeur) -> str:
    """« 16emes de finale » -> « 16es de finale »."""
    return str(valeur or "").replace("emes de finale", "es de finale")


#: Le circuit, tel qu'il s'affiche. La base rend « Atp », « Wta ».
def circuit(valeur) -> str:
    v = str(valeur or "")
    return v.upper() if v.lower() in {"atp", "wta"} else v
