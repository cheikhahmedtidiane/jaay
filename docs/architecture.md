# Architecture de Jaay

*Complétée au fil des paliers. Sert de support pour « les coulisses » de la démo.*

## Chemin d'un produit (cible, fin du palier 7)

1. La vendeuse obtient une URL présignée (Lambda) et dépose `photo.jpg` et `vocal.m4a` dans `entrees/<id>/` (S3).
2. Le dépôt de la photo déclenche une Lambda : Rekognition propose le rayon, le produit est créé en `brouillon` (DynamoDB).
3. Le dépôt du vocal déclenche une Lambda : Transcribe (fr-FR, vocabulaire personnalisé), puis extraction du produit, du prix et de l'unité.
4. Bedrock rédige la description ; la vendeuse relit, corrige et publie (`brouillon` → `publie`).
5. La vitrine (CloudFront + S3) lit le catalogue publié via une Lambda ; l'assistant répond aux clients à partir des produits publiés uniquement.

## Points d'entrée (palier 4)

- Fonction `jaay-url-photo` (Function URL, auth NONE pour la démo) : `https://z5k3pnnrn4mrmsaqwdecralyai0ouphk.lambda-url.us-east-1.on.aws/`
- Fonction `jaay-produits` (Function URL, auth NONE pour la démo) : `https://m2ss3kh2ujgww5id333lduoume0gmhmv.lambda-url.us-east-1.on.aws/`
- Compartiment photos : `jaay-site-equipe3-ckr`, préfixe `entrees/`