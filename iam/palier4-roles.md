# Palier 4 · Rôles IAM

- `jaay-lambda-produits-role` : AWSLambdaBasicExecutionRole + politique `jaay-produits-dynamo`
  (dynamodb:GetItem, dynamodb:Scan, dynamodb:UpdateItem sur table/jaay-produits)
- `jaay-lambda-photo-role` : AWSLambdaBasicExecutionRole + politique `jaay-photos-put`
  (s3:PutObject sur jaay-site-equipe3-ckr/entrees/*)

Aucun droit `Resource: "*"`, aucune politique d'administrateur.
Écart avec le guide : `UpdateItem` au lieu de `PutItem`, conformément à docs/contrat-donnees.md.