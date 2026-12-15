# Palier 2 · Une première vitrine — preuve

Responsable : B. Région : `us-east-1`. Instance `jaay-vitrine-ec2` (`i-0b99763b6054a62cc`), **résiliée** à la fin du palier 3.

## Ce qui a été construit

| Élément | Réalisation |
|---|---|
| Instance | `t3.micro`, Amazon Linux 2023, IP publique, **sans paire de clés** |
| Serveur web | nginx installé au démarrage par les données utilisateur ([palier2-ec2/user-data.sh](../../palier2-ec2/user-data.sh)) |
| Groupe de sécurité | `jaay-vitrine-sg` : **HTTP (TCP 80)** ouvert à tous, **aucun port 22** |
| Accès administrateur | Session Manager (SSM), via le rôle `jaay-ec2-ssm-role` (`AmazonSSMManagedInstanceCore`) |

## Pourquoi ces choix

- **Pas de port 22 ni de clé SSH** : rien à voler, rien d'exposé. Session Manager passe par l'authentification IAM et laisse une trace des connexions.
- **Port 80 seul** : la vitrine est publique, mais c'est la seule porte ouverte.
- **Limite connue** : en HTTP simple, sans chiffrement. Le palier 3 règle cela (HTTPS via CloudFront).

## Démonstration (moins de 2 minutes)

1. La page `http://<IP publique>` affiche « Jaay - vitrine (EC2) ».
2. Le groupe de sécurité : une seule règle entrante, TCP 80.
3. Une session SSM : `systemctl status nginx` indique `active (running)`.

## Captures

- `palier2-page.png`
- `palier2-groupe-securite.png`
- `palier2-ssm.png`
