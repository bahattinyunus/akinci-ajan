"""Tüm şelale veri sağlayıcıları için soyut temel sınıf (ABC)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class KaynakSonucu(BaseModel):
    """Tek bir zenginleştirme kaynağından dönen standart sonuç."""

    bulundu: bool = False
    eposta: str | None = None
    dogrulama_durumu: str = "not_found"
    kaynak_adi: str
    harcanan_maliyet_usd: float = Field(default=0.0, ge=0.0)
    catch_all_durumu: bool | None = None
    ek_veri: dict[str, Any] = Field(default_factory=dict)
    hata: str | None = None


class BaseKaynak(ABC):
    """Yeni OSINT veya API veri sağlayıcıları bu sınıftan türetilir."""

    kaynak_adi: str = "base"
    maliyet_usd: float = 0.0

    def aktif_mi(self) -> bool:
        """Gerekli API anahtarı / ön koşul sağlanıyorsa True döner."""
        return True

    @abstractmethod
    async def zenginlestir(
        self,
        alan_adi: str,
        hedef_kisi: str | None = None,
        baglam: dict[str, Any] | None = None,
    ) -> KaynakSonucu:
        """Hedef alan adı ve kişi için iletişim/istihbarat sinyali arar."""
