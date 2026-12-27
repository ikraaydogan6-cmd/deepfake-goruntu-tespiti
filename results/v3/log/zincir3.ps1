Set-Location C:\Projeler\deepfake-tespit
$env:HF_HUB_OFFLINE = "1"
while (-not ((Test-Path results\v3\log\zincir2.done) -and (Test-Path results\v3\log\p9.done))) { Start-Sleep 20 }
.venv\Scripts\python.exe -m src.v3_train --name clipft_b16_l4 --arch vit_base_patch16_clip_224.openai --epochs 5 --bs 64 --lr 5e-5 --head_lr_mult 20 --wd 0.05 --train_last 4 --workers 3 --note "CLIP B/16 son 4 blok + bas ince ayar, sinifdan bagimsiz olcek+JPEG artirmasi, 9 parca degerlendirme" *> results\v3\log\clipft_b16_l4.log
"bitti" | Out-File results\v3\log\zincir3.done
