"""Reprendre l'historique des soldes d'un compte, une fois.

    python -m web.caisse importer 1 soldes.csv      lignes « 2026-10-22T00:03:57;13441.20 »
    python -m web.caisse etat                       ce qui est releve, sans aucun montant

Les soldes deja releves ne sont jamais remplaces.
"""

from __future__ import annotations

import sys

import pandas as pd


def main(args: list[str]) -> int:
    from web.serveur import caisse

    if args[:1] == ["etat"]:
        for c, n, a, b in caisse._base("SELECT compte, COUNT(*), MIN(t), MAX(t) FROM soldes GROUP BY compte"):
            print(f"compte {c} : {n} soldes, du {a} au {b}")
        return 0
    if args[:1] != ["importer"] or len(args) != 3 or not args[1].isdigit():
        print(__doc__)
        return 2
    d = pd.read_csv(args[2], sep=";", names=["t", "solde"])
    d["t"] = pd.to_datetime(d["t"]).dt.strftime("%Y-%m-%dT%H:%M:%S")
    d = d[d["solde"] > 0].sort_values("t")
    premier = caisse._base("SELECT MIN(t) FROM soldes WHERE compte = ?", int(args[1]))[0][0]
    if premier:
        d = d[d["t"] < premier]
    d = d[d["solde"].diff().abs().fillna(1) >= 0.005]
    caisse._base("INSERT OR IGNORE INTO soldes VALUES (?, ?, ?)",
                 plusieurs=[(int(args[1]), t, float(v)) for t, v in zip(d["t"], d["solde"])])
    print(f"compte {args[1]} : {len(d)} soldes repris")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
