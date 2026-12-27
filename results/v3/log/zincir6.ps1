Set-Location C:\Projeler\deepfake-tespit
$env:HF_HUB_OFFLINE = "1"
.venv\Scripts\python.exe -m src.v3_train --name clipft_l14_l6_e6 --arch vit_large_patch14_clip_224.openai --epochs 6 --bs 48 --lr 3e-5 --head_lr_mult 20 --wd 0.05 --train_last 6 --workers 3 --note "CLIP L/14 son 6 blok + bas, 6 epoch (clipft_l14_l4 son epochta hala iyilesiyordu)" *> results\v3\log\clipft_l14_l6_e6.log
"bitti" | Out-File results\v3\log\zincir6.done
