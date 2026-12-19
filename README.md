# Jaay — une vitrine intelligente pour les vendeuses du marché Tilène

<p align="center">
  <strong>Valoriser le commerce local grâce au cloud et à l’intelligence artificielle.</strong><br/>
  Une expérience de publication de produits pensée pour être simple, accessible et contrôlée par les vendeuses.
</p>

<p align="center">
  <a href="https://github.com/cheikhahmedtidiane/jaay"><img src="https://img.shields.io/badge/Projet-Jaay-0D9488?style=for-the-badge" alt="Projet Jaay"/></a>
  <img src="https://img.shields.io/badge/AWS-Cloud-orange?style=for-the-badge&logo=amazonaws" alt="AWS"/>
  <img src="https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python" alt="Python 3.12"/>
  <img src="https://img.shields.io/badge/Région-us--east--1-232F3E?style=for-the-badge&logo=amazonaws" alt="Région AWS"/>
  <img src="https://img.shields.io/badge/Statut-Projet%20en%20construction-blueviolet?style=for-the-badge" alt="Projet en construction"/>
</p>

<p align="center">
  <a href="#-présentation">Présentation</a> •
  <a href="#-architecture">Architecture</a> •
  <a href="#-parcours-de-développement">Développement</a> •
  <a href="#-résultats-techniques">Résultats</a> •
  <a href="#-installation-et-déploiement">Déploiement</a> •
  <a href="#-équipe">Équipe</a>
</p>

---

## 📌 Présentation

**Jaay** signifie « vendre » en wolof. Le projet imagine une vitrine numérique destinée aux vendeuses du marché Tilène, à Dakar, afin de faciliter la mise en ligne de leurs produits et de rendre leur offre plus visible.

Le principe fonctionnel est volontairement simple : une vendeuse ajoute **une photo et un message vocal**. Les services AWS traitent progressivement ces informations pour préparer une fiche produit. L’intelligence artificielle assiste la vendeuse, mais ne décide pas à sa place : **la validation humaine reste nécessaire avant toute publication**.

Jaay est développé comme un projet cloud évolutif, organisé en paliers. Il permet de mettre en pratique la conception d’une architecture AWS, la gestion des identités et des accès, l’hébergement web, le stockage objet, les traitements événementiels, les bases NoSQL et les services d’IA managés.

> **Contexte :** projet pédagogique réalisé dans le cadre du programme Data & IA d’Orange Digital Center, en équipe de trois personnes (décembre 2026). Les données et exemples de test sont fictifs ou préparés pour les démonstrations.

### 🎯 Problématique

De nombreuses vendeuses disposent de produits et d’un savoir-faire commercial, mais la création de fiches numériques détaillées peut être chronophage : prendre des photos, saisir les noms, les prix, les unités et rédiger des descriptions.

Jaay explore une approche où les services cloud et l’IA réduisent cette charge de saisie, tout en conservant un parcours compréhensible et la maîtrise de la publication par la vendeuse.

### Objectifs du projet

- Concevoir une vitrine web hébergée sur une infrastructure cloud.
- Stocker les images et fichiers audio de manière privée et structurée.
- Déclencher des traitements automatiquement à l’arrivée de nouveaux fichiers.
- Utiliser la vision par ordinateur pour proposer une catégorie de produit.
- Préparer l’intégration de la transcription vocale et de la génération de descriptions.
- Centraliser les informations produits dans une base NoSQL.
- Appliquer le principe du moindre privilège et suivre les dépenses cloud.
- Tester les traitements sur des exemples représentatifs de produits locaux : bissap, wax, mangues, karité et artisanat.

---

## 🧭 Parcours utilisateur cible

Le parcours complet visé à la fin des différents paliers est le suivant :

1. La vendeuse accède à l’interface Jaay.
2. Elle ajoute une photo et un message vocal décrivant son produit et son prix.
3. Les fichiers sont déposés dans un compartiment Amazon S3 privé.
4. Des événements S3 déclenchent les traitements adaptés :
   - l’image est analysée par Amazon Rekognition ;
   - le message vocal est destiné à être transcrit par Amazon Transcribe.
5. Les résultats enrichissent la fiche produit dans Amazon DynamoDB.
6. Amazon Bedrock doit ensuite aider à rédiger une description à partir des informations collectées.
7. La vendeuse relit et valide la fiche avant publication.
8. La vitrine présente uniquement les produits publiés.

**Principe de confiance :** l’IA fournit des propositions et des éléments d’aide. Une prédiction incertaine ou une image inappropriée peut conduire à signaler la fiche plutôt qu’à la publier automatiquement.

---

## 🏗️ Architecture

### Vue d’ensemble de l’architecture cible

Le diagramme ci-dessous représente le parcours fonctionnel visé. Il distingue les composants déjà documentés dans le dépôt des intégrations prévues dans les paliers suivants.

```mermaid
flowchart TD
    V["Vendeuse"] --> UI["Vitrine web"]
    UI --> S3["Amazon S3<br/>Stockage privé des médias"]

    S3 -->|photo.jpg| EVT1["Événement S3"]
    EVT1 --> L1["AWS Lambda<br/>jaay-rekognition"]
    L1 --> R["Amazon Rekognition<br/>Labels + modération"]
    R --> MAP["Correspondance<br/>vers les rayons Jaay"]
    MAP --> DB[("Amazon DynamoDB<br/>jaay-produits")]

    S3 -.->|vocal.m4a| EVT2["Événement S3"]
    EVT2 -.-> L2["AWS Lambda<br/>Traitement vocal prévu"]
    L2 -.-> TR["Amazon Transcribe"]
    TR -.-> DB

    DB -.-> BR["Amazon Bedrock<br/>Description assistée"]
    BR -.-> REVIEW["Relecture et validation<br/>par la vendeuse"]
    REVIEW -.-> PUB["Publication du produit"]

    PUB -.-> CDN["Amazon CloudFront"]
    CDN -.-> UI

    CW["Amazon CloudWatch<br/>Journaux et diagnostic"] -.-> L1
    CW -.-> L2
```

*Les traits pleins représentent le flux Rekognition documenté dans le dépôt. Les traits pointillés représentent les intégrations prévues ou à finaliser dans les paliers suivants.*

### Services AWS et responsabilités

| Service | Rôle dans Jaay | Utilisation |
|---|---|---|
| **AWS IAM** | Gestion des identités et permissions | Utilisateurs, groupes, rôles d’exécution et politiques |
| **Amazon EC2** | Premier hébergement de démonstration | Instance de test avec nginx, ensuite résiliée |
| **Amazon S3** | Stockage objet | Site statique et fichiers envoyés par les vendeuses |
| **Amazon CloudFront** | Distribution de contenu | Diffusion HTTPS de la vitrine |
| **AWS Lambda** | Exécution serverless | Traitement déclenché par les événements S3 |
| **Amazon DynamoDB** | Base NoSQL | Stockage et enrichissement des fiches produits |
| **Amazon Rekognition** | Vision par ordinateur | Détection d’étiquettes et modération d’images |
| **Amazon Transcribe** | Reconnaissance vocale | Transcription des messages vocaux — intégration prévue |
| **Amazon Bedrock** | IA générative | Génération assistée des descriptions — intégration prévue |
| **Amazon CloudWatch** | Observabilité | Journaux d’exécution et diagnostic |
| **AWS Budgets** | Maîtrise des dépenses | Budget prévisionnel et alertes de coûts |

### Région et conventions AWS

| Paramètre | Valeur documentée |
|---|---|
| Région de travail | `us-east-1` — US East (N. Virginia) |
| Préfixe des ressources | `jaay-` |
| Étiquette de projet | `Projet=jaay` |
| Budget de référence | 10 USD |
| Authentification CLI | `aws login` — identifiants temporaires |

---

## 🚀 Parcours de développement

Le projet est structuré en sept paliers fonctionnels. Le statut ci-dessous reflète les éléments présents dans le dépôt public sur la branche `main` au moment de cette mise à jour. Un palier documenté n’implique pas nécessairement que toute l’application finale soit déjà intégrée.

| Palier | Thème | Services principaux | État dans le dépôt |
|---|---|---|---|
| **1** | Sécuriser les accès | IAM, AWS Budgets | Documentation et preuves présentes |
| **2** | Construire une première vitrine | EC2, nginx, Systems Manager | Réalisé comme étape intermédiaire ; EC2 résiliée |
| **3** | Passer à une vitrine serverless | S3, CloudFront, OAC | Vitrine HTTPS documentée |
| **4** | Préparer le catalogue de produits | S3, Lambda, DynamoDB | Socle et contrat de données documentés ; intégration à consolider |
| **5** | Jaay voit | Rekognition, Lambda, S3, DynamoDB | Code, scripts et résultats de tests présents |
| **6** | Jaay écoute | Transcribe, Lambda | Intégration prévue ; à compléter dans le dépôt |
| **7** | Jaay parle | Bedrock | Intégration prévue ; à compléter dans le dépôt |

### Palier 1 — Sécurité et gouvernance des accès

**Objectif :** établir une base de sécurité avant de déployer les ressources.

Travaux documentés :
- création d’identités IAM individuelles pour les membres ;
- séparation des accès par groupes : développement, administration et lecture ;
- activation du MFA ;
- utilisation d’identifiants temporaires pour la CLI via `aws login` ;
- mise en place d’un budget AWS de référence de 10 USD et d’alertes ;
- activation de l’étiquette de répartition des coûts `Projet=jaay`.

Une démonstration de refus d’accès est documentée : un utilisateur en lecture seule ne peut pas supprimer un utilisateur IAM. Cela illustre le principe du refus implicite lorsqu’aucune politique n’autorise l’action.

📄 Documentation : [preuve du palier 1](docs/preuves/palier1.md) · [politique IAM développeur](iam/jaay-dev-iam.json)

### Palier 2 — Première vitrine sur EC2

**Objectif :** mettre en ligne une première page web et comprendre les composants d’un hébergement sur machine virtuelle.

Travaux documentés :
- instance EC2 `t3.micro` sous Amazon Linux 2023 ;
- installation de nginx au démarrage par User Data ;
- accès d’administration par AWS Systems Manager Session Manager ;
- absence de port SSH 22 et de paire de clés SSH ;
- exposition du seul port HTTP 80 pour la démonstration.

Cette étape a servi de base d’apprentissage. L’instance a ensuite été **résiliée** au profit de l’architecture S3 + CloudFront du palier 3.

📄 Documentation : [preuve du palier 2](docs/preuves/palier2.md) · [script User Data](palier2-ec2/user-data.sh)

### Palier 3 — Vitrine statique avec S3 et CloudFront

**Objectif :** remplacer le serveur toujours actif par une diffusion de contenu managée.

Travaux documentés :
- stockage du site statique dans un compartiment S3 privé ;
- blocage de l’accès public direct au compartiment ;
- distribution CloudFront avec Origin Access Control (OAC) ;
- accès HTTPS à la vitrine ;
- résiliation de l’instance EC2 de démonstration.

**Vitrine de démonstration :** [https://d32pj2anlnzatp.cloudfront.net](https://d32pj2anlnzatp.cloudfront.net)

📄 Documentation : [preuve du palier 3](docs/preuves/palier3.md) · [page HTML](vitrine/index.html)

### Palier 4 — Catalogue et contrat de données

**Objectif :** définir la structure commune des fiches produits et permettre aux différents traitements de les enrichir sans écraser les informations précédentes.

La table de référence est `jaay-produits`. Le contrat documenté prévoit notamment :
- `id` : identifiant unique du produit ;
- `vendeuse` : vendeuse à l’origine de la fiche ;
- `statut` : état de la fiche (`brouillon`, `publie` ou `signale`) ;
- `photo` : clé de l’objet dans S3 ;
- `rayon`, `etiquettes`, `scores_rayons` : résultats de l’analyse visuelle ;
- `transcription`, `produit`, `prix`, `unite` : informations issues du vocal ;
- `description` : description assistée destinée à être relue.

**Décision technique importante :** les traitements doivent utiliser `UpdateItem` plutôt que remplacer l’élément complet avec `PutItem`. Ainsi, le traitement de la photo et celui du vocal peuvent enrichir le même produit sans s’écraser mutuellement.

📄 Documentation : [contrat de données](docs/contrat-donnees.md) · [architecture](docs/architecture.md)

### Palier 5 — Jaay voit : analyse intelligente des images

**Objectif :** proposer automatiquement un rayon à partir de la photo du produit.

Flux implémenté et documenté :
1. Une photo `entrees/<id>/photo.jpg` est déposée dans S3.
2. Une notification `ObjectCreated` déclenche la fonction Lambda `jaay-rekognition`.
3. La fonction appelle Amazon Rekognition :
   - `DetectLabels` pour identifier les étiquettes visuelles ;
   - `DetectModerationLabels` pour détecter les contenus à signaler.
4. Le module `rayons.py` associe les étiquettes aux cinq rayons métier.
5. La fonction met à jour la fiche dans DynamoDB.
6. La fiche reste en brouillon si une catégorie est proposée ; elle est signalée si l’image est inappropriée ou si aucun rayon suffisamment fiable n’est identifié.

**Rayons métier :**
- Fruits et légumes
- Épices
- Tissus
- Artisanat
- Cosmétiques

#### Évaluation sur un jeu de test

Un jeu de **18 photos** a été constitué : 17 photos de produits réparties entre les cinq rayons et une photo sans produit. Les exemples comprennent notamment des mangues, du bissap, du wax, des paniers artisanaux, des chaussures en cuir et des produits au karité.

Le seuil de confiance a été comparé sur plusieurs valeurs :

| Seuil de confiance | Bon classement des produits | Observation |
|---:|---:|---|
| 60 % | 14 / 17 | Trop permissif : certaines étiquettes ambiguës influencent le classement |
| **75 %** | **16 / 17** | Seuil retenu pour le jeu de test |
| 90 % | 15 / 17 | Trop strict : certains indices utiles sont ignorés |

<details>
<summary><strong>Résultat détaillé à 75 %</strong></summary>

- **16 produits correctement classés sur 17**, soit environ **94,1 %** sur ce jeu de test.
- La photo ne présentant pas un produit a été correctement signalée.
- L’erreur restante concerne une photo de wax classée dans l’artisanat.

Ce résultat est une mesure sur un petit jeu de test préparé pour le projet. Il ne constitue pas une garantie de performance sur toutes les photos réelles.

</details>

Cette expérimentation a également mis en évidence les limites d’un modèle généraliste face à des produits et contextes locaux : Rekognition peut reconnaître des motifs, des fleurs ou des objets proches sans identifier le nom culturel ou commercial exact du produit. C’est pourquoi la validation humaine est conservée dans le parcours.

📄 Documentation et analyse : [preuve du palier 5](docs/preuves/palier5.md) · [résultats CSV](tests/resultats/) · [photos de test](tests/photos/)

**Code :** [Lambda](lambdas/jaay-rekognition/lambda_function.py) · [correspondance des rayons](lambdas/jaay-rekognition/rayons.py)

**Déploiement et tests :** [script de déploiement](scripts/palier5-deployer.ps1) · [script de test](scripts/palier5-tester.ps1)

### Palier 6 — Jaay écoute : traitement des messages vocaux

**Objectif :** convertir le message vocal de la vendeuse en texte exploitable.

Intégration cible :
- déclenchement à l’arrivée de `vocal.m4a` dans S3 ;
- transcription avec Amazon Transcribe ;
- prise en compte du vocabulaire métier local (bissap, ditakh, bouye, thiouraye, wax, karité, etc.) ;
- extraction des informations produit, prix et unité ;
- mise à jour de la fiche DynamoDB.

Le dépôt contient déjà un vocabulaire métier et une politique IAM associée au traitement vocal. Le code complet de la Lambda et les preuves de validation restent à intégrer/documenter.

📄 Ressources : [vocabulaire Jaay](infra/vocabulaire-jaay.txt) · [politique IAM Transcribe](iam/jaay-lambda-transcription-policy.json)

### Palier 7 — Jaay parle : génération de descriptions avec Bedrock

**Objectif :** produire une description claire à partir des informations validées ou extraites de la fiche produit.

Intégration cible :
- transmettre à Amazon Bedrock les informations utiles du produit ;
- générer une proposition de description en français ;
- éviter d’inventer des caractéristiques ou des prix absents des données ;
- permettre à la vendeuse de relire, corriger et valider ;
- publier uniquement après validation explicite.

Ce palier est une évolution prévue et ne doit pas être considéré comme une fonctionnalité déjà livrée dans la version actuelle du dépôt.

---

## 🧪 Résultats techniques et démarche expérimentale

Le palier Rekognition illustre une démarche de développement orientée mesure :

1. constituer un jeu de test couvrant les catégories métier ;
2. exécuter le traitement sur plusieurs seuils de confiance ;
3. comparer les rayons proposés aux catégories attendues ;
4. analyser les erreurs et les étiquettes ambiguës ;
5. ajuster la table de correspondance métier ;
6. retenir un seuil en tenant compte du compromis entre bruit et absence d’indices ;
7. documenter les limites plutôt que masquer les erreurs.

Les ajustements de la table de correspondance ont notamment consisté à réduire le poids de termes trop génériques comme `art`, `clothing` ou `food`, qui pouvaient entraîner des classements incorrects.

**Enseignement :** l’intégration d’un service d’IA ne se limite pas à appeler une API. Il faut aussi construire un jeu de validation, définir des règles métier, mesurer les résultats et prévoir un comportement sûr lorsque le modèle est incertain.

---

## 🧰 Technologies, outils et environnement

| Catégorie | Outils / technologies |
|---|---|
| Cloud | Amazon Web Services (AWS) |
| Infrastructure | EC2, S3, CloudFront, IAM |
| Serverless | AWS Lambda |
| Base de données | Amazon DynamoDB |
| Intelligence artificielle | Amazon Rekognition ; Amazon Transcribe et Bedrock prévus |
| Observabilité | Amazon CloudWatch |
| Langage | Python 3.12 |
| Scripts d’automatisation | PowerShell, AWS CLI v2 |
| Interface web | HTML |
| Versionnement | Git, GitHub |
| Documentation technique | Markdown, diagrammes Mermaid |
| Poste de développement | Windows, Visual Studio Code |

---

## 📂 Structure du dépôt

```text
jaay/
├── docs/
│   ├── architecture.md              # Architecture cible et flux métier
│   ├── contrat-donnees.md           # Schéma logique des produits DynamoDB
│   ├── couts.md                     # Suivi des dépenses AWS
│   └── preuves/
│       ├── palier1.md               # Sécurité et gouvernance
│       ├── palier2.md               # Première vitrine EC2
│       ├── palier3.md               # S3 et CloudFront
│       ├── palier5.md               # Rekognition, tests et résultats
│       └── *.png                    # Captures de démonstration
├── iam/
│   ├── confiance-lambda.json
│   ├── jaay-dev-iam.json
│   ├── jaay-lambda-transcription-policy.json
│   └── palier5-rekognition-politique.json
├── infra/
│   └── vocabulaire-jaay.txt         # Vocabulaire métier pour la transcription
├── lambdas/
│   └── jaay-rekognition/
│       ├── lambda_function.py       # Traitement événementiel des photos
│       └── rayons.py                # Mapping labels -> rayons Jaay
├── palier2-ec2/
│   └── user-data.sh                 # Initialisation nginx sur EC2
├── scripts/
│   ├── palier5-deployer.ps1         # Déploiement du palier Rekognition
│   └── palier5-tester.ps1           # Campagne de tests des photos
├── tests/
│   ├── photos/                      # Jeu d’images de validation
│   ├── resultats/                   # Résultats CSV des campagnes
│   └── vocaux/                      # Exemple de message vocal
├── vitrine/
│   └── index.html                   # Site statique
└── README.md
```

---

## ⚙️ Installation et déploiement

### Prérequis

Pour reproduire les opérations AWS documentées, prévoir :

- un compte AWS et les autorisations nécessaires ;
- AWS CLI v2 installée ;
- PowerShell (Windows) ;
- Python 3.12 pour le développement et les éventuels tests locaux ;
- Git ;
- l’accès aux ressources AWS du projet ou un environnement de test isolé.

> **Attention :** les commandes de déploiement peuvent créer ou modifier des ressources facturables. Utilisez un compte de test, vérifiez la région et les noms de ressources avant exécution. Ne publiez jamais de clés, mots de passe, identifiants temporaires ou données sensibles dans Git.

### 1. Récupérer le dépôt

```powershell
git clone https://github.com/cheikhahmedtidiane/jaay.git
cd jaay
```

### 2. S’authentifier auprès d’AWS

Le projet documente l’utilisation de la connexion CLI avec des identifiants temporaires :

```powershell
aws login --region us-east-1
aws sts get-caller-identity
```

Vérifiez que l’identité retournée correspond au compte et au profil autorisés pour l’environnement de test.

### 3. Déployer le palier 5 — Rekognition

Le script PowerShell automatise la création ou la mise à jour du rôle d’exécution, la préparation du paquet Lambda, le déploiement de la fonction, son autorisation d’invocation par S3 et la configuration de la notification.

Depuis la racine du dépôt :

```powershell
.\scripts\palier5-deployer.ps1
```

Les paramètres par défaut documentés sont :
- région : `us-east-1` ;
- compartiment : `jaay-site-equipe3-ckr` ;
- table : `jaay-produits` ;
- fonction : `jaay-rekognition`.

Le script est conçu pour préserver les notifications Lambda déjà présentes sur le compartiment. Vérifiez néanmoins la configuration effective dans AWS avant toute exécution dans un environnement partagé.

### 4. Exécuter le jeu de tests

```powershell
.\scripts\palier5-tester.ps1
```

Le script :
- envoie les images de `tests/photos/` dans le préfixe de test S3 ;
- attend le traitement événementiel ;
- lit les résultats dans DynamoDB ;
- compare les rayons obtenus aux rayons attendus ;
- exporte un rapport CSV dans `tests/resultats/`.

Pour supprimer les objets et éléments DynamoDB de test créés par ce script :

```powershell
.\scripts\palier5-tester.ps1 -Nettoyer
```

**À utiliser avec prudence :** l’option de nettoyage supprime les données de test correspondantes dans le compartiment et la table configurés. Ne l’exécutez pas sur des données réelles.

---

## 🔐 Sécurité, fiabilité et maîtrise des coûts

La sécurité et la maîtrise des coûts sont des axes de conception, pas des ajouts de dernière minute.

### Sécurité

- MFA documentée pour les identités privilégiées.
- Séparation des rôles et des groupes IAM.
- Utilisation de sessions CLI temporaires plutôt que de clés d’accès permanentes.
- Compartiments S3 privés et contrôle d’accès CloudFront via OAC pour la vitrine.
- Permissions Lambda limitées aux actions nécessaires au traitement.
- Accès S3 restreint au préfixe `entrees/*` pour la lecture des médias.
- Écriture DynamoDB limitée à `UpdateItem` sur la table du projet.
- Journaux d’exécution destinés à faciliter le diagnostic.

### Fiabilité des traitements

- Filtrage des événements S3 par préfixe et suffixe.
- Vérification de la clé objet avant de lancer l’analyse.
- Mise à jour ciblée de la fiche produit.
- Conservation du statut existant lorsqu’une fiche a déjà été validée.
- Signalement des images inappropriées ou insuffisamment reconnues.
- Traçabilité par identifiant produit dans les journaux.

### Coûts

Le budget de référence documenté est de **10 USD**. Le suivi est centralisé dans [docs/couts.md](docs/couts.md).

Les bonnes pratiques prévues ou appliquées comprennent :
- étiqueter les ressources avec `Projet=jaay` ;
- suivre les dépenses avec AWS Budgets et Cost Explorer ;
- résilier les ressources de démonstration qui ne sont plus nécessaires ;
- privilégier les services managés et serverless lorsque cela est pertinent ;
- supprimer les données de test après les campagnes ;
- mesurer le coût par traitement avant d’envisager une montée en charge.

Les coûts réels dépendent de la région, du volume de médias, du nombre d’appels IA, du trafic et des durées de stockage. Le budget de référence n’est pas une estimation garantie du coût de production.

---

## 👥 Équipe

Projet réalisé par une équipe de trois personnes, avec une répartition des responsabilités par domaine afin de faciliter le travail en parallèle.

| Rôle | Périmètre de responsabilité | Paliers principaux |
|---|---|---|
| **A — Sécurité et coûts** | IAM, gouvernance des accès, suivi budgétaire, analyse d’images et Rekognition | 1 et 5 |
| **B — Infrastructure web** | Hébergement, réseau d’accès, stockage, distribution web, observabilité et traitement vocal | 2, 3 et 6 |
| **C — Données et intégration IA** | Modèle de données, intégration applicative, génération de contenu et documentation du dépôt | 4 et 7 |

La répartition permet à chaque membre de développer une expertise, tout en s’appuyant sur des contrats communs — notamment le schéma DynamoDB — pour garantir l’intégration des composants.

---

## 🗺️ Feuille de route

Les prochaines étapes de consolidation du projet sont :

- [ ] Finaliser et documenter le flux applicatif complet du palier 4.
- [ ] Intégrer le traitement vocal du palier 6 et ses tests reproductibles.
- [ ] Intégrer Bedrock au palier 7 avec validation humaine avant publication.
- [ ] Documenter les API ou mécanismes de lecture du catalogue publié par la vitrine.
- [ ] Ajouter des tests automatisés et des scénarios d’erreur pour les traitements asynchrones.
- [ ] Consolider les politiques IAM et vérifier les permissions avec le principe du moindre privilège.
- [ ] Compléter les relevés de coûts réels et le guide de nettoyage global.
- [ ] Ajouter des captures de démonstration pour chaque parcours utilisateur final.

---

## 📚 Documentation complémentaire

| Document | Contenu |
|---|---|
| [Architecture](docs/architecture.md) | Flux cible et composants |
| [Contrat de données](docs/contrat-donnees.md) | Attributs et règles de mise à jour DynamoDB |
| [Suivi des coûts](docs/couts.md) | Budget et relevés |
| [Preuve palier 1](docs/preuves/palier1.md) | IAM, MFA, CLI et budget |
| [Preuve palier 2](docs/preuves/palier2.md) | EC2, nginx et Session Manager |
| [Preuve palier 3](docs/preuves/palier3.md) | S3 privé et CloudFront |
| [Preuve palier 5](docs/preuves/palier5.md) | Rekognition, expérimentation et limites |

---

## 💡 Ce que ce projet démontre

Jaay est un projet pratique qui met en évidence plusieurs compétences recherchées dans les métiers du cloud, de la data et de l’IA :

- conception et évolution d’une architecture cloud AWS ;
- gestion des identités, des permissions et des accès ;
- hébergement web et distribution de contenu ;
- conception de traitements événementiels serverless ;
- intégration d’API d’intelligence artificielle managées ;
- structuration et mise à jour de données NoSQL ;
- expérimentation, mesure de performance et analyse d’erreurs ;
- automatisation de déploiements avec AWS CLI et PowerShell ;
- documentation technique, travail en équipe et suivi des coûts.

**La valeur de Jaay ne réside pas uniquement dans l’utilisation de services AWS : elle réside aussi dans les choix d’architecture, les tests réalisés, les limites observées et les mécanismes prévus pour garder l’humain dans la boucle.**

---

## 📬 Contact et dépôt

- **Dépôt GitHub :** [cheikhahmedtidiane/jaay](https://github.com/cheikhahmedtidiane/jaay)
- **Vitrine de démonstration :** [jaay — CloudFront](https://d32pj2anlnzatp.cloudfront.net)

<p align="center">
  <strong>Jaay — Le commerce local, augmenté par le cloud et l’intelligence artificielle.</strong>
</p>
