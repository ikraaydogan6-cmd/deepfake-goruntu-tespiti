"""Drive klasörünü embeddedfolderview sayfasıyla özyinelemeli sayar (gdown listesini çapraz doğrulamak için)."""
import json, re, sys, urllib.request
UA = {"User-Agent": "Mozilla/5.0"}

def page(fid):
    u = f"https://drive.google.com/embeddedfolderview?id={fid}#list"
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "replace")

def walk(fid, path=""):
    h = page(fid)
    out = []
    for m in re.finditer(r'<a href="https://drive.google.com/(file/d/|drive/folders/)([\w-]+)[^"]*"[^>]*>.*?<div class="flip-entry-title">(.*?)</div>', h, re.S):
        kind, i, name = m.groups()
        name = re.sub(r"&#(\d+);", lambda z: chr(int(z.group(1))), name).replace("&amp;", "&").replace("&#39;", "'")
        if kind.startswith("drive"):
            out += walk(i, f"{path}{name}/")
        else:
            out.append({"id": i, "path": path + name})
    return out

if __name__ == "__main__":
    L = walk(sys.argv[1])
    json.dump(L, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(L))
