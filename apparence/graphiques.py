"""Les figures. Chacune prend des tableaux de `calculs` et rend une figure.

Regles communes : une seule echelle par graphique, des traits fins, une
grille qui s'efface, des nombres a la francaise, et le signe ecrit partout ou
la couleur en porte un.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from affichage import MOIS_COURTS, argent, date_courte, en_unites, nombre, pourcent
from apparence.jetons import couleur_surface, jetons, transparent
from calculs import bande_du_hasard, jour_de_saison, ruban_des_surfaces

POLICE = "Archivo, system-ui, sans-serif"
CONFIG = {"displayModeBar": False, "scrollZoom": False, "locale": "fr"}


def _suffixe() -> str:
    return " u" if en_unites() else " €"


def _format() -> str:
    """Pour une valeur survolee : le signe est toujours ecrit."""
    return "+,.1f" if en_unites() else "+,.0f"


#: Pour une graduation : pas de « +0 € ».
_AXE = ",.0f"


def _etroit() -> bool:
    """Un telephone ? Douze mois n'y tiennent pas cote a cote."""
    try:
        return "Mobi" in (st.context.headers.get("User-Agent") or "")
    except Exception:
        return False


def habiller(fig: go.Figure, hauteur: int, j: dict | None = None, **marges) -> go.Figure:
    j = j or jetons()
    fig.update_layout(
        height=hauteur, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=POLICE, size=13, color=j["encre2"]), separators=", ",
        margin={"l": 8, "r": 8, "t": 8, "b": 8, **marges},
        hoverlabel=dict(bgcolor=j["creux"], bordercolor=j["trait"],
                        font=dict(family=POLICE, size=13, color=j["encre"])),
        legend=dict(orientation="h", x=0, y=1.0, yanchor="bottom",
                    font=dict(color=j["encre2"], size=13), bgcolor="rgba(0,0,0,0)"),
        bargap=0.35, dragmode=False,
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=j["trait"],
                     tickfont=dict(color=j["encre2"]), automargin=True, fixedrange=True)
    fig.update_yaxes(gridcolor=j["grille"], zeroline=True, zerolinecolor=j["neutre"],
                     zerolinewidth=1, tickfont=dict(color=j["encre2"]), automargin=True,
                     fixedrange=True)
    return fig


def tracer(fig: go.Figure, cle: str, selection: bool = False):
    """Pose la figure. Avec `selection`, un clic sur un point relance la page."""
    options = {"on_select": "rerun", "selection_mode": "points"} if selection else {}
    return st.plotly_chart(fig, theme=None, config=CONFIG, key=cle, width="stretch", **options)


def _axe_des_mois(fig, debut, fin, **ou) -> None:
    """Des mois ecrits en francais : Plotly ne connait que l'anglais sans
    un fichier de langue que le site ne charge pas."""
    debut, fin = pd.Timestamp(debut), pd.Timestamp(fin)
    heures = (fin - debut).total_seconds() / 3600
    if heures < 48:
        # Le premier jour d'une saison tient en quelques heures.
        pas = max(1, int(heures // (3 if _etroit() else 6)) + 1)
        reperes = pd.date_range(debut.ceil("h"), fin, freq=f"{pas}h")
        textes = [f"{r:%H:%M}" + (f"<br>{date_courte(r)}" if i == 0 or r.hour < pas else "")
                  for i, r in enumerate(reperes)]
    elif (fin - debut).days < 45:
        pas = max(1, (fin - debut).days // (3 if _etroit() else 6) + 1)
        reperes = pd.date_range(debut.normalize(), fin, freq=f"{pas}D")
        textes = [date_courte(r) for r in reperes]
    else:
        reperes = pd.date_range(debut.normalize().replace(day=1), fin, freq="MS")
        reperes = reperes[::max(1, len(reperes) // (4 if _etroit() else 12))]
        # Un premier mois reduit a quelques jours (la saison ouvre fin
        # decembre) n'a pas la place de son nom a cote du suivant.
        if len(reperes) > 1 and (reperes[1] - debut).days < 14:
            reperes = reperes[1:]
        # L'annee ne s'ecrit que si l'axe en montre plusieurs.
        annees = reperes[0].year != reperes[-1].year
        textes = [MOIS_COURTS[r.month - 1] + (f" {r.year}" if annees and (i == 0 or r.month == 1)
                  else "") for i, r in enumerate(reperes)]
        # Le premier mois commence avant la courbe : son nom se pose au bord.
        reperes = [max(r, debut) for r in reperes]
    fig.update_xaxes(tickvals=list(reperes), ticktext=textes, tickangle=0, **ou)


def courbe(d: pd.DataFrame, axe: str = "date", attendu: bool = True, hasard: bool = False,
           reperes: bool = False, ruban: bool = True, hauteur: int = 380) -> go.Figure:
    """Les gains cumules, contre ce qui etait attendu.

    `axe` : « pari » (un cran par pari), « date » (l'heure du match), « jour »
    (un point par journee). Le ruban du bas dit la surface du moment.
    """
    j = jetons()
    cumul, prevu = d["gain"].cumsum(), d["attendu"].cumsum()
    bande = bande_du_hasard(d) if hasard else None
    garde = np.ones(len(d), dtype=bool)
    if axe == "jour":
        jour = d["quand"].dt.normalize()
        garde = (jour != jour.shift(-1)).to_numpy()
    x = pd.Series(np.arange(1, len(d) + 1)) if axe == "pari" else (
        d["quand"].dt.normalize() if axe == "jour" else d["quand"])
    x, cumul, prevu = x[garde], cumul[garde], prevu[garde]
    fig = go.Figure()
    if bande is not None:
        b = bande[garde]
        fig.add_trace(go.Scatter(x=x, y=b["haut"], mode="lines", line=dict(width=0),
                                 hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(
            x=x, y=b["bas"], mode="lines", line=dict(width=0), fill="tonexty",
            fillcolor=transparent(j["attendu"], 0.13), hoverinfo="skip",
            name="9 fois sur 10 si le modèle voit juste"))
    if attendu:
        fig.add_trace(go.Scatter(
            x=x, y=prevu, mode="lines", name="Attendu",
            # Muette au survol, et c'est OBLIGATOIRE : un clic selectionne la
            # premiere courbe survolee, et une ligne sans point ne rend rien.
            # Le clic n'ouvrait alors aucun match. Sa valeur est dite par
            # l'infobulle des gains.
            line=dict(color=j["attendu"], width=1.5, dash="6px,4px"), hoverinfo="skip"))
    lignes = d[garde]
    titres = [(f"{m}<br>{date_courte(q)}, {argent(g, signe=True)}" if axe != "jour"
               else date_courte(q)) + f"<br>attendu {argent(a, signe=True)}" for m, q, g, a in
              zip(lignes["Match"], lignes["quand"], lignes["gain"], prevu)]
    fig.add_trace(go.Scatter(
        x=x, y=cumul, mode="lines+markers" if len(x) < 3 else "lines", name="Gains",
        line=dict(color=j["gain"], width=2.2), marker=dict(size=8, color=j["gain"]),
        # Une nappe de lumiere sous la courbe, eteinte quand la zone du hasard
        # est affichee : deux aplats superposes ne se lisent plus.
        fill=None if hasard else "tozeroy",
        fillgradient=None if hasard else dict(type="vertical", colorscale=[
            [0, transparent(j["gain"], 0.0)], [1, transparent(j["gain"], 0.30)]]),
        customdata=titres, selected=dict(marker=dict(size=10)),
        hovertemplate=f"<b>%{{y:{_format()}}}{_suffixe()}</b><br>%{{customdata}}<extra></extra>"))
    # Des points invisibles mais cliquables : c'est eux que `on_select` rend.
    fig.data[-1].update(mode="lines+markers",
                        marker=dict(size=7, color=j["gain"], opacity=0 if len(x) > 12 else 1))
    # Le bout de la courbe. Muet, comme l'attendu : il ne doit pas voler le clic.
    fig.add_trace(go.Scatter(x=[x.iloc[-1]], y=[float(cumul.values[-1])], mode="markers",
                             marker=dict(size=9, color=j["gain"]), hoverinfo="skip",
                             showlegend=False, cliponaxis=False))
    if reperes and len(cumul) > 2:
        for i, mot in ((int(cumul.values.argmax()), "plus haut"),
                       (int(cumul.values.argmin()), "plus bas")):
            v = float(cumul.values[i])
            haut = mot == "plus haut"
            part = i / len(cumul)
            fig.add_annotation(x=x.iloc[i], y=v, text=f"{mot} {argent(v, signe=True)}",
                               showarrow=True, arrowhead=0, arrowwidth=1,
                               arrowcolor=j["neutre"], ax=0, ay=-26 if haut else 26,
                               # Pres d'un bord, le texte se tourne vers l'interieur.
                               xanchor="right" if part > 0.9 else "left" if part < 0.1
                               else "center",
                               font=dict(color=j["encre"], size=13))
    elif len(cumul) > 2:
        fig.add_annotation(x=x.iloc[-1], y=float(cumul.values[-1]), xanchor="right",
                           text=argent(cumul.values[-1], signe=True), showarrow=False,
                           yshift=20, font=dict(color=j["encre"], size=14),
                           bgcolor=transparent(j["carte"], .8), borderpad=2)
    habiller(fig, hauteur, j, t=30, r=14)
    fig.update_layout(hovermode="closest" if len(x) < 3 else "x")
    fig.update_yaxes(tickformat=_AXE, ticksuffix=_suffixe(), nticks=7)
    if axe == "pari":
        fig.update_xaxes(title=dict(text="numéro du pari", font=dict(size=13)))
    else:
        _axe_des_mois(fig, x.iloc[0], x.iloc[-1])
    if len(x) > 1:
        fig.update_xaxes(range=[x.iloc[0], x.iloc[-1]])
    if ruban and len(d) > 1:
        # De la place sous la courbe : le nom des surfaces s'y ecrit.
        hauts = [cumul, prevu if attendu else cumul, 0]
        bas = [cumul, prevu if attendu else cumul, 0]
        if bande is not None:
            hauts.append(b["haut"])
            bas.append(b["bas"])
        haut, bas = max(np.max(v) for v in hauts), min(np.min(v) for v in bas)
        marge = (haut - bas) or 1.0
        fig.update_yaxes(range=[bas - 0.13 * marge, haut + 0.09 * marge])
        _poser_le_ruban(fig, d, axe, j)
    return fig


def _poser_le_ruban(fig, d, axe, j) -> None:
    """Le ruban des surfaces, sous l'axe : la saison se lit en surfaces."""
    total = (d["quand"].iloc[-1] - d["quand"].iloc[0]).total_seconds() or 1
    for m in ruban_des_surfaces(d):
        if axe == "pari":
            x0, x1 = m["i0"] + 1, m["i1"] + 1
            part = (x1 - x0) / max(len(d), 1)
            milieu = (x0 + x1) / 2
        else:
            x0, x1 = m["debut"], m["fin"]
            part = (x1 - x0).total_seconds() / total
            milieu = x0 + (x1 - x0) / 2
        fig.add_shape(type="rect", xref="x", yref="paper", x0=x0, x1=x1, y0=0, y1=0,
                      line=dict(width=5, color=couleur_surface(m["surface"], j)),
                      layer="above")
        # Le nom n'est ecrit que s'il tient ; la legende le porte sinon.
        if part > (0.2 if _etroit() else 0.09):
            fig.add_annotation(x=milieu, y=0, yref="paper", yshift=11, showarrow=False,
                               text=m["surface"].lower(),
                               font=dict(size=13, color=j["encre2"]))


def baisses(d: pd.DataFrame, serie: np.ndarray, hauteur: int = 220) -> go.Figure:
    j = jetons()
    fig = go.Figure(go.Scatter(
        x=d["quand"], y=serie, mode="lines", line=dict(color=j["perte"], width=1.6),
        fill="tozeroy", fillcolor=transparent(j["perte"], 0.12),
        customdata=[date_courte(q) for q in d["quand"]],
        hovertemplate=f"%{{customdata}}<br><b>%{{y:{_format()}}}{_suffixe()}</b> sous le sommet"
                      "<extra></extra>"))
    habiller(fig, hauteur, j)
    fig.update_yaxes(tickformat=_AXE, ticksuffix=_suffixe(), nticks=5)
    _axe_des_mois(fig, d["quand"].iloc[0], d["quand"].iloc[-1])
    return fig


def barres_signees(x, y, textes_survol, hauteur: int = 230, etiquettes=None,
                   attendu=None) -> go.Figure:
    """Des barres au-dessus ou en dessous de zero ; l'attendu en trait."""
    j = jetons()
    y = np.asarray(y, dtype=float)
    fig = go.Figure(go.Bar(
        x=x, y=y, marker=dict(color=[j["gain"] if v >= 0 else j["perte"] for v in y],
                              cornerradius=3),
        customdata=textes_survol, hovertemplate="%{customdata}<extra></extra>",
        text=etiquettes, textposition="outside", cliponaxis=False,
        textfont=dict(color=j["encre"], size=13), name="Gains", showlegend=False))
    if attendu is not None:
        fig.add_trace(go.Scatter(
            x=x, y=attendu, mode="markers", name="attendu",
            marker=dict(symbol="line-ew", size=16, line=dict(color=j["attendu"], width=2)),
            hoverinfo="skip"))
    habiller(fig, hauteur, j, t=26 if etiquettes is not None else 12)
    fig.update_yaxes(tickformat=_AXE, ticksuffix=_suffixe(), nticks=5)
    return fig


def calendrier(jours: pd.DataFrame, annee: int, mesure: str = "gain",
               hauteur: int = 190) -> go.Figure:
    """Une annee, un carre par jour, les semaines en colonnes."""
    j = jetons()
    # La saison deborde sur les derniers jours de decembre precedent : on part
    # du premier pari s'il est plus tot que le 1er janvier.
    debut = pd.Timestamp(annee, 1, 1)
    if len(jours):
        debut = min(debut, jours["jour"].min())
    debut -= pd.Timedelta(days=debut.weekday())
    tous = pd.date_range(debut, pd.Timestamp(annee, 12, 31), freq="D")
    t = jours.set_index("jour").reindex(tous)
    semaine = (tous - debut).days // 7
    n = int(semaine.max()) + 1
    z = np.full((7, n), np.nan)
    texte = np.full((7, n), "", dtype=object)
    valeurs = {
        "gain": t["gain"], "paris": t["paris"],
        "roi": t["gain"] / t["mise"].replace(0, np.nan) * 100,
    }[mesure].to_numpy(dtype=float)
    for k, jour in enumerate(tous):
        l, c = jour.weekday(), semaine[k]
        z[l, c] = valeurs[k]
        paris = t["paris"].iloc[k]
        if paris == paris:
            texte[l, c] = (f"{date_courte(jour)}<br><b>{argent(t['gain'].iloc[k], signe=True)}</b>"
                           f"<br>{nombre(paris)} paris")
        else:
            texte[l, c] = f"{date_courte(jour)}<br>aucun pari"
    if mesure == "paris":
        echelle = [[0, transparent(j["gain"], 0.2)], [1, j["gain"]]]
        bas, haut = 0, np.nanmax(z) if np.isfinite(z).any() else 1
    else:
        echelle = [[0, j["perte"]], [0.5, j["creux"]], [1, j["gain"]]]
        # Le 95e centile, pas le maximum : une seule grosse journee rendrait
        # toutes les autres grises.
        borne = np.nanpercentile(np.abs(z), 95) if np.isfinite(z).any() else 1
        bas, haut = -(borne or 1), (borne or 1)
    fig = go.Figure()
    fig.add_trace(go.Heatmap(z=np.zeros((7, n)), colorscale=[[0, j["voile"]], [1, j["voile"]]],
                             showscale=False, xgap=3, ygap=3, text=texte, hoverinfo="text"))
    fig.add_trace(go.Heatmap(z=z, zmin=bas, zmax=haut, colorscale=echelle, showscale=False,
                             xgap=3, ygap=3, text=texte, hoverinfo="text"))
    habiller(fig, hauteur, j, l=4)
    premiers = [k for k, jour in enumerate(tous) if jour.day == 1 and jour.year == annee]
    fig.update_xaxes(tickvals=[semaine[k] for k in premiers],
                     ticktext=[MOIS_COURTS[tous[k].month - 1] for k in premiers],
                     showline=False, side="top")
    fig.update_yaxes(tickvals=[0, 2, 4, 6], ticktext=["lun.", "mer.", "ven.", "dim."],
                     autorange="reversed", showgrid=False, zeroline=False)
    return fig


def fourchettes(s: pd.DataFrame, hauteur: int | None = None) -> go.Figure:
    """Le ROI de chaque categorie et sa fourchette, contre zero.

    Un point COLORE sort de ce que le hasard explique ; un point gris, non.
    C'est la fourchette qu'on regarde d'abord, pas le point.
    """
    j = jetons()
    t = s.iloc[::-1]
    teintes = {"gagnant": j["gain"], "perdant": j["perte"]}
    couleurs = [teintes.get(v, j["neutre"]) for v in t["verdict"]]
    fig = go.Figure()
    for (_, r), couleur in zip(t.iterrows(), couleurs):
        if r["bas"] == r["bas"]:
            fig.add_trace(go.Scatter(
                x=[r["bas"], r["haut"]], y=[r["categorie"]] * 2, mode="lines",
                line=dict(color=transparent(couleur, 0.55), width=6), hoverinfo="skip",
                showlegend=False))
    survol = [
        f"<b>{r['categorie']}</b><br>ROI {pourcent(r['roi'], 1, True)}"
        + (f"<br>entre {pourcent(r['bas'], 1, True)} et {pourcent(r['haut'], 1, True)}"
           if r["bas"] == r["bas"] else "<br>trop peu de matchs pour une fourchette")
        + f"<br>{nombre(r['paris'])} paris, {argent(r['gain'], signe=True)}"
        for _, r in t.iterrows()]
    fig.add_trace(go.Scatter(
        x=t["roi_attendu"], y=t["categorie"], mode="markers", name="ROI attendu",
        marker=dict(symbol="line-ns", size=13, line=dict(color=j["attendu"], width=2)),
        hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=t["roi"], y=t["categorie"], mode="markers", name="ROI obtenu",
        marker=dict(size=11, color=couleurs, line=dict(color=j["carte"], width=2)),
        customdata=survol, hovertemplate="%{customdata}<extra></extra>"))
    habiller(fig, hauteur or max(170, 36 * len(t) + 78), j, t=34)
    bornes = pd.concat([t["bas"], t["haut"], t["roi"], t["roi_attendu"], pd.Series([0.0])]).dropna()
    marge = 0.04 * (bornes.max() - bornes.min() or 1.0)
    fig.update_xaxes(range=[bornes.min() - marge, bornes.max() + marge], ticksuffix=" %", tickformat=",.0f", gridcolor=j["grille"],
                     showgrid=True, zeroline=True, zerolinecolor=j["encre3"], zerolinewidth=1.5)
    # L'ordre du tableau, dit explicitement : une ligne sans fourchette n'a pas
    # de trait, et Plotly la rejetait en tete.
    fig.update_yaxes(showgrid=False, zeroline=False, tickfont=dict(color=j["encre"], size=13.5),
                     categoryorder="array", categoryarray=list(t["categorie"]))
    return fig


def fiabilite(t: pd.DataFrame, hauteur: int = 380) -> go.Figure:
    j = jetons()
    fig = go.Figure(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="modèle parfait",
                               line=dict(color=j["attendu"], width=1.5, dash="6px,4px"),
                               hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=t["annonce"], y=t["observe"], mode="markers", name="observé",
        error_y=dict(type="data", symmetric=False, array=t["haut"] - t["observe"],
                     arrayminus=t["observe"] - t["bas"], color=transparent(j["gain"], 0.5),
                     thickness=3, width=0),
        marker=dict(size=11, color=j["gain"], line=dict(color=j["carte"], width=2)),
        customdata=[[pourcent(a * 100, 0), pourcent(o * 100, 0), nombre(n)] for a, o, n in
                    zip(t["annonce"], t["observe"], t["paris"])],
        hovertemplate="annoncé %{customdata[0]}<br><b>gagné %{customdata[1]}</b><br>"
                      "%{customdata[2]} paris<extra></extra>"))
    habiller(fig, hauteur, j, t=34)
    bas = max(0.0, float(min(t["annonce"].min(), t["bas"].min())) - 0.05)
    haut = min(1.0, float(max(t["annonce"].max(), t["haut"].max())) + 0.05)
    fig.update_xaxes(range=[bas, haut], tickformat=".0%", showgrid=True, gridcolor=j["grille"],
                     title=dict(text="chance de gagner annoncée par le modèle", font=dict(size=13)))
    fig.update_yaxes(range=[bas, haut], tickformat=".0%", zeroline=False,
                     title=dict(text="part réellement gagnée", font=dict(size=13)))
    return fig


def saisons(series: dict[str, pd.DataFrame], hauteur: int = 360) -> go.Figure:
    """Les saisons superposees, chacune comptee depuis son 1er janvier."""
    j = jetons()
    fig = go.Figure()
    for i, (nom, d) in enumerate(series.items()):
        if d.empty:
            continue
        couleur = j[f"saison{min(i, 2) + 1}"]
        cumul = d["gain"].cumsum()
        x = jour_de_saison(d["quand"], nom)
        fig.add_trace(go.Scatter(
            x=x, y=cumul, mode="lines", name=nom,
            line=dict(color=couleur, width=2.4 if i == 0 else 1.8),
            customdata=[date_courte(q) for q in d["quand"]],
            hovertemplate=f"%{{customdata}} {nom}<br><b>%{{y:{_format()}}}{_suffixe()}</b>"
                          "<extra></extra>"))
        fig.add_annotation(x=float(x.iloc[-1]), y=float(cumul.iloc[-1]), text=nom,
                           xanchor="left", xshift=6, showarrow=False,
                           font=dict(color=j["encre"], size=13))
    habiller(fig, hauteur, j, r=48, t=34)
    debuts = [(pd.Timestamp(2027, m, 1) - pd.Timestamp(2027, 1, 1)).days for m in range(1, 13)]
    pas = 3 if _etroit() else 1
    fig.update_xaxes(tickvals=debuts[::pas], ticktext=list(MOIS_COURTS)[::pas], range=[-6, 372])
    fig.update_yaxes(tickformat=_AXE, ticksuffix=_suffixe(), nticks=6)
    return fig


def suites(t: pd.DataFrame, hauteur: int = 230) -> go.Figure:
    """Combien de fois chaque longueur de suite est arrivee."""
    j = jetons()
    fig = go.Figure()
    for gagnee, nom, couleur in ((True, "suites gagnées", j["gain"]),
                                 (False, "suites perdues", j["perte"])):
        n = t.loc[t["gagnee"] == gagnee, "longueur"].value_counts().sort_index()
        fig.add_trace(go.Bar(x=n.index, y=n.values, name=nom,
                             marker=dict(color=couleur, cornerradius=3),
                             hovertemplate=f"%{{y}} {nom} de %{{x}}<extra></extra>"))
    habiller(fig, hauteur, j, t=34)
    fig.update_layout(barmode="group", bargroupgap=0.08)
    fig.update_xaxes(dtick=1, title=dict(text="paris d'affilée", font=dict(size=13)))
    fig.update_yaxes(nticks=5)
    return fig


def nuage_joueurs(t: pd.DataFrame, hauteur: int = 380) -> go.Figure:
    j = jetons()
    fig = go.Figure(go.Scatter(
        x=t["paris"], y=t["gain"], mode="markers",
        marker=dict(size=9, opacity=0.75, line=dict(color=j["carte"], width=1),
                    color=[j["gain"] if v >= 0 else j["perte"] for v in t["gain"]]),
        customdata=[[n, argent(g, signe=True), pourcent(r, 1, True), nombre(k)] for n, g, r, k in
                    zip(t["joueur"], t["gain"], t["roi"], t["paris"])],
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]} en %{customdata[3]} paris"
                      "<br>ROI %{customdata[2]}<extra></extra>"))
    extremes = pd.concat([t.nlargest(1, "gain"), t.nsmallest(1, "gain")]).drop_duplicates("joueur")
    for _, r in extremes.iterrows():
        fig.add_annotation(x=r["paris"], y=r["gain"], text=str(r["joueur"]), showarrow=False,
                           yshift=17 if r["gain"] >= 0 else -17,
                           font=dict(size=13, color=j["encre2"]))
    habiller(fig, hauteur, j, t=20)
    fig.update_xaxes(title=dict(text="nombre de paris", font=dict(size=13)))
    fig.update_yaxes(tickformat=_AXE, ticksuffix=_suffixe(), nticks=6)
    return fig


def projections(scenarios: list[dict], capital: float, hauteur: int = 400) -> go.Figure:
    """La mediane de chaque scenario et, autour, neuf trajectoires sur dix."""
    j = jetons()
    fig = go.Figure()
    for i, s in enumerate(scenarios):
        couleur = j[f"saison{i % 3 + 1}"]
        x = np.arange(len(s["p50"]))
        fig.add_trace(go.Scatter(x=x, y=s["p95"], mode="lines", line=dict(width=0),
                                 hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=x, y=s["p5"], mode="lines", line=dict(width=0),
                                 fill="tonexty", fillcolor=transparent(couleur, 0.13),
                                 hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(
            x=x, y=s["p50"], mode="lines", name=s["nom"], line=dict(color=couleur, width=2.2),
            hovertemplate=f"{s['nom']}<br>après %{{x}} paris : <b>%{{y:,.0f}}{s['suffixe']}</b>"
                          "<extra></extra>"))
    fig.add_hline(y=capital, line=dict(color=j["attendu"], width=1.5, dash="6px,4px"))
    habiller(fig, hauteur, j, t=34)
    fig.update_yaxes(tickformat=",.0f", ticksuffix=scenarios[0]["suffixe"], zeroline=False, nticks=6)
    fig.update_xaxes(title=dict(text="paris à venir", font=dict(size=13)))
    return fig
