"""akinci-ajan Pydantic v2 veri modelleri ve katı çıktı şemaları."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field, field_validator


def _alan_adi_temizle(deger: str) -> str:
    """URL veya kirli alan adını saf host adına indirger."""
    temiz = deger.strip().lower()
    for onek in ("https://", "http://", "www."):
        if temiz.startswith(onek):
            temiz = temiz[len(onek) :]
    temiz = temiz.split("/")[0].split("?")[0].split("#")[0].split(":")[0]
    return temiz.strip(".")


class HedefGirdi(BaseModel):
    """Boru hattına giren tekil hedef satırı."""

    alan_adi: str = Field(..., min_length=3, description="Hedef kurum alan adı (örn. ankaotonom.com.tr)")
    kurum_adi: str | None = Field(default=None, description="Opsiyonel kurum adı")
    hedef_kisi: str | None = Field(default=None, description="Opsiyonel hedef kişi adı soyadı")
    github_org: str | None = Field(default=None, description="Opsiyonel GitHub organizasyon adı")

    @field_validator("alan_adi")
    @classmethod
    def dogrula_alan_adi(cls, v: str) -> str:
        temiz = _alan_adi_temizle(v)
        if "." not in temiz:
            raise ValueError(f"Geçersiz alan adı: {v!r}")
        return temiz

    @property
    def varsayilan_kurum_adi(self) -> str:
        if self.kurum_adi and self.kurum_adi.strip():
            return self.kurum_adi.strip()
        kok = self.alan_adi.split(".")[0]
        return kok.replace("-", " ").replace("_", " ").title()


class DnsAnalizSonucu(BaseModel):
    """Katman 1: DNS (A, MX, TXT, SPF, DMARC) çözümleme çıktısı."""

    alan_adi: str
    a_kayitlari: list[str] = Field(default_factory=list)
    mx_kayitlari: list[str] = Field(default_factory=list)
    txt_kayitlari: list[str] = Field(default_factory=list)
    spf_kaydi: str | None = None
    dmarc_kaydi: str | None = None
    eposta_saglayici: str | None = None
    hatalar: list[str] = Field(default_factory=list)


class TeknolojiParmakIziSonucu(BaseModel):
    """Katman 1: HTTP başlıkları ve HTML üzerinden teknoloji yığını çıktısı."""

    alan_adi: str
    erisim_url: str | None = None
    durum_kodu: int | None = None
    sunucu_bilgisi: str | None = None
    cdn_waf: list[str] = Field(default_factory=list)
    web_teknolojileri: list[str] = Field(default_factory=list)
    sayfa_basligi: str | None = None
    meta_aciklama: str | None = None
    hatalar: list[str] = Field(default_factory=list)


class GithubIstihbaratSonucu(BaseModel):
    """Katman 2/3: Kurumsal GitHub organizasyon ve depo istihbaratı."""

    organizasyon_adi: str | None = None
    organizasyon_url: str | None = None
    aciklama: str | None = None
    toplam_acik_repo: int = 0
    son_90_gun_aktif_repo: int = 0
    baskin_diller: list[str] = Field(default_factory=list)
    bagimliliklar: list[str] = Field(default_factory=list)
    katki_saglayan_epostalar: list[str] = Field(default_factory=list)
    cekirdek_katkicilar: list[str] = Field(default_factory=list)
    hatalar: list[str] = Field(default_factory=list)


class SmtpDogrulamaSonucu(BaseModel):
    """Katman 2: SMTP permütasyon ve Catch-All doğrulama çıktısı."""

    eposta: str | None = None
    dogrulama_durumu: str = "not_found"
    catch_all_durumu: bool | None = None
    mx_sunucusu: str | None = None
    denenen_adresler: list[str] = Field(default_factory=list)
    detay: str | None = None


class WebKesifSonucu(BaseModel):
    """Katman 3: Çok sayfalı web kazıma ve LLM yapısal çıkarım çıktısı."""

    taranan_sayfalar: list[str] = Field(default_factory=list)
    ozet: str = ""
    tespit_edilen_teknoloji_yigini: list[str] = Field(default_factory=list)
    acik_teknik_pozisyonlar: list[str] = Field(default_factory=list)
    aktif_arge_sinyali: bool = False
    soru_yanitlari: dict[str, str] = Field(default_factory=dict)
    ham_markdown_uzunlugu: int = 0
    kullanilan_motor: str = "heuristic"
    hatalar: list[str] = Field(default_factory=list)


class AltyapiIstihbarati(BaseModel):
    """Nihai rapordaki altyapı istihbaratı bloğu."""

    eposta_saglayici: str | None = None
    mx_kayitlari: list[str] = Field(default_factory=list)
    spf_kaydi: str | None = None
    dmarc_kaydi: str | None = None
    catch_all_durumu: bool | None = None
    web_teknolojileri: list[str] = Field(default_factory=list)
    sunucu_bilgisi: str | None = None
    cdn_waf: list[str] = Field(default_factory=list)
    github_organizasyonu: str | None = None
    github_baskin_diller: list[str] = Field(default_factory=list)
    github_bagimliliklar: list[str] = Field(default_factory=list)
    github_son_90_gun_aktif_repo: int = 0


class IletisimKaydi(BaseModel):
    """Nihai rapordaki iletişim ve şelale zenginleştirme bloğu."""

    hedef_kisi: str | None = None
    eposta: str | None = None
    dogrulama_durumu: str = "not_found"
    bulunan_kaynak: str | None = None
    harcanan_maliyet_usd: float = Field(default=0.0, ge=0.0)
    denenen_kaynaklar: list[str] = Field(default_factory=list)


class AjanAnalizi(BaseModel):
    """Nihai rapordaki otonom analiz ve skorlama bloğu."""

    ozet: str = ""
    tespit_edilen_teknoloji_yigini: list[str] = Field(default_factory=list)
    acik_teknik_pozisyonlar: list[str] = Field(default_factory=list)
    aktif_arge_sinyali: bool = False
    uyum_skoru: int = Field(default=0, ge=0, le=100)
    skor_gerekcesi: str = ""
    taranan_sayfalar: list[str] = Field(default_factory=list)


class IstihbaratRaporu(BaseModel):
    """README şemasına tam uyumlu, doğrulanmış nihai hedef istihbarat raporu."""

    kurum_adi: str
    alan_adi: str
    tarama_zamani: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    altyapi_istihbarati: AltyapiIstihbarati = Field(default_factory=AltyapiIstihbarati)
    iletisim_kaydi: IletisimKaydi = Field(default_factory=IletisimKaydi)
    ajan_analizi: AjanAnalizi = Field(default_factory=AjanAnalizi)
    erisim_taslagi: str | None = None
    hatalar: list[str] = Field(default_factory=list)

    def duzlestir(self) -> dict[str, Any]:
        """CSV, Parquet ve SQLite dışa aktarımı için iç içe alanları düzleştirir."""
        return {
            "kurum_adi": self.kurum_adi,
            "alan_adi": self.alan_adi,
            "tarama_zamani": self.tarama_zamani.isoformat(),
            "eposta_saglayici": self.altyapi_istihbarati.eposta_saglayici or "",
            "catch_all_durumu": self.altyapi_istihbarati.catch_all_durumu,
            "web_teknolojileri": "; ".join(self.altyapi_istihbarati.web_teknolojileri),
            "cdn_waf": "; ".join(self.altyapi_istihbarati.cdn_waf),
            "github_organizasyonu": self.altyapi_istihbarati.github_organizasyonu or "",
            "github_baskin_diller": "; ".join(self.altyapi_istihbarati.github_baskin_diller),
            "github_bagimliliklar": "; ".join(self.altyapi_istihbarati.github_bagimliliklar),
            "hedef_kisi": self.iletisim_kaydi.hedef_kisi or "",
            "eposta": self.iletisim_kaydi.eposta or "",
            "dogrulama_durumu": self.iletisim_kaydi.dogrulama_durumu,
            "bulunan_kaynak": self.iletisim_kaydi.bulunan_kaynak or "",
            "harcanan_maliyet_usd": self.iletisim_kaydi.harcanan_maliyet_usd,
            "ozet": self.ajan_analizi.ozet,
            "tespit_edilen_teknoloji_yigini": "; ".join(
                self.ajan_analizi.tespit_edilen_teknoloji_yigini
            ),
            "acik_teknik_pozisyonlar": "; ".join(self.ajan_analizi.acik_teknik_pozisyonlar),
            "aktif_arge_sinyali": self.ajan_analizi.aktif_arge_sinyali,
            "uyum_skoru": self.ajan_analizi.uyum_skoru,
            "skor_gerekcesi": self.ajan_analizi.skor_gerekcesi,
            "erisim_taslagi": self.erisim_taslagi or "",
            "hatalar": "; ".join(self.hatalar),
        }


class SelaleAdimi(BaseModel):
    """yapilandirma.yaml içindeki tekil şelale adımı."""

    kaynak: str
    aktif: bool = True
    maliyet_usd: float = Field(default=0.0, ge=0.0)
