# Changement de compte AWS (17/12/2026)

## Pourquoi

Sur le premier compte (502663752660), AWS appliquait un **quota de 0** à l'inférence Bedrock pour tous les
modèles (Claude et Nova), dans toutes les régions testées. Cette valeur est inférieure au quota par défaut :
c'est une restriction du compte, qu'une demande d'augmentation de quota ne peut pas lever.

Le projet a été redéployé sur le compte **851844343568**, avec l'accord de son responsable. Bedrock y
fonctionne (Claude Haiku 4.5 et Nova Lite testés).

## Règles sur ce compte partagé

Ce compte héberge d'autres projets, dont une autre équipe Jaay.

- Toutes nos ressources sont préfixées **`jaay-equipe3-`** et portent l'étiquette **`Projet=jaay-equipe3`**.
- Nous ne modifions aucune ressource existante.
- Chaque script vérifie le numéro de compte avant d'agir et s'arrête s'il ne correspond pas.
- Le profil CLI s'appelle `jaay-nouveau` : `aws login --profile jaay-nouveau`.
- Le coût du projet se lit dans Cost Explorer, filtré sur l'étiquette `Projet=jaay-equipe3`.

## Correspondance des ressources

| Rôle | Ancien compte | Nouveau compte |
|---|---|---|
| Table des produits | `jaay-produits` | `jaay-equipe3-produits` (paiement à la demande) |
| Bucket du site | `jaay-site-equipe3-cgd` | `jaay-equipe3-site-851844343568` (privé, versionné) |
| Bucket photos et vocaux | `jaay-site-equipe3-ckr` | `jaay-equipe3-medias-851844343568` (privé, versionné) |
| CloudFront | `d32pj2anlnzatp.cloudfront.net` | **`dttt9vl59j5zc.cloudfront.net`** (`E31IZTDRSFB4J`, accès S3 par OAC) |
| Fonctions | `jaay-produits`, `jaay-url-photo`, `jaay-rekognition`, `jaay-transcription`, `jaay-assistant`, `jaay-validation` | mêmes noms, préfixe `jaay-equipe3-` |
| Rôles des fonctions | `jaay-lambda-*-role` | `jaay-equipe3-lambda-*-role`, un rôle par fonction |
| Garde-fou | `jaay-garde-fou` (`trqdpih2iiy4`) | `jaay-equipe3-garde-fou` (`ayjvvcx4jg4z`, version 2) |
| Code vendeuse | SSM `/jaay/code-vendeuse` | SSM `/jaay-equipe3/code-vendeuse` (SecureString, nouveau code, jamais affiché) |
| Vocabulaire Transcribe | `jaay-vocabulaire` | `jaay-equipe3-vocabulaire` |

Les adresses des fonctions sont dans [scripts/migration/etape4-resultat.json](../scripts/migration/etape4-resultat.json).

## Différences volontaires

- **Pas de pare-feu WAF devant CloudFront.** Il coûte environ 5 à 6 $ par mois, soit plus de la moitié du
  budget, pour une vitrine statique.
- **`PriceClass_100`** pour CloudFront : la diffusion la moins chère (Europe et Amérique du Nord).
- **Identités IAM (palier 1).** Elles sont gérées par le propriétaire du compte partagé. La preuve du palier 1
  reste celle du premier compte.
- **Variable `VOCABULAIRE`.** Elle contenait des espaces parasites sur l'ancien compte ; c'est corrigé.

## Redéployer de zéro (dans l'ordre)

```
aws login --profile jaay-nouveau
# 1. Table DynamoDB et buckets : commandes dans l'historique de la migration (create-table, create-bucket, tags, versionnage)
powershell -ExecutionPolicy Bypass -File scripts/migration/etape3-cloudfront.ps1   # CloudFront + OAC + politique du bucket
python scripts/migration/etape4_backend.py prerequis      # garde-fou, code vendeuse, vocabulaire
python scripts/migration/etape4_backend.py lambdas        # 6 rôles, 6 fonctions, URLs (CORS = vitrine)
python scripts/migration/etape4_backend.py declencheurs   # CORS des médias, photo -> rekognition, vocal -> transcription
python scripts/migration/etape6_garde_fou_v2.py           # garde-fou v2, publié seulement si les tests passent
aws s3 sync vitrine s3://jaay-equipe3-site-851844343568/ --profile jaay-nouveau --cache-control no-cache
```

`vitrine/index.html` (la page de B, sur la branche `palier-2-3-infra-web`) doit pointer vers les nouvelles
adresses de `jaay-equipe3-produits` et `jaay-equipe3-url-photo`. La version en ligne le fait déjà.

`scripts/palier7_deployer.py` est l'ancien script de déploiement du palier 7 (premier compte). Il est
conservé pour l'historique et ne doit pas être lancé sur le nouveau compte.

## Code du palier 6

`lambdas/jaay-transcription` n'était pas dans le dépôt. Il a été récupéré depuis le premier compte et
ajouté au dépôt, avec le vocabulaire (`scripts/migration/vocabulaire-jaay.txt`).

## Ancien compte

Une sauvegarde complète a été faite le 17/12, hors du dépôt : code et configuration des 6 fonctions,
politiques IAM, table, buckets, garde-fou, CloudFront, budget. Les ressources de l'ancien compte seront
supprimées une fois le nouveau compte validé, pour qu'il ne reste rien de facturable.
