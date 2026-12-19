# Palier 5 · Jaay voit — preuve

Responsable : A. Région : `us-east-1`.

## Ce qui a été construit

| Élément | Réalisation |
|---|---|
| Déclencheur | Notification S3 sur `jaay-site-equipe3-ckr` : `entrees/` + `photo.jpg` (création d'objet) |
| Fonction | `jaay-rekognition` (Python 3.12) : [lambdas/jaay-rekognition](../../lambdas/jaay-rekognition) |
| Analyse | Rekognition `DetectLabels` (étiquettes) et `DetectModerationLabels` (modération) |
| Table de correspondance | [rayons.py](../../lambdas/jaay-rekognition/rayons.py) : étiquettes → 5 rayons, poids FORT / FAIBLE |
| Résultat | `UpdateItem` sur `jaay-produits` : `rayon`, `etiquettes`, `statut = brouillon` ; ou `statut = signale` + motif |
| Rôle | `jaay-lambda-rekognition-role` : [politique](../../iam/palier5-rekognition-politique.json) + journaux CloudWatch |
| Déploiement | [scripts/palier5-deployer.ps1](../../scripts/palier5-deployer.ps1) · test : [scripts/palier5-tester.ps1](../../scripts/palier5-tester.ps1) |

## Le rôle, ligne par ligne

- `rekognition:DetectLabels`, `rekognition:DetectModerationLabels` sur `*` : ces deux actions **n'acceptent pas
  de ressource précise** (elles analysent une image, pas une ressource AWS). C'est la seule ligne en `*`.
- `s3:GetObject` sur `jaay-site-equipe3-ckr/entrees/*` : Rekognition lit la photo **avec les droits de la fonction** ;
  limité au préfixe des dépôts.
- `dynamodb:UpdateItem` sur `table/jaay-produits` : écrire le rayon proposé, jamais supprimer ni lire toute la table.
- `AWSLambdaBasicExecutionRole` : écrire les journaux CloudWatch (« les coulisses » de la démo).

## Le jeu de test

18 photos prises par l'équipe (dossier [tests/photos](../../tests/photos)) : 17 produits répartis sur les
5 rayons, dont **3 bissap** et **3 wax** (les cas difficiles demandés), et 1 photo **sans produit**.
Toutes réduites à 1 600 px maximum et **sans métadonnées** (position GPS retirée avant le dépôt Git).

## Le seuil de confiance

Deux réglages, en variables d'environnement (modifiables dans la console sans redéployer) :
`SEUIL_CONFIANCE` (une étiquette n'entre dans la décision qu'au-dessus de ce pourcentage) et
`SCORE_MINIMUM = 0.6` (en dessous, la photo est signalée au lieu de recevoir un rayon).

Mesuré le 16 décembre 2026 sur les 18 photos, avec la table de correspondance finale :

| Seuil | Bon rayon (sur 17) | Photo sans produit signalée | Ce qui se passe |
|---|---|---|---|
| 60 % | 14 | oui | Trop bas : des étiquettes incertaines entrent en jeu (`Fruit 61 %`, `Produce 61 %` sur le bissap), 2 bissap partent en fruits-légumes |
| **75 %** | **16** | **oui** | **Retenu** : seul le wax n° 3 est mal classé |
| 90 % | 15 | oui | Trop haut : `Spice 80 %` est ignoré, le bissap n° 3 n'a plus aucun indice et il est signalé à tort |

**Choix : 75 %.** C'est le seul seuil qui garde les indices utiles (`Spice 80 %`) tout en écartant le bruit (`Fruit 61 %`).

## Résultats à 75 % (16/17, objectif 8/10 atteint)

| Photo | Attendu | Proposé | Correct | Étiquettes principales renvoyées |
|---|---|---|---|---|
| fruits-legumes__mangues_1 | fruits-legumes | fruits-legumes | oui | Fruit 100, Produce 100, Pear 96, Mango 94 |
| fruits-legumes__mangues_2 | fruits-legumes | fruits-legumes | oui | Fruit 100, Mango 99, Pear 98 |
| fruits-legumes__apple | fruits-legumes | fruits-legumes | oui | Apple 100, Fruit 100, Produce 100 |
| fruits-legumes__banana | fruits-legumes | fruits-legumes | oui | Banana 100, Fruit 100, Produce 100 |
| epices__bissap_1 | epices | epices | oui | Herbal 100, Flower 100, Petal 100, Leaf 98 |
| epices__bissap_2 | epices | epices | oui | Flower 100, Petal 100, Herbal 100 |
| epices__bissap_3 | epices | epices | oui | **Chicken 99**, Food 94, Spice 80, Star Anise 68 |
| tissus__wax_1 | tissus | tissus | oui | Home Decor 95, Pattern 92, Quilt 72 |
| tissus__wax_2 | tissus | tissus | oui | Pattern 100, Accessories 95, Art 94, **Tie 91** |
| tissus__wax_3 | tissus | **artisanat** | **NON** | Art 97, **Handicraft 96**, Woven 74, Blanket 57 |
| artisanat__panier_1 | artisanat | artisanat | oui | Art 100, Handicraft 100 |
| artisanat__panier_2 | artisanat | artisanat | oui | Handicraft 100, Woman 100, Woven 51 |
| artisanat__panier_3 | artisanat | artisanat | oui | Handicraft 100, Handbag 93, Basket 53 |
| artisanat__chaussures_cuir | artisanat | artisanat | oui | Footwear 100, Shoe 100, Sneaker 99 |
| cosmetiques__karite_1 | cosmetiques | cosmetiques | oui | Cream 94, **Dessert 94**, Frozen Yogurt 94 |
| cosmetiques__karite_2 | cosmetiques | cosmetiques | oui | Spoon 100, Cream 96, Dessert 96, Jar 83 |
| cosmetiques__karite_3 | cosmetiques | cosmetiques | oui | Cream 100, **Ice Cream 100**, Dessert 100 |
| aucun__mur (sans produit) | signalé | signalé | oui | Animal, Bird, Goose, Grass : aucun indice de rayon |

Détail brut : `tests/resultats/palier5-20261216-2006.csv` (75 %), `-2009` (60 %), `-2011` (90 %).

## Comment on est passé de 13/17 à 16/17

Premier passage : **13/17**. Les 4 erreurs venaient de mots trop généraux dans la table, pas de Rekognition :

| Erreur | Cause | Correction dans `rayons.py` |
|---|---|---|
| Wax 2 et 3 → artisanat | `art` en poids fort : Rekognition l'attribue à tout motif coloré | `art` passe en faible ; `accessories` retiré ; `pattern`, `blanket`, `tapestry`, `applique` en fort pour tissus |
| Chaussures → tissus | `Shoe` a pour parent `Clothing`, qui était en fort pour tissus | `clothing` passe en faible ; `footwear`, `shoe`, `sandal`… ajoutés à artisanat (maroquinerie) |
| Bissap 3 → fruits-légumes | `food`, parent de tout ce qui se mange, poussait vers fruits-légumes | `food` retiré de la table |

Règle suivie : ne corriger que des mots **ambigus pour tous les produits**, jamais ajouter un mot qui ne servirait qu'à une photo.

## Les limites de Rekognition

- **Le bissap n'est jamais nommé.** Rekognition voit des fleurs séchées (`Flower`, `Petal`, `Herbal`), et sur la
  photo n° 3 un **poulet à 99 %**. On le classe bien grâce à `herbal`, `spice` et `flower`, pas parce qu'il le reconnaît.
- **Le wax n'est jamais nommé** : `Pattern`, `Quilt`, `Art`, voire `Tie` (cravate). Plié ou photographié de près, il
  passe pour de l'artisanat (`Handicraft 96`) : c'est l'erreur restante, que la table ne peut pas corriger sans casser les paniers.
- **Le karité est vu comme un dessert** (`Ice Cream`, `Frozen Yogurt`). Le mot `Cream` sauve le classement, de justesse :
  un pot sans étiquette visible pourrait partir ailleurs.
- **Le modèle est entraîné sur des produits occidentaux** : il connaît « Mango » et « Banana », pas les produits du
  marché Tilène. D'où la règle du projet : Rekognition **propose** un rayon, la vendeuse **valide** (statut `brouillon`).
- La photo « sans produit » montrait en fait des oies sur de l'herbe : elle est signalée parce qu'aucune étiquette
  ne correspond à un rayon, ce qui est le comportement voulu.

## Coût

2 appels Rekognition par photo (étiquettes + modération) ≈ 0,002 $ ≈ 1,2 F CFA par produit ajouté.

Tests du palier : 4 passages × 18 photos + 1 essai = 73 photos ≈ **0,15 $** (couvert par les crédits).
Les produits et photos de test ont été supprimés après mesure : la table est revenue à ses 2 produits.

## Nouveau compte (17/12/2026)

Le projet a été redéployé sur le compte 851844343568 (voir [docs/migration-compte.md](../migration-compte.md)) :
même code, même table de rayons, mêmes seuils. Relance du test sur le bucket `jaay-equipe3-medias-851844343568`
et la table `jaay-equipe3-produits` :

```
.\scripts\palier5-tester.ps1 -Bucket jaay-equipe3-medias-851844343568 -Table jaay-equipe3-produits
```

Résultat identique à l'ancien compte : **16/17 photos dans le bon rayon**, la photo sans produit
(`aucun__mur.jpg`) est **signalée**. Fichier : `tests/resultats/palier5-20261217-1822.csv`.
