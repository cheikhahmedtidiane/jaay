"""jaay-url-photo : liens de dépôt temporaires (5 min) vers le bucket médias.

GET               -> un nouvel identifiant + un lien pour entrees/<id>/photo.jpg
GET ?vocal=webm   -> en plus, un lien pour entrees/<id>/vocal.m4a (message vocal de la vendeuse)

L'identifiant est toujours créé ici, jamais fourni par le navigateur : on ne peut donc pas
déposer un vocal sur le produit de quelqu'un d'autre. Le fichier vocal garde le nom
vocal.m4a (c'est ce nom qui déclenche jaay-transcription) ; son vrai format est transmis
par le Content-Type, que la transcription relit.
"""
import json
import os
import uuid

import boto3

s3 = boto3.client("s3", region_name="us-east-1")
FORMATS_AUDIO = {"webm": "audio/webm", "mp4": "audio/mp4", "mp3": "audio/mpeg", "ogg": "audio/ogg", "wav": "audio/wav"}


def lien(key, content_type):
    return s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": os.environ["BUCKET_PHOTOS"], "Key": key, "ContentType": content_type},
        ExpiresIn=300,
    )


def lambda_handler(event, context):
    id_produit = str(uuid.uuid4())
    key = f"entrees/{id_produit}/photo.jpg"
    corps = {"id": id_produit, "url": lien(key, "image/jpeg"), "key": key}

    fmt = ((event or {}).get("queryStringParameters") or {}).get("vocal")
    if fmt:
        if fmt not in FORMATS_AUDIO:
            return {"statusCode": 400, "body": json.dumps({"erreur": "format audio non pris en charge"})}
        key_vocal = f"entrees/{id_produit}/vocal.m4a"
        corps |= {"url_vocal": lien(key_vocal, FORMATS_AUDIO[fmt]), "key_vocal": key_vocal,
                  "content_type_vocal": FORMATS_AUDIO[fmt]}

    return {"statusCode": 200, "body": json.dumps(corps)}
