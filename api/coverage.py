"""Belirtim tabanlı (kara kutu) API kapsamı.

İki ölçüt uygulanır (Martin-Lopez, Segura ve Ruiz-Cortés'in REST API kapsam ölçütlerinden):
  - İşlem kapsamı: belirtimdeki her işlem (metot + yol) en az bir kez çağrıldı mı?
  - Durum kodu kapsamı: belirtimde belgelenen her yanıt kodu en az bir kez gözlendi mi?

Ek olarak, gözlendiği hâlde belgelenmemiş yanıt kodları listelenir
(belirtim ile uygulama arasındaki uyumsuzlukların otomatik tespiti).
"""

import json
from collections import defaultdict

HTTP_METOTLARI = {"get", "put", "post", "delete", "patch", "head", "options"}


def belirtimdeki_islemler(spec):
    """{(METOT, yol): {belgelenen yanıt kodları}} sözlüğü döndürür."""
    islemler = {}
    for yol, ogeler in spec["paths"].items():
        for metot, islem in ogeler.items():
            if metot.lower() in HTTP_METOTLARI:
                islemler[(metot.upper(), yol)] = set(islem.get("responses", {}).keys())
    return islemler


def kapsam_hesapla(spec, cagrilar):
    """cagrilar: [(METOT, yol şablonu, durum kodu), ...]"""
    islemler = belirtimdeki_islemler(spec)

    gozlenen = defaultdict(set)
    for metot, yol, kod in cagrilar:
        gozlenen[(metot, yol)].add(str(kod))

    satirlar = []
    kod_toplam = kod_kapsanan = 0
    for (metot, yol), belgeli in sorted(islemler.items(), key=lambda x: (x[0][1], x[0][0])):
        acik_kodlar = {k for k in belgeli if k != "default"}
        gozlenen_kodlar = gozlenen.get((metot, yol), set())
        yalnizca_default = "default" in belgeli and not acik_kodlar
        # "default" yanıtı tanımlıysa her kod belgelenmiş sayılır
        belgesiz = set() if "default" in belgeli else gozlenen_kodlar - acik_kodlar

        kod_toplam += len(acik_kodlar)
        kod_kapsanan += len(acik_kodlar & gozlenen_kodlar)

        satirlar.append({
            "metot": metot,
            "yol": yol,
            "cagrildi": bool(gozlenen_kodlar),
            "belgelenen": sorted(belgeli),
            "gozlenen": sorted(gozlenen_kodlar),
            "kapsanan_kodlar": sorted(acik_kodlar & gozlenen_kodlar),
            "kapsanmayan_kodlar": sorted(acik_kodlar - gozlenen_kodlar),
            "belgesiz": sorted(belgesiz),
            "yalnizca_default": yalnizca_default,
        })

    return {
        "islem_toplam": len(islemler),
        "islem_kapsanan": sum(1 for s in satirlar if s["cagrildi"]),
        "kod_toplam": kod_toplam,
        "kod_kapsanan": kod_kapsanan,
        "belgesiz_toplam": sum(len(s["belgesiz"]) for s in satirlar),
        "belirtimde_olmayan_cagrilar": sorted(f"{m} {y}" for m, y in set(gozlenen) - set(islemler)),
        "satirlar": satirlar,
    }


def _yuzde(pay, payda):
    return f"%{100 * pay / payda:.0f}" if payda else "-"


def ozet_satiri(sonuc):
    return (
        f"işlem {sonuc['islem_kapsanan']}/{sonuc['islem_toplam']} "
        f"({_yuzde(sonuc['islem_kapsanan'], sonuc['islem_toplam'])}) · "
        f"durum kodu {sonuc['kod_kapsanan']}/{sonuc['kod_toplam']} "
        f"({_yuzde(sonuc['kod_kapsanan'], sonuc['kod_toplam'])}) · "
        f"belgelenmemiş kod: {sonuc['belgesiz_toplam']}"
    )


def markdown_raporu(sonuc):
    s = sonuc
    satirlar = [
        "# API Kapsam Raporu",
        "",
        "| Ölçüt | Değer |",
        "|---|---|",
        f"| İşlem kapsamı | **{s['islem_kapsanan']}/{s['islem_toplam']}** "
        f"({_yuzde(s['islem_kapsanan'], s['islem_toplam'])}) |",
        f"| Durum kodu kapsamı | **{s['kod_kapsanan']}/{s['kod_toplam']}** "
        f"({_yuzde(s['kod_kapsanan'], s['kod_toplam'])}) |",
        f"| Gözlenen ama belgelenmemiş kod | **{s['belgesiz_toplam']}** |",
    ]
    if "istek_sayisi" in s:
        satirlar.append(f"| Ölçülen istek sayısı | {s['istek_sayisi']} |")
    satirlar += [
        "",
        "## Uç nokta ayrıntısı",
        "",
        "| Uç nokta | Çağrıldı | Belgelenen | Gözlenen | Kapsanmayan | Belgelenmemiş |",
        "|---|---|---|---|---|---|",
    ]
    for r in s["satirlar"]:
        belgelenen = ", ".join(r["belgelenen"]) + (" ⚠️" if r["yalnizca_default"] else "")
        satirlar.append(
            f"| `{r['metot']} {r['yol']}` | {'✅' if r['cagrildi'] else '❌'} | {belgelenen} | "
            f"{', '.join(r['gozlenen']) or '—'} | {', '.join(r['kapsanmayan_kodlar']) or '—'} | "
            f"{('**' + ', '.join(r['belgesiz']) + '**') if r['belgesiz'] else '—'} |"
        )
    satirlar += [
        "",
        "⚠️ Belirtimde yalnızca `default` yanıtı tanımlı; somut bir durum kodu belgelenmemiş.",
        "",
        "**Belgelenmemiş:** Testler sırasında gözlenen ancak belirtimde tanımlanmamış yanıt kodları.",
        "Belirtim ile uygulama arasındaki uyumsuzlukları gösterir.",
    ]
    if s["belirtimde_olmayan_cagrilar"]:
        satirlar += ["", "**Belirtimde olmayan çağrılar:** " + ", ".join(s["belirtimde_olmayan_cagrilar"])]
    return "\n".join(satirlar) + "\n"


def raporlari_yaz(sonuc, klasor):
    klasor.mkdir(parents=True, exist_ok=True)
    (klasor / "coverage.md").write_text(markdown_raporu(sonuc), encoding="utf-8")
    (klasor / "coverage.json").write_text(
        json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8"
    )
