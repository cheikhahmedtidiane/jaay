import boto3
import json
import os

dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
table = dynamodb.Table(os.environ["TABLE_PRODUITS"])

CHAMPS_AUTORISES = {
    "vendeuse", "statut", "photo", "rayon",
    "produit", "transcription", "unite", "description",
}

HEADERS = {
    "Access-Control-Allow-Origin": "https://d32pj2anlnzatp.cloudfront.net",
    "Content-Type": "application/json",
}


def reponse(code, corps):
    return {
        "statusCode": code,
        "headers": HEADERS,
        "body": json.dumps(corps, ensure_ascii=False),
    }


def lambda_handler(event, context):
    methode = event.get("requestContext", {}).get("http", {}).get("method", "GET")

    if methode == "GET":
        resultat = table.scan()
        return reponse(200, {"produits": resultat.get("Items", [])})

    if methode == "POST":
        corps = json.loads(event.get("body") or "{}")
        id_produit = corps.get("id")
        if not id_produit:
            return reponse(400, {"erreur": "le champ id est obligatoire"})

        champs = {k: v for k, v in corps.items() if k in CHAMPS_AUTORISES}
        champs.setdefault("statut", "brouillon")

        table.update_item(
            Key={"id": id_produit},
            UpdateExpression="SET " + ", ".join(f"#{k} = :{k}" for k in champs),
            ExpressionAttributeNames={f"#{k}": k for k in champs},
            ExpressionAttributeValues={f":{k}": v for k, v in champs.items()},
        )
        return reponse(200, {"id": id_produit, "ok": True})

    return reponse(405, {"erreur": "méthode non prise en charge"})