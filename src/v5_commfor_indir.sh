#!/bin/bash
# Community Forensics ticari parquet dosyalarını sırayla diske indirir (curl, kaldığı yerden), örnekleri çıkarır, parquet'i siler.
# Bant genişliği için önce arkadaş setinin bitmesini bekler.
cd /c/Projeler/deepfake-tespit

mkdir -p data/raw/_tmp_commfor
for i in 0 1; do
  f=HFCF_Commercial_$i.parquet
  if [ -f results/v5/commfor_v5_secim.csv ] && grep -q "$f" results/v5/commfor_v5_secim.csv; then continue; fi
  until curl -sSL -C - --retry 20 --retry-delay 10 -o data/raw/_tmp_commfor/$f \
    "https://huggingface.co/datasets/OwensLab/CommunityForensics/resolve/main/data/commercial/$f"; do sleep 30; done
  .venv/Scripts/python.exe -X utf8 src/v5_commfor.py
done
rmdir data/raw/_tmp_commfor 2>/dev/null
echo "commfor bitti"
