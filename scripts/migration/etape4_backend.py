"""Étape 4 - Back-end Jaay sur le nouveau compte (851844343568), rejouable sans risque.

Crée UNIQUEMENT des ressources préfixées jaay-equipe3-, étiquetées Projet=jaay-equipe3,
et ne modifie rien d'autre sur ce compte partagé.

  python etape4_backend.py prerequis     garde-fou Bedrock, code vendeuse (SSM chiffré), vocabulaire Transcribe
  python etape4_backend.py lambdas       6 rôles + 6 fonctions + URLs HTTPS (CORS = vitrine uniquement)
  python etape4_backend.py declencheurs  CORS du bucket médias + déclenchement photo/vocal

Prérequis : pip install boto3 "botocore[crt]" ; session « aws login --profile jaay-nouveau ».
"""
import io
import json
import secrets
import string
import sys
import time
import zipfile
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

PROFIL, REGION, COMPTE = "jaay-nouveau", "us-east-1", "851844343568"
P = "jaay-equipe3"
TABLE = f"{P}-produits"
BUCKET_SITE = f"{P}-site-{COMPTE}"
BUCKET_MEDIAS = f"{P}-medias-{COMPTE}"
VITRINE = "https://dttt9vl59j5zc.cloudfront.net"
GARDE_FOU = f"{P}-garde-fou"
PARAM_CODE = f"/{P}/code-vendeuse"
VOCABULAIRE = f"{P}-vocabulaire"
MODEL_ID = "us.anthropic.claude-haiku-4-5-20251001-v1:0"
MODELE = "anthropic.claude-haiku-4-5-20251001-v1:0"
PRIX = {"PRIX_ENTREE_M": "1.10", "PRIX_SORTIE_M": "5.50"}
TAGS = {"Projet": P}

ICI = Path(__file__).resolve().parent
DEPOT = ICI.parent.parent                                         # racine du dépôt Git
RESULTAT = ICI / "etape4-resultat.json"

s = boto3.Session(profile_name=PROFIL, region_name=REGION)
iam, lam, logs = s.client("iam"), s.client("lambda"), s.client("logs")
ARN_TABLE = f"arn:aws:dynamodb:{REGION}:{COMPTE}:table/{TABLE}"
ARN_ENTREES = f"arn:aws:s3:::{BUCKET_MEDIAS}/entrees/*"


def etat():
    return json.loads(RESULTAT.read_text()) if RESULTAT.exists() else {}


def sauver(**kw):
    d = etat(); d.update(kw)
    RESULTAT.write_text(json.dumps(d, indent=2))


def verifier_compte():
    ident = s.client("sts").get_caller_identity()
    if ident["Account"] != COMPTE:
        sys.exit(f"ARRÊT : profil {PROFIL} pointe sur le compte {ident['Account']}, pas {COMPTE}.")
    print("Compte vérifié :", ident["Arn"])


# ---------------------------------------------------------------- prérequis
def prerequis():
    br = s.client("bedrock")
    # 1. Garde-fou (même définition que le dépôt, nom et étiquette propres à l'équipe)
    existants = [g for g in br.list_guardrails()["guardrails"] if g["name"] == GARDE_FOU]
    if existants:
        gid = existants[0]["id"]
        print(f"Garde-fou {GARDE_FOU} : existe déjà ({gid}).")
    else:
        d = json.loads((DEPOT / "bedrock/garde-fou.json").read_text(encoding="utf-8"))
        d["name"] = GARDE_FOU
        d["tags"] = [{"key": "Projet", "value": P}]
        gid = br.create_guardrail(**d)["guardrailId"]
        print(f"Garde-fou créé : {gid}")
    versions = [v["version"] for v in br.list_guardrails(guardrailIdentifier=gid)["guardrails"]
                if v["version"] != "DRAFT"]
    version = max(versions, key=int) if versions else br.create_guardrail_version(
        guardrailIdentifier=gid, description="Version figée pour la démo")["version"]
    print(f"Version du garde-fou : {version}")
    sauver(guardrail_id=gid, guardrail_version=version)

    # 2. Code vendeuse : aléatoire, chiffré (SecureString), JAMAIS affiché
    ssm = s.client("ssm")
    try:
        ssm.get_parameter(Name=PARAM_CODE)
        print(f"Code vendeuse {PARAM_CODE} : existe déjà (non affiché).")
    except ssm.exceptions.ParameterNotFound:
        a = string.ascii_uppercase + string.digits
        code = "-".join("".join(secrets.choice(a) for _ in range(4)) for _ in range(3))
        ssm.put_parameter(Name=PARAM_CODE, Value=code, Type="SecureString",
                          Description="Code de l'espace vendeuse Jaay (equipe 3)",
                          Tags=[{"Key": "Projet", "Value": P}])
        print(f"Code vendeuse créé dans {PARAM_CODE} (chiffré, non affiché).")

    # 3. Vocabulaire Transcribe (palier 6)
    tr = s.client("transcribe")
    fichier = ICI / "vocabulaire-jaay.txt"
    cle = "vocabulaire/vocabulaire-jaay.txt"
    s.client("s3").upload_file(str(fichier), BUCKET_MEDIAS, cle)
    try:
        tr.get_vocabulary(VocabularyName=VOCABULAIRE)
        # Déjà là : on le met à jour avec la liste du dépôt (mots du marché ajoutés au fil du projet)
        tr.update_vocabulary(VocabularyName=VOCABULAIRE, LanguageCode="fr-FR",
                             VocabularyFileUri=f"s3://{BUCKET_MEDIAS}/{cle}")
        print(f"Vocabulaire {VOCABULAIRE} : mis à jour (prêt en 1 à 2 min).")
    except tr.exceptions.BadRequestException:
        tr.create_vocabulary(VocabularyName=VOCABULAIRE, LanguageCode="fr-FR",
                             VocabularyFileUri=f"s3://{BUCKET_MEDIAS}/{cle}",
                             Tags=[{"Key": "Projet", "Value": P}])
        print(f"Vocabulaire {VOCABULAIRE} en préparation (prêt en 1 à 2 min).")


# ---------------------------------------------------------------- lambdas
def politiques(e):
    gid = e["guardrail_id"]
    bedrock = [
        {"Sid": "AppelerLeModeleViaLeProfilUS", "Effect": "Allow", "Action": "bedrock:InvokeModel",
         "Resource": [f"arn:aws:bedrock:{REGION}:{COMPTE}:inference-profile/{MODEL_ID}"]
                     + [f"arn:aws:bedrock:{r}::foundation-model/{MODELE}" for r in ("us-east-1", "us-east-2", "us-west-2")]},
        {"Sid": "AppliquerLeGardeFou", "Effect": "Allow", "Action": "bedrock:ApplyGuardrail",
         "Resource": [f"arn:aws:bedrock:{REGION}:{COMPTE}:guardrail/{gid}",
                      f"arn:aws:bedrock:*:{COMPTE}:guardrail-profile/us.guardrail.v1:0",
                      "arn:aws:bedrock:*::guardrail-profile/us.guardrail.v1:0"]},
    ]
    dyn = lambda *a: {"Sid": "TableDuProjet", "Effect": "Allow", "Action": [f"dynamodb:{x}" for x in a], "Resource": ARN_TABLE}
    return {
        "produits": [dyn("GetItem", "Scan", "UpdateItem")],
        "url-photo": [{"Sid": "DeposerDansEntrees", "Effect": "Allow", "Action": "s3:PutObject", "Resource": ARN_ENTREES}],
        "rekognition": [
            {"Sid": "AnalyserLesImages", "Effect": "Allow",
             "Action": ["rekognition:DetectLabels", "rekognition:DetectModerationLabels"], "Resource": "*"},
            {"Sid": "LireLesPhotos", "Effect": "Allow", "Action": "s3:GetObject", "Resource": ARN_ENTREES},
            dyn("UpdateItem")],
        "transcription": [
            {"Sid": "LireLesVocaux", "Effect": "Allow", "Action": "s3:GetObject", "Resource": ARN_ENTREES},
            {"Sid": "LancerEtSuivreTranscribe", "Effect": "Allow",
             "Action": ["transcribe:StartTranscriptionJob", "transcribe:GetTranscriptionJob"], "Resource": "*"},
            dyn("UpdateItem")],
        "assistant": [dyn("Scan")] + bedrock,
        "validation": [dyn("Scan", "GetItem", "UpdateItem"),
                       {"Sid": "LireLeCodeVendeuse", "Effect": "Allow", "Action": "ssm:GetParameter",
                        "Resource": f"arn:aws:ssm:{REGION}:{COMPTE}:parameter{PARAM_CODE}"}] + bedrock,
    }


def fonctions(e):
    g = {"GUARDRAIL_ID": e["guardrail_id"], "GUARDRAIL_VERSION": e["guardrail_version"]}
    return {  # nom court: (dossier du code, timeout, mémoire, variables, CORS ou None)
        "produits": (DEPOT / "lambdas/jaay-produits", 3, 128, {"TABLE_PRODUITS": TABLE},
                     {"AllowMethods": ["GET", "POST"], "AllowHeaders": ["content-type"]}),
        "url-photo": (DEPOT / "lambdas/jaay-url-photo", 3, 128, {"BUCKET_PHOTOS": BUCKET_MEDIAS},
                      {"AllowMethods": ["GET", "POST"], "AllowHeaders": ["content-type"]}),
        "rekognition": (DEPOT / "lambdas/jaay-rekognition", 30, 256,
                        {"TABLE_PRODUITS": TABLE, "SEUIL_CONFIANCE": "75", "SCORE_MINIMUM": "0.6",
                         "SEUIL_MODERATION": "60"}, None),
        "transcription": (DEPOT / "lambdas/jaay-transcription", 120, 256,
                          {"TABLE_PRODUITS": TABLE, "VOCABULAIRE": VOCABULAIRE}, None),
        "assistant": (DEPOT / "lambdas/jaay-assistant", 30, 256,
                      {"TABLE_PRODUITS": TABLE, "MODEL_ID": MODEL_ID, **g, **PRIX},
                      {"AllowMethods": ["POST"], "AllowHeaders": ["content-type"]}),
        "validation": (DEPOT / "lambdas/jaay-validation", 30, 256,
                       {"TABLE_PRODUITS": TABLE, "MODEL_ID": MODEL_ID, "PARAM_CODE": PARAM_CODE, **g, **PRIX},
                       {"AllowMethods": ["POST"], "AllowHeaders": ["content-type", "x-jaay-code"]}),
    }


def paquet(dossier):
    t = io.BytesIO()
    with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(dossier.glob("*.py")):
            z.write(f, f.name)
    return t.getvalue()


def role(court, statements):
    nom = f"{P}-lambda-{court}-role"
    confiance = {"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole",
        "Condition": {"StringEquals": {"aws:SourceAccount": COMPTE}}}]}
    try:
        arn = iam.create_role(RoleName=nom, AssumeRolePolicyDocument=json.dumps(confiance),
                              Description="Jaay equipe 3", Tags=[{"Key": "Projet", "Value": P}])["Role"]["Arn"]
        print(f"  rôle {nom} créé")
    except iam.exceptions.EntityAlreadyExistsException:
        arn = iam.get_role(RoleName=nom)["Role"]["Arn"]
        print(f"  rôle {nom} : existe déjà, politique remise à jour")
    iam.put_role_policy(RoleName=nom, PolicyName=f"{P}-{court}",
                        PolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": statements}))
    iam.attach_role_policy(RoleName=nom, PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole")
    return arn


def deployer(court, dossier, timeout, memoire, env, cors, statements):
    nom = f"{P}-{court}"
    print(f"\n== {nom}")
    arn_role = role(court, statements)
    code = paquet(dossier)
    attendre = lambda: lam.get_waiter("function_updated_v2").wait(FunctionName=nom)
    try:
        lam.get_function(FunctionName=nom)
        lam.update_function_code(FunctionName=nom, ZipFile=code); attendre()
        lam.update_function_configuration(FunctionName=nom, Role=arn_role, Timeout=timeout, MemorySize=memoire,
                                          Environment={"Variables": env})
        print("  fonction mise à jour")
    except lam.exceptions.ResourceNotFoundException:
        for essai in range(12):     # un rôle neuf met quelques secondes à être visible par Lambda
            try:
                lam.create_function(FunctionName=nom, Runtime="python3.12", Role=arn_role,
                                    Handler="lambda_function.lambda_handler", Code={"ZipFile": code},
                                    Timeout=timeout, MemorySize=memoire, Environment={"Variables": env},
                                    Description="Jaay equipe 3", Tags=TAGS)
                break
            except lam.exceptions.InvalidParameterValueException:
                if essai == 11:
                    raise
                time.sleep(5)
        print("  fonction créée")
    attendre()
    groupe = f"/aws/lambda/{nom}"
    try:
        logs.create_log_group(logGroupName=groupe, tags=TAGS)
    except logs.exceptions.ResourceAlreadyExistsException:
        pass
    logs.put_retention_policy(logGroupName=groupe, retentionInDays=14)
    if not cors:
        return nom, None
    c = {"AllowOrigins": [VITRINE], "MaxAge": 300, **cors}
    try:
        url = lam.create_function_url_config(FunctionName=nom, AuthType="NONE", Cors=c)["FunctionUrl"]
    except lam.exceptions.ResourceConflictException:
        url = lam.update_function_url_config(FunctionName=nom, AuthType="NONE", Cors=c)["FunctionUrl"]
    for sid, action, cond in [("FunctionURLAllowPublicAccess", "lambda:InvokeFunctionUrl", {"FunctionUrlAuthType": "NONE"}),
                              ("FunctionURLAllowInvokeAction", "lambda:InvokeFunction", {"InvokedViaFunctionUrl": True})]:
        try:
            lam.add_permission(FunctionName=nom, StatementId=sid, Action=action, Principal="*", **cond)
        except lam.exceptions.ResourceConflictException:
            pass
    print(f"  URL : {url}")
    return nom, url


def lambdas():
    e = etat()
    if "guardrail_id" not in e:
        sys.exit("Lance d'abord : python etape4_backend.py prerequis")
    pol, urls = politiques(e), {}
    for court, (dossier, t, m, env, cors) in fonctions(e).items():
        nom, url = deployer(court, dossier, t, m, env, cors, pol[court])
        if url:
            urls[nom] = url
    sauver(urls=urls)
    print("\nRésumé des URLs :")
    for n, u in urls.items():
        print(f"  {n:24} {u}")


# ---------------------------------------------------------------- déclencheurs
def declencheurs():
    s3 = s.client("s3")
    s3.put_bucket_cors(Bucket=BUCKET_MEDIAS, CORSConfiguration={"CORSRules": [{
        "AllowedOrigins": [VITRINE], "AllowedMethods": ["PUT"], "AllowedHeaders": ["Content-Type"],
        "ExposeHeaders": ["ETag"], "MaxAgeSeconds": 3000}]})
    print("CORS du bucket médias : PUT autorisé depuis la vitrine uniquement.")
    regles = []
    for court, suffixe in (("rekognition", "photo.jpg"), ("transcription", "vocal.m4a")):
        nom = f"{P}-{court}"
        try:
            lam.add_permission(FunctionName=nom, StatementId="S3MediasInvoke", Action="lambda:InvokeFunction",
                               Principal="s3.amazonaws.com", SourceArn=f"arn:aws:s3:::{BUCKET_MEDIAS}",
                               SourceAccount=COMPTE)
        except lam.exceptions.ResourceConflictException:
            pass
        regles.append({"Id": f"{nom}-declencheur",
                       "LambdaFunctionArn": lam.get_function(FunctionName=nom)["Configuration"]["FunctionArn"],
                       "Events": ["s3:ObjectCreated:*"],
                       "Filter": {"Key": {"FilterRules": [{"Name": "prefix", "Value": "entrees/"},
                                                          {"Name": "suffix", "Value": suffixe}]}}})
    s3.put_bucket_notification_configuration(Bucket=BUCKET_MEDIAS,
                                             NotificationConfiguration={"LambdaFunctionConfigurations": regles})
    print("Déclencheurs : entrees/…/photo.jpg → rekognition, entrees/…/vocal.m4a → transcription.")


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action not in ("prerequis", "lambdas", "declencheurs"):
        sys.exit(__doc__)
    try:
        verifier_compte()
        {"prerequis": prerequis, "lambdas": lambdas, "declencheurs": declencheurs}[action]()
    except ClientError as err:
        sys.exit(f"Erreur AWS : {err}")
