Set-Location C:\Projeler\deepfake-tespit
$env:HF_HUB_OFFLINE = "1"
while (-not (Test-Path results\v3\log\zincir3.done)) { Start-Sleep 20 }
while (-not (Test-Path results\v3\log\indirme.done)) { Start-Sleep 20 }
$py = ".venv\Scripts\python.exe"
& $py -m src.v3_clip --name clip_l14_336 --backbone l14_336 --note "CLIP L/14 336 px, butun gorsel" *> results\v3\log\clip_l14_336.log
& $py -m src.v3_clip --name clip_l14_336_aile --backbone l14_336 --sw aile --note "CLIP L/14 336 px, aile agirligi" *> results\v3\log\clip_l14_336_aile.log
& $py -m src.v3_clip --name dinov2_l --backbone dinov2_l --note "DINOv2 L/14 (336 px), butun gorsel" *> results\v3\log\dinov2_l.log
& $py -m src.v3_clip --name dinov2_l_aile --backbone dinov2_l --sw aile --note "DINOv2 L/14 (336 px), aile agirligi" *> results\v3\log\dinov2_l_aile.log
"bitti" | Out-File results\v3\log\zincir4.done
