"""Hunter.io yedek API bağdaştırıcısı (Şelale Katmanı - Ücretli Yedek)."""

from __future__ import annotations

import os
from typing import Any

import httpx

from zenginlestirici.kaynaklar.base_kaynak import BaseKaynak, KaynakSonucu


class HunterKaynagi(BaseKaynak):
    """Hunter.io Email Finder API istemcisi."""

    kaynak_adi = "hunter_io"
    maliyet_usd = 0.01
    API_URL = "https://api.hunter.io/v2/email-finder"

    def __init__(self, api_key: str | None = None, maliyet_usd: float = 0.01) -> None:
        self.api_key = api_key if api_key is not None else os.getenv("HUNTER_API_KEY", "")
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
                hata="HUNTER_API_KEY tanımlı değil.",
            )
        if not hedef_kisi:
            return KaynakSonucu(
                kaynak_adi=self.kaynak_adi,
                dogrulama_durumu="skipped_no_person",
            )

        parcalar = hedef_kisi.strip().split()
        ad = parcalar[0]
        soyad = parcalar[-1] if len(parcalar) > 1 else ""

        params = {
            "domain": alan_adi,
            "first_name": ad,
            "last_name": soyad,
            "api_key": self.api_key,
        }

        try:
            async with httpx.AsyncClient(timeout=12.0) as istemci:
                yanit = await istemci.get(self.API_URL, params=params)
                yanit.raise_for_status()
                veri = yanit.json().get("data", {})
                eposta = veri.get("email")
                skor = veri.get("score", 0)
                if eposta:
                    return KaynakSonucu(
                        bulundu=True,
                        eposta=eposta,
                        dogrulama_durumu=f"hunter_api_verified (score:{skor})",
                        kaynak_adi=self.kaynak_adi,
                        harcanan_maliyet_usd=self.maliyet_usd,
                        ek_veri={"score": skor, "position": veri.get("position")},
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
                hata=f"Hunter.io API hatası: {exc}",
            )
