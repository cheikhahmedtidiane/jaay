"""Palier 5 · Jaay voit — analyse de chaque photo déposée dans entrees/<id>/photo.jpg.

Déclenchement : notification S3 (ObjectCreated) sur le compartiment photos.
1. Rekognition DetectLabels : que montre la photo ?
2. Rekognition DetectModerationLabels : la photo est-elle publiable ?
3. Table de correspondance (rayons.py) : étiquettes -> rayon de Jaay.
4. DynamoDB UpdateItem sur jaay-produits : rayon proposé + statut « brouillon »,
   ou statut « signale » si aucun produit n'est reconnu ou si la photo est inappropriée.
"""

import json
import os
import re
from datetime import datetime, timezone
from decimal import Decimal
from urllib.parse import unquote_plus

import boto3

from rayons import RAYONS, poids

rekognition = boto3.client("rekognition")
table = boto3.resource("dynamodb").Table(os.environ["TABLE_PRODUITS"])

# Seuils réglables sans redéployer le code (variables d'environnement de la fonction)
SEUIL_CONFIANCE = float(os.environ.get("SEUIL_CONFIANCE", "75"))  # étiquette prise en compte pour décider du rayon
SCORE_MINIMUM = float(os.environ.get("SCORE_MINIMUM", "0.6"))      # score minimal du meilleur rayon
SEUIL_MODERATION = float(os.environ.get("SEUIL_MODERATION", "60"))
CONFIANCE_ENREGISTREE = 50  # étiquettes gardées pour la description du palier 7

CLE_PHOTO = re.compile(r"^entrees/([A-Za-z0-9_-]+)/photo\.(jpe?g|png)$", re.IGNORECASE)


def journal(id_produit, etape, **details):
    """Une ligne JSON par étape, avec l'id du produit : la démo retrace le chemin de la photo."""
    print(json.dumps({"id": id_produit, "etape": etape, **details}, ensure_ascii=False))


def dec(nombre):
    """DynamoDB n'accepte pas les float : on passe par Decimal, arrondi à 0,1."""
    return Decimal(str(round(nombre, 1)))


def noms_de(etiquette):
    """Le nom d'une étiquette, plus ceux de ses parents et alias (« Mango » -> « Fruit », « Food »…)."""
    noms = [etiquette["Name"]]
    noms += [p["Name"] for p in etiquette.get("Parents", [])]
    noms += [a["Name"] for a in etiquette.get("Aliases", [])]
    return noms


def choisir_rayon(etiquettes):
    """Calcule un score par rayon à partir des étiquettes au-dessus du seuil de confiance.

    Chaque étiquette apporte confiance x poids (FORT 1.0, FAIBLE 0.4) au rayon qui lui
    correspond ; on garde le meilleur poids par étiquette pour ne pas compter deux fois
    une étiquette et son parent.
    """
    scores = {rayon: 0.0 for rayon in RAYONS}
    for etiquette in etiquettes:
        if etiquette["Confidence"] < SEUIL_CONFIANCE:
            continue
        for rayon in RAYONS:
            meilleur_poids = max(poids(nom, rayon) for nom in noms_de(etiquette))
            scores[rayon] += etiquette["Confidence"] / 100 * meilleur_poids

    meilleur = max(scores, key=scores.get)
    if scores[meilleur] < SCORE_MINIMUM:
        return None, scores
    return meilleur, scores


def analyser(bucket, cle):
    match = CLE_PHOTO.match(cle)
    if not match:
        print(json.dumps({"etape": "ignore", "cle": cle, "raison": "pas une photo entrees/<id>/photo.jpg"}))
        return
    id_produit = match.group(1)
    image = {"S3Object": {"Bucket": bucket, "Name": cle}}
    journal(id_produit, "photo_recue", bucket=bucket, cle=cle)

    labels = rekognition.detect_labels(
        Image=image, MaxLabels=25, MinConfidence=CONFIANCE_ENREGISTREE
    )["Labels"]
    journal(id_produit, "etiquettes", etiquettes=[f"{l['Name']} {l['Confidence']:.0f}%" for l in labels])

    moderation = rekognition.detect_moderation_labels(
        Image=image, MinConfidence=SEUIL_MODERATION
    )["ModerationLabels"]

    rayon, scores = choisir_rayon(labels)
    journal(id_produit, "rayon", rayon=rayon, scores={r: round(s, 2) for r, s in scores.items()})

    valeurs = {
        ":photo": cle,
        ":etiquettes": [{"nom": l["Name"], "confiance": dec(l["Confidence"])} for l in labels],
        ":scores": {r: dec(s * 100) for r, s in scores.items()},
        ":date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    expression = "SET photo = :photo, etiquettes = :etiquettes, scores_rayons = :scores, date_analyse = :date"

    if moderation:
        motif = "photo inappropriée : " + ", ".join(m["Name"] for m in moderation)
    elif rayon is None:
        motif = "aucun produit reconnu sur la photo"
    else:
        motif = None

    if motif:
        expression += ", statut = :signale, motif_signalement = :motif REMOVE rayon"
        valeurs[":signale"] = "signale"
        valeurs[":motif"] = motif
    else:
        # if_not_exists : on ne repasse jamais en brouillon un produit déjà validé
        expression += ", rayon = :rayon, statut = if_not_exists(statut, :brouillon) REMOVE motif_signalement"
        valeurs[":rayon"] = rayon
        valeurs[":brouillon"] = "brouillon"

    table.update_item(
        Key={"id": id_produit},
        UpdateExpression=expression,
        ExpressionAttributeValues=valeurs,
    )
    journal(id_produit, "produit_mis_a_jour", statut="signale" if motif else "brouillon", rayon=rayon, motif=motif)


def lambda_handler(event, context):
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        cle = unquote_plus(record["s3"]["object"]["key"])
        analyser(bucket, cle)
    return {"statut": "ok"}
