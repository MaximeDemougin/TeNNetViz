"""Les morceaux d'interface partages par les pages.

Chaque fonction rend du HTML ou le pose. Tout ce qui vient de la base passe
par `e()` : un nom de joueur porte des apostrophes, et rien n'interdit qu'un
nom de tournoi porte un chevron.
"""

from __future__ import annotations

import html
from contextlib import contextmanager

import pandas as pd
import streamlit as st

from affichage import argent, circuit, cote, pourcent, sens, tour


def e(texte) -> str:
    return html.escape("—" if texte is None or texte != texte else str(texte), quote=True)


def poser(morceau: str) -> None:
    st.html(morceau)


@contextmanager
def carte(cle: str, titre: str | None = None, note: str | None = None,
          pleine: bool = False):
    """Un panneau. La cle donne sa classe CSS, elle doit etre unique.

    `pleine` l'etire a la hauteur de sa colonne : deux panneaux voisins
    finissent alors sur la meme ligne.
    """
    with st.container(key=f"carte_{cle}", gap="small",
                      height="stretch" if pleine else "content"):
        if titre:
            poser(f"<div class='tn-titre'><b>{e(titre)}</b>"
                  f"<span>{e(note) if note else ''}</span></div>")
        yield


def tete(titre: str, sous_titre: str = "") -> None:
    st.markdown(f"# {titre}")
    if sous_titre:
        poser(f"<div class='tn-tete'><p>{e(sous_titre)}</p></div>")


def note(texte: str) -> None:
    poser(f"<p class='tn-note'>{e(texte)}</p>")


def vide(titre: str, quoi_faire: str = "") -> None:
    poser(f"<div class='tn-vide'><b>{e(titre)}</b>{e(quoi_faire)}</div>")


def rouleau(texte: str) -> str:
    """Un montant dont les chiffres roulent jusqu'a leur valeur.

    Le montant est aussi ecrit d'un bloc, hors de la vue : un lecteur d'ecran,
    une impression ou une recherche lisent « +876 € », pas dix chiffres.
    """
    bande = "".join(f"<em>{c}</em>" for c in range(10))
    morceaux, n = [], 0
    for c in texte:
        if c.isdigit():
            morceaux.append(f"<span class='case'><b>{c}</b><span class='bande' "
                            f"style='--d:{c};--n:{n}'>{bande}</span></span>")
            n += 1
        else:
            morceaux.append(f"<span class='fixe'>{e(c)}</span>")
    return (f"<span class='tn-lu'>{e(texte)}</span>"
            f"<span class='tn-rouleau' aria-hidden='true'>{''.join(morceaux)}</span>")


def mesure(libelle: str, valeur: str, detail: str = "", classe: str = "",
           heros: bool = False, aide: str = "") -> str:
    infobulle = f" title='{e(aide)}'" if aide else ""
    return (f"<div class='tn-mesure{' tn-heros' if heros else ''}'{infobulle}>"
            f"<span>{e(libelle)}</span><strong class='{classe}'>"
            f"{rouleau(valeur) if heros else e(valeur)}</strong>"
            f"<small>{detail}</small></div>")


def mesures(*blocs: str, nue: bool = False) -> None:
    poser(f"<div class='tn-mesures{' nue' if nue else ''}'>{''.join(blocs)}</div>")


def signe(valeur, texte: str) -> str:
    """Un montant colore selon son signe -- le signe est deja dans le texte."""
    nul = not any(c in "123456789" for c in texte)
    return f"<span class='{'' if nul else sens(valeur)}'>{e(texte)}</span>"


def camps(match: str, joueur: str) -> tuple[str, str]:
    """(joueur parie, adversaire) a partir de « A - B »."""
    a, _, b = str(match).partition(" - ")
    return (joueur, b if joueur == a else a) if b else (joueur or match, "")


def lien_flashscore(ident) -> str:
    return f"https://www.flashscore.fr/match/{ident}"


def fiche_pari(p: pd.Series, quand: str, unites: bool) -> str:
    """Un pari en cours : qui, quand, combien, et pourquoi."""
    a, _, b = str(p["Match"]).partition(" - ")
    rangs = "".join(
        f"<div class='choisi' data-mot='pari'><span>{e(n)}</span></div>"
        if n == p["player_bet"] else f"<div><span>{e(n)}</span></div>"
        for n in (a, b) if n)
    mise = 1.0 if unites else p["Mise"]
    gain = mise * (p["Cote"] - 1)
    av = (p["Cote"] / p["Prédiction"] - 1) * 100 if p["Prédiction"] else None
    return (
        f"<div class='tn-fiche'><div class='ligne'><span>{e(p.get('Tournoi'))}, "
        f"{e(tour(p.get('Round')).lower())}</span><span>{e(quand)}</span></div>"
        f"<div class='camps'>{rangs}</div><dl>"
        f"<div><dt>Mise</dt><dd>{argent(mise, None if unites else 2, unites=unites)}</dd></div>"
        f"<div><dt>Cote</dt><dd>{cote(p['Cote'])}</dd></div>"
        f"<div><dt>Cote juste</dt><dd>{cote(p['Prédiction'])}</dd></div>"
        f"<div><dt>Gain possible</dt><dd>{argent(gain, None if unites else 2, True, unites)}</dd></div>"
        f"</dl><div class='ligne'><span>{e(circuit(p.get('Compétition')))}, "
        f"{e(str(p.get('Surface') or '').lower())}</span>"
        f"<span>avantage estimé {signe(av, pourcent(av, 1, True))}</span></div></div>")
