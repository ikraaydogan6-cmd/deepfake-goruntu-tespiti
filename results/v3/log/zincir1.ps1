Set-Location C:\Projeler\deepfake-tespit
$py = ".venv\Scripts\python.exe"
& $py -m src.v3_data cache 3 *> results\v3\log\cache2.log
& $py -m src.v3_feats b16 l14 *> results\v3\log\feats2.log
& $py -m src.v3_baseline *> results\v3\log\baseline.log
"ZINCIR1 BITTI" | Out-File results\v3\log\zincir1.done
