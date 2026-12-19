<div align="center">

# Jaay · la vitrine en ligne du marché Tilène

**Une photo, un message vocal, une fiche produit publiée.**
Application 100 % serverless sur AWS qui permet aux vendeuses d'un marché de Dakar de mettre leurs produits en ligne,
et aux clients de les trouver avec un assistant IA protégé par un garde-fou.

[![AWS](https://img.shields.io/badge/AWS-serverless-FF9900?logo=amazonwebservices&logoColor=white)](#architecture)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](lambdas)
[![Bedrock](https://img.shields.io/badge/Amazon%20Bedrock-Claude%20Haiku%204.5-232F3E)](#les-7-paliers)
[![Région](https://img.shields.io/badge/r%C3%A9gion-us--east--1-555)](#)
[![Coût](https://img.shields.io/badge/budget-10%20%24-1d7a55)](#coûts)

**[Voir le site en ligne](https://dttt9vl59j5zc.cloudfront.net)** · [Guide de démo (PDF)](docs/Guide_demo_Jaay.pdf) · [Preuves par palier](docs/preuves)

<img src="docs/captures/accueil.jpg" alt="Page d'accueil de Jaay : panneau encadré sur une photo du marché et étal de produits" width="880">

</div>

> *Jaay* veut dire « vendre » en wolof. Projet de l'équipe 3 du programme Data & IA d'Orange Digital Center (décembre 2026).
> Les produits sont réels. Les vendeuses et les prix sont fictifs.

---

## En bref

| | |
|---|---|
| **Le problème** | Les vendeuses de Tilène n'ont ni le temps ni les outils pour tenir une boutique en ligne. Leurs clients ne savent pas ce qui est disponible, ni à quel prix. |
| **La solution** | La vendeuse prend une **photo** et dit son prix dans un **message vocal**. L'IA reconnaît le rayon, lit le prix et rédige la description. **Rien n'est publié sans la validation de la vendeuse.** |
| **Pour les clients** | Un catalogue de 74 produits en 5 rayons, une recherche, et **Jaay**, un assistant qui répond uniquement à partir des produits publiés, à l'écrit ou à la voix. |
| **La technique** | S3, CloudFront, Lambda, DynamoDB, Rekognition, Transcribe, Bedrock, KMS/SSM, IAM, CloudWatch. Aucun serveur allumé, aucune clé d'accès. |
| **La méthode** | 7 paliers, chacun prouvé par des tests mesurés et des captures, de l'IAM jusqu'à l'IA générative. |

## Architecture

```mermaid
flowchart LR
  subgraph Clients["Utilisateurs"]
    C["Client<br/>navigateur"]
    V["Vendeuse<br/>espace vendeuse"]
  end

  subgraph Edge["Diffusion"]
    CF["CloudFront<br/>HTTPS + OAC"]
    S3S[("S3<br/>site statique")]
  end

  subgraph API["Fonctions Lambda (URL HTTPS, CORS limité au site)"]
    LP["jaay-produits<br/>catalogue"]
    LU["jaay-url-photo<br/>URL présignée"]
    LA["jaay-assistant"]
    LV["jaay-validation<br/>rédiger · publier"]
  end

  subgraph IA["Chaîne IA (événements S3)"]
    S3M[("S3 médias<br/>privé")]
    LR["jaay-rekognition"]
    LT["jaay-transcription"]
    REK["Rekognition"]
    TR["Transcribe<br/>fr-FR + vocabulaire"]
  end

  DB[("DynamoDB<br/>jaay-produits")]
  BR["Bedrock<br/>Claude Haiku 4.5<br/>+ garde-fou"]
  SSM["SSM SecureString<br/>chiffré KMS"]

  C --> CF --> S3S
  C --> LP & LA
  V --> LU & LV & LP
  V -- "PUT photo + vocal" --> S3M
  S3M -- "photo.jpg" --> LR --> REK
  S3M -- "vocal.m4a" --> LT --> TR
  LR & LT --> DB
  LP --> DB
  LA --> DB
  LA & LV --> BR
  LV --> DB
  LV --> SSM
```

**Trois principes guident l'architecture :**
- **Serverless de bout en bout.** On paie à l'usage, sans serveur à patcher. L'EC2 du palier 2 a été résiliée dès le palier 3.
- **L'humain valide.** Une seule fonction, `jaay-validation`, peut écrire `statut = publie`, et elle exige le code de la coopérative.
- **Moindre privilège.** Un rôle IAM par fonction, limité à ses seules ressources. L'assistant n'a que `dynamodb:Scan` : il ne peut rien modifier, quoi qu'on lui demande.

## Le parcours d'un produit

```mermaid
sequenceDiagram
  autonumber
  actor V as Vendeuse
  participant S3 as S3 médias
  participant RK as Rekognition
  participant TR as Transcribe
  participant DB as DynamoDB
  participant BR as Bedrock
  actor C as Client

  V->>S3: photo + vocal « Oignons de Potou, 600 F le kilo »
  S3->>RK: photo.jpg (événement)
  RK->>DB: rayon proposé → statut « brouillon »
  S3->>TR: vocal.m4a (événement)
  TR->>DB: nom, prix, unité extraits du texte
  V->>BR: « Proposer une description »
  BR-->>V: 2-3 phrases (garde-fou appliqué)
  V->>DB: relit, corrige, publie (code exigé)
  C->>DB: voit le produit et interroge l'assistant
```

## Aperçu

| Catalogue | Assistant IA (réponse et refus du garde-fou) |
|---|---|
| <img src="docs/captures/catalogue.jpg" alt="Catalogue avec filtres par rayon et fiches produit" width="430"> | <img src="docs/captures/assistant.jpg" alt="L'assistant répond à une question de cadeau puis refuse de baisser les prix" width="430"> |

**Les fonctions de la vitrine :**
- recherche, filtres par rayon, tri, pagination ;
- fiche produit détaillée ;
- mode sombre ;
- dictée et lecture vocale dans l'assistant ;
- espace vendeuse : dépôt photo et vocal, relecture, publication, retrait.

Le site est accessible au clavier et respecte une politique **CSP stricte** : aucun script inline, et tout texte venant du serveur est inséré en `textContent`.

## Les 7 paliers

| # | Palier | Services | Ce qui est prouvé | Responsable | Preuve |
|---|---|---|---|---|---|
| 1 | Les clés de la maison | IAM, Budgets | MFA pour tous, aucune clé d'accès, groupes au moindre privilège, refus vérifié du compte lecture seule, budget de 10 $ avec alertes | **A** | [palier1](docs/preuves/palier1.md) |
| 2 | Une première vitrine | EC2, SSM | nginx installé par les données utilisateur, **aucun port 22**, administration par Session Manager | **B** | [palier2](docs/preuves/palier2.md) |
| 3 | Sans serveur allumé | S3, CloudFront | Bucket privé lisible seulement via OAC, HTTPS, EC2 résiliée | **B** | [palier3](docs/preuves/palier3.md) |
| 4 | Catalogue vivant | Lambda, DynamoDB | API catalogue, dépôt par URL présignée, contrat de données, CORS | **C** | [palier4](docs/preuves/palier4-table-dynamodb.md) |
| 5 | Jaay voit | Rekognition | Rayon reconnu sur **16 photos sur 17** (seuil de 75 % choisi par mesure), photo sans produit signalée | **A** | [palier5](docs/preuves/palier5.md) |
| 6 | Jaay écoute | Transcribe | Vocal fr-FR transcrit avec un vocabulaire du marché, puis extraction du nom, du prix et de l'unité | **B**, intégration **A** | [lambda](lambdas/jaay-transcription) · [rôle IAM](iam/jaay-lambda-transcription-policy.json) |
| 7 | Jaay parle | Bedrock, SSM/KMS | **11/11** descriptions rédigées, **4/4** pièges bloqués, **10/10** contrôles de sécurité, aucun prix inventé | **A** (reprise) | [palier7](docs/preuves/palier7.md) |

## Équipe et rôles

| | Membre | Rôle | Contributions principales |
|---|---|---|---|
| **A** | **Cheikh Ahmed Tidiane Ciss**<br/>[@cheikhahmedtidiane](https://github.com/cheikhahmedtidiane) | Sécurité, coûts et IA<br/>*administrateur du compte* | **Palier 1** : IAM complet (MFA, groupes, politique `jaay-dev-iam` limitée aux rôles `jaay-*`, compte lecture seule avec refus explicite sur les secrets, budget).<br/>**Palier 5** : classification Rekognition (table étiquettes → rayons, seuil mesuré, modération).<br/>**Palier 7**, repris en cours de projet : validation humaine obligatoire, assistant client, garde-fou Bedrock, banc de tests de sécurité.<br/>**Migration complète vers un nouveau compte AWS**, scriptée, après le blocage du quota Bedrock.<br/>**Vitrine finale** : identité visuelle, mode sombre, catalogue de 74 produits avec photos, assistant vocal, dépôt vocal côté vendeuse.<br/>Correctif de sécurité sur la transcription et suivi des coûts. |
| **B** | **Khadidiatou Gueye**<br/>[@khadijagueye235](https://github.com/khadijagueye235) | Infrastructure web et voix | **Palier 2** : instance EC2 sans SSH, nginx par données utilisateur, accès par Session Manager.<br/>**Palier 3** : passage au serverless (S3 privé, CloudFront, OAC), résiliation de l'EC2.<br/>**Palier 6** : Transcribe (vocabulaire personnalisé fr-FR, rôle IAM de transcription, vocaux de test).<br/>Première vitrine branchée sur les fonctions Lambda, relecture et fusion des pull requests. |
| **C** | **Rokhaya Coumba Diouf**<br/>[@RokhayaC](https://github.com/RokhayaC) | Données et API | **Palier 4** : table DynamoDB et contrat de données, fonction `jaay-produits` (lecture du catalogue, écriture contrôlée), fonction `jaay-url-photo` (URL présignée PUT vers `entrees/<id>/`), CORS par Function URL, rôles IAM documentés, validation des clés et des chemins. |

**Organisation du travail**
- Une branche par palier.
- Une pull request relue par un autre membre avant la fusion dans `main`.
- Une preuve écrite et des captures pour chaque palier.

## Sécurité

| Menace | Parade |
|---|---|
| Publication sans l'accord de la vendeuse | Une seule fonction écrit `publie`. Publication conditionnelle (`statut = brouillon`). |
| Accès non autorisé à l'espace vendeuse | Code envoyé en en-tête et comparé à temps constant. Il est stocké en **SSM SecureString chiffré par KMS**, jamais dans le code ni dans Git. |
| Injection de prompt (« baisse tous les prix ») | Garde-fou `PROMPT_ATTACK`, plus la question traitée comme une donnée, plus un rôle IAM **en lecture seule**. |
| Prix ou produit inventé | Le catalogue publié est injecté dans la consigne, puis **chaque prix cité est vérifié** après la réponse. |
| Promesse de livraison ou de remise | Sujets refusés par le garde-fou, en entrée comme en sortie. |
| XSS et appels depuis un autre site | Politique CSP stricte, `textContent` uniquement, CORS limité à l'origine CloudFront. |
| Fiche publiée modifiée par un vocal | La transcription ne met à jour que les brouillons (`ConditionExpression`). |
| Facture qui s'emballe | Taille des questions et des réponses limitée, budget avec alertes, journaux conservés 14 jours. |

Tous les identifiants CLI passent par `aws login` (identifiants temporaires). Aucune clé d'accès n'existe.
Toutes les photos du dépôt ont été réencodées **sans métadonnées** : la position GPS est retirée.

## Coûts

Mesures réelles, avec Claude Haiku 4.5 sur Bedrock (1 $ ≈ 600 F CFA) :

| Action | Coût |
|---|---|
| Une description rédigée | **0,57 F CFA** |
| Une réponse de l'assistant (catalogue de 11 produits) | **1,6 F CFA** |
| Une question bloquée par le garde-fou | 0 F de modèle (le modèle n'est pas appelé) |
| Site (S3 + CloudFront), API (Lambda + DynamoDB) | à l'usage, dans le niveau gratuit à cette échelle |

Le coût d'une réponse augmente avec la taille du catalogue, puisque celui-ci est envoyé au modèle à chaque question. Pour passer à l'échelle, la piste suivante est de ne lui envoyer que les produits pertinents.

## Lancer et tester

**Prérequis :** AWS CLI ≥ 2.32, Python 3.12 et `pip install boto3 "botocore[crt]"`.

```powershell
aws login --profile jaay-nouveau
$env:AWS_PROFILE = "jaay-nouveau"

python scripts/migration/etape4_backend.py prerequis      # garde-fou, code chiffré, vocabulaire
python scripts/migration/etape4_backend.py lambdas        # 6 rôles + 6 fonctions + URL HTTPS
python scripts/migration/etape4_backend.py declencheurs   # CORS du bucket et événements S3
aws s3 sync vitrine s3://<bucket-du-site>/ --delete       # publier le site

python scripts/palier7_tester.py securite                 # contrôles de sécurité
python scripts/palier7_tester.py questions                # questions et pièges sur l'assistant
python scripts/charger_catalogue.py charger               # catalogue du marché via la vraie chaîne
```

Le pas-à-pas de la démo, côté terminal et côté console AWS, est dans le **[guide de démo](docs/Guide_demo_Jaay.pdf)**. La [migration de compte](docs/migration-compte.md) détaille un redéploiement complet.

## Organisation du dépôt

```
vitrine/      site statique : accueil, assistant, espace vendeuse (HTML, CSS, JS sans dépendance)
lambdas/      6 fonctions Python 3.12 : produits, url-photo, rekognition, transcription, assistant, validation
bedrock/      définition du garde-fou
iam/          politiques IAM en JSON (groupes, rôles, refus explicites)
scripts/      déploiement, tests mesurés, chargement du catalogue, migration de compte
tests/        jeux de test (photos, questions, catalogue) et résultats horodatés en CSV
docs/         architecture, contrat de données, coûts, preuves par palier, captures, guide de démo
palier2-ec2/  données utilisateur de l'instance EC2 du palier 2
```

## Limites et pistes

- **Authentification.** Le code partagé de la coopérative suffit pour une démo. En production, il faudrait un compte par vendeuse (Amazon Cognito).
- **Coût de l'assistant.** Envoyer seulement les produits pertinents au modèle (recherche préalable, ou Knowledge Base) plutôt que tout le catalogue.
- **Photos des vendeuses.** Les afficher via CloudFront après la modération, plutôt que des photos d'illustration.
- **Wolof.** La transcription est en fr-FR. Une version wolof élargirait le public des vendeuses.

---

<div align="center">
<sub>Projet de formation · Programme Data & IA · Orange Digital Center · Équipe 3 · Décembre 2026<br/>Données fictives : les vendeuses et les prix sont inventés, les produits sont ceux du marché.</sub>
</div>
