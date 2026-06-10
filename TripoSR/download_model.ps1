New-Item -ItemType Directory -Path "pretrained_models" -Force | Out-Null

$model_url = "https://hf-mirror.com/stabilityai/TripoSR/resolve/main/model.ckpt"
$config_url = "https://hf-mirror.com/stabilityai/TripoSR/resolve/main/config.yaml"

Write-Host "Downloading model.ckpt ..."
Invoke-WebRequest -Uri $model_url -OutFile "pretrained_models/model.ckpt" -UseBasicParsing

Write-Host "Downloading config.yaml ..."
Invoke-WebRequest -Uri $config_url -OutFile "pretrained_models/config.yaml" -UseBasicParsing

Write-Host "Done!"
Get-ChildItem pretrained_models