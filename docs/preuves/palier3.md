# Palier 3 · Sans serveur allumé — preuve

Responsable : B. Région : `us-east-1`.

## Ce qui a été construit

| Élément | Réalisation |
|---|---|
| Compartiment du site | `jaay-site-equipe3-cgd`, **privé** (accès public bloqué), contient `index.html` ([vitrine/index.html](../../vitrine/index.html)) |
| Compartiment des photos | créé pour le palier 4, privé |
| CloudFront | distribution `jaay-vitrine-cdn` (`E2KEODEBQU522R`), plan gratuit, objet racine `index.html` |
| Accès au compartiment | **Origin Access Control (OAC)** : seule cette distribution peut lire le compartiment |
| URL de la vitrine | https://d32pj2anlnzatp.cloudfront.net (HTTPS) |
| EC2 du palier 2 | **résiliée** (état « Terminée »), plus aucun serveur à payer ni à maintenir |

## Pourquoi remplacer l'EC2

- Plus de serveur à mettre à jour, à surveiller ni à payer en continu : S3 et CloudFront facturent à l'usage.
- HTTPS inclus et contenu servi depuis des points de présence proches des visiteurs.
- Le compartiment reste privé : on ne peut pas contourner CloudFront.

## Démonstration (moins de 2 minutes)

1. L'URL CloudFront dans le navigateur (cadenas HTTPS).
2. Le compartiment : accès public bloqué, `index.html` présent.
3. La politique du compartiment : elle autorise uniquement `cloudfront.amazonaws.com` pour cette distribution.
4. L'EC2 à l'état « Terminée ».

## Captures

- `palier3-cloudfront.png`
- `palier3-compartiment.png`
- `palier3-politique.png`
- `palier3-ec2-terminee.png`
