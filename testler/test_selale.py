"""Maliyet duyarlı Şelale Zenginleştirme (Waterfall) Motoru testleri."""

from __future__ import annotations

import asyncio
from typing import Any

from boru_hatti.yapilandirma import SelalePolitikasi, yapilandirma_yukle
from semalar.istihbarat_semasi import SelaleAdimi
from zenginlestirici.kaynaklar.base_kaynak import BaseKaynak, KaynakSonucu
from zenginlestirici.selale_motoru import GithubOsintKaynagi, SelaleMotoru


class _SahteKaynak(BaseKaynak):
    def __init__(self, ad: str, maliyet: float, eposta: str | None = None) -> None:
        self.kaynak_adi = ad
        self.maliyet_usd = maliyet
        self._eposta = eposta
        self.cagrildi = False

    async def zenginlestir(
        self,
        alan_adi: str,
        hedef_kisi: str | None = None,
        baglam: dict[str, Any] | None = None,
    ) -> KaynakSonucu:
        self.cagrildi = True
        if self._eposta:
            return KaynakSonucu(
                bulundu=True,
                eposta=self._eposta,
                dogrulama_durumu="verified",
                kaynak_adi=self.kaynak_adi,
                harcanan_maliyet_usd=self.maliyet_usd,
            )
        return KaynakSonucu(
            bulundu=False,
            kaynak_adi=self.kaynak_adi,
            dogrulama_durumu="not_found",
            harcanan_maliyet_usd=self.maliyet_usd,
        )


def test_selale_ucretsiz_kaynakta_durur_ucretliye_gitmez() -> None:
    ucretsiz = _SahteKaynak("github_osint", 0.0, eposta="mehmet.kaya@ankaotonom.com.tr")
    ucretli = _SahteKaynak("hunter_io", 0.01, eposta="baska@ankaotonom.com.tr")

    politika = SelalePolitikasi(
        satir_basi_maksimum_maliyet_usd=0.02,
        adimlar=[
            SelaleAdimi(kaynak="github_osint", aktif=True, maliyet_usd=0.0),
            SelaleAdimi(kaynak="hunter_io", aktif=True, maliyet_usd=0.01),
        ],
    )
    motor = SelaleMotoru(
        politika=politika,
        kaynak_kayitlari={"github_osint": ucretsiz, "hunter_io": ucretli},
    )

    kayit, _ = asyncio.run(motor.calistir("ankaotonom.com.tr", "Mehmet Kaya"))
    assert kayit.eposta == "mehmet.kaya@ankaotonom.com.tr"
    assert kayit.bulunan_kaynak == "github_osint"
    assert kayit.harcanan_maliyet_usd == 0.0
    assert ucretsiz.cagrildi is True
    assert ucretli.cagrildi is False


def test_selale_butce_limitini_asan_adimi_atlar() -> None:
    ucretsiz = _SahteKaynak("smtp_permutasyon", 0.0, eposta=None)
    pahali = _SahteKaynak("apollo_io", 0.05, eposta="mehmet@ankaotonom.com.tr")

    politika = SelalePolitikasi(
        satir_basi_maksimum_maliyet_usd=0.02,
        adimlar=[
            SelaleAdimi(kaynak="smtp_permutasyon", aktif=True, maliyet_usd=0.0),
            SelaleAdimi(kaynak="apollo_io", aktif=True, maliyet_usd=0.05),
        ],
    )
    motor = SelaleMotoru(
        politika=politika,
        kaynak_kayitlari={"smtp_permutasyon": ucretsiz, "apollo_io": pahali},
    )

    kayit, _ = asyncio.run(motor.calistir("ankaotonom.com.tr", "Mehmet Kaya"))
    assert kayit.eposta is None
    assert pahali.cagrildi is False
    assert kayit.harcanan_maliyet_usd == 0.0


def test_github_osint_kaynagi_kisi_eslestirme() -> None:
    kaynak = GithubOsintKaynagi()
    sonuc = asyncio.run(
        kaynak.zenginlestir(
            alan_adi="ankaotonom.com.tr",
            hedef_kisi="Mehmet Kaya",
            baglam={
                "github_epostalar": [
                    "ali@gmail.com",
                    "mehmet.kaya@ankaotonom.com.tr",
                ]
            },
        )
    )
    assert sonuc.bulundu is True
    assert sonuc.eposta == "mehmet.kaya@ankaotonom.com.tr"
    assert sonuc.harcanan_maliyet_usd == 0.0


def test_sadece_ucretsiz_bayragi_ucretli_adimlari_kapatir() -> None:
    yapilandirma = yapilandirma_yukle("yapilandirma.yaml", sadece_ucretsiz=True)
    assert yapilandirma.selale_politikasi.satir_basi_maksimum_maliyet_usd == 0.0
    for adim in yapilandirma.selale_politikasi.adimlar:
        if adim.maliyet_usd > 0:
            assert adim.aktif is False
