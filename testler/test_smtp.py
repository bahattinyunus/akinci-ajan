"""SMTP permütasyon, Türkçe karakter dönüşümü ve Catch-All doğrulama testleri."""

from __future__ import annotations

import asyncio

from zenginlestirici.smtp_dogrulayici import (
    SmtpDogrulayici,
    eposta_permutasyonlari_uret,
    metni_ascii_yap,
)


def test_turkce_karakter_normalizasyonu() -> None:
    assert metni_ascii_yap("Çağrı Şahin") == "cagri sahin"
    assert metni_ascii_yap("Ömer GÜNEŞ") == "omer gunes"
    assert metni_ascii_yap("Işık İnan") == "isik inan"


def test_eposta_permutasyonlari_sirali_ve_tekil() -> None:
    adaylar = eposta_permutasyonlari_uret("Mehmet Kaya", "ankaotonom.com.tr")
    assert adaylar[0] == "mehmet.kaya@ankaotonom.com.tr"
    assert "m.kaya@ankaotonom.com.tr" in adaylar
    assert "mehmet@ankaotonom.com.tr" in adaylar
    assert "mehmet_kaya@ankaotonom.com.tr" in adaylar
    assert len(adaylar) == len(set(adaylar))


def test_smtp_mx_yoksa_no_mx_doner() -> None:
    dogrulayici = SmtpDogrulayici()
    sonuc = asyncio.run(dogrulayici.dogrula("ornek.com.tr", "Ali Veli", mx_kayitlari=[]))
    assert sonuc.eposta is None
    assert sonuc.dogrulama_durumu == "no_mx_records"


def test_smtp_catch_all_atlama() -> None:
    dogrulayici = SmtpDogrulayici(catch_all_atla=True)

    async def sahte_rcpt(mx: str, adres: str) -> tuple[int | None, str]:
        # Her adrese 250 dönerek Catch-All sunucuyu simüle et
        return 250, "OK"

    dogrulayici._rcpt_test = sahte_rcpt  # type: ignore[method-assign]
    sonuc = asyncio.run(
        dogrulayici.dogrula("catchall.com.tr", "Mehmet Kaya", mx_kayitlari=["mx.catchall.com.tr"])
    )
    assert sonuc.catch_all_durumu is True
    assert sonuc.eposta is None
    assert sonuc.dogrulama_durumu == "catch_all_skipped"


def test_smtp_gecerli_el_sikisma() -> None:
    dogrulayici = SmtpDogrulayici(catch_all_atla=True)

    async def sahte_rcpt(mx: str, adres: str) -> tuple[int | None, str]:
        if adres.startswith("akinci-test-"):
            return 550, "User unknown"
        if adres == "m.kaya@ankaotonom.com.tr":
            return 250, "2.1.5 OK"
        return 550, "User unknown"

    dogrulayici._rcpt_test = sahte_rcpt  # type: ignore[method-assign]
    sonuc = asyncio.run(
        dogrulayici.dogrula("ankaotonom.com.tr", "Mehmet Kaya", mx_kayitlari=["aspmx.l.google.com"])
    )
    assert sonuc.catch_all_durumu is False
    assert sonuc.eposta == "m.kaya@ankaotonom.com.tr"
    assert sonuc.dogrulama_durumu == "valid_smtp_handshake"
    assert "mehmet.kaya@ankaotonom.com.tr" in sonuc.denenen_adresler
