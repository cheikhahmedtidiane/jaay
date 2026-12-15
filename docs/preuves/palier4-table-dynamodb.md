# Palier 4 · Étape 1 : table DynamoDB jaay-produits

- Date : 15 décembre 2026
- Région : us-east-1 (N. Virginia)
- Table : `jaay-produits`, état Actif
- Clé de partition : `id` (String), pas de clé de tri
- Capacité : à la demande (on-demand)
- Tag : `Projet` = `jaay`
- Élément de test : `test-001` avec les attributs `vendeuse`, `statut`, `photo`
  (`photo` = `entrees/test-001/photo.jpg`), conforme à `docs/contrat-donnees.md`

Preuve : capture de la liste des éléments, dans `docs/preuves/palier4-table-dynamodb.png`.