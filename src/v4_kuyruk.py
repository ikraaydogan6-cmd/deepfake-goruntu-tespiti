"""v4 iş kuyruğu: indirmeler -> çakışma -> manifest -> önbellek -> boyut -> mevcut model -> eğitim A, B -> seçim.

  python -m src.v4_kuyruk
Her adım bitince results/v4/kuyruk_durum.json dosyasına yazılır; tekrar çalıştırılınca kalan adımdan sürer.
Eğitim adımları kendi kontrol noktalarından sürer. Bilgisayar yeniden başlarsa Başlangıç klasöründeki
"deepfake_v4_egitim" kısayolu (egitim_devam.bat) bu betiği yeniden çalıştırır; kuyruk bitince kısayol silinir.
Kilitli 1, kilitli 2 ve arkadaş seti (kilitli 3) hiçbir adımda okunmaz (çakışma kontrolündeki algısal özet hariç).
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R4 = ROOT / "results" / "v4"
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
DURUM = R4 / "kuyruk_durum.json"
LOG = R4 / "kuyruk.log"
STARTUP = Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup/deepfake_v4_egitim.lnk"


def log(msg):
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def durum():
    return json.load(open(DURUM, encoding="utf-8")) if DURUM.exists() else {}


def bitti(ad):
    d = durum(); d[ad] = datetime.now().isoformat(timespec="seconds")
    json.dump(d, open(DURUM, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(f"ADIM BİTTİ: {ad}")


def calisiyor(anahtar):
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-CimInstance Win32_Process | ? { $_.CommandLine -like '*" + anahtar + "*' -and "
                          "$_.CommandLine -notlike '*Get-CimInstance*' } | % { $_.ProcessId }"],
                         capture_output=True, text=True).stdout.split()
    return [p for p in out if p.strip() and int(p) not in (os.getpid(), os.getppid())]


def kuyruk_baska():
    """Başka bir python.exe kuyruk süreci var mı? (venv başlatıcısı + alt süreç çifti: kendimiz ve ebeveynimiz hariç)"""
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? { $_.CommandLine -like "
                          "'*src.v4_kuyruk*' } | % { \"$($_.ProcessId) $($_.ParentProcessId)\" }"],
                         capture_output=True, text=True).stdout.splitlines()
    ben = {os.getpid(), os.getppid()}
    for line in out:
        if line.strip():
            pid, ppid = map(int, line.split())
            if pid not in ben and ppid not in ben:
                return True
    return False


def durdur(anahtar):
    for p in calisiyor(anahtar):
        subprocess.run(["powershell", "-NoProfile", "-Command", f"Stop-Process -Id {p} -Force"], capture_output=True)


def calistir(args, ad):
    log(f"başlıyor: {ad}: {' '.join(args)}")
    with open(R4 / f"kuyruk_{ad}.log", "a", encoding="utf-8") as f:
        r = subprocess.run(args, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if r.returncode != 0:
        log(f"HATA: {ad} çıkış kodu {r.returncode}; ayrıntı results/v4/kuyruk_{ad}.log")
        sys.exit(r.returncode)


def bekle_veya_baslat(anahtar, tamam, komut, ad):
    while not tamam():
        if calisiyor(anahtar):
            time.sleep(60); continue
        calistir(komut, ad)
        if not tamam():
            log(f"{ad}: tamamlanmadı, 10 dk sonra yeniden denenecek"); time.sleep(600)


def commfor_tamam():
    p = R4 / "commfor_secim.csv"
    return p.exists() and sum(1 for _ in open(p, encoding="utf-8")) - 1 >= 3300 and not (ROOT / "data/raw/_tmp_commfor").exists()


def protokol_dogrula():
    sabit = (R4 / "protokol_v4.sha256").read_text(encoding="utf-8").split()[0]
    h = hashlib.sha256((R4 / "protokol_v4.md").read_bytes()).hexdigest()
    if h != sabit:
        log("HATA: protokol_v4.md özeti protokol_v4.sha256 ile uyuşmuyor; eğitim başlatılmadı")
        sys.exit(2)


def main():
    R4.mkdir(parents=True, exist_ok=True)
    if kuyruk_baska():
        print("kuyruk zaten çalışıyor; çıkılıyor"); return
    log("kuyruk başladı")
    protokol_dogrula()
    d = durum()
    if "indirmeler" not in d:
        while calisiyor("v4_vision.py"):  # ilk tur sürüyorsa bekle
            time.sleep(60)
        if not durum().get("vision_tur2"):
            # var olan dosyaları atlar; ilk turda 429 ile düşenleri yeniden dener
            calistir([PY, "-X", "utf8", "src/v4_vision.py"], "vision"); bitti("vision_tur2")
        bekle_veya_baslat("v4_commfor", commfor_tamam, ["bash", "src/v4_commfor_indir.sh"], "commfor")
        # Wikimedia: dondurma anında inmiş olanlar kullanılır (protokol §3.4)
        durdur("v3_wikimedia")
        bitti("indirmeler")
    adimlar = [
        ("cakisma", [PY, "-X", "utf8", "-m", "src.v4_cakisma"]),
        ("manifest", [PY, "-X", "utf8", "-m", "src.v4_data", "manifest"]),
        ("cache", [PY, "-X", "utf8", "-m", "src.v4_data", "cache"]),
        ("boyut", [PY, "-X", "utf8", "-m", "src.v4_data", "boyut"]),
        ("mevcut_kal", [PY, "-X", "utf8", "-m", "src.v4_mevcut_kal"]),
        ("egitim_A", [PY, "-X", "utf8", "-m", "src.v4_train", "--name", "v4_l14_l4", "--train_last", "4",
                      "--note", "A: v3 tarifinin aynısı, v4 verisi"]),
        ("egitim_B", [PY, "-X", "utf8", "-m", "src.v4_train", "--name", "v4_l14_l4_tel2", "--train_last", "4",
                      "--oversample", "vision:2,wiki_phone:2,hdrplus:2",
                      "--note", "B: A + eğitimdeki telefon gerçekleri x2 (dengelemeden önce)"]),
        ("secim", [PY, "-X", "utf8", "-m", "src.v4_sec"]),
    ]
    for ad, komut in adimlar:
        if ad in durum():
            continue
        calistir(komut, ad)
        bitti(ad)
    log("KUYRUK TAMAMLANDI")
    if STARTUP.exists():
        STARTUP.unlink()
        log("Başlangıç kısayolu silindi")


if __name__ == "__main__":
    main()
