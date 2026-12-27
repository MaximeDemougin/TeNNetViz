"""Base FICTIVE, pour voir et montrer le site sans toucher a la vraie base."""

import os


def active() -> bool:
    """Vrai quand le site tourne sur la base fictive.

    Une VARIABLE D'ENVIRONNEMENT et rien d'autre : pas de bouton, pas de
    parametre d'adresse. Des chiffres inventes ne doivent jamais pouvoir
    s'afficher sur le site en service a cause d'un clic.
    """
    return os.getenv("TENNETVIZ_DEMO", "").strip().lower() in {"1", "true", "yes", "on"}
