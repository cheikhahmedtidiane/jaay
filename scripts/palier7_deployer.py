"""Palier 7 · déploiement (rejouable) : assistant, espace vendeuse, garde-fou, durcissement.

Prérequis : python 3.12, pip install boto3 "botocore[crt]", session « aws login --region us-east-1 ».
Le garde-fou (bedrock/garde-fou.json) et le code vendeuse (SSM /jaay/code-vendeuse) sont créés
une seule fois, voir docs/preuves/palier7.md.

Usage : python scripts/palier7_deployer.py
"""
import io
import json
import time
import zipfile
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

REGION = "us-east-1"
COMPTE = "502663752660"
TABLE = "jaay-produits"
ORIGINE_VITRINE = "https://d32pj2anlnzatp.cloudfront.net"
MODEL_ID = "us.anthropic.claude-haiku-4-5-20251001-v1:0"
PRIX = {"PRIX_ENTREE_M": "1.10", "PRIX_SORTIE_M": "5.50"}   # $ / million de jetons (profil US)
GUARDRAIL = {"GUARDRAIL_ID": "trqdpih2iiy4", "GUARDRAIL_VERSION": "1"}
TAGS = {"Projet": "jaay"}

RACINE = Path(__file__).resolve().parent.parent
s = boto3.Session(region_name=REGION)
iam, lam, logs = s.client("iam"), s.client("lambda"), s.client("logs")

FONCTIONS = {
    "jaay-assistant": {
        "role": "jaay-lambda-assistant-role",
        "politique": "iam/palier7-assistant-politique.json",
        "env": {"TABLE_PRODUITS": TABLE, "MODEL_ID": MODEL_ID, **GUARDRAIL, **PRIX},
        "en_tetes": ["content-type"],
    },
    "jaay-validation": {
        "role": "jaay-lambda-validation-role",
        "politique": "iam/palier7-validation-politique.json",
        "env": {"TABLE_PRODUITS": TABLE, "MODEL_ID": MODEL_ID, "PARAM_CODE": "/jaay/code-vendeuse",
                **GUARDRAIL, **PRIX},
        "en_tetes": ["content-type", "x-jaay-code"],
    },
}


def titre(t):
    print(f"\n== {t}")


def paquet(dossier):
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted((RACINE / "lambdas" / dossier).glob("*.py")):
            z.write(f, f.name)
    return tampon.getvalue()


def role(nom, politique):
    confiance = (RACINE / "iam/confiance-lambda.json").read_text(encoding="utf-8")
    try:
        arn = iam.create_role(RoleName=nom, AssumeRolePolicyDocument=confiance,
                              Description="Palier 7 (Jaay)",
                              Tags=[{"Key": k, "Value": v} for k, v in TAGS.items()])["Role"]["Arn"]
        print(f"Rôle {nom} créé.")
        neuf = True
    except iam.exceptions.EntityAlreadyExistsException:
        arn = iam.get_role(RoleName=nom)["Role"]["Arn"]
        print(f"Rôle {nom} : existe déjà, politique mise à jour.")
        neuf = False
    iam.put_role_policy(RoleName=nom, PolicyName=nom.replace("-role", ""),
                        PolicyDocument=(RACINE / politique).read_text(encoding="utf-8"))
    iam.attach_role_policy(RoleName=nom,
                           PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole")
    return arn, neuf


def attendre(nom):
    lam.get_waiter("function_updated_v2").wait(FunctionName=nom)


def fonction(nom, cfg):
    arn_role, neuf = role(cfg["role"], cfg["politique"])
    code = paquet(nom)
    try:
        lam.get_function(FunctionName=nom)
        lam.update_function_code(FunctionName=nom, ZipFile=code)
        attendre(nom)
        lam.update_function_configuration(FunctionName=nom, Role=arn_role, Timeout=30, MemorySize=256,
                                          Environment={"Variables": cfg["env"]})
        print(f"Fonction {nom} mise à jour.")
    except lam.exceptions.ResourceNotFoundException:
        for essai in range(10):    # un rôle neuf met quelques secondes à être visible par Lambda
            try:
                lam.create_function(FunctionName=nom, Runtime="python3.12", Role=arn_role,
                                    Handler="lambda_function.lambda_handler", Code={"ZipFile": code},
                                    Timeout=30, MemorySize=256, Environment={"Variables": cfg["env"]},
                                    Description="Palier 7 (Jaay)", Tags=TAGS)
                break
            except lam.exceptions.InvalidParameterValueException:
                if essai == 9:
                    raise
                time.sleep(5)
        print(f"Fonction {nom} créée.")
    attendre(nom)

    # Journaux : conservés 14 jours (ni plus de coût, ni de données clients gardées sans fin).
    groupe = f"/aws/lambda/{nom}"
    try:
        logs.create_log_group(logGroupName=groupe, tags=TAGS)
    except logs.exceptions.ResourceAlreadyExistsException:
        pass
    logs.put_retention_policy(logGroupName=groupe, retentionInDays=14)

    # URL publique (HTTPS), appelable seulement depuis la vitrine CloudFront (CORS).
    cors = {"AllowOrigins": [ORIGINE_VITRINE], "AllowMethods": ["POST"],
            "AllowHeaders": cfg["en_tetes"], "MaxAge": 300}
    try:
        url = lam.create_function_url_config(FunctionName=nom, AuthType="NONE", Cors=cors)["FunctionUrl"]
    except lam.exceptions.ResourceConflictException:
        url = lam.update_function_url_config(FunctionName=nom, AuthType="NONE", Cors=cors)["FunctionUrl"]
    for sid, action, condition in [
        ("FunctionURLAllowPublicAccess", "lambda:InvokeFunctionUrl", {"FunctionUrlAuthType": "NONE"}),
        ("FunctionURLAllowInvokeAction", "lambda:InvokeFunction", {"InvokedViaFunctionUrl": True}),
    ]:
        try:
            lam.add_permission(FunctionName=nom, StatementId=sid, Action=action, Principal="*", **condition)
        except lam.exceptions.ResourceConflictException:
            pass
    print(f"URL : {url}")
    return url


def main():
    print("Identité :", s.client("sts").get_caller_identity()["Arn"])
    urls = {}
    for nom, cfg in FONCTIONS.items():
        titre(nom)
        urls[nom] = fonction(nom, cfg)

    titre("jaay-produits (palier 4) : code durci")
    lam.update_function_code(FunctionName="jaay-produits", ZipFile=paquet("jaay-produits"))
    attendre("jaay-produits")
    print("Code mis à jour : statut et description refusés au dépôt public, GET limité aux produits publiés.")

    titre("Groupe jaay-lecture : refus explicite de lire les secrets /jaay/*")
    iam.put_group_policy(GroupName="jaay-lecture", PolicyName="jaay-lecture-refus-secrets",
                         PolicyDocument=(RACINE / "iam/jaay-lecture-refus-secrets.json").read_text(encoding="utf-8"))
    print("Politique en ligne appliquée.")

    titre("Résumé")
    for nom, url in urls.items():
        print(f"{nom:16} {url}")


if __name__ == "__main__":
    try:
        main()
    except ClientError as e:
        raise SystemExit(f"Erreur AWS : {e}")
