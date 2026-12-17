# Étape 3 - CloudFront devant le bucket du site (compte 851844343568)
# Reproduit la configuration de l'ancien compte : HTTPS obligatoire, accès S3 privé via OAC,
# cache "CachingOptimized", page d'accueil index.html.
$ErrorActionPreference = "Stop"
$P = "jaay-nouveau"
$Compte = "851844343568"
$Bucket = "jaay-equipe3-site-$Compte"
$Dossier = $PSScriptRoot

# 0. Garde-fou : on refuse de continuer si on n'est pas sur le bon compte
$id = aws sts get-caller-identity --profile $P --query Account --output text
if ($id -ne $Compte) { throw "Mauvais compte : $id" }

# 1. Contrôle d'accès à l'origine (OAC) : CloudFront signe ses requêtes vers S3
$oac = aws cloudfront create-origin-access-control --profile $P `
  --origin-access-control-config "Name=jaay-equipe3-oac,Description=Jaay equipe 3,SigningProtocol=sigv4,SigningBehavior=always,OriginAccessControlOriginType=s3" `
  --query "OriginAccessControl.Id" --output text
Write-Host "OAC cree : $oac"

# 2. Distribution
$config = @{
  DistributionConfig = @{
    CallerReference   = "jaay-equipe3-" + (Get-Date -Format "yyyyMMddHHmmss")
    Comment           = "Jaay equipe 3 - vitrine"
    Enabled           = $true
    DefaultRootObject = "index.html"
    PriceClass        = "PriceClass_100"
    HttpVersion       = "http2"
    IsIPV6Enabled     = $true
    Origins = @{ Quantity = 1; Items = @(@{
      Id = "s3-site"; DomainName = "$Bucket.s3.us-east-1.amazonaws.com"
      OriginAccessControlId = $oac
      S3OriginConfig = @{ OriginAccessIdentity = "" }
    }) }
    DefaultCacheBehavior = @{
      TargetOriginId       = "s3-site"
      ViewerProtocolPolicy = "redirect-to-https"
      CachePolicyId        = "658327ea-f89d-4fab-a63d-7e88639e58f6"   # Managed-CachingOptimized
      Compress             = $true
      AllowedMethods = @{ Quantity = 2; Items = @("GET","HEAD"); CachedMethods = @{ Quantity = 2; Items = @("GET","HEAD") } }
    }
  }
  Tags = @{ Items = @(@{ Key = "Projet"; Value = "jaay-equipe3" }) }
}
$fichier = Join-Path $Dossier "cloudfront-config.json"
$config | ConvertTo-Json -Depth 10 | Out-File -Encoding ascii $fichier
$dist = aws cloudfront create-distribution-with-tags --profile $P `
  --distribution-config-with-tags "file://$fichier" `
  --query "Distribution.[Id,DomainName,ARN]" --output text
$distId, $domaine, $arn = $dist -split "\s+"
Write-Host "Distribution : $distId  ->  https://$domaine"

# 3. Politique du bucket : seule CETTE distribution peut lire les fichiers
$politique = @{
  Version = "2012-10-17"
  Statement = @(@{
    Sid = "LectureParCloudFrontUniquement"; Effect = "Allow"
    Principal = @{ Service = "cloudfront.amazonaws.com" }
    Action = "s3:GetObject"; Resource = "arn:aws:s3:::$Bucket/*"
    Condition = @{ StringEquals = @{ "AWS:SourceArn" = $arn } }
  })
}
$fpol = Join-Path $Dossier "politique-site.json"
$politique | ConvertTo-Json -Depth 10 | Out-File -Encoding ascii $fpol
aws s3api put-bucket-policy --profile $P --bucket $Bucket --policy "file://$fpol"
Write-Host "Politique du bucket appliquee."
"$distId https://$domaine" | Out-File -Encoding ascii (Join-Path $Dossier "cloudfront-resultat.txt")
