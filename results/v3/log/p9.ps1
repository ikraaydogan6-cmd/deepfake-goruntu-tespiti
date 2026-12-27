Set-Location C:\Projeler\deepfake-tespit
$env:HF_HUB_OFFLINE = "1"
.venv\Scripts\python.exe -m src.v3_clip --name clip_l14_p9 --backbone l14 --mode p9 --note "CLIP L/14, 448+JPEG90 sonrasi 3x3 parca ozellik ortalamasi" *> results\v3\log\clip_l14_p9.log
"bitti" | Out-File results\v3\log\p9.done
