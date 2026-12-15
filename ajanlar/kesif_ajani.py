"""Katman 3: Crawl4AI (opsiyonel) + httpx/BS4 yedekli çok sayfalı otonom web keşif ajanı."""

from __future__ import annotations

import asyncio
import random
import re
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field

from ajanlar.llm_istemcisi import LlmIstemcisi
from boru_hatti.yapilandirma import KesifAjaniAyarlari
from semalar.istihbarat_semasi import WebKesifSonucu

# Sezgisel (LLM erişilemediğinde) teknoloji ve Ar-Ge sinyal sözlüğü
TEKNOLOJI_ANAHTARLARI: dict[str, str] = {
    "ros2": "ROS2",
    "ros ": "ROS",
    "c++20": "C++20",
    "c++": "C++",
    "python": "Python",
    "rust": "Rust",
    "golang": "Go",
    "typescript": "TypeScript",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "tensorrt": "TensorRT",
    "cuda": "CUDA",
    "nvidia jetson": "NVIDIA Jetson",
    "rtos": "RTOS",
    "freertos": "FreeRTOS",
    "embedded linux": "Embedded Linux",
    "fpga": "FPGA",
    "kubernetes": "Kubernetes",
    "docker": "Docker",
    "fastapi": "FastAPI",
    "next.js": "Next.js",
    "react": "React",
    "postgresql": "PostgreSQL",
    "kafka": "Apache Kafka",
    "llm": "LLM",
    "edge ai": "Edge-AI",
    "computer vision": "Bilgisayarlı Görü",
    "görüntü işleme": "Bilgisayarlı Görü",
    "otonom": "Otonom Sistemler",
}

ARGE_SINYAL_KELIMELERI: tuple[str, ...] = (
    "ar-ge",
    "r&d",
    "research",
    "patent",
    "tübitak",
    "tubitak",
    "teknopark",
    "yeni sürüm",
    "lansman",
    "roadmap",
    "whitepaper",
    "open positions",
    "açık pozisyon",
    "kariyer",
    "we are hiring",
    "büyüyoruz",
)

POZISYON_DESENI = re.compile(
    r"(?:senior|kıdemli|lead|junior|staff|principal)?\s*"
    r"(?:software|yazılım|embedded|gömülü|ai|yapay zeka|yapay zekâ|ml|machine learning|"
    r"robotics|robotik|computer vision|görüntü işleme|backend|frontend|devops|cloud|data|veri|"
    r"fpga|firmware|systems|sistem|security|güvenlik)\s*"
    r"(?:engineer|mühendisi|developer|geliştirici|architect|mimarı|scientist|uzmanı)",
    flags=re.IGNORECASE,
)


class _LlmWebCikarimSemasi(BaseModel):
    ozet: str = Field(..., description="Kurumun teknik odak alanlarını özetleyen 1-3 cümle.")
    tespit_edilen_teknoloji_yigini: list[str] = Field(default_factory=list)
    acik_teknik_pozisyonlar: list[str] = Field(default_factory=list)
    aktif_arge_sinyali: bool = False
    soru_yanitlari: dict[str, str] = Field(default_factory=dict)


def html_temiz_markdowna_cevir(html: str) -> str:
    """Navigasyon, script, reklam ve footer gürültüsünü temizleyerek kompakt metin üretir."""
    soup = BeautifulSoup(html, "html.parser")
    for etiket in soup(["script", "style", "noscript", "svg", "iframe", "nav", "footer"]):
        etiket.decompose()

    satirlar: list[str] = []
    for eleman in soup.find_all(["h1", "h2", "h3", "p", "li"]):
        metin = re.sub(r"\s+", " ", eleman.get_text(" ", strip=True)).strip()
        if len(metin) < 12:
            continue
        if eleman.name == "h1":
            satirlar.append(f"# {metin}")
        elif eleman.name == "h2":
            satirlar.append(f"## {metin}")
        elif eleman.name == "h3":
            satirlar.append(f"### {metin}")
        elif eleman.name == "li":
            satirlar.append(f"- {metin}")
        else:
            satirlar.append(metin)

    return "\n".join(dict.fromkeys(satirlar))


def oncelikli_ic_baglantilari_sec(
    temel_url: str,
    html: str,
    oncelikli_yollar: list[str],
    maksimum_sayfa: int,
) -> list[str]:
    """Ana sayfa HTML'inden hedef alan adına ait öncelikli alt sayfaları seçer."""
    ana_host = urlparse(temel_url).netloc.lower()
    soup = BeautifulSoup(html, "html.parser")
    adaylar: list[tuple[int, str]] = []
    gorulen: set[str] = {temel_url.rstrip("/")}

    for a in soup.find_all("a", href=True):
        tam_url = urljoin(temel_url, str(a["href"])).split("#")[0].split("?")[0].rstrip("/")
        ayr = urlparse(tam_url)
        if ayr.scheme not in ("http", "https") or ayr.netloc.lower() != ana_host:
            continue
        if tam_url in gorulen:
            continue
        yol = ayr.path.lower()
        for indeks, oncelik in enumerate(oncelikli_yollar):
            if oncelik.lower() in yol:
                gorulen.add(tam_url)
                adaylar.append((indeks, tam_url))
                break

    adaylar.sort(key=lambda x: x[0])
    return [url for _, url in adaylar[: max(0, maksimum_sayfa - 1)]]


def sezgisel_web_analizi(birlesik_metin: str, kurum_adi: str) -> _LlmWebCikarimSemasi:
    """Yerel LLM sunucusu erişilebilir değilken deterministik metin madenciliği yapar."""
    kucuk = birlesik_metin.lower()
    teknolojiler = [
        etiket
        for anahtar, etiket in TEKNOLOJI_ANAHTARLARI.items()
        if anahtar in kucuk
    ]
    pozisyonlar = list(
        dict.fromkeys(
            re.sub(r"\s+", " ", m.group(0)).strip().title()
            for m in POZISYON_DESENI.finditer(birlesik_metin)
        )
    )[:8]
    arge_sinyali = any(k in kucuk for k in ARGE_SINYAL_KELIMELERI) or bool(pozisyonlar)

    paragraflar = [
        s.lstrip("#- ").strip()
        for s in birlesik_metin.splitlines()
        if len(s.lstrip("#- ").strip()) > 40
    ]
    ozet = (
        " ".join(paragraflar[:2])[:360]
        if paragraflar
        else f"{kurum_adi} web sayfalarından sınırlı metin içeriği çıkarıldı."
    )

    return _LlmWebCikarimSemasi(
        ozet=ozet,
        tespit_edilen_teknoloji_yigini=list(dict.fromkeys(teknolojiler))[:15],
        acik_teknik_pozisyonlar=pozisyonlar,
        aktif_arge_sinyali=arge_sinyali,
        soru_yanitlari={},
    )


class KesifAjani:
    """Çok sayfalı otonom web tarayıcı ve yapısal istihbarat çıkarım ajanı."""

    def __init__(
        self,
        ayarlar: KesifAjaniAyarlari,
        kullanici_ajani: str = "AkinciAjan-OSINT/1.0",
        bekleme_suresi_sn: float = 1.5,
        zaman_asimi_sn: float = 15.0,
    ) -> None:
        self.ayarlar = ayarlar
        self.kullanici_ajani = kullanici_ajani
        self.bekleme_suresi_sn = bekleme_suresi_sn
        self.zaman_asimi_sn = zaman_asimi_sn
        self.llm = LlmIstemcisi(ayarlar=ayarlar)

    async def _crawl4ai_ile_tara(self, url: str) -> tuple[str, str] | None:
        """crawl4ai kuruluysa headless Playwright taraması yapar; yoksa None döner."""
        try:
            from crawl4ai import AsyncWebCrawler  # type: ignore[import-not-found]
        except ImportError:
            return None

        try:
            async with AsyncWebCrawler(verbose=False) as tarayici:
                sonuc = await tarayici.arun(url=url)
                if sonuc and sonuc.success:
                    return (sonuc.markdown or "", sonuc.html or "")
        except Exception:
            return None
        return None

    async def _httpx_ile_tara(
        self, istemci: httpx.AsyncClient, url: str
    ) -> tuple[str, str] | None:
        try:
            yanit = await istemci.get(url)
            if yanit.status_code >= 400:
                return None
            html = yanit.text[:300_000]
            return html_temiz_markdowna_cevir(html), html
        except httpx.HTTPError:
            return None

    async def tara_ve_analiz_et(
        self,
        alan_adi: str,
        kurum_adi: str,
        llm_kullan: bool = True,
    ) -> WebKesifSonucu:
        """Ana sayfa + öncelikli alt sayfaları sırayla (insani gecikmeyle) tarar ve çıkarım yapar."""
        hatalar: list[str] = []
        taranan_sayfalar: list[str] = []
        sayfa_metinleri: list[str] = []
        kullanilan_motor = "httpx+bs4"

        ana_url = f"https://{alan_adi}"
        basliklar = {
            "User-Agent": self.kullanici_ajani,
            "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        }

        async with httpx.AsyncClient(
            timeout=self.zaman_asimi_sn, follow_redirects=True, headers=basliklar
        ) as istemci:
            # Önce Crawl4AI dene, kurulu değilse httpx+bs4 kullan
            ilk = await self._crawl4ai_ile_tara(ana_url)
            if ilk is not None:
                kullanilan_motor = "crawl4ai"
            else:
                ilk = await self._httpx_ile_tara(istemci, ana_url)
                if ilk is None:
                    ana_url = f"http://{alan_adi}"
                    ilk = await self._httpx_ile_tara(istemci, ana_url)

            if ilk is None:
                hatalar.append(f"Web erişimi başarısız ({alan_adi})")
                return WebKesifSonucu(
                    ozet=f"{kurum_adi} ({alan_adi}) web sitesine erişilemedi.",
                    hatalar=hatalar,
                )

            ana_md, ana_html = ilk
            taranan_sayfalar.append(ana_url)
            sayfa_metinleri.append(f"### KAYNAK: {ana_url}\n{ana_md}")

            alt_linkler = oncelikli_ic_baglantilari_sec(
                temel_url=ana_url,
                html=ana_html,
                oncelikli_yollar=self.ayarlar.oncelikli_yollar,
                maksimum_sayfa=self.ayarlar.maksimum_sayfa_derinligi,
            )

            for alt_url in alt_linkler:
                # Aynı alan adına insani gecikme (jitter)
                if self.bekleme_suresi_sn > 0:
                    await asyncio.sleep(self.bekleme_suresi_sn * random.uniform(0.6, 1.2))
                alt_sonuc = (
                    await self._crawl4ai_ile_tara(alt_url)
                    if kullanilan_motor == "crawl4ai"
                    else await self._httpx_ile_tara(istemci, alt_url)
                )
                if alt_sonuc:
                    taranan_sayfalar.append(alt_url)
                    sayfa_metinleri.append(f"### KAYNAK: {alt_url}\n{alt_sonuc[0]}")

        birlesik_metin = "\n\n".join(sayfa_metinleri)[: self.ayarlar.maksimum_icerik_karakter]

        cikarim: _LlmWebCikarimSemasi | None = None
        if llm_kullan and birlesik_metin.strip():
            sorular = "\n".join(f"- {s}" for s in self.ayarlar.istihbarat_sorulari)
            kullanici_istemi = (
                f"Hedef Kurum: {kurum_adi} ({alan_adi})\n"
                f"Yanıtlanacak İstihbarat Soruları:\n{sorular}\n\n"
                f"Taranan Web İçeriği (Temizlenmiş Markdown):\n{birlesik_metin}"
            )
            cikarim = await self.llm.yapisal_uret(
                sistem_istemi=(
                    "Sen uzman bir teknik OSINT ve B2B istihbarat analistisin. "
                    "Yalnızca verilen web metnindeki somut teknik bulguları çıkar; asla uydurma yapma."
                ),
                kullanici_istemi=kullanici_istemi,
                sema_sinifi=_LlmWebCikarimSemasi,
            )
            if cikarim is not None:
                kullanilan_motor = f"{kullanilan_motor}+llm({self.ayarlar.model})"

        if cikarim is None:
            cikarim = sezgisel_web_analizi(birlesik_metin, kurum_adi)
            kullanilan_motor = f"{kullanilan_motor}+heuristic"

        return WebKesifSonucu(
            taranan_sayfalar=taranan_sayfalar,
            ozet=cikarim.ozet,
            tespit_edilen_teknoloji_yigini=cikarim.tespit_edilen_teknoloji_yigini,
            acik_teknik_pozisyonlar=cikarim.acik_teknik_pozisyonlar,
            aktif_arge_sinyali=cikarim.aktif_arge_sinyali,
            soru_yanitlari=cikarim.soru_yanitlari,
            ham_markdown_uzunlugu=len(birlesik_metin),
            kullanilan_motor=kullanilan_motor,
            hatalar=hatalar,
        )
