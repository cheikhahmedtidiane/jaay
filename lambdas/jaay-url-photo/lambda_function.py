import boto3
import json
import os
import uuid

s3 = boto3.client("s3", region_name="us-east-1")

def lambda_handler(event, context):
    id_produit = str(uuid.uuid4())
    key = f"entrees/{id_produit}/photo.jpg"
    url = s3.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": os.environ["BUCKET_PHOTOS"],
            "Key": key,
            "ContentType": "image/jpeg",
        },
        ExpiresIn=300,
    )
    return {
        "statusCode": 200,
        "headers": {"Access-Control-Allow-Origin": "https://d32pj2anlnzatp.cloudfront.net"},
        "body": json.dumps({"id": id_produit, "url": url, "key": key}),
    }