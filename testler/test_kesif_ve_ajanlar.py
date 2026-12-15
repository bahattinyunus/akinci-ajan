"""Katman 1, Katman 3, Katman 4, dışa aktarıcılar ve FastAPI uç nokta testleri."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from ajanlar.github_istihbarat import bagimlilik_dosyasi_ayristir
from ajanlar.kesif_ajani import (
    html_temiz_markdowna_cevir,
    oncelikli_ic_baglantilari_sec,
    sezgisel_web_analizi,
)
from ajanlar.sentez_ajani import sezgisel_skorla_ve_taslak_uret
from boru_hatti.api_sunucu import app
from boru_hatti.disa_aktarici import DisaAktarici
from boru_hatti.yapilandirma import SentezAyarlari
from kesif.dns_analiz import eposta_saglayici_tespit_et
from kesif.teknoloji_parmak_izi import parmak_izi_cikar
from semalar.istihbarat_semasi import (
    AjanAnalizi,
    AltyapiIstihbarati,
    HedefGirdi,
    IletisimKaydi,
    IstihbaratRaporu,
    WebKesifSonucu,
)


def test_hedef_girdi_alan_adi_temizleme() -> None:
    hedef = HedefGirdi(alan_adi="https://www.AnkaOtonom.com.tr/hakkimizda?ref=1")
    assert hedef.alan_adi == "ankaotonom.com.tr"
    assert hedef.varsayilan_kurum_adi == "Ankaotonom"


def test_dns_eposta_saglayici_tespiti() -> None:
    assert "Google Workspace" in (
        eposta_saglayici_tespit_et(["aspmx.l.google.com", "alt1.aspmx.l.google.com"]) or ""
    )
    assert "Microsoft 365" in (
        eposta_saglayici_tespit_et(["anka-com.mail.protection.outlook.com"]) or ""
    )


def test_teknoloji_parmak_izi_cikarimi() -> None:
    html = """
    <html>
      <head>
        <title>Anka Otonom Sistemler</title>
        <meta name="description" content="Otonom hava araçları Ar-Ge">
        <script src="/_next/static/chunks/main.js"></script>
      </head>
      <body><div id="__NEXT_DATA__"></div></body>
    </html>
    """
    sonuc = parmak_izi_cikar(
        alan_adi="ankaotonom.com.tr",
        basliklar={"Server": "cloudflare", "CF-Ray": "12345-IST", "X-Powered-By": "Next.js"},
        html_icerik=html,
        erisim_url="https://ankaotonom.com.tr",
        durum_kodu=200,
    )
    assert "Cloudflare" in sonuc.cdn_waf
    assert "Next.js" in sonuc.web_teknolojileri
    assert sonuc.sayfa_basligi == "Anka Otonom Sistemler"


def test_github_bagimlilik_ayristirici() -> None:
    req = "fastapi>=0.111.0\npydantic==2.7.0 # yorum\nhttpx\n"
    assert bagimlilik_dosyasi_ayristir("requirements.txt", req) == ["fastapi", "pydantic", "httpx"]

    pkg = json.dumps({"dependencies": {"next": "14.2.0", "react": "18.3.0"}})
    assert bagimlilik_dosyasi_ayristir("package.json", pkg) == ["next", "react"]

    cmake = "cmake_minimum_required(VERSION 3.20)\nfind_package(OpenCV REQUIRED)\nfind_package(Eigen3)\n"
    assert bagimlilik_dosyasi_ayristir("CMakeLists.txt", cmake) == ["OpenCV", "Eigen3"]


def test_web_kesif_yardimcilari_ve_sentez() -> None:
    html = """
    <html>
      <body>
        <nav><a href="/hakkimizda">Hakkımızda</a><a href="/kariyer">Kariyer</a><a href="https://dis.com">Dış</a></nav>
        <h1>Otonom Navigasyon ve Edge AI</h1>
        <p>NVIDIA Jetson üzerinde ROS2, C++20 ve TensorRT ile gerçek zamanlı görüntü işleme geliştiriyoruz.</p>
        <p>Açık pozisyonlarımız: Kıdemli Gömülü Yazılım Mühendisi ve Bilgisayarlı Görü Mühendisi.</p>
        <footer>Telif hakkı 2026</footer>
      </body>
    </html>
    """
    linkler = oncelikli_ic_baglantilari_sec(
        "https://ankaotonom.com.tr", html, ["/hakkimizda", "/kariyer"], maksimum_sayfa=4
    )
    assert "https://ankaotonom.com.tr/hakkimizda" in linkler
    assert "https://ankaotonom.com.tr/kariyer" in linkler

    md = html_temiz_markdowna_cevir(html)
    assert "Telif hakkı" not in md
    assert "ROS2" in md

    analiz = sezgisel_web_analizi(md, "Anka Otonom")
    assert "ROS2" in analiz.tespit_edilen_teknoloji_yigini
    assert "TensorRT" in analiz.tespit_edilen_teknoloji_yigini
    assert analiz.aktif_arge_sinyali is True

    sentez = sezgisel_skorla_ve_taslak_uret(
        kurum_adi="Anka Otonom",
        hedef_kisi="Mehmet Kaya",
        altyapi=AltyapiIstihbarati(
            github_organizasyonu="https://github.com/anka-otonom",
            github_baskin_diller=["C++", "Python"],
            github_son_90_gun_aktif_repo=4,
        ),
        web_kesif=WebKesifSonucu(
            ozet=analiz.ozet,
            tespit_edilen_teknoloji_yigini=analiz.tespit_edilen_teknoloji_yigini,
            acik_teknik_pozisyonlar=analiz.acik_teknik_pozisyonlar,
            aktif_arge_sinyali=analiz.aktif_arge_sinyali,
        ),
        ayarlar=SentezAyarlari(),
    )
    assert sentez.uyum_skoru >= 75
    assert sentez.erisim_taslagi is not None
    assert "Mehmet" in sentez.erisim_taslagi


def test_disa_aktarici_tum_formatlar(tmp_path: Path) -> None:
    rapor = IstihbaratRaporu(
        kurum_adi="Anka Otonom",
        alan_adi="ankaotonom.com.tr",
        iletisim_kaydi=IletisimKaydi(
            hedef_kisi="Mehmet Kaya",
            eposta="mehmet.kaya@ankaotonom.com.tr",
            dogrulama_durumu="valid_smtp_handshake",
            bulunan_kaynak="smtp_permutasyon",
        ),
        ajan_analizi=AjanAnalizi(
            ozet="Otonom sistemler Ar-Ge",
            tespit_edilen_teknoloji_yigini=["ROS2", "C++20"],
            uyum_skoru=92,
            aktif_arge_sinyali=True,
        ),
    )

    json_yol = DisaAktarici.otomatik_yaz([rapor], tmp_path / "rapor.json")
    assert json.loads(json_yol.read_text(encoding="utf-8"))["alan_adi"] == "ankaotonom.com.tr"

    jsonl_yol = DisaAktarici.otomatik_yaz([rapor], tmp_path / "rapor.jsonl")
    assert len(jsonl_yol.read_text(encoding="utf-8").splitlines()) == 1

    csv_yol = DisaAktarici.otomatik_yaz([rapor], tmp_path / "rapor.csv")
    assert "ankaotonom.com.tr" in csv_yol.read_text(encoding="utf-8-sig")

    sqlite_yol = DisaAktarici.otomatik_yaz([rapor], tmp_path / "rapor.sqlite")
    baglanti = sqlite3.connect(str(sqlite_yol))
    try:
        satir_sayisi = baglanti.execute("SELECT COUNT(*) FROM istihbarat_raporlari").fetchone()[0]
        assert satir_sayisi == 1
    finally:
        baglanti.close()


def test_fastapi_saglik_uc_noktasi() -> None:
    istemci = TestClient(app)
    yanit = istemci.get("/saglik")
    assert yanit.status_code == 200
    assert yanit.json()["durum"] == "aktif"
