Set-Location C:\Projeler\deepfake-tespit
$env:HF_HUB_OFFLINE = "1"
.venv\Scripts\python.exe -m src.v3_train --name clipft_l14_l4 --arch vit_large_patch14_clip_224.openai --epochs 4 --bs 48 --lr 3e-5 --head_lr_mult 20 --wd 0.05 --train_last 4 --workers 3 --note "CLIP L/14 son 4 blok + bas ince ayar, sinifdan bagimsiz olcek+JPEG, 9 parca degerlendirme" *> results\v3\log\clipft_l14_l4.log
"bitti" | Out-File results\v3\log\zincir5.done
