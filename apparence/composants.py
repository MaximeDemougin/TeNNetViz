"""Les morceaux d'interface partages par les pages.

Chaque fonction rend du HTML ou le pose. Tout ce qui vient de la base passe
par `e()` : un nom de joueur porte des apostrophes, et rien n'interdit qu'un
nom de tournoi porte un chevron.
"""

from __future__ import annotations

import html
import re
from contextlib import contextmanager

import pandas as pd
import streamlit as st

from affichage import argent, cote, pourcent, sens, tour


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


def affiche(valeur: str, dessous: str, *cotes: tuple[str, str]) -> None:
    """Le grand chiffre peint sur le terrain, et trois petits en face."""
    autres = "".join(f"<div><dt>{e(n)}</dt><dd>{e(v)}</dd></div>" for n, v in cotes)
    poser(f"<div class='tn-affiche'><div><div class='geant'>{rouleau(valeur)}</div>"
          f"<span class='dessous'>{e(dessous)}</span></div><dl>{autres}</dl></div>")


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
           aide: str = "") -> str:
    infobulle = f" title='{e(aide)}'" if aide else ""
    return (f"<div class='tn-mesure'{infobulle}>"
            f"<span>{e(libelle)}</span><strong class='{classe}'>"
            f"{e(valeur)}</strong>"
            f"{f'<small>{detail}</small>' if detail else ''}</div>")


def mesures(*blocs: str) -> None:
    poser(f"<div class='tn-mesures'>{''.join(blocs)}</div>")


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


def _sets(score) -> list[tuple[str, str]]:
    """« 6-4 4-6 7-6 » -> [("6","4"), ("4","6"), ("7","6")]. Un score qu'on ne
    sait pas decouper (abandon, texte libre) rend une liste VIDE : il s'ecrit
    alors tel quel, plutot que d'etre range de travers."""
    sets = []
    for morceau in str(score or "").replace(",", " ").split():
        m = re.fullmatch(r"(\d{1,2})[-:](\d{1,2})(?:\(\d+\))?", morceau)
        if m is None:
            return []
        sets.append(m.groups())
    return sets


def tableau_de_score(match: str, score, joueur: str = "") -> str:
    """Un match comme au bord du court : deux lignes, les sets en colonnes, la
    balle devant NOTRE joueur."""
    a, _, b = str(match).partition(" - ")
    sets = _sets(score)
    rangs = []
    for k, nom in enumerate((a, b)):
        if not nom:
            continue
        cases = "".join(f"<i class='{'set' if int(s[k]) > int(s[1 - k]) else ''}'>{s[k]}</i>"
                        for s in sets)
        if not sets and k == 0 and score:
            cases = f"<span>{e(score)}</span>"
        rangs.append(f"<div class='rang{' choisi' if nom == joueur else ''}'>"
                     f"<span class='qui'>{e(nom)}</span>{cases}</div>")
    return f"<div class='tn-score'>{''.join(rangs)}</div>"


def forme(d: pd.DataFrame, n: int = 40) -> str:
    """Les derniers paris, un trait chacun : au-dessus s'il a gagne, en
    dessous sinon, haut comme le montant."""
    v = d.tail(n)
    if v.empty:
        return ""
    borne = max(float(v["gain"].abs().quantile(.95)), 1e-9)
    traits = "".join(
        f"<span class='{'haut' if g >= 0 else 'sous'}' title='{e(m)}, {argent(g, signe=True)}'>"
        f"<u style='height:{max(4.0, min(1.0, abs(g) / borne) * 50):.0f}%'></u></span>"
        for m, g in zip(v["Match"], v["gain"]))
    # Les places vides restent a gauche : trois paris font trois traits, pas
    # trois paves.
    traits = "<span></span>" * (n - len(v)) + traits
    gagnes = int((v["gain"] > 0).sum())
    return (f"<div class='tn-forme' role='img' aria-label='{gagnes} gagnés sur les "
            f"{len(v)} derniers paris'>{traits}</div>")


#: Un avantage de 20 % remplit la barre : au-dela, on ne lit plus une
#: difference, on lit « enorme ».
_AVANTAGE_PLEIN = 20.0


def avantage(valeur) -> str:
    """Une barre et son chiffre."""
    if valeur is None or valeur != valeur:
        return ""
    part = min(abs(valeur) / _AVANTAGE_PLEIN, 1) * 100
    return (f"<div class='tn-avantage' title='Avantage estimé par le modèle'><div class='piste'>"
            f"<u class='{'' if valeur >= 0 else 'sous'}' style='width:{part:.0f}%'></u></div>"
            f"{signe(valeur, pourcent(valeur, 1, True)).replace('span', 'b')}</div>")


def fiche_pari(p: pd.Series, quand: str, unites: bool) -> str:
    """Un pari en cours : qui, quand, a quelle cote, avec quel avantage."""
    a, _, b = str(p["Match"]).partition(" - ")
    rangs = "".join(
        f"<div class='choisi'><span>{e(n)}</span><b>{cote(p['Cote'])}</b></div>"
        if n == p["player_bet"] else f"<div><span>{e(n)}</span></div>"
        for n in (a, b) if n)
    mise = 1.0 if unites else p["Mise"]
    gain = mise * (p["Cote"] - 1)
    av = (p["Cote"] / p["Prédiction"] - 1) * 100 if p["Prédiction"] else None
    return (
        f"<div class='tn-fiche'><div class='ligne'><span>{e(p.get('Tournoi'))}, "
        f"{e(tour(p.get('Round')).lower())}</span><span class='heure'>{e(quand)}</span></div>"
        f"<div class='camps'>{rangs}</div>{avantage(av)}"
        f"<div class='somme'><span>Mise <b>{argent(mise, None if unites else 2, unites=unites)}</b></span>"
        f"<span>Gain possible <b>{argent(gain, None if unites else 2, True, unites)}</b></span></div></div>")
