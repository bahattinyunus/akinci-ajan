"""Ollama, vLLM, OpenAI ve Anthropic uyumlu, Pydantic v2 doğrulamalı asenkron LLM istemcisi."""

from __future__ import annotations

import json
import os
import re
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from boru_hatti.yapilandirma import KesifAjaniAyarlari

T = TypeVar("T", bound=BaseModel)


def _json_blogu_ayikla(metin: str) -> str:
    """LLM çıktısındaki markdown kod bloğu veya çevreleyen metinden saf JSON ayıklar."""
    temiz = metin.strip()
    eslesme = re.search(r"```(?:json)?\s*(\{.*\})\s*```", temiz, flags=re.DOTALL)
    if eslesme:
        return eslesme.group(1).strip()
    bas = temiz.find("{")
    son = temiz.rfind("}")
    if bas != -1 and son != -1 and son > bas:
        return temiz[bas : son + 1]
    return temiz


class LlmIstemcisi:
    """Harici SDK zorunluluğu olmadan OpenAI/Ollama/Anthropic uç noktalarına erişir."""

    def __init__(self, ayarlar: KesifAjaniAyarlari, zaman_asimi_sn: float = 45.0) -> None:
        self.ayarlar = ayarlar
        self.zaman_asimi_sn = zaman_asimi_sn

    def _api_anahtari(self) -> str:
        if self.ayarlar.saglayici == "openai":
            return os.getenv("OPENAI_API_KEY", "")
        if self.ayarlar.saglayici == "anthropic":
            return os.getenv("ANTHROPIC_API_KEY", "")
        return os.getenv("OPENAI_API_KEY", "ollama")

    def _uc_nokta_url(self) -> str:
        if self.ayarlar.saglayici == "anthropic":
            return "https://api.anthropic.com/v1/messages"
        taban = self.ayarlar.base_url.rstrip("/")
        if self.ayarlar.saglayici == "openai" and "localhost" in taban:
            taban = "https://api.openai.com/v1"
        return f"{taban}/chat/completions"

    async def yapisal_uret(
        self,
        sistem_istemi: str,
        kullanici_istemi: str,
        sema_sinifi: type[T],
        maksimum_deneme: int = 2,
    ) -> T | None:
        """LLM'den belirtilen Pydantic v2 şemasına %100 uyan yapısal yanıt alır."""
        if self.ayarlar.saglayici in ("openai", "anthropic") and not self._api_anahtari():
            return None

        sema_json = json.dumps(sema_sinifi.model_json_schema(), ensure_ascii=False)
        zengin_sistem = (
            f"{sistem_istemi}\n\n"
            "Çıktını YALNIZCA aşağıdaki JSON şemasına tam uyan geçerli bir JSON nesnesi olarak ver. "
            "Markdown açıklaması veya ek metin ekleme.\n"
            f"JSON Şeması:\n{sema_json}"
        )

        son_hata = ""
        for _ in range(maksimum_deneme):
            istek_metni = kullanici_istemi
            if son_hata:
                istek_metni = (
                    f"{kullanici_istemi}\n\n"
                    f"Önceki çıktıda doğrulama hatası oluştu: {son_hata}. "
                    "Lütfen şemaya tam uyan saf JSON döndür."
                )
            ham_yanit = await self._ham_tamamla(zengin_sistem, istek_metni)
            if not ham_yanit:
                return None
            try:
                json_metni = _json_blogu_ayikla(ham_yanit)
                veri = json.loads(json_metni)
                return sema_sinifi.model_validate(veri)
            except (json.JSONDecodeError, ValidationError) as exc:
                son_hata = str(exc)[:300]

        return None

    async def _ham_tamamla(self, sistem_istemi: str, kullanici_istemi: str) -> str | None:
        url = self._uc_nokta_url()
        anahtar = self._api_anahtari()

        try:
            async with httpx.AsyncClient(timeout=self.zaman_asimi_sn) as istemci:
                if self.ayarlar.saglayici == "anthropic":
                    basliklar = {
                        "x-api-key": anahtar,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    }
                    govde = {
                        "model": self.ayarlar.model,
                        "max_tokens": 1400,
                        "temperature": self.ayarlar.sicaklik,
                        "system": sistem_istemi,
                        "messages": [{"role": "user", "content": kullanici_istemi}],
                    }
                    yanit = await istemci.post(url, headers=basliklar, json=govde)
                    yanit.raise_for_status()
                    icerik = yanit.json().get("content") or []
                    return "".join(b.get("text", "") for b in icerik if b.get("type") == "text")

                basliklar = {
                    "Authorization": f"Bearer {anahtar}",
                    "Content-Type": "application/json",
                }
                govde = {
                    "model": self.ayarlar.model,
                    "temperature": self.ayarlar.sicaklik,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": sistem_istemi},
                        {"role": "user", "content": kullanici_istemi},
                    ],
                }
                yanit = await istemci.post(url, headers=basliklar, json=govde)
                yanit.raise_for_status()
                secenekler = yanit.json().get("choices") or []
                if not secenekler:
                    return None
                return secenekler[0].get("message", {}).get("content")
        except (httpx.HTTPError, KeyError, ValueError):
            return None
