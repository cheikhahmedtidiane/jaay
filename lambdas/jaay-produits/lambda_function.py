"""Palier 4 · jaay-produits : catalogue public (GET) et enregistrement d'un brouillon (POST).

Renforcé au palier 7 (validation obligatoire) :
- GET ne renvoie que les produits PUBLIÉS, et seulement leurs champs publics
  (les brouillons et les produits signalés par la modération restent invisibles).
- POST ne peut plus écrire « statut » ni « description » : un nouveau produit naît toujours
  « brouillon », et seule la fonction jaay-validation (protégée par code) peut publier.
- POST refuse de modifier un produit déjà publié ou signalé (sinon on pourrait changer une
  fiche validée, ou réintroduire un produit écarté par la modération).
- Identifiant et champs validés (format, type, longueur).
"""
import json
import os
import re

import boto3
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
table = dynamodb.Table(os.environ["TABLE_PRODUITS"])

# Champs qu'un dépôt public peut renseigner, avec leur longueur maximale.
# Ni statut, ni description, ni prix : ils passent par la validation de la vendeuse.
CHAMPS_AUTORISES = {"vendeuse": 40, "photo": 120, "rayon": 30, "produit": 80, "unite": 20}
CHAMPS_PUBLICS = ("id", "produit", "prix", "unite", "rayon", "description", "vendeuse", "photo")
ID_VALIDE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

HEADERS = {
    "Content-Type": "application/json",
}


def reponse(code, corps):
    return {
        "statusCode": code,
        "headers": HEADERS,
        "body": json.dumps(corps, ensure_ascii=False, default=str),
    }


def catalogue_publie():
    noms = {f"#{c}": c for c in CHAMPS_PUBLICS} | {"#s": "statut"}
    params = {
        "FilterExpression": "#s = :publie",
        "ProjectionExpression": ", ".join(f"#{c}" for c in CHAMPS_PUBLICS),
        "ExpressionAttributeNames": noms,
        "ExpressionAttributeValues": {":publie": "publie"},
    }
    produits = []
    while True:
        page = table.scan(**params)
        produits += page.get("Items", [])
        if "LastEvaluatedKey" not in page:
            break
        params["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    for p in produits:
        p["statut"] = "publie"
        if "prix" in p:
            p["prix"] = int(p["prix"])
    return produits


def lambda_handler(event, context):
    methode = event.get("requestContext", {}).get("http", {}).get("method", "GET")

    if methode == "GET":
        return reponse(200, {"produits": catalogue_publie()})

    if methode == "POST":
        try:
            corps = json.loads(event.get("body") or "{}")
        except ValueError:
            return reponse(400, {"erreur": "corps JSON invalide"})
        id_produit = str(corps.get("id", ""))
        if not ID_VALIDE.match(id_produit):
            return reponse(400, {"erreur": "le champ id est obligatoire (lettres, chiffres, - et _)"})

        # Les champs non autorisés (statut, description…) sont ignorés, jamais enregistrés.
        champs = {k: str(corps[k]).strip()[:limite] for k, limite in CHAMPS_AUTORISES.items()
                  if isinstance(corps.get(k), (str, int, float)) and str(corps[k]).strip()}

        sets = [f"#{k} = :{k}" for k in champs if k != "rayon"]
        # Le palier 5 a peut-être déjà proposé le rayon : on ne l'écrase pas.
        if "rayon" in champs:
            sets.append("#rayon = if_not_exists(#rayon, :rayon)")
        sets.append("#statut = if_not_exists(#statut, :brouillon)")
        try:
            table.update_item(
                Key={"id": id_produit},
                UpdateExpression="SET " + ", ".join(sets),
                ConditionExpression="attribute_not_exists(#statut) OR #statut = :brouillon",
                ExpressionAttributeNames={f"#{k}": k for k in champs} | {"#statut": "statut"},
                ExpressionAttributeValues={f":{k}": v for k, v in champs.items()} | {":brouillon": "brouillon"},
            )
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return reponse(409, {"erreur": "produit déjà publié ou signalé : passez par l'espace vendeuse"})
            raise
        return reponse(200, {"id": id_produit, "ok": True, "statut": "brouillon"})

    return reponse(405, {"erreur": "méthode non prise en charge"})
