"""Faz 3: n8n, Make ve NocoDB entegrasyonları için FastAPI sunucu ve webhook arayüzü."""

from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from boru_hatti.disa_aktarici import DisaAktarici
from boru_hatti.orkestrator import AkinciOrkestrator
from boru_hatti.yapilandirma import yapilandirma_yukle
from semalar.istihbarat_semasi import HedefGirdi, IstihbaratRaporu

app = FastAPI(
    title="akinci-ajan OSINT API",
    description="Maliyet duyarlı şelale zenginleştirme ve otonom teknik istihbarat mikroservisi.",
    version="0.2.0",
)


class TekilTaramaIstegi(BaseModel):
    alan_adi: str
    kurum_adi: str | None = None
    hedef_kisi: str | None = None
    github_org: str | None = None
    sadece_ucretsiz: bool = True
    llm_kullan: bool = True
    webhook_url: str | None = None


class TopluTaramaIstegi(BaseModel):
    hedefler: list[HedefGirdi] = Field(..., min_length=1, max_length=100)
    es_zamanlilik: int = Field(default=5, ge=1, le=20)
    sadece_ucretsiz: bool = True
    llm_kullan: bool = True
    webhook_url: str | None = None


@app.get("/saglik")
async def saglik_kontrolu() -> dict[str, str]:
    return {"durum": "aktif", "servis": "akinci-ajan", "surum": "0.2.0"}


@app.post("/tara", response_model=IstihbaratRaporu)
async def tekil_tara(istek: TekilTaramaIstegi) -> IstihbaratRaporu:
    yapilandirma = yapilandirma_yukle(sadece_ucretsiz=istek.sadece_ucretsiz)
    orkestrator = AkinciOrkestrator(yapilandirma=yapilandirma)
    hedef = HedefGirdi(
        alan_adi=istek.alan_adi,
        kurum_adi=istek.kurum_adi,
        hedef_kisi=istek.hedef_kisi,
        github_org=istek.github_org,
    )
    rapor = await orkestrator.tekil_hedef_tara(hedef, llm_kullan=istek.llm_kullan)
    if istek.webhook_url:
        await DisaAktarici.webhook_gonder([rapor], istek.webhook_url)
    return rapor


@app.post("/tara/toplu", response_model=list[IstihbaratRaporu])
async def toplu_tara(istek: TopluTaramaIstegi) -> list[IstihbaratRaporu]:
    yapilandirma = yapilandirma_yukle(sadece_ucretsiz=istek.sadece_ucretsiz)
    orkestrator = AkinciOrkestrator(yapilandirma=yapilandirma)
    raporlar = await orkestrator.toplu_tara(
        hedefler=istek.hedefler,
        es_zamanlilik=istek.es_zamanlilik,
        llm_kullan=istek.llm_kullan,
        ilerleme_goster=False,
    )
    if istek.webhook_url:
        await DisaAktarici.webhook_gonder(raporlar, istek.webhook_url)
    return raporlar
