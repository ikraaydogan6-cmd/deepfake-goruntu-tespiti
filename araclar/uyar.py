"""Kullanıcıdan bir şey istendiğinde: BENDEN_ISTENENLER.md'ye yaz + Windows bildirimi + ses.

  python araclar/uyar.py "<kısa başlık>" "<ne istiyorum>" "<neden>" "<senin yapacağın>"
  python araclar/uyar.py --tamam <no> ["not"]       -> ilgili maddeyi "tamamlandı" olarak işaretler
"""
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
DOSYA = KOK / "BENDEN_ISTENENLER.md"
BAS = "# Benden istenenler\n\nClaude'un kullanıcıdan istedikleri. En yenisi en altta. Yapılınca \"tamamlandı\" diye işaretlenir.\n"


def bildir(baslik, metin):
    ps = KOK / "araclar" / "bildirim.ps1"
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps),
                        "-Baslik", baslik, "-Metin", metin[:200]], capture_output=True, text=True, timeout=60)
    return (r.stdout + r.stderr).strip()


def ekle(baslik, ne, neden, yap):
    s = DOSYA.read_text(encoding="utf-8") if DOSYA.exists() else BAS
    no = len(re.findall(r"^## \d+\.", s, re.M)) + 1
    s += (f"\n## {no}. {baslik}\n\n- **Tarih:** {datetime.now():%Y-%m-%d %H:%M}\n- **Durum:** BEKLİYOR\n"
          f"- **Ne istiyorum:** {ne}\n- **Neden:** {neden}\n- **Senin yapacağın:** {yap}\n")
    DOSYA.write_text(s, encoding="utf-8")
    print(f"madde {no} yazıldı;", bildir(f"Senden istenen ({no}): {baslik}", ne))


def tamam(no, notu=""):
    s = DOSYA.read_text(encoding="utf-8")
    m = re.search(rf"(^## {no}\. .*?- \*\*Durum:\*\* )BEKLİYOR", s, re.M | re.S)
    if not m:
        sys.exit(f"madde {no} bulunamadı ya da zaten tamamlandı")
    s = s[:m.start()] + m.group(1) + f"tamamlandı ({datetime.now():%Y-%m-%d %H:%M}){' - ' + notu if notu else ''}" + s[m.end():]
    DOSYA.write_text(s, encoding="utf-8")
    print(f"madde {no} tamamlandı")


if __name__ == "__main__":
    if sys.argv[1] == "--tamam":
        tamam(int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "")
    else:
        ekle(*sys.argv[1:5])
