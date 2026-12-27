Set-Location C:\Projeler\deepfake-tespit
$py = ".venv\Scripts\python.exe"
$env:HF_HUB_OFFLINE = "1"
& $py -m src.v3_clip --name clip_b16 --backbone b16 --note "CLIP B/16 linear probe, tüm eğitim" *> results\v3\log\clip_b16.log
& $py -m src.v3_clip --name clip_l14 --backbone l14 --note "CLIP L/14 linear probe, tüm eğitim" *> results\v3\log\clip_l14.log
& $py -m src.v3_train --name r18_v3 --arch resnet18.a1_in1k --epochs 8 --workers 3 --note "ResNet-18 ImageNet başlangıçlı, tüm eğitim, sınıftan bağımsız ölçek+JPEG" *> results\v3\log\r18_v3.log
"ZINCIR2 BITTI" | Out-File results\v3\log\zincir2.done
