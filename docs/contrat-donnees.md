# Contrat de données (à valider à trois avant le sprint 2)
Décision validée le 15 décembre 2026 : clé de partition `id` (String), photos dans `entrees/<id>/photo.jpg`, écriture par `UpdateItem`. Validé par : <C>, à confirmer avec A et B.

Les paliers 5 (A), 6 (B) et 7 (C) écrivent tous dans le **même produit**. Ce contrat fixe
les noms et les règles pour que les trois morceaux s'emboîtent sans surprise.

## Dépôt des fichiers (palier 4)

La Lambda qui délivre les URL présignées génère **un identifiant unique** par produit
et l'utilise pour les deux fichiers :

```
s3://<compartiment-photos>/entrees/<id>/photo.jpg
s3://<compartiment-photos>/entrees/<id>/vocal.m4a
```

`<id>` : à décider (UUID ou horodatage + vendeuse).

## Table DynamoDB `jaay-produits`

| Attribut | Type | Écrit par | Exemple |
|---|---|---|---|
| `id` (clé de partition) | S | palier 4 | `a1b2c3…` |
| `vendeuse` | S | palier 4 | `awa` |
| `statut` | S | 4 / 5 / 7 | `brouillon` → `publie` (ou `signale`). **Seule `jaay-validation` écrit `publie`** |
| `photo` | S | palier 4 | `entrees/<id>/photo.jpg` |
| `rayon` | S | palier 5 | `fruits-legumes`, `epices`, `tissus`, `artisanat`, `cosmetiques` |
| `etiquettes` | L | palier 5 | étiquettes Rekognition retenues + confiance |
| `scores_rayons` | M | palier 5 | score de chaque rayon (sert à expliquer la décision) |
| `motif_signalement` | S | palier 5 | présent seulement si `statut = signale` |
| `date_analyse` | S | palier 5 | horodatage ISO de l'analyse de la photo |
| `transcription` | S | palier 6 | `Mangues de Casamance, mille francs le kilo` |
| `produit` | S | palier 6 | `Mangues de Casamance` |
| `prix` | N | palier 6 | `1000` (en F CFA) |
| `unite` | S | palier 6 | `kg` |
| `description` | S | palier 7 | texte rédigé par Bedrock, relu par la vendeuse |
| `description_source` | S | palier 7 | `bedrock` tant que la vendeuse n'a pas publié |
| `date_description` | S | palier 7 | horodatage ISO de la proposition Bedrock |
| `date_publication` | S | palier 7 | horodatage ISO de la validation par la vendeuse |
| `valide_par` | S | palier 7 | `vendeuse` (espace protégé par code) |

## Règle d'écriture

**Toujours `UpdateItem`, jamais `PutItem`.** Le vocal peut être traité avant la photo :
avec `PutItem`, la Lambda du palier 5 et celle du palier 6 s'écraseraient mutuellement.
`UpdateItem` crée l'élément s'il n'existe pas et ne modifie que ses propres attributs.

## Journaux

Chaque Lambda écrit l'`id` du produit dans chaque ligne de journal CloudWatch, pour
retracer le chemin d'une photo pendant la démo.
