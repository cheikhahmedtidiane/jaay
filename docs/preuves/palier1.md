# Palier 1 · Les clés de la maison — preuve

Responsable : A. Région : `us-east-1`. Compte : alias `jaayequipe3`.

## Ce qui a été construit

| Élément | Réalisation |
|---|---|
| Utilisateur racine | MFA activée, aucune clé d'accès, n'est plus utilisé au quotidien |
| Un utilisateur IAM par membre | `cheikh`, `khadija`, `rokhaya`, tous avec MFA, sans clé d'accès |
| Groupe `jaay-dev` (3 membres) | `PowerUserAccess` + `jaay-dev-iam` ([iam/jaay-dev-iam.json](../../iam/jaay-dev-iam.json)) |
| Groupe `jaay-admin` (A seul) | `AdministratorAccess` : gestion des utilisateurs, facturation, nettoyage |
| Groupe `jaay-lecture` | `stagiaire` : `ReadOnlyAccess` + `SignInLocalDevelopmentAccess` (connexion CLI) |
| CLI | `aws login` sur chaque poste : identifiants temporaires, aucune clé d'accès |
| Budget | `jaay-budget-10usd` : 10 $, crédits exclus, alertes réel et prévisionnel |
| Étiquette de coûts | `Projet=jaay` activée dans les balises de répartition des coûts |

## Pourquoi ces droits

- **`jaay-dev`** : `PowerUserAccess` permet de construire (EC2, S3, Lambda, DynamoDB, IA) mais exclut IAM.
  `jaay-dev-iam` rend juste ce qu'il faut d'IAM :
  - gérer **sa propre** MFA et son mot de passe (`${aws:username}`) ;
  - créer, modifier et passer aux services **uniquement** les rôles et politiques nommés `jaay-*`
    (rôle de l'instance EC2 pour Session Manager, rôles d'exécution des Lambda) ;
  - lire IAM pour que la console s'affiche.
- **`jaay-admin`** : un seul administrateur nommé ; le compte racine reste « au coffre ».
- **`jaay-lecture`** : un compte de test qui ne peut rien modifier.
- **Tous les droits passent par des groupes**, aucune politique n'est attachée directement à un utilisateur.

**Limite connue** : un membre de `jaay-dev` qui crée un rôle `jaay-*` pourrait lui donner des droits étendus.
Acceptable pour une équipe de trois ; en entreprise, on ajouterait une *permissions boundary* (limite d'autorisations).

## Démonstration (moins de 2 minutes)

1. **Rapport des identifiants** (IAM → Rapport sur les informations d'identification) :
   `mfa_active = true` sur les 5 lignes (root compris), `access_key_1_active` et `access_key_2_active = false` partout.
2. **CLI sans clé** :
   ```
   aws sts get-caller-identity
   ```
   → `arn:aws:iam::502663752660:user/cheikh`
3. **Le refus** :
   ```
   aws iam delete-user --user-name khadija --profile stagiaire
   ```
   → `An error occurred (AccessDenied) when calling the DeleteUser operation: User: …/stagiaire is not
   authorized to perform: iam:DeleteUser on resource: user khadija because no identity-based policy allows
   the iam:DeleteUser action`
4. **Budget** : `jaay-budget-10usd` à 10 $, et l'étiquette `Projet` active.

## Expliquer le refus

Dans AWS, **tout est refusé par défaut** (refus implicite). Une action n'est permise que si une politique
l'autorise explicitement. `ReadOnlyAccess` n'autorise que des lectures (`Get*`, `List*`, `Describe*`) ;
aucune politique du stagiaire n'autorise `iam:DeleteUser`, donc AWS refuse — sans qu'aucune règle `Deny`
n'ait été écrite. Le message le dit lui-même : *no identity-based policy allows*.

Dans la console, la même tentative échoue sur `iam:DeleteLoginProfile` : la console supprime d'abord le mot de
passe de l'utilisateur, puis sa MFA, ses groupes, et seulement à la fin l'utilisateur. Le premier appel est refusé,
rien n'est supprimé.

## Captures

- `palier1-rapport-identifiants.png`
- `palier1-refus-cli.png`
- `palier1-refus-stagiaire.png` (console)
- `palier1-budget.png`
