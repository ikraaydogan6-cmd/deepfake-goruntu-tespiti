"""v5 iş kuyruğu (protokol_v5.md + protokol_v5_ek1.md). TAKVİM YOK (ek1 §1): bütün adaylar arka arkaya çalışır.

veri dondurma -> çakışma -> manifest -> benzetim -> önbellek -> boyut -> v4 A referansı ->
ek1 §2: kilitli 2'nin 52 Gemini görseli kalibrasyona (ekle; referanslar yeniden puanlanır) ->
adaylar: 1 v5_base, 2 v5_b8, 3 v5_b8_ema -> 4 en iyisi + ağırlıklandırma -> 5 iki tohum + topluluk ->
7 düşük çözünürlük ablasyonu -> 6 336 giriş -> seçim (protokol §7, değişmedi) -> model dondurulur.
Her aday bitince 52 görsel o adayın kalibrasyonunda ayrıca puanlanır (v5_kal_ek puanla).

  python -m src.v5_kuyruk
Her adım results/v5/kuyruk_durum_v5.json'a yazılır; yeniden çalıştırılınca kalan adımdan sürer (eğitimler kendi
kontrol noktalarından; uyku/kapanma sonrası Başlangıç kısayolu). Önceki kuyruktan kalmış ve hâlâ çalışan bir eğitim
varsa yenisi başlatılmaz, bitmesi beklenir. Kuyruk bitince kısayol silinir. Kilitli setlerde model ÇALIŞTIRMAZ.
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
R5 = ROOT / "results" / "v5"
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
DURUM = R5 / "kuyruk_durum_v5.json"
LOG = R5 / "kuyruk_v5.log"
STARTUP = Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup/deepfake_v5_egitim.lnk"
DONDURMA = datetime(2026, 12, 8, 14, 0)  # yalnızca veri dondurma (8 Aralık 11:18'de erken yapıldı)


def log(msg):
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def durum():
    return json.load(open(DURUM, encoding="utf-8")) if DURUM.exists() else {}


def yaz(k, v):
    d = durum(); d[k] = v
    tmp = DURUM.with_suffix(".part")
    json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, DURUM)


def bitti(ad):
    yaz(ad, datetime.now().isoformat(timespec="seconds")); log(f"ADIM BİTTİ: {ad}")


def whea():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-WHEA-Logger'} "
                          "-ErrorAction SilentlyContinue | Measure-Object).Count"], capture_output=True, text=True).stdout.strip()
    return int(out) if out.isdigit() else -1


def calisiyor(anahtar):
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? { $_.CommandLine -like '*" + anahtar +
                          "*' } | % { $_.ProcessId }"], capture_output=True, text=True).stdout.split()
    return [p for p in out if p.strip()]


def kuyruk_baska():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? { $_.CommandLine -like "
                          "'*src.v5_kuyruk*' } | % { \"$($_.ProcessId) $($_.ParentProcessId)\" }"],
                         capture_output=True, text=True).stdout.splitlines()
    ben = {os.getpid(), os.getppid()}
    return any(l.strip() and not ({*map(int, l.split())} & ben) for l in out)


def calistir(args, ad, dur=True):
    log(f"başlıyor: {ad}: {' '.join(args[3:])}")
    with open(R5 / f"kuyruk_{ad}.log", "a", encoding="utf-8") as f:
        r = subprocess.run(args, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if r.returncode != 0:
        log(f"HATA: {ad} çıkış kodu {r.returncode}; ayrıntı results/v5/kuyruk_{ad}.log")
        if dur:
            sys.exit(r.returncode)
    return r.returncode


def protokol_dogrula():
    for ad in ("protokol_v5", "protokol_v5_ek1"):
        sabit = (R5 / f"{ad}.sha256").read_text(encoding="utf-8").split()[0]
        if hashlib.sha256((R5 / f"{ad}.md").read_bytes()).hexdigest() != sabit:
            log(f"HATA: {ad}.md özeti uyuşmuyor; durdu"); sys.exit(2)


def ana(ad):
    p = R5 / f"deneme_{ad}.json"
    return json.load(open(p, encoding="utf-8"))["kalibrasyon"]["ana"] if p.exists() else -1


def guvenli_yigin():
    """protokol §8: sıcaklık beklemesi > %20 ya da yeni WHEA olayı -> yığın 24 x 2."""
    return ["--bs", "24", "--accum", "2"] if durum().get("guvenli_yigin") else []


def puanla(ad):
    """ek1 §2: 52 kilitli 2 Gemini görseli bu adayın kalibrasyonunda ayrıca puanlanır, ölçüt yeniden hesaplanır."""
    k = "k2_" + ad
    if k not in durum():
        calistir([PY, "-X", "utf8", "-m", "src.v5_kal_ek", "puanla", ad], k); bitti(k)


DISK_DUR_GB = 8.0   # kullanıcı kuralı (8 Aralık): boş alan bunun altındaysa yeni adaya başlanmaz
ADAY_GB = 0.45      # v5_fark biçiminde bir en iyi dosya (8 blok + baş; 4 blokta ~0,22)
LAST_GB = 1.3       # eğitim sürerken geçici _last.pt (eğitilen parametreler + AdamW durumu)


def disk_kontrol(ad, kalan):
    import shutil
    bos = shutil.disk_usage(ROOT).free / 2**30
    ihtiyac = kalan * ADAY_GB + LAST_GB
    log(f"disk: {ad} öncesi boş {bos:.1f} GB; kalan {kalan} aday için tahmini ihtiyaç {ihtiyac:.1f} GB "
        f"(+10 GB pay = {ihtiyac + 10:.1f} GB){'' if bos >= ihtiyac + 10 else ' — PAY KURALININ ALTINDA'}")
    if bos < DISK_DUR_GB:
        log(f"HATA: DİSK — boş alan {bos:.1f} GB < {DISK_DUR_GB} GB; {ad} başlatılmadı, kuyruk durdu (kullanıcıya sor)")
        sys.exit(4)


def egit(ad, args, kalan=1):
    if ad not in durum():
        if not calisiyor(f"src.v5_train --name {ad} ") and not (ROOT / "results" / "models" / f"v5_{ad}_last.pt").exists():
            disk_kontrol(ad, kalan)
        anah = f"src.v5_train --name {ad} "
        if calisiyor(anah):  # önceki kuyruktan kalan eğitim: bitmesini bekle (yeniden başlatma yok)
            log(f"{ad}: önceki kuyruğun başlattığı eğitim sürüyor; bitmesi bekleniyor")
            while calisiyor(anah):
                time.sleep(60)
        w0 = whea()
        if not (R5 / f"deneme_{ad}.json").exists() or (ROOT / "results" / "models" / f"v5_{ad}_last.pt").exists():
            ek = [] if "--res" in args else guvenli_yigin()  # 336'nın yığını bellek denemesiyle belirlenir
            calistir([PY, "-X", "utf8", "-m", "src.v5_train", "--name", ad, *args, *ek], "egitim_" + ad)
        w1 = whea()
        info = json.load(open(R5 / f"deneme_{ad}.json", encoding="utf-8"))
        bek = info["gecmis"][-1].get("sicaklik_bekleme_sn", 0)
        sure = sum(h["egitim_dk"] for h in info["gecmis"]) * 60
        log(f"{ad}: ana {info['kalibrasyon']['ana']:.4f} (epoch {info['en_iyi_epoch']}); sıcaklık bekleme {bek:.0f} sn "
            f"/ eğitim {sure:.0f} sn; WHEA {w0} -> {w1}")
        if (sure and bek / sure > 0.2) or (w1 > w0 >= 0):
            yaz("guvenli_yigin", True); log("sonraki denemeler yığın 24 x 2 ile (protokol §8)")
        bitti(ad)
    lp = ROOT / "results" / "models" / f"v5_{ad}_last.pt"
    if lp.exists() and (R5 / f"deneme_{ad}.json").exists():  # kullanıcı kuralı: biten adayın _last.pt'si silinir
        lp.unlink(); log(f"{ad}: _last.pt silindi")
    puanla(ad)


def main():
    R5.mkdir(parents=True, exist_ok=True)
    if kuyruk_baska():
        print("kuyruk zaten çalışıyor"); return
    log(f"kuyruk başladı (ek1: takvim yok); WHEA olay sayısı {whea()}")
    protokol_dogrula()
    if "veri_dondurma" not in durum():
        while datetime.now() < DONDURMA and not (R5 / "DONDUR_SIMDI").exists():
            time.sleep(300)
        (R5 / "VERI_DONDURULDU").write_text(datetime.now().isoformat(), encoding="utf-8")
        bitti("veri_dondurma")
    for ad, k in [("cakisma", ["-m", "src.v5_cakisma"]), ("manifest", ["-m", "src.v5_data", "manifest"]),
                  ("sim", ["-m", "src.v5_data", "sim"]), ("manifest2", ["-m", "src.v5_data", "manifest"]),
                  ("cache", ["-m", "src.v5_data", "cache"]), ("boyut", ["-m", "src.v5_data", "boyut"]),
                  ("v4A_referans", ["-m", "src.v5_referans"]), ("k2_ekle", ["-m", "src.v5_kal_ek", "ekle"])]:
        if ad not in durum():
            calistir([PY, "-X", "utf8", *k], ad); bitti(ad)
    for ref in ("v4A_referans", "mevcut_referans"):
        puanla(ref)
    L8 = ["--train_last", "8", "--layer_decay", "0.85"]
    adaylar = {"v5_base": ["--train_last", "4", "--p_lowres", "0.3"],
               "v5_b8": [*L8, "--p_lowres", "0.3"],
               "v5_b8_ema": [*L8, "--p_lowres", "0.3", "--lr", "1.5e-5", "--epochs", "8", "--ema", "0.999", "--wd", "0.1"]}
    for ad, a in adaylar.items():
        egit(ad, a + ["--note", f"aday {ad} (protokol §6)"], kalan=9 - list(adaylar).index(ad))
    en = durum().get("en_iyi_1_3") or max(adaylar, key=ana)
    yaz("en_iyi_1_3", en)
    adaylar[en + "_w"] = adaylar[en] + ["--agirlik", "modern_gercek:3,guncel_yapay:2"]
    egit(en + "_w", adaylar[en + "_w"] + ["--note", "aday 4: ağırlıklandırma"], kalan=6)
    en2 = durum().get("en_iyi_1_4") or max(adaylar, key=ana)
    yaz("en_iyi_1_4", en2)
    for sd in (1, 2):
        egit(f"{en2}_s{sd}", adaylar[en2] + ["--seed", str(sd), "--note", f"aday 5: tohum {sd}"], kalan=6 - sd)
    if "topluluk" not in durum():
        calistir([PY, "-X", "utf8", "-m", "src.v5_sec", "topluluk", en2], "topluluk"); bitti("topluluk")
    puanla(f"E3_{en2}")
    # aday 7: düşük çözünürlük artırması ablasyonu (ek1: koşulsuz)
    nolr = [x for x in adaylar[en2] if x not in ("--p_lowres", "0.3")] + ["--p_lowres", "0"]
    egit(en2 + "_nolr", nolr + ["--note", "aday 7: düşük çözünürlük artırması kapalı (ablasyon)"], kalan=2)
    # aday 6: 336 giriş (ek1: koşulsuz); önce bellek denemesi, sığmazsa yığın küçültülür (etkin yığın 48 korunur)
    if "r336_yigin" not in durum():
        disk_kontrol("r336_hiz", 1)
        for bs, acc in ((24, 2), (16, 3), (12, 4)):
            rc = calistir([PY, "-X", "utf8", "-m", "src.v5_train", "--name", "r336_hiz", *adaylar[en2], "--res", "336",
                           "--grad_ckpt", "--bs", str(bs), "--accum", str(acc), "--max_steps", "30"], "r336_hiz", dur=False)
            if rc == 0:
                yaz("r336_yigin", [bs, acc]); log(f"336 bellek denemesi geçti: yığın {bs} x {acc}"); break
        else:
            log("HATA: 336 hiçbir yığında belleğe sığmadı; durdu"); sys.exit(3)
    bs, acc = durum()["r336_yigin"]
    egit(en2 + "_r336", adaylar[en2] + ["--res", "336", "--grad_ckpt", "--bs", str(bs), "--accum", str(acc),
                                        "--note", "aday 6: 336 giriş"], kalan=1)
    if "secim" not in durum():
        calistir([PY, "-X", "utf8", "-m", "src.v5_sec", "sec"], "secim"); bitti("secim")
    log("KUYRUK TAMAMLANDI: seçim yapıldı, model ve kural donduruldu (v5_kural.json). Kilitli test 4 kullanıcının "
        "fotoğraf ve Gemini görsellerini bekliyor.")
    if STARTUP.exists():
        STARTUP.unlink(); log("Başlangıç kısayolu silindi")


if __name__ == "__main__":
    main()
