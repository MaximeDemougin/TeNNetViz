"""Les ordres de vente qui attendent preneur, relus dans le journal du robot.

Aucune table ne les garde : `Bet` ne connait que les paris pris. Mais le robot ecrit
chaque ordre pose, deplace, retire, et ce qu'il relit chez OrbitX (« en_cours=… »).
On rejoue ces lignes. Le robot n'est pas touche, OrbitX n'est pas interroge.

Un ordre vendu a la cote c pour une mise m : on gagne m si le joueur perd, on perd
m x (c - 1) s'il gagne.
"""

from __future__ import annotations

import re

#: Ce que `grep` garde du journal : rien d'autre n'est lu, ni envoye par le reseau.
MOTIF = (r"Canceling bet|Bet INSERT|API (place|edit|cancel)_bet|Ordre retir|→ [^ ]+ .*Lay @|🎾 \[|🔄 Update|en_cours=|went inPlay|Pas de matchs")
#: Sous ce reste, en euros, l'ordre est pris.
POUSSIERE = 0.5

_L = re.compile(r"^(?:\d\d/\d\d/\d{4} )?(\d\d:\d\d):\d\d - (?:\w+ - )?(.*)$")
_MATCH = re.compile(r"🎾 \[(\w+)\] (.+?) vs (.+?) \| Δt=(-?\d+)m")
_COTE = re.compile(r"^ *([HA]) .*Lay @")
_POSE = re.compile(r"API place_bet OK — market=(\S+) sel=(\d+) @([\d.]+) size=([\d.]+) side=LAY")
_DEPLACE = re.compile(r"API edit_bet OK.* — offer=(\d+) @([\d.]+) size=([\d.]+)")
_VERS = re.compile(r"🔄 Update (\w+) ([HA]) ")
_VISE = re.compile(r"Canceling bet (\d+): (?:No value on (home|away) lay - ID_MATCH: (\w+)|Market (\S+) )")
_ATTEINT = re.compile(r"Ordre retiré \[(\w+)\].* : [\d.]+@([\d.]+) \(offre (\d+)\)")
_RETIRE = re.compile(r"API cancel_bet(?: OK.* — offer=| |: offer )(\d+)")
_PRIS = re.compile(r"Bet INSERT — ref=(\d+) ID_MATCH=(\w+) bet=([01]) .*lay @([\d.]+) .*liab=([\d.]+)")
_VU = re.compile(r"\[(\w+)\] \| .*en_cours=")
_VU_COTE = re.compile(r"([HA]): liab=\S+ matché=\S+ en_cours=([\d.]+)@([\d.]+)")
_COMMENCE = re.compile(r"market (\S+) went inPlay")
_SITE = re.compile(r"Ordre retiré par le site.*market=(\S+)")


def rejouer(lignes, voir=None) -> tuple[list[dict], dict | None]:
    """(les ordres encore ouverts, le dernier qui s'est ferme). `lignes` : du plus
    ancien au plus recent. `voir(heure, ouverts)`, apres chaque ligne, sert aux tests."""
    ouverts: dict[tuple[str, str], dict] = {}
    noms: dict[str, tuple[str, str, int, str]] = {}
    marches: dict[str, str] = {}
    vises: dict[str, tuple] = {}
    match = cote = deplace = dernier = None

    def fermer(cle, heure, comment):
        nonlocal dernier
        o = ouverts.pop(cle, None)
        if o:
            dernier = {**o, "fin": heure, "comment": comment}

    def fermer_le_match(m, heure, comment):
        for c in ("H", "A"):
            fermer((m, c), heure, comment)

    for ligne in lignes:
        l = _L.match(ligne)
        if not l:
            continue
        heure, t = l[1], l[2]
        if x := _MATCH.search(t):
            match, cote = x[1], None
            noms[match] = (x[2].strip(), x[3].strip(), int(x[4]), heure)
        elif x := _COTE.match(t):
            cote = x[1]
        elif x := _POSE.search(t):
            if match and cote:
                marches[x[1]] = match
                ouverts[match, cote] = {"match": match, "cote": cote, "prix": float(x[3]), "reste": float(x[4]), "taille": float(x[4]),
                                        "pose": heure, "ref": None}
        elif x := _VERS.search(t):
            deplace = (x[1], x[2])
        elif x := _DEPLACE.search(t):
            if deplace:
                o = ouverts.setdefault(deplace, {"match": deplace[0], "cote": deplace[1], "pose": heure})
                o.update(prix=float(x[2]), reste=float(x[3]), taille=float(x[3]), ref=None)  # OrbitX lui donne un autre numero
                match, cote = deplace
        elif x := _VISE.search(t):
            vises[x[1]] = (x[3], "H" if x[2] == "home" else "A") if x[2] else (marches.get(x[4]), None)
        elif x := _SITE.search(t):
            fermer_le_match(marches.get(x[1]), heure, "retiré par OrbitX")
        elif x := _ATTEINT.search(t):
            vises[x[3]] = (x[1], next((c for c in "HA" if ouverts.get((x[1], c), {}).get("prix") == float(x[2])), None))
        elif x := _RETIRE.search(t):
            v = vises.pop(x[1], None) or deplace
            if v and v[1]:
                fermer(v, heure, "pris" if "MATCHED" in t else "retiré")
            elif v:
                fermer_le_match(v[0], heure, "retiré")
        elif x := _PRIS.search(t):
            cle = (x[2], "HA"[int(x[3])])
            if o := ouverts.get(cle):
                o["ref"], o["reste"] = x[1], o["taille"] - float(x[5]) / max(float(x[4]) - 1, 0.01)
                if o["reste"] < POUSSIERE:
                    fermer(cle, heure, "pris")
        elif x := _VU.search(t):
            for c, reste, prix in _VU_COTE.findall(t):
                if float(reste) < POUSSIERE:
                    fermer((x[1], c), heure, "pris")
                else:  # ce qu'OrbitX dit vraiment : cela corrige tout le reste
                    o = ouverts.setdefault((x[1], c), {"match": x[1], "cote": c, "pose": None, "ref": None, "taille": float(reste)})
                    o.update(reste=float(reste), prix=float(prix))
        elif x := _COMMENCE.search(t):
            fermer_le_match(marches.get(x[1]), heure, "match commencé")
        elif "Pas de matchs" in t:
            for c in list(ouverts):
                fermer(c, heure, "match commencé")
        if voir:
            voir(heure, ouverts)

    def dire(o):
        n = noms.get(o["match"])
        i = "HA".index(o["cote"])
        return {**o, "joueur": n[i] if n else "Joueur inconnu", "adverse": n[1 - i] if n else ""}

    return [dire(o) for o in ouverts.values()], dire(dernier) if dernier else None


def prendre(o: dict, mise_prise: float) -> dict | None:
    """Ce que la base sait de plus : la part deja prise. Rien s'il ne reste rien."""
    reste = min(o["reste"], o["taille"] - mise_prise)
    return None if reste < POUSSIERE else {**o, "reste": reste}
