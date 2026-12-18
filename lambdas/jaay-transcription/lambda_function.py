"""Palier 6 - Jaay écoute.
Déclenchée par le dépôt de entrees/<id>/vocal.m4a : Transcribe (fr-FR, vocabulaire
personnalisé), extraction du produit, du prix et de l'unité, puis UpdateItem dans jaay-produits.
"""
import json, os, re, time, urllib.request
from urllib.parse import unquote_plus
import boto3

transcribe = boto3.client("transcribe", region_name="us-east-1")
s3 = boto3.client("s3", region_name="us-east-1")
dynamo = boto3.client("dynamodb", region_name="us-east-1")
TABLE = os.environ.get("TABLE_PRODUITS", "jaay-produits")
VOCABULAIRE = os.environ.get("VOCABULAIRE", "jaay-vocabulaire")


def log(id_, **kw):  # l'id est dans chaque ligne de journal (contrat de données)
    print(json.dumps({"id": id_, **kw}, ensure_ascii=False))


# ---------- Nombres en toutes lettres (ex. « mille cinq cents ») ----------
NB = {"zéro": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6,
      "sept": 7, "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "douze": 12, "treize": 13,
      "quatorze": 14, "quinze": 15, "seize": 16, "vingt": 20, "vingts": 20, "trente": 30,
      "quarante": 40, "cinquante": 50, "soixante": 60}
MOTS = list(NB) + ["cent", "cents", "mille"]


def mots_vers_nombre(texte):
    total = cur = 0
    prev = ""
    for w in re.split(r"[\s-]+", texte.lower()):
        if w == "et" or not w:
            continue
        if w in ("vingt", "vingts") and prev == "quatre":
            cur += 76          # quatre-vingt = 80
        elif w in NB:
            cur += NB[w]
        elif w in ("cent", "cents"):
            cur = (cur or 1) * 100
        elif w == "mille":
            total += (cur or 1) * 1000
            cur = 0
        prev = w
    return total + cur


UNITES = {"kilo": "kg", "kilos": "kg", "kg": "kg", "kilogramme": "kg", "pièce": "pièce", "piece": "pièce",
          "sachet": "sachet", "lot": "lot", "pot": "pot", "tas": "tas", "bol": "bol", "litre": "litre",
          "mètre": "mètre", "yard": "yard", "botte": "botte", "paquet": "paquet"}
MONNAIE = r"(?:francs?\s+cfa|francs?|fcfa|cfa|f\b)"
RE_CHIFFRES = re.compile(r"(\d{1,3}(?:[ \u202f\u00a0.]\d{3})+|\d+)\s*" + MONNAIE, re.I)
RE_MOTS = re.compile(r"((?:(?:%s)(?:[\s-]+(?:et|%s))*))\s+%s" % ("|".join(MOTS), "|".join(MOTS), MONNAIE), re.I)
RE_UNITE = re.compile(r"\b(?:le|la|l'|par|/)\s*(%s)\b" % "|".join(UNITES), re.I)
FILLERS = r"^(bonjour|salut|alors|voici|voilà|ici|c'est|ce sont|je vends|j'ai|des|du|de la|de l'|les|le|la|l'|un|une)\b[\s,']*"


def extraire(texte):
    """Renvoie (produit, prix, unite). Une valeur non trouvée reste None : on n'invente rien."""
    prix = debut = None
    m = RE_CHIFFRES.search(texte)
    if m:
        prix, debut = int(re.sub(r"\D", "", m.group(1))), m.start()
    else:
        m = RE_MOTS.search(texte)
        if m:
            prix, debut = mots_vers_nombre(m.group(1)), m.start()
    produit = texte[:debut] if debut is not None else texte
    produit = produit.strip(" ,.;:!?")
    produit = re.sub(r"[\s,]*(c'est|ça fait|est à|à|pour)$", "", produit, flags=re.I).strip(" ,.;:")
    prev = None
    while prev != produit:
        prev, produit = produit, re.sub(FILLERS, "", produit, flags=re.I).strip(" ,.;:")
    produit = produit[:1].upper() + produit[1:] if produit else None
    u = RE_UNITE.search(texte[debut:] if debut is not None else texte)
    unite = UNITES[u.group(1).lower()] if u else None
    return produit, prix, unite


# Le vocal enregistré dans le navigateur garde le nom vocal.m4a (déclencheur S3),
# mais son vrai format est dans le Content-Type posé par le lien de dépôt.
FORMATS = {"audio/webm": "webm", "audio/mp4": "mp4", "audio/x-m4a": "m4a", "audio/m4a": "m4a",
           "audio/mpeg": "mp3", "audio/ogg": "ogg", "audio/wav": "wav"}


def format_du_vocal(bucket, key):
    ct = s3.head_object(Bucket=bucket, Key=key).get("ContentType", "").split(";")[0].strip().lower()
    return FORMATS.get(ct, "m4a")


def transcrire(bucket, key, id_):
    nom = "jaay-%s-%d" % (re.sub(r"[^0-9A-Za-z._-]", "-", id_), int(time.time()))
    transcribe.start_transcription_job(
        TranscriptionJobName=nom, LanguageCode="fr-FR", MediaFormat=format_du_vocal(bucket, key),
        Media={"MediaFileUri": "s3://%s/%s" % (bucket, key)},
        Settings={"VocabularyName": VOCABULAIRE})
    log(id_, etape="transcription lancée", job=nom)
    while True:
        job = transcribe.get_transcription_job(TranscriptionJobName=nom)["TranscriptionJob"]
        etat = job["TranscriptionJobStatus"]
        if etat == "COMPLETED":
            with urllib.request.urlopen(job["Transcript"]["TranscriptFileUri"]) as r:
                return json.load(r)["results"]["transcripts"][0]["transcript"]
        if etat == "FAILED":
            raise RuntimeError(job.get("FailureReason", "échec Transcribe"))
        time.sleep(3)


def lambda_handler(event, context):
    for rec in event["Records"]:
        bucket = rec["s3"]["bucket"]["name"]
        key = unquote_plus(rec["s3"]["object"]["key"])
        id_ = key.split("/")[1]           # entrees/<id>/vocal.m4a
        try:
            texte = transcrire(bucket, key, id_)
            produit, prix, unite = extraire(texte)
            log(id_, etape="transcription", texte=texte, produit=produit, prix=prix, unite=unite)
            sets, vals = ["transcription = :t"], {":t": {"S": texte}}
            for champ, v, typ in (("produit", produit, "S"), ("prix", prix, "N"), ("unite", unite, "S")):
                if v is not None:
                    sets.append("%s = :%s" % (champ, champ))
                    vals[":" + champ] = {typ: str(v)}
            # Un vocal ne modifie jamais une fiche déjà publiée ou signalée : seulement un brouillon.
            vals[":b"] = {"S": "brouillon"}
            try:
                dynamo.update_item(TableName=TABLE, Key={"id": {"S": id_}},
                                   UpdateExpression="SET " + ", ".join(sets), ExpressionAttributeValues=vals,
                                   ConditionExpression="attribute_not_exists(statut) OR statut = :b")
            except dynamo.exceptions.ConditionalCheckFailedException:
                log(id_, etape="ignoré : la fiche n'est plus un brouillon")
                continue
            log(id_, etape="jaay-produits mis à jour")
        except Exception as e:
            log(id_, etape="erreur", message=str(e))
            raise
    return {"ok": True}
