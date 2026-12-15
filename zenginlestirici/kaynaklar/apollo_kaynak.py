"""Apollo.io yedek API bağdaştırıcısı (Şelale Katmanı - Ücretli Yedek)."""

from __future__ import annotations

import os
from typing import Any

import httpx

from zenginlestirici.kaynaklar.base_kaynak import BaseKaynak, KaynakSonucu


class ApolloKaynagi(BaseKaynak):
    """Apollo.io People Match API istemcisi."""

    kaynak_adi = "apollo_io"
    maliyet_usd = 0.02
    API_URL = "https://api.apollo.io/api/v1/people/match"

    def __init__(self, api_key: str | None = None, maliyet_usd: float = 0.02) -> None:
        self.api_key = api_key if api_key is not None else os.getenv("APOLLO_API_KEY", "")
        self.maliyet_usd = maliyet_usd

    def aktif_mi(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    async def zenginlestir(
        self,
        alan_adi: str,
        hedef_kisi: str | None = None,
        baglam: dict[str, Any] | None = None,
    ) -> KaynakSonucu:
        if not self.aktif_mi():
            return KaynakSonucu(
                kaynak_adi=self.kaynak_adi,
                dogrulama_durumu="skipped_no_api_key",
                hata="APOLLO_API_KEY tanımlı değil.",
            )
        if not hedef_kisi:
            return KaynakSonucu(
                kaynak_adi=self.kaynak_adi,
                dogrulama_durumu="skipped_no_person",
            )

        parcalar = hedef_kisi.strip().split()
        ad = parcalar[0]
        soyad = parcalar[-1] if len(parcalar) > 1 else ""

        govde = {
            "first_name": ad,
            "last_name": soyad,
            "domain": alan_adi,
            "reveal_personal_emails": False,
        }
        basliklar = {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
            "X-Api-Key": self.api_key,
        }

        try:
            async with httpx.AsyncClient(timeout=12.0) as istemci:
                yanit = await istemci.post(self.API_URL, json=govde, headers=basliklar)
                yanit.raise_for_status()
                kisi = yanit.json().get("person") or {}
                eposta = kisi.get("email")
                durum = kisi.get("email_status") or "apollo_api_verified"
                if eposta:
                    return KaynakSonucu(
                        bulundu=True,
                        eposta=eposta,
                        dogrulama_durumu=f"apollo_{durum}",
                        kaynak_adi=self.kaynak_adi,
                        harcanan_maliyet_usd=self.maliyet_usd,
                        ek_veri={"title": kisi.get("title"), "linkedin_url": kisi.get("linkedin_url")},
                    )
                return KaynakSonucu(
                    bulundu=False,
                    kaynak_adi=self.kaynak_adi,
                    dogrulama_durumu="not_found",
                    harcanan_maliyet_usd=self.maliyet_usd,
                )
        except httpx.HTTPError as exc:
            return KaynakSonucu(
                kaynak_adi=self.kaynak_adi,
                dogrulama_durumu="api_error",
                hata=f"Apollo.io API hatası: {exc}",
            )
