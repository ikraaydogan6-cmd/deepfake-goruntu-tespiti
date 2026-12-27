Set-Location C:\Projeler\deepfake-tespit
$env:HF_HUB_OFFLINE = "1"
.venv\Scripts\python.exe -m src.v3_train --name clipft_l14_l4_s2 --seed 7 --arch vit_large_patch14_clip_224.openai --epochs 4 --bs 48 --lr 3e-5 --head_lr_mult 20 --wd 0.05 --train_last 4 --workers 3 --note "clipft_l14_l4 ile ayni ayar, farkli tohum (7): kararlilik kontrolu" *> results\v3\log\clipft_l14_l4_s2.log
"bitti" | Out-File results\v3\log\zincir7.done
