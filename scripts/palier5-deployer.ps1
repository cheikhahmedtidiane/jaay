<#
.SYNOPSIS
  Palier 5 · déploie la fonction jaay-rekognition et la branche sur le compartiment photos.

.DESCRIPTION
  1. Rôle d'exécution jaay-lambda-rekognition-role (journaux + politique limitée).
  2. Paquet de la fonction (lambda_function.py + rayons.py).
  3. Fonction jaay-rekognition (création, ou mise à jour du code si elle existe).
  4. Autorisation pour S3 d'appeler la fonction.
  5. Notification S3 : chaque entrees/*photo.jpg déclenche la fonction.
     Les notifications déjà présentes sur le compartiment (par exemple celle du palier 6) sont conservées.

  Prérequis : AWS CLI v2 connectée (aws login) avec un utilisateur du groupe jaay-dev.
  Relançable sans risque : chaque étape vérifie ce qui existe déjà.

.EXAMPLE
  .\scripts\palier5-deployer.ps1
#>
param(
    [string]$Region = "us-east-1",
    [string]$Bucket = "jaay-site-equipe3-ckr",
    [string]$Table = "jaay-produits"
)

$Fonction = "jaay-rekognition"
$Role = "jaay-lambda-rekognition-role"
$IdNotification = "jaay-rekognition-photos"
$Racine = Split-Path $PSScriptRoot -Parent

# Trouver la CLI AWS, même si le PATH du terminal n'est pas à jour
$aws = (Get-Command aws -ErrorAction SilentlyContinue).Source
if (-not $aws) { $aws = "$env:LOCALAPPDATA\Programs\Amazon\AWSCLIV2\aws.exe" }
if (-not (Test-Path $aws)) { throw "AWS CLI introuvable : installez-la puis lancez 'aws login'." }

function Write-Etape($texte) { Write-Host "`n== $texte" -ForegroundColor Cyan }
function Save-Json($objet, $chemin) {
    # JSON en UTF-8 sans BOM : la CLI AWS refuse le BOM
    $json = $objet | ConvertTo-Json -Depth 12
    [IO.File]::WriteAllText($chemin, $json, (New-Object Text.UTF8Encoding $false))
}

$Compte = & $aws sts get-caller-identity --query Account --output text
if ($LASTEXITCODE -ne 0) { throw "Session AWS expirée : lancez 'aws login --region $Region'." }
Write-Host "Compte $Compte, région $Region, compartiment $Bucket, table $Table"

# 1. Rôle d'exécution -------------------------------------------------------
Write-Etape "1/5 Rôle $Role"
& $aws iam get-role --role-name $Role --query Role.Arn --output text 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    & $aws iam create-role --role-name $Role `
        --assume-role-policy-document "file://$Racine\iam\confiance-lambda.json" `
        --description "Palier 5 : Rekognition sur entrees/, mise a jour de jaay-produits" `
        --tags Key=Projet,Value=jaay --output text --query Role.Arn
    $roleCree = $true
} else { Write-Host "Le rôle existe déjà." }
& $aws iam put-role-policy --role-name $Role --policy-name jaay-rekognition `
    --policy-document "file://$Racine\iam\palier5-rekognition-politique.json"
& $aws iam attach-role-policy --role-name $Role `
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
$RoleArn = "arn:aws:iam::${Compte}:role/$Role"

# 2. Paquet de la fonction --------------------------------------------------
Write-Etape "2/5 Paquet de la fonction"
$zip = Join-Path $env:TEMP "jaay-rekognition.zip"
Compress-Archive -Force -DestinationPath $zip -Path `
    "$Racine\lambdas\jaay-rekognition\lambda_function.py", `
    "$Racine\lambdas\jaay-rekognition\rayons.py"
Write-Host "Paquet : $zip"

# 3. Fonction Lambda --------------------------------------------------------
Write-Etape "3/5 Fonction $Fonction"
& $aws lambda get-function --function-name $Fonction --region $Region --query Configuration.FunctionArn --output text 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    if ($roleCree) { Write-Host "Attente de la propagation du nouveau rôle IAM (10 s)..."; Start-Sleep -Seconds 10 }
    for ($essai = 1; $essai -le 6; $essai++) {
        & $aws lambda create-function --function-name $Fonction --region $Region `
            --runtime python3.12 --handler lambda_function.lambda_handler `
            --role $RoleArn --zip-file "fileb://$zip" --timeout 30 --memory-size 256 `
            --environment "Variables={TABLE_PRODUITS=$Table,SEUIL_CONFIANCE=75,SCORE_MINIMUM=0.6,SEUIL_MODERATION=60}" `
            --tags Projet=jaay --query FunctionArn --output text
        if ($LASTEXITCODE -eq 0) { break }
        Write-Host "Le rôle n'est pas encore utilisable, nouvel essai dans 10 s ($essai/6)..."
        Start-Sleep -Seconds 10
    }
    if ($LASTEXITCODE -ne 0) { throw "Création de la fonction impossible." }
} else {
    & $aws lambda update-function-code --function-name $Fonction --region $Region `
        --zip-file "fileb://$zip" --query LastModified --output text
    Write-Host "Code mis à jour (les seuils réglés dans la console sont conservés)."
}
& $aws lambda wait function-active-v2 --function-name $Fonction --region $Region
& $aws lambda wait function-updated-v2 --function-name $Fonction --region $Region
$FonctionArn = "arn:aws:lambda:${Region}:${Compte}:function:$Fonction"

# 4. Autoriser S3 à appeler la fonction --------------------------------------
Write-Etape "4/5 Autorisation S3 -> Lambda"
& $aws lambda add-permission --function-name $Fonction --region $Region `
    --statement-id s3-entrees-photos --action lambda:InvokeFunction `
    --principal s3.amazonaws.com --source-arn "arn:aws:s3:::$Bucket" `
    --source-account $Compte --output text --query Statement 2>$null | Out-Null
if ($LASTEXITCODE -eq 0) { Write-Host "Autorisation ajoutée." } else { Write-Host "Autorisation déjà présente." }

# 5. Notification S3 (fusion avec l'existant) --------------------------------
Write-Etape "5/5 Notification S3 sur entrees/*photo.jpg"
$brut = & $aws s3api get-bucket-notification-configuration --bucket $Bucket --output json
$actuelle = if ($brut) { ($brut -join "`n") | ConvertFrom-Json } else { $null }

$config = [ordered]@{}
if ($actuelle) {
    foreach ($nom in "TopicConfigurations", "QueueConfigurations", "EventBridgeConfiguration") {
        if ($actuelle.$nom) { $config[$nom] = $actuelle.$nom }
    }
}
$lambdas = @()
if ($actuelle -and $actuelle.LambdaFunctionConfigurations) {
    $lambdas += @($actuelle.LambdaFunctionConfigurations | Where-Object { $_.Id -ne $IdNotification })
}
$lambdas += [ordered]@{
    Id                = $IdNotification
    LambdaFunctionArn = $FonctionArn
    Events            = @("s3:ObjectCreated:*")
    Filter            = @{ Key = @{ FilterRules = @(
                @{ Name = "Prefix"; Value = "entrees/" },
                @{ Name = "Suffix"; Value = "photo.jpg" }
            ) } }
}
$config["LambdaFunctionConfigurations"] = $lambdas

$fichier = Join-Path $env:TEMP "jaay-notification.json"
Save-Json $config $fichier
& $aws s3api put-bucket-notification-configuration --bucket $Bucket `
    --notification-configuration "file://$fichier"
if ($LASTEXITCODE -ne 0) { throw "Notification S3 refusée." }

Write-Host "`nPalier 5 déployé : chaque photo déposée dans s3://$Bucket/entrees/<id>/photo.jpg est analysée." -ForegroundColor Green
Write-Host "Notifications actives sur le compartiment :"
& $aws s3api get-bucket-notification-configuration --bucket $Bucket `
    --query "LambdaFunctionConfigurations[].{Id:Id,Fonction:LambdaFunctionArn}" --output table
