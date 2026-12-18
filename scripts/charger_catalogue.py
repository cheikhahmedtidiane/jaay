"""Catalogue du marché Tilène : chargement par la vraie chaîne Jaay.

Chaque produit de tests/catalogue-tilene.json suit le même chemin qu'un dépôt de vendeuse :
  1. dépôt du brouillon (jaay-produits, palier 4), avec les étiquettes photo (palier 5)
     et la phrase du vocal (palier 6) ;
  2. description proposée par Amazon Bedrock (jaay-validation « rediger », palier 7) ;
  3. publication par la coopérative (jaay-validation « publier », code lu dans SSM).

Usage :
  python scripts/charger_catalogue.py verifier   # état des produits tilene-* (lecture seule)
  python scripts/charger_catalogue.py charger    # charge ce qui n'est pas encore publié (rejouable)

Le code vendeuse est lu dans SSM : jamais affiché, jamais écrit sur disque.
Coût : environ 0,6 F CFA de Bedrock par description.
Résultats : tests/resultats/catalogue-tilene-<date>.csv
"""
import csv
import json
import os
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import boto3

from palier7_tester import URL_PRODUITS, URL_VALIDATION, TABLE, PARAM_CODE, COMPTE, appel

RACINE = Path(__file__).resolve().parent.parent
FICHIER = RACINE / "tests/catalogue-tilene.json"
s = boto3.Session(profile_name=os.environ.get("AWS_PROFILE", "jaay-nouveau"), region_name="us-east-1")
table = s.resource("dynamodb").Table(TABLE)


def verifier_compte():
    arn = s.client("sts").get_caller_identity()["Arn"]
    if f":{COMPTE}:" not in arn:
        sys.exit(f"Mauvais compte : {arn}")
    print(f"Compte vérifié : {arn}\n")


def produits():
    return json.loads(FICHIER.read_text(encoding="utf-8"))


def statut(id_):
    return table.get_item(Key={"id": id_}, ProjectionExpression="statut").get("Item", {}).get("statut")


def verifier():
    verifier_compte()
    compte = {}
    for p in produits():
        st = statut(p["id"]) or "absent"
        compte[st] = compte.get(st, 0) + 1
        print(f"{p['id']:28} {st}")
    print("\n" + " · ".join(f"{k} : {v}" for k, v in sorted(compte.items())))


def charger():
    verifier_compte()
    code = s.client("ssm").get_parameter(Name=PARAM_CODE, WithDecryption=True)["Parameter"]["Value"]
    lignes, total, faits = [], 0.0, 0
    for p in produits():
        if statut(p["id"]) == "publie":
            print(f"{p['id']:28} déjà publié, ignoré")
            continue
        # 1. Dépôt du brouillon, puis ce que les paliers 5 et 6 auraient ajouté
        st0, _ = appel(URL_PRODUITS, {k: p[k] for k in ("id", "produit", "vendeuse", "rayon", "unite")})
        table.update_item(Key={"id": p["id"]}, UpdateExpression="SET etiquettes = :e, transcription = :t",
                          ConditionExpression="statut = :b",
                          ExpressionAttributeValues={":e": [{"nom": n, "confiance": Decimal(95)} for n in p["etiquettes"]],
                                                     ":t": p["transcription"], ":b": "brouillon"})
        # 2. Description proposée par Bedrock (le produit reste brouillon)
        st1, r = appel(URL_VALIDATION, {"action": "rediger", "id": p["id"]}, {"x-jaay-code": code})
        description = r.get("description", "")
        # 3. Publication avec le prix dit dans le vocal
        st2, r2 = appel(URL_VALIDATION, {"action": "publier", "id": p["id"], "produit": p["produit"], "prix": p["prix"],
                                         "rayon": p["rayon"], "unite": p["unite"], "description": description},
                        {"x-jaay-code": code})
        total += r.get("cout_fcfa", 0) or 0
        faits += 1
        ok = st0 == 200 and st1 == 200 and st2 == 200 and description
        print(f"{'OK ' if ok else 'ÉCHEC'} {p['id']:28} dépôt {st0} · rédaction {st1} · publication {st2}"
              + ("" if ok else f" · {r.get('erreur') or r2.get('erreur')}"))
        lignes.append({"id": p["id"], "produit": p["produit"], "depot_http": st0, "redaction_http": st1,
                       "publication_http": st2, "cout_fcfa": r.get("cout_fcfa"), "description": description})
    if not lignes:
        print("\nTout est déjà publié.")
        return
    reussis = sum(l["publication_http"] == 200 for l in lignes)
    print(f"\n{reussis}/{faits} produits publiés · coût Bedrock total : {total:.1f} F CFA")
    sortie = RACINE / "tests/resultats" / f"catalogue-tilene-{datetime.now():%Y%m%d-%H%M}.csv"
    with open(sortie, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    print(f"Résultats : {sortie.relative_to(RACINE)}")


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action not in ("verifier", "charger"):
        sys.exit(__doc__)
    {"verifier": verifier, "charger": charger}[action]()
