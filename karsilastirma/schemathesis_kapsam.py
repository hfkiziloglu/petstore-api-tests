"""Schemathesis çalıştırmasının kapsamını bizim ölçütlerimizle hesaplar.

Schemathesis'in HAR kaydındaki (her istek + yanıt) çağrılar, belirtimdeki yol
şablonlarına eşlenir ve api/coverage.py içindeki kapsam_hesapla fonksiyonuna
verilir. Böylece iki yöntem aynı ölçütle karşılaştırılır.

Kullanım (proje kök klasöründen):
    python -m karsilastirma.schemathesis_kapsam reports/schemathesis/seed-403
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests

from api.coverage import kapsam_hesapla, ozet_satiri, raporlari_yaz

VARSAYILAN_SPEC = "http://localhost:8080/api/v3/openapi.json"


def har_dosyalarini_bul(yol):
    """Verilen yol bir klasörse içindeki HAR dosyalarını bulur."""
    yol = Path(yol)
    adaylar = [yol] if yol.is_file() else sorted(p for p in yol.rglob("*") if p.is_file())
    bulunan = []
    for aday in adaylar:
        try:
            icerik = json.loads(aday.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        if isinstance(icerik, dict) and "entries" in icerik.get("log", {}):
            bulunan.append((aday, icerik))
    return bulunan


def sablon_eslestirici(spec):
    """Somut bir yolu (/pet/123) belirtimdeki şablona (/pet/{petId}) eşleyen fonksiyon döndürür."""
    sunucu = (spec.get("servers") or [{"url": ""}])[0]["url"]
    taban_yol = urlparse(sunucu).path.rstrip("/")

    kaliplar = []
    for sablon in spec["paths"]:
        parcalar = re.split(r"(\{[^}]+\})", sablon)
        kalip = "".join("[^/]+" if p.startswith("{") else re.escape(p) for p in parcalar)
        degisken_sayisi = sablon.count("{")
        kaliplar.append((degisken_sayisi, sablon, re.compile(f"^{kalip}$")))
    # Sabit yollar önce denenir: /pet/findByStatus, /pet/{petId} kalıbına da uyar
    kaliplar.sort(key=lambda k: k[0])

    def esle(url):
        yol = urlparse(url).path
        if taban_yol and yol.startswith(taban_yol):
            yol = yol[len(taban_yol):] or "/"
        for _, sablon, kalip in kaliplar:
            if kalip.match(yol):
                return sablon
        return unquote(yol)  # belirtimde yok: raporda ayrıca listelenir

    return esle


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("har", help="HAR dosyası ya da onu içeren klasör")
    ap.add_argument("--spec", default=VARSAYILAN_SPEC, help="OpenAPI belirtiminin adresi")
    ap.add_argument("--cikti", help="Rapor klasörü (varsayılan: HAR klasörü)")
    args = ap.parse_args()

    har_listesi = har_dosyalarini_bul(args.har)
    if not har_listesi:
        sys.exit(f"HAR dosyası bulunamadı: {args.har}")

    spec = requests.get(args.spec, timeout=10).json()
    esle = sablon_eslestirici(spec)

    cagrilar = []
    for _, har in har_listesi:
        for kayit in har["log"]["entries"]:
            istek, yanit = kayit["request"], kayit.get("response") or {}
            kod = yanit.get("status")
            if not kod:  # yanıt alınamayan istek (zaman aşımı vb.)
                continue
            cagrilar.append((istek["method"].upper(), esle(istek["url"]), kod))

    sonuc = kapsam_hesapla(spec, cagrilar)
    sonuc["istek_sayisi"] = len(cagrilar)
    sonuc["islem_basina_istek"] = {
        f"{m} {y}": n for (m, y), n in sorted(Counter((m, y) for m, y, _ in cagrilar).items())
    }

    klasor = Path(args.cikti) if args.cikti else Path(har_listesi[0][0]).parent
    raporlari_yaz(sonuc, klasor)

    print("Okunan HAR:", ", ".join(str(p) for p, _ in har_listesi))
    print(f"Toplam istek: {len(cagrilar)}")
    print("Kapsam:", ozet_satiri(sonuc))
    print(f"Rapor: {klasor / 'coverage.md'}")


if __name__ == "__main__":
    main()
