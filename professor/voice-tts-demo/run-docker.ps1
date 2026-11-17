Set-Location $PSScriptRoot
docker build -t indus-voice .
$size = docker image inspect indus-voice --format '{{.Size}}'
Write-Host ("Image size on disk: {0:N0} MB" -f ($size / 1MB))
docker rm -f indus-voice 2>$null | Out-Null
docker run --rm --name indus-voice -p 7860:7860 --env-file .env -e IMAGE_SIZE_BYTES=$size indus-voice
