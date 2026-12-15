"""Katman 4: Kriter bazlı 0-100 teknik uyum skorlaması ve klişesiz erişim taslağı üretici."""

from __future__ import annotations

from pydantic import BaseModel, Field

from ajanlar.llm_istemcisi import LlmIstemcisi
from boru_hatti.yapilandirma import KesifAjaniAyarlari, SentezAyarlari
from semalar.istihbarat_semasi import (
    AltyapiIstihbarati,
    WebKesifSonucu,
)


class SentezCiktisi(BaseModel):
    """Katman 4'ün doğrulanmış skor ve erişim taslağı çıktısı."""

    uyum_skoru: int = Field(..., ge=0, le=100)
    skor_gerekcesi: str
    erisim_taslagi: str | None = None


def sezgisel_skorla_ve_taslak_uret(
    kurum_adi: str,
    hedef_kisi: str | None,
    altyapi: AltyapiIstihbarati,
    web_kesif: WebKesifSonucu,
    ayarlar: SentezAyarlari,
) -> SentezCiktisi:
    """LLM çevrimdışıyken somut sinyallere dayalı deterministik skor ve erişim metni üretir."""
    puan = 20
    gerekceler: list[str] = []

    tum_teknolojiler = list(
        dict.fromkeys(
            web_kesif.tespit_edilen_teknoloji_yigini
            + altyapi.github_baskin_diller
            + altyapi.web_teknolojileri
        )
    )

    if tum_teknolojiler:
        katki = min(25, len(tum_teknolojiler) * 4)
        puan += katki
        gerekceler.append(f"Tespit edilen teknoloji sinyalleri: {', '.join(tum_teknolojiler[:5])}")

    if web_kesif.aktif_arge_sinyali:
        puan += 20
        gerekceler.append("Web sayfalarında aktif Ar-Ge / büyüme sinyali mevcut")

    if web_kesif.acik_teknik_pozisyonlar:
        puan += 15
        gerekceler.append(
            f"Açık teknik roller tespit edildi ({len(web_kesif.acik_teknik_pozisyonlar)} pozisyon)"
        )

    if altyapi.github_organizasyonu:
        puan += 10
        if altyapi.github_son_90_gun_aktif_repo > 0:
            puan += 10
            gerekceler.append(
                f"GitHub organizasyonu son 90 günde {altyapi.github_son_90_gun_aktif_repo} aktif depoya sahip"
            )
        else:
            gerekceler.append("Açık kaynak GitHub organizasyonu mevcut")

    puan = max(0, min(100, puan))
    gerekce_metni = "; ".join(gerekceler) + "." if gerekceler else "Temel alan adı keşfi tamamlandı."

    taslak: str | None = None
    if ayarlar.erisim_metni_uret:
        hitap = f"Merhaba {hedef_kisi.split()[0]} Bey/Hanım," if hedef_kisi else f"Merhaba {kurum_adi} ekibi,"
        sinyaller: list[str] = []
        if tum_teknolojiler:
            sinyaller.append(f"{', '.join(tum_teknolojiler[:3])} tabanlı teknik altyapınızı")
        if altyapi.github_organizasyonu and altyapi.github_baskin_diller:
            sinyaller.append(
                f"GitHub üzerindeki {', '.join(altyapi.github_baskin_diller[:2])} açık kaynak çalışmalarınızı"
            )
        if web_kesif.acik_teknik_pozisyonlar:
            sinyaller.append(
                f"{web_kesif.acik_teknik_pozisyonlar[0]} gibi açık mühendislik rollerinizle ekibinizi büyüttüğünüzü"
            )

        if sinyaller:
            kanit = " ve ".join(sinyaller[:2])
            taslak = (
                f"{hitap} {kurum_adi} bünyesinde {kanit} inceledim. "
                "Bu teknik odak alanlarınızda verimlilik sağlayabilecek açık kaynak araç ve mimari yaklaşımlar "
                "üzerine kısa bir teknik fikir alışverişi yapmak ister misiniz?"
            )
        else:
            taslak = (
                f"{hitap} {kurum_adi} teknik çalışmalarını inceledim. "
                "Mühendislik süreçlerinize değer katabilecek açık kaynak çözümler hakkında "
                "kısa bir görüşme planlayabilir miyiz?"
            )

    return SentezCiktisi(
        uyum_skoru=puan,
        skor_gerekcesi=gerekce_metni,
        erisim_taslagi=taslak,
    )


class SentezAjani:
    """Tüm katman sinyallerini birleştirerek uyum skoru ve şablonsuz erişim taslağı üretir."""

    def __init__(
        self,
        sentez_ayarlari: SentezAyarlari,
        kesif_ayarlari: KesifAjaniAyarlari,
    ) -> None:
        self.sentez_ayarlari = sentez_ayarlari
        self.llm = LlmIstemcisi(ayarlar=kesif_ayarlari)

    async def sentezle(
        self,
        kurum_adi: str,
        alan_adi: str,
        hedef_kisi: str | None,
        altyapi: AltyapiIstihbarati,
        web_kesif: WebKesifSonucu,
        llm_kullan: bool = True,
    ) -> SentezCiktisi:
        """LLM ile (veya erişilemezse sezgisel motorla) skor ve erişim taslağı oluşturur."""
        if llm_kullan:
            kriterler = "\n".join(f"- {k}" for k in self.sentez_ayarlari.hedef_kriterler)
            kullanici_istemi = (
                f"Kurum: {kurum_adi} ({alan_adi})\n"
                f"Hedef Kişi: {hedef_kisi or 'Belirtilmedi'}\n"
                f"Değerlendirme Kriterleri:\n{kriterler}\n\n"
                f"Altyapı Sinyalleri:\n{altyapi.model_dump_json(indent=2)}\n\n"
                f"Web Keşif Özeti: {web_kesif.ozet}\n"
                f"Tespit Edilen Teknoloji Yığını: {web_kesif.tespit_edilen_teknoloji_yigini}\n"
                f"Açık Teknik Pozisyonlar: {web_kesif.acik_teknik_pozisyonlar}\n"
                f"Aktif Ar-Ge Sinyali: {web_kesif.aktif_arge_sinyali}\n\n"
                f"Erişim metni üretilsin mi: {self.sentez_ayarlari.erisim_metni_uret} "
                f"(Dil: {self.sentez_ayarlari.erisim_dili}, Maksimum kelime: {self.sentez_ayarlari.maksimum_kelime})"
            )
            sonuc = await self.llm.yapisal_uret(
                sistem_istemi=(
                    "Sen kıdemli bir B2B teknik istihbarat ve GTM mühendisisin. "
                    "Hedef kurumu kriterlere göre 0-100 arasında puanla ve gerekçelendir. "
                    "Erişim taslağında 'yenilikçi çözümlerinizi inceledim' gibi klişeleri ASLA kullanma; "
                    "doğrudan somut teknoloji, GitHub reposu veya açık iş ilanına atıf yap."
                ),
                kullanici_istemi=kullanici_istemi,
                sema_sinifi=SentezCiktisi,
            )
            if sonuc is not None:
                return sonuc

        return sezgisel_skorla_ve_taslak_uret(
            kurum_adi=kurum_adi,
            hedef_kisi=hedef_kisi,
            altyapi=altyapi,
            web_kesif=web_kesif,
            ayarlar=self.sentez_ayarlari,
        )
