<#
.SYNOPSIS
  Palier 5 · teste la reconnaissance du rayon sur le jeu de photos de tests/photos.

.DESCRIPTION
  Nommage des photos : <rayon-attendu>__<description>.jpg
    fruits-legumes__mangues.jpg, epices__bissap.jpg, tissus__wax.jpg,
    artisanat__panier.jpg, cosmetiques__karite.jpg, aucun__mur.jpg (photo sans produit)

  Pour chaque photo : dépôt dans s3://<compartiment>/entrees/test5-<nom>/photo.jpg,
  ce qui déclenche jaay-rekognition, puis lecture du produit dans jaay-produits.
  Le résultat est affiché et enregistré dans tests/resultats/palier5-<date>.csv.

  -Nettoyer : supprime ensuite les photos et les produits de test créés par ce script.

.EXAMPLE
  .\scripts\palier5-tester.ps1
  .\scripts\palier5-tester.ps1 -Nettoyer
#>
param(
    [string]$Region = "us-east-1",
    [string]$Bucket = "jaay-site-equipe3-ckr",
    [string]$Table = "jaay-produits",
    [int]$Attente = 20,
    [switch]$Nettoyer
)

$Racine = Split-Path $PSScriptRoot -Parent
$Dossier = Join-Path $Racine "tests\photos"
$aws = (Get-Command aws -ErrorAction SilentlyContinue).Source
if (-not $aws) { $aws = "$env:LOCALAPPDATA\Programs\Amazon\AWSCLIV2\aws.exe" }

& $aws sts get-caller-identity --query Arn --output text
if ($LASTEXITCODE -ne 0) { throw "Session AWS expirée : lancez 'aws login --region $Region'." }

$photos = @(Get-ChildItem $Dossier -File | Where-Object { $_.Extension -match '^\.(jpe?g)$' })
if ($photos.Count -eq 0) { throw "Aucune photo .jpg dans $Dossier." }

function Get-IdTest($fichier) {
    $nom = ($fichier.BaseName -replace '[^A-Za-z0-9_-]', '-').ToLower()
    return "test5-$nom"
}

# 1. Dépôt de toutes les photos (chaque dépôt déclenche la fonction)
Write-Host "`nDépôt de $($photos.Count) photos dans s3://$Bucket/entrees/ ..." -ForegroundColor Cyan
foreach ($p in $photos) {
    $id = Get-IdTest $p
    & $aws s3 cp $p.FullName "s3://$Bucket/entrees/$id/photo.jpg" --content-type image/jpeg --only-show-errors
    Write-Host "  $($p.Name) -> entrees/$id/photo.jpg"
}

Write-Host "`nAttente de l'analyse ($Attente s)..." -ForegroundColor Cyan
Start-Sleep -Seconds $Attente

# 2. Lecture des résultats dans DynamoDB
$cle = Join-Path $env:TEMP "jaay-cle.json"
$resultats = foreach ($p in $photos) {
    $id = Get-IdTest $p
    $attendu = ($p.BaseName -split '__')[0].ToLower()
    [IO.File]::WriteAllText($cle, "{`"id`":{`"S`":`"$id`"}}", (New-Object Text.UTF8Encoding $false))
    $item = (& $aws dynamodb get-item --table-name $Table --region $Region --key "file://$cle" --output json | Out-String | ConvertFrom-Json).Item

    $rayon = if ($item.rayon) { $item.rayon.S } else { "" }
    $statut = if ($item.statut) { $item.statut.S } else { "(pas encore analysé)" }
    $etiquettes = if ($item.etiquettes) { ($item.etiquettes.L | Select-Object -First 5 | ForEach-Object { "$($_.M.nom.S) $([math]::Round([double]$_.M.confiance.N))%" }) -join ", " } else { "" }
    $correct = if ($attendu -eq "aucun") { $statut -eq "signale" } else { $rayon -eq $attendu }

    [pscustomobject]@{
        Photo      = $p.Name
        Attendu    = $attendu
        Rayon      = $rayon
        Statut     = $statut
        Correct    = if ($correct) { "oui" } else { "NON" }
        Etiquettes = $etiquettes
    }
}

$resultats | Format-Table Photo, Attendu, Rayon, Statut, Correct -AutoSize
$produits = @($resultats | Where-Object { $_.Attendu -ne "aucun" })
$bons = @($produits | Where-Object { $_.Correct -eq "oui" }).Count
$sans = @($resultats | Where-Object { $_.Attendu -eq "aucun" })
Write-Host ("Bon rayon : {0}/{1} photos de produits" -f $bons, $produits.Count) -ForegroundColor Green
foreach ($s in $sans) { Write-Host ("Photo sans produit {0} : {1}" -f $s.Photo, $(if ($s.Correct -eq "oui") { "signalée" } else { "NON signalée" })) -ForegroundColor Green }

$sortie = Join-Path $Racine ("tests\resultats\palier5-{0}.csv" -f (Get-Date -Format "yyyyMMdd-HHmm"))
$resultats | Export-Csv -Path $sortie -NoTypeInformation -Encoding UTF8 -Delimiter ";"
Write-Host "Résultats enregistrés : $sortie"

# 3. Nettoyage facultatif
if ($Nettoyer) {
    Write-Host "`nNettoyage des données de test..." -ForegroundColor Yellow
    foreach ($p in $photos) {
        $id = Get-IdTest $p
        & $aws s3 rm "s3://$Bucket/entrees/$id/photo.jpg" --only-show-errors
        [IO.File]::WriteAllText($cle, "{`"id`":{`"S`":`"$id`"}}", (New-Object Text.UTF8Encoding $false))
        & $aws dynamodb delete-item --table-name $Table --region $Region --key "file://$cle"
    }
    Write-Host "Photos et produits de test supprimés (les anciennes versions restent si la gestion des versions est activée)."
}
