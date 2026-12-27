Set-Location C:\Projeler\deepfake-tespit
$env:HF_HUB_OFFLINE = "1"
while (-not (Test-Path results\v3\log\zincir7.done)) { Start-Sleep 20 }
.venv\Scripts\python.exe -m src.v3_train --name clipft_l14_l4_google4 --arch vit_large_patch14_clip_224.openai --epochs 4 --bs 48 --lr 3e-5 --head_lr_mult 20 --wd 0.05 --train_last 4 --workers 3 --oversample "hf_nano-banana-2:4,hf_imagen-3.0-002:4,hf_imagen-4.0:4" --note "clipft_l14_l4 + Google ailesi uretici (nano-banana-2, imagen-3/4) egitim yapaylari x4" *> results\v3\log\clipft_l14_l4_google4.log
"bitti" | Out-File results\v3\log\zincir8.done
