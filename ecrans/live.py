"""Page liste : ce qui se joue maintenant, et si la collecte capte.

La colonne de fraicheur est la raison d'etre de cette page. Le capteur de
cotes a affiche « 52 marches suivis » pendant des heures sans en alimenter un
seul, et rien nulle part ne le signalait -- il a fallu une semaine pour le
voir. Ici, ca se lit d'un coup d'oeil.

Une LIGNE par match, pas une carte : on compare ainsi les cotes verticalement
d'un match a l'autre, ce que des cartes empilees ne permettent pas. Le detail
s'ouvre en FENETRE plutot que sur une autre page -- la liste reste en place
derriere, et on passe d'un match a l'autre sans perdre le contexte ni sa
position dans la page.
"""

import time

import pandas as pd
import streamlit as st

import paris_live
from affichage import presentation
from detail_match import afficher
from flux_continu import CSS_FLUX, bandeau_battement, instantane, marquer_changements
from liste_dense import (
    CSS, cle_bouton, cle_carte, cle_ligne, entete_competition,
    entete_tournoi, lignes,
    mouvements_de_prix, rendu,
)
from live_data import (
    SEUIL_BATTEMENT_ARRETE_S,
    a_joue,
    capteur_score_mort,
    charger_matchs,
    charger_mouvements,
    charger_serie,
    ordonner_par_tournoi,
    publieur_arrete,
    publieur_ecritures_refusees,
    source_score_figee,
)
from session import exiger_connexion

exiger_connexion()

with st.container(horizontal=True, vertical_alignment="center"):
    CADENCES = {"5 s": 5, "15 s": 15, "60 s": 60, "Manuel": None}
    st.session_state.setdefault("pref_cadence_live", "15 s")
    choix = st.selectbox(
        "Actualisation", list(CADENCES), key="pref_cadence_live",
        label_visibility="collapsed", width=170,
        format_func=lambda c: c if c == "Manuel" else f"Toutes les {c}",
    )
    periode = CADENCES[choix]

# La feuille du flux continu et celle de la liste sont injectees UNE fois,
# au chargement. Elles vivaient dans le fragment, donc reemises a chaque
# cycle : un `<style>` de plus toutes les quinze secondes, pour un resultat
# identique.
st.markdown(CSS_FLUX, unsafe_allow_html=True)
st.markdown(CSS, unsafe_allow_html=True)

def _dessiner(structure, ouvert: str, prefixe: str) -> None:
    """Un tournoi par CARTE, un match par ligne cliquable.

    La carte n'est pas une decoration : elle reprend la surface arrondie et
    surelevee du reste de l'application, et elle borne visuellement un
    tournoi -- ce qu'un simple titre suivi de lignes ne faisait pas des que
    la liste s'allongeait.

    Le clic est porte par un bouton Streamlit a part -- il ne peut pas vivre
    DANS le HTML -- mais il ne recharge pas la page, donc il ne deconnecte
    pas. C'est tout ce que le lien ne savait pas faire. La feuille de style
    l'etale sur toute la ligne et le rend transparent : le clic porte
    partout.
    """
    groupes = []
    for ligne in structure:
        cle = (ligne["tournoi"], ligne["competition"])
        if not groupes or groupes[-1][0] != cle:
            groupes.append((cle, []))
        groupes[-1][1].append(ligne)

    competition = None
    for rang, (_cle, matchs) in enumerate(groupes):
        # Premier niveau : le circuit, annonce une fois pour tous ses
        # tournois. Le badge de l'entete de tournoi le repetait.
        if matchs[0]["competition"] != competition:
            competition = matchs[0]["competition"]
            st.markdown(entete_competition(matchs[0]), unsafe_allow_html=True)
        with st.container(border=True, gap=None, key=cle_carte(prefixe, rang)):
            st.markdown(entete_tournoi(matchs[0]), unsafe_allow_html=True)
            for ligne in matchs:
                # Un conteneur NOMME : Streamlit en derive une classe CSS,
                # seul point d'accroche pour etaler le bouton sur la ligne
                # entiere et le rendre transparent. `cle_ligne` est partagee
                # avec la feuille de style : elles ne peuvent pas diverger.
                with st.container(key=cle_ligne(prefixe, ligne["event_id"])):
                    st.markdown(
                        rendu([ligne], ouvert, entetes=False, section=prefixe),
                        unsafe_allow_html=True)
                    noms = " contre ".join(j["nom"] for j in ligne["joueurs"])
                    # Invisible a l'ecran, ce libelle reste le SEUL que lit un
                    # lecteur d'ecran : « Ouvrir » quinze fois de suite ne
                    # designerait rien.
                    if st.button(f"Ouvrir {noms}",
                                 key=cle_bouton(prefixe, ligne["event_id"])):
                        st.session_state["match_ouvert"] = ligne["event_ids"]
                        st.rerun()


def _refermer() -> None:
    """Oublier le match ouvert quand la fenetre se ferme.

    Sans cela, l'etat resterait pose : le rafraichissement automatique
    rouvrirait la fenetre quelques secondes apres qu'on l'a fermee, et elle
    deviendrait impossible a quitter.
    """
    st.session_state["match_ouvert"] = ""


@st.dialog("Détail du match", width="large", on_dismiss=_refermer)
def _fenetre(m, serie, maintenant: float, position=None) -> None:
    """Le detail en fenetre de dialogue.

    Il s'affichait sous la liste, ce qui obligeait a derouler toute la page
    pour le lire puis a remonter pour changer de match. Une fenetre garde la
    liste en place et se ferme d'un geste.
    """
    afficher(m, serie, maintenant, position=position)


@st.fragment(run_every=periode)
def zone_donnees():
    maintenant = time.time()
    try:
        matchs = charger_matchs()
    except Exception:
        # Base injoignable (réseau, identifiants, table absente...) : un
        # message explicite, jamais la trace Python brute à l'écran.
        st.error("Base de données injoignable. Réessaie dans un instant.")
        return

    en_cours = matchs[matchs["en_cours"]] if "en_cours" in matchs.columns else matchs
    # Seuls les matchs COMMENCÉS : un match annoncé mais pas débuté encombre
    # la liste sans rien apprendre -- ni score, ni points, ni cotes qui bougent.
    #
    # La troisième condition est devenue décisive le 2026-08-10 : certains
    # matchs n'ont de score chez AUCUNE source, et leur ligne ne porte QUE des
    # cotes. Un marché rattaché veut dire que l'exchange le déclare en jeu et
    # que le carnet arrive ; c'est ce qui distingue ces lignes d'un match
    # simplement annoncé.
    if {"score", "points"} <= set(en_cours.columns):
        marches = (en_cours["id_market"] if "id_market" in en_cours.columns
                   else [None] * len(en_cours))
        en_cours = en_cours[[
            a_joue(sc, pt, cotes_bougent=not pd.isna(mk) and str(mk or "") != "")
            for sc, pt, mk in zip(en_cours["score"], en_cours["points"], marches)
        ]]
    # Une heure INCONNUE va en fin de liste : sans cela, un match dont on
    # ignore l'heure occuperait la première ligne sur la foi d'une absence.
    en_cours = ordonner_par_tournoi(en_cours)

    # La position du compte sur les matchs AFFICHES, et sur eux seuls.
    #
    # Sur TOUS les matchs, pas seulement ceux en cours : les matchs finis
    # restent consultables six heures et portent leurs paris. N'en cabler que
    # la premiere liste ferait disparaitre une position a la seconde ou le
    # match se termine -- au moment precis ou l'on veut la relire.
    #
    # Le compte vient de la SESSION : la table porte les paris de trois
    # comptes, et un pari est prive.
    #
    # Un echec ici n'emporte PAS la liste. La production et le PoC ne vivent
    # pas dans le meme schema : l'une peut etre injoignable pendant que
    # l'autre publie. Une position absente est une ABSENCE, pas une panne.
    #
    # En mode presentation, aucune position : elle est en euros, et c'est le
    # compte de quelqu'un.
    try:
        marches = [] if presentation() else [
                   m for m in matchs.get("id_market", pd.Series(dtype=object))
                   if m is not None and str(m) not in ("", "nan")]
        position_par_match = paris_live.positions(
            paris_live.charger_paris(st.session_state.get("ID_USER"), marches),
            matchs.to_dict("records"))
    except Exception:
        position_par_match = {}

    if en_cours.empty:
        # Snapshot perime si la liste se vide puis se repeuple : sans ce
        # reset, un event_ids qui revient plus tard se compare a un
        # instantane arbitrairement vieux et allume tout ce qui a derive
        # pendant que ce match etait absent de la liste.
        st.session_state["vu_en_cours"] = {}

    # Le signal de vie AVANT tout retour anticipé, y compris quand la table est
    # vide : une table vide ne prouve RIEN sur la santé du publieur, et ce
    # retour prématuré a déjà rendu le signal inatteignable une fois.
    if publieur_arrete(en_cours):
        st.error(
            "Le publieur temps réel semble arrêté : aucun signe de vie "
            f"depuis plus de {SEUIL_BATTEMENT_ARRETE_S:.0f} s. Les pastilles "
            "des flux normalement actifs vont virer au rouge ; celles déjà "
            "blanches (flux jamais reçus pour ce match) le restent."
        )
    elif publieur_ecritures_refusees(en_cours):
        st.error(
            "Le publieur temps réel est VIVANT (signe de vie récent) mais "
            "ses écritures vers la base semblent refusées : les matchs en "
            "cours peuvent rester affichés sans se mettre à jour. Ce n'est "
            "pas le publieur qu'il faut redémarrer : vérifie sa connexion "
            "à la base (identifiants, réseau)."
        )
    elif source_score_figee():
        st.warning(
            "La source de score RÉPOND mais ne bouge plus : elle sert son "
            "cache. Le publieur s'en aperçoit et refuse de déclarer les "
            "matchs terminés, sans quoi la liste se viderait toute seule "
            "en pleine soirée. Les scores affichés restent ceux du dernier "
            "état reçu ; la pastille « score » vire au rouge en attendant "
            "que la source reparte."
        )
    elif capteur_score_mort(en_cours):
        st.error(
            "Le capteur de score semble arrêté (le publieur, lui, répond "
            "toujours) : plus aucun signe de vie, fichier de battement "
            f"absent (arrêt propre) ou périmé depuis plus de "
            f"{SEUIL_BATTEMENT_ARRETE_S:.0f} s. Les matchs en cours peuvent "
            "rester affichés sans se mettre à jour tant que ce capteur ne "
            "reprend pas. Ce n'est pas le publieur qu'il faut redémarrer."
        )

    if matchs.empty:
        st.info("Aucun match publié. Le publieur tourne-t-il ?")
        return
    if en_cours.empty:
        # Un MESSAGE, pas un retour : les matchs termines restent consultables
        # six heures, et c'est la qu'on relit un match apres coup. Ce retour
        # anticipe rendait la page entierement vide des le dernier match fini
        # -- l'etat normal une bonne partie de la journee -- et faisait
        # disparaitre la fenetre de detail qu'on etait en train de lire.
        st.info("Aucun match en cours.")

    # Le match ouvert vit dans la SESSION et non dans l'URL : un lien
    # <a href="?..."> rechargeait la page, ce qui cree une nouvelle session
    # Streamlit -- et comme l'authentification de cette application ne vit
    # que dans session_state (le cookie est commente dans pages/login.py),
    # le rechargement DECONNECTAIT. Constate a l'usage.
    ouvert = str(st.session_state.get("match_ouvert") or "")
    if not en_cours.empty:
        st.markdown(bandeau_battement(len(en_cours), maintenant),
                    unsafe_allow_html=True)
        st.caption("Clique une ligne pour ouvrir le détail du match.")
        # Le SENS du dernier mouvement de chaque prix. Une seule requete pour
        # toute la liste, SANS repli : `charger_serie` fusionnait, ce qui
        # coutait 289 ms des 341 du cycle -- et surtout ecrasait 62 % des
        # lignes en prenant un horodatage commun pour un match commun. Six
        # colonnes, aucune fusion : 16 ms mesurees le 2026-08-10.
        try:
            serie = charger_mouvements(",".join(en_cours["event_ids"].astype(str)))
            bouge = mouvements_de_prix(serie, maintenant)
        except Exception:
            # Le mouvement est un CONFORT : son absence ne doit pas emporter
            # la liste, qui elle porte le score et les prix.
            bouge = {}
        structure = lignes(en_cours, maintenant, bouge,
                           positions=position_par_match)
        # La memoire vit dans la SESSION, une entree par section : les deux
        # listes de la page se marcheraient dessus en partageant la meme.
        marquer_changements(structure, st.session_state.get("vu_en_cours") or {})
        st.session_state["vu_en_cours"] = instantane(structure)
        _dessiner(structure, ouvert, "en-cours")

    termines = matchs[~matchs["en_cours"]] if "en_cours" in matchs.columns else matchs.iloc[0:0]
    if not termines.empty:
        # Les matchs finis restent consultables tant que le publieur ne les a
        # pas retires (six heures) : leur serie vit sept jours, et c'est la
        # qu'on relit un match apres coup.
        st.subheader(f"Matchs terminés ({len(termines)})")
        _dessiner(lignes(termines, maintenant,
                         positions=position_par_match),
                  ouvert, "termines")

    if not ouvert:
        return
    demandes = {i.strip() for i in ouvert.split(",") if i.strip()}
    colonne = "event_ids" if "event_ids" in matchs.columns else "event_id"
    appartient = matchs[colonne].map(
        lambda ids: bool(demandes & {i.strip() for i in str(ids).split(",")})
    )
    choisi = matchs[appartient]
    if choisi.empty:
        st.info("Ce match n'est plus publié.")
        return
    m = choisi.iloc[0]

    try:
        # TOUS les identifiants du match : la série est répartie entre eux
        # quand la source en a émis plusieurs, et n'en lire qu'un afficherait
        # un demi-graphique sans le dire.
        serie = charger_serie(m.get("event_ids") or m.get("event_id"))
    except Exception:
        st.error("Base de données injoignable. Réessaie dans un instant.")
        return
    _fenetre(m, serie, maintenant,
             position_par_match.get(str(m.get("event_id") or "")))


zone_donnees()
