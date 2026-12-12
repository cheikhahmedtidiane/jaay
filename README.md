# Jaay — la vitrine des vendeuses du marché Tilène

*Jaay* veut dire « vendre » en wolof. Vitrine en ligne construite sur AWS, palier par palier :
une vendeuse ajoute un produit avec **une photo et un message vocal**, Jaay reconnaît le produit,
lit le prix, rédige la description, et ne publie rien sans son accord.

> Projet pédagogique — Programme Data & IA, Orange Digital Center (décembre 2026).
> Données fictives uniquement.

## Équipe

| Rôle | Responsabilités |
|---|---|
| A · Sécurité et coûts | Palier 1 (IAM), palier 5 (Rekognition), suivi des coûts, nettoyage, facture finale |
| B · Infrastructure web | Paliers 2 et 3 (EC2, S3, CloudFront), palier 6 (Transcribe), journaux CloudWatch |
| C · Données et code | Palier 4 (Lambda, DynamoDB), palier 7 (Bedrock), README, dépôt GitHub |

## Paramètres communs

| Paramètre | Valeur |
|---|---|
| Région | `us-east-1` (N. Virginia), pour **toutes** les ressources |
| Préfixe des noms | `jaay-` |
| Étiquette obligatoire | `Projet=jaay` |
| Budget | 10 $ (AWS Budgets, crédits exclus) |
| Accès CLI | `aws login` uniquement, aucune clé d'accès |

## Avancement

| Palier | Service | Statut |
|---|---|---|
| 1 · Les clés de la maison | IAM, Budgets | En cours |
| 2 · Une première vitrine | EC2 | À faire |
| 3 · Sans serveur allumé | S3, CloudFront | À faire |
| 4 · Catalogue vivant | Lambda, DynamoDB | À faire |
| 5 · Jaay voit | Rekognition | À faire |
| 6 · Jaay écoute | Transcribe | À faire |
| 7 · Jaay parle | Bedrock | À faire |

## Organisation du dépôt

```
docs/         architecture, contrat de données, coûts, preuves de chaque palier
iam/          politiques IAM (groupes et rôles), en JSON
palier2-ec2/  données utilisateur de l'instance EC2 et première page
vitrine/      site statique servi par CloudFront
lambdas/      un sous-dossier par fonction Lambda
infra/        modèle de déploiement (SAM / CloudFormation)
scripts/      déploiement, nettoyage du compte, suivi des coûts
tests/        photos et messages vocaux de test, résultats des mesures
```

## Règles de travail

- La branche `main` est protégée : une branche par palier (`palier-1-iam`, …), puis une pull request **relue par un autre membre**.
- Aucune clé d'accès, aucun mot de passe, aucun rapport du compte dans le dépôt.
- Toute ressource créée porte le préfixe `jaay-` et l'étiquette `Projet=jaay` (sinon le script de nettoyage ne la trouvera pas).

## Tout refaire depuis zéro

*Section complétée au fil des paliers : prérequis, déploiement, tests, nettoyage.*
