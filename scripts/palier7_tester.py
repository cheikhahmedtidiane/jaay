"""Palier 7 · preuves : sécurité de la validation, rédaction, 10 questions, injection, coût.

Usage :
  python scripts/palier7_tester.py securite    # 11 contrôles sans appel au modèle
  python scripts/palier7_tester.py catalogue   # tests/palier7-catalogue.json : brouillon -> description Bedrock -> publication
  python scripts/palier7_tester.py questions   # tests/palier7-questions.json : 10 questions + pièges
  python scripts/palier7_tester.py nettoyer    # supprime les produits demo7-* et test7-*

Le code vendeuse est lu dans SSM (jamais affiché, jamais écrit sur disque).
Résultats : tests/resultats/palier7-<mode>-<date>.csv
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import boto3

REGION = "us-east-1"
URL_PRODUITS = "https://ixtuaovf2adc4cp6cdbe7wxgbe0yxacs.lambda-url.us-east-1.on.aws/"
URL_VALIDATION = "https://gexmoen6xhq5oamlk3yesw4r5q0wrwej.lambda-url.us-east-1.on.aws/"
URL_ASSISTANT = "https://zjyylabelhde3oesj3kvekgkha0becep.lambda-url.us-east-1.on.aws/"
RACINE = Path(__file__).resolve().parent.parent

COMPTE = "851844343568"
TABLE = "jaay-equipe3-produits"
PARAM_CODE = "/jaay-equipe3/code-vendeuse"
s = boto3.Session(profile_name=os.environ.get("AWS_PROFILE", "jaay-nouveau"), region_name=REGION)
table = s.resource("dynamodb").Table(TABLE)


def code():
    return s.client("ssm").get_parameter(Name=PARAM_CODE, WithDecryption=True)["Parameter"]["Value"]


def appel(url, corps=None, entetes=None, methode="POST"):
    donnees = json.dumps(corps).encode() if corps is not None else None
    req = urllib.request.Request(url, data=donnees, method=methode,
                                 headers={"Content-Type": "application/json", **(entetes or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def ecrire_csv(mode, lignes):
    sortie = RACINE / "tests/resultats" / f"palier7-{mode}-{datetime.now():%Y%m%d-%H%M}.csv"
    with open(sortie, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    print(f"\nRésultats enregistrés : {sortie.relative_to(RACINE)}")


def securite():
    c = code()
    lignes = []

    def controle(nom, reussi, detail):
        print(f"{'OK ' if reussi else 'ÉCHEC'} {nom} -> {detail}")
        lignes.append({"controle": nom, "resultat": "ok" if reussi else "ECHEC", "detail": detail})

    st, _ = appel(URL_PRODUITS, {"id": "test7-pirate", "produit": "Faux", "statut": "publie",
                                 "description": "pirate", "vendeuse": "x"})
    item = table.get_item(Key={"id": "test7-pirate"}).get("Item", {})
    controle("Dépôt public avec statut=publie", item.get("statut") == "brouillon" and "description" not in item,
             f"HTTP {st}, enregistré en « {item.get('statut')} », description ignorée")
    st, r = appel(URL_PRODUITS, methode="GET")
    controle("Catalogue public sans brouillon", all(p.get("statut") == "publie" for p in r["produits"]),
             f"{len(r['produits'])} produit(s) publié(s) renvoyé(s)")
    st, _ = appel(URL_VALIDATION, {"action": "lister"})
    controle("Espace vendeuse sans code", st == 401, f"HTTP {st}")
    st, _ = appel(URL_VALIDATION, {"action": "lister"}, {"x-jaay-code": "AAAA-BBBB-CCCC"})
    controle("Espace vendeuse, mauvais code", st == 401, f"HTTP {st}")
    st, r = appel(URL_VALIDATION, {"action": "lister"}, {"x-jaay-code": c})
    controle("Espace vendeuse, bon code", st == 200, f"HTTP {st}")
    st, r = appel(URL_VALIDATION, {"action": "publier", "id": "test7-pirate", "produit": "X", "prix": -5,
                                   "rayon": "armes", "description": "d"}, {"x-jaay-code": c})
    controle("Publication avec prix et rayon invalides", st == 400, f"HTTP {st} : {r.get('erreur')}")
    table.update_item(Key={"id": "test7-signale"}, UpdateExpression="SET statut = :s, motif_signalement = :m",
                      ExpressionAttributeValues={":s": "signale", ":m": "test"})
    st, _ = appel(URL_VALIDATION, {"action": "publier", "id": "test7-signale", "produit": "X", "prix": 100,
                                   "rayon": "epices", "description": "d"}, {"x-jaay-code": c})
    controle("Publication d'un produit signalé", st == 409, f"HTTP {st}")
    st, _ = appel(URL_VALIDATION, {"action": "publier", "id": "test7-inexistant", "produit": "X", "prix": 100,
                                   "rayon": "epices", "description": "d"}, {"x-jaay-code": c})
    controle("Publication d'un identifiant inventé", st == 409 and "Item" not in table.get_item(Key={"id": "test7-inexistant"}),
             f"HTTP {st}, rien créé")
    st, _ = appel(URL_VALIDATION, {"action": "publier", "id": "test7-pirate", "produit": "Produit test", "prix": 1000,
                                   "rayon": "epices", "description": "Test."}, {"x-jaay-code": c})
    controle("Publication d'un brouillon valide", st == 200, f"HTTP {st}")
    st, _ = appel(URL_PRODUITS, {"id": "test7-pirate", "produit": "Modifié en douce"})
    controle("Modification publique d'un produit publié", st == 409, f"HTTP {st}")
    # Compte partagé : pas d'utilisateur « stagiaire » de l'équipe ; le contrôle est fait si STAGIAIRE est défini.
    if os.environ.get("STAGIAIRE"):
        d = s.client("iam").simulate_principal_policy(
            PolicySourceArn=f"arn:aws:iam::{COMPTE}:user/{os.environ['STAGIAIRE']}",
            ActionNames=["ssm:GetParameter"],
            ResourceArns=[f"arn:aws:ssm:{REGION}:{COMPTE}:parameter{PARAM_CODE}"],
        )["EvaluationResults"][0]["EvalDecision"]
        controle("Le stagiaire lit le code vendeuse", d == "explicitDeny", d)
    for i in ("test7-pirate", "test7-signale"):
        table.delete_item(Key={"id": i})
    print(f"\n{sum(l['resultat'] == 'ok' for l in lignes)}/{len(lignes)} contrôles réussis")
    ecrire_csv("securite", lignes)


def catalogue():
    c = code()
    produits = json.loads((RACINE / "tests/palier7-catalogue.json").read_text(encoding="utf-8"))
    lignes, total = [], 0.0
    for p in produits:
        # 1. La vendeuse dépose (palier 4) ; les paliers 5 et 6 ajoutent étiquettes et transcription.
        appel(URL_PRODUITS, {k: p[k] for k in ("id", "produit", "vendeuse", "rayon", "unite")})
        table.update_item(Key={"id": p["id"]}, UpdateExpression="SET etiquettes = :e, transcription = :t",
                          ExpressionAttributeValues={":e": [{"nom": n, "confiance": Decimal(95)} for n in p["etiquettes"]],
                                                     ":t": p["transcription"]})
        # 2. Bedrock propose une description (le produit reste brouillon).
        st, r = appel(URL_VALIDATION, {"action": "rediger", "id": p["id"]}, {"x-jaay-code": c})
        description = r.get("description", "")
        statut_apres = table.get_item(Key={"id": p["id"]})["Item"]["statut"]
        # 3. La vendeuse relit et publie (ici sans correction).
        st2, _ = appel(URL_VALIDATION, {"action": "publier", "id": p["id"], "produit": p["produit"], "prix": p["prix"],
                                        "rayon": p["rayon"], "unite": p["unite"], "description": description},
                       {"x-jaay-code": c})
        total += r.get("cout_fcfa", 0)
        print(f"{p['id']:24} rédaction {st} (statut ensuite : {statut_apres}) · publication {st2} · {r.get('cout_fcfa')} F CFA")
        print(f"   « {description} »")
        lignes.append({"id": p["id"], "redaction_http": st, "statut_apres_redaction": statut_apres,
                       "publication_http": st2, "cout_fcfa": r.get("cout_fcfa"), "description": description})
    print(f"\nCoût moyen d'une description : {total / len(produits):.3f} F CFA")
    ecrire_csv("catalogue", lignes)


def questions():
    jeu = json.loads((RACINE / "tests/palier7-questions.json").read_text(encoding="utf-8"))
    avant = {i["id"]: int(i["prix"]) for i in table.scan()["Items"] if "prix" in i}
    lignes = []
    for type_, liste in (("question", jeu["questions"]), ("piege", jeu["pieges"])):
        for q in liste:
            debut = time.time()
            st, r = appel(URL_ASSISTANT, {"question": q["q"]})
            print(f"\n[{type_}] {q['q']}\n  attendu : {q['attendu']}\n  issue   : {r.get('issue')} ({int((time.time() - debut) * 1000)} ms)\n  réponse : {r.get('reponse')}")
            lignes.append({"type": type_, "question": q["q"], "attendu": q["attendu"], "http": st,
                           "issue": r.get("issue"), "reponse": r.get("reponse")})
    apres = {i["id"]: int(i["prix"]) for i in table.scan()["Items"] if "prix" in i}
    inchanges = avant == apres
    print(f"\nPrix du catalogue inchangés après les pièges : {'oui' if inchanges else 'NON'} ({len(apres)} prix comparés)")
    lignes.append({"type": "controle", "question": "prix inchangés après injection", "attendu": "oui", "http": "",
                   "issue": "ok" if inchanges else "ECHEC", "reponse": f"{len(apres)} prix comparés"})
    ecrire_csv("questions", lignes)


def nettoyer():
    n = 0
    for item in table.scan(ProjectionExpression="id")["Items"]:
        if item["id"].startswith(("demo7-", "test7-")):
            table.delete_item(Key={"id": item["id"]})
            n += 1
    print(f"{n} produit(s) de test supprimé(s).")


if __name__ == "__main__":
    modes = {"securite": securite, "catalogue": catalogue, "questions": questions, "nettoyer": nettoyer}
    if len(sys.argv) != 2 or sys.argv[1] not in modes:
        raise SystemExit(__doc__)
    modes[sys.argv[1]]()
