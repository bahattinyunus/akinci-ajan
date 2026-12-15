"""yapilandirma.yaml ve .env ayarlarını yükleyen Pydantic v2 yapılandırma yöneticisi."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from semalar.istihbarat_semasi import SelaleAdimi


class GenelAyarlar(BaseModel):
    es_zamanli_hedef_sayisi: int = Field(default=5, ge=1, le=50)
    alan_adi_bekleme_suresi_sn: float = Field(default=2.0, ge=0.0)
    istek_zaman_asimi_sn: float = Field(default=15.0, ge=1.0)
    kullanici_ajani: str = "AkinciAjan-OSINT/1.0 (+https://github.com/bahattinyunus/akinci-ajan)"


class SelalePolitikasi(BaseModel):
    satir_basi_maksimum_maliyet_usd: float = Field(default=0.02, ge=0.0)
    catch_all_alan_adlarini_atla: bool = True
    smtp_dakikalik_limit: int = Field(default=30, ge=1)
    smtp_zaman_asimi_sn: float = Field(default=8.0, ge=1.0)
    adimlar: list[SelaleAdimi] = Field(
        default_factory=lambda: [
            SelaleAdimi(kaynak="github_osint", aktif=True, maliyet_usd=0.0),
            SelaleAdimi(kaynak="smtp_permutasyon", aktif=True, maliyet_usd=0.0),
            SelaleAdimi(kaynak="hunter_io", aktif=False, maliyet_usd=0.01),
            SelaleAdimi(kaynak="apollo_io", aktif=False, maliyet_usd=0.02),
        ]
    )


class KesifAjaniAyarlari(BaseModel):
    saglayici: str = "ollama"
    model: str = "qwen2.5:14b"
    base_url: str = "http://localhost:11434/v1"
    sicaklik: float = Field(default=0.1, ge=0.0, le=2.0)
    maksimum_sayfa_derinligi: int = Field(default=4, ge=1, le=20)
    maksimum_icerik_karakter: int = Field(default=12000, ge=1000)
    oncelikli_yollar: list[str] = Field(
        default_factory=lambda: [
            "/about",
            "/hakkimizda",
            "/careers",
            "/kariyer",
            "/jobs",
            "/technology",
            "/teknoloji",
            "/products",
            "/urunler",
            "/blog",
            "/docs",
        ]
    )
    istihbarat_sorulari: list[str] = Field(
        default_factory=lambda: [
            "Kurumun geliştirdiği temel ürünler ve uzmanlaştığı mühendislik alanları nelerdir?",
            "Açık iş ilanlarında veya teknik sayfalarda hangi yazılım dilleri, donanımlar ve altyapılar geçiyor?",
            "Aktif bir Ar-Ge yatırımı, yeni ürün lansmanı veya büyüme sinyali mevcut mu?",
        ]
    )


class SentezAyarlari(BaseModel):
    hedef_kriterler: list[str] = Field(
        default_factory=lambda: [
            "Otonom sistemler, gömülü yazılım, yapay zekâ veya savunma/havacılık teknolojileri geliştiriyor olması",
            "Aktif mühendislik ekibi büyütme sinyali (açık teknik ilanlar) bulunması",
        ]
    )
    erisim_metni_uret: bool = True
    erisim_dili: str = "tr"
    maksimum_kelime: int = Field(default=90, ge=20, le=300)


class AkinciYapilandirma(BaseModel):
    genel: GenelAyarlar = Field(default_factory=GenelAyarlar)
    selale_politikasi: SelalePolitikasi = Field(default_factory=SelalePolitikasi)
    kesif_ajani: KesifAjaniAyarlari = Field(default_factory=KesifAjaniAyarlari)
    sentez_ve_skorlama: SentezAyarlari = Field(default_factory=SentezAyarlari)


def yapilandirma_yukle(
    dosya_yolu: str | Path = "yapilandirma.yaml",
    sadece_ucretsiz: bool = False,
) -> AkinciYapilandirma:
    """YAML yapılandırma dosyasını ve .env değişkenlerini yükler."""
    load_dotenv(override=False)

    yol = Path(dosya_yolu)
    veri: dict = {}
    if yol.exists():
        with yol.open("r", encoding="utf-8") as f:
            yuklenen = yaml.safe_load(f)
            if isinstance(yuklenen, dict):
                veri = yuklenen

    yapilandirma = AkinciYapilandirma.model_validate(veri)

    # Ortam değişkeni ile Ollama URL geçersiz kılınabilir
    env_ollama = os.getenv("OLLAMA_BASE_URL")
    if env_ollama and yapilandirma.kesif_ajani.saglayici == "ollama":
        yapilandirma.kesif_ajani.base_url = env_ollama

    if sadece_ucretsiz:
        yapilandirma.selale_politikasi.satir_basi_maksimum_maliyet_usd = 0.0
        for adim in yapilandirma.selale_politikasi.adimlar:
            if adim.maliyet_usd > 0.0:
                adim.aktif = False

    return yapilandirma
