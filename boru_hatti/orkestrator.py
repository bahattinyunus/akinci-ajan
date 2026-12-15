"""4 Katmanlı Akın Mimarisi asenkron orkestratörü ve CLI giriş noktası."""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import sys
from pathlib import Path

from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TaskProgressColumn, TextColumn
from rich.table import Table

from ajanlar.github_istihbarat import GithubIstihbaratAjani
from ajanlar.kesif_ajani import KesifAjani
from ajanlar.sentez_ajani import SentezAjani
from boru_hatti.disa_aktarici import DisaAktarici
from boru_hatti.yapilandirma import AkinciYapilandirma, yapilandirma_yukle
from kesif.dns_analiz import DnsAnalizoru
from kesif.teknoloji_parmak_izi import TeknolojiParmakIziAnalizoru
from semalar.istihbarat_semasi import (
    AjanAnalizi,
    AltyapiIstihbarati,
    HedefGirdi,
    IstihbaratRaporu,
)
from zenginlestirici.selale_motoru import SelaleMotoru


class AkinciOrkestrator:
    """Her hedefi 4 katmanlı asenkron istihbarat hattından geçiren ana motor."""

    def __init__(self, yapilandirma: AkinciYapilandirma) -> None:
        self.yapilandirma = yapilandirma
        self.dns_analizoru = DnsAnalizoru(zaman_asimi_sn=min(8.0, yapilandirma.genel.istek_zaman_asimi_sn))
        self.parmak_izi_analizoru = TeknolojiParmakIziAnalizoru(
            kullanici_ajani=yapilandirma.genel.kullanici_ajani,
            zaman_asimi_sn=yapilandirma.genel.istek_zaman_asimi_sn,
        )
        self.github_ajani = GithubIstihbaratAjani(
            kullanici_ajani=yapilandirma.genel.kullanici_ajani,
            zaman_asimi_sn=yapilandirma.genel.istek_zaman_asimi_sn,
        )
        self.selale_motoru = SelaleMotoru(politika=yapilandirma.selale_politikasi)
        self.kesif_ajani = KesifAjani(
            ayarlar=yapilandirma.kesif_ajani,
            kullanici_ajani=yapilandirma.genel.kullanici_ajani,
            bekleme_suresi_sn=yapilandirma.genel.alan_adi_bekleme_suresi_sn,
            zaman_asimi_sn=yapilandirma.genel.istek_zaman_asimi_sn,
        )
        self.sentez_ajani = SentezAjani(
            sentez_ayarlari=yapilandirma.sentez_ve_skorlama,
            kesif_ayarlari=yapilandirma.kesif_ajani,
        )
        self._alan_kilitleri: dict[str, asyncio.Lock] = {}

    def _alan_kilidi_al(self, alan_adi: str) -> asyncio.Lock:
        if alan_adi not in self._alan_kilitleri:
            self._alan_kilitleri[alan_adi] = asyncio.Lock()
        return self._alan_kilitleri[alan_adi]

    async def tekil_hedef_tara(
        self,
        hedef: HedefGirdi,
        llm_kullan: bool = True,
    ) -> IstihbaratRaporu:
        """Tek bir hedef satırı için Katman 1 -> 2 -> 3 -> 4 akışını yürütür."""
        hatalar: list[str] = []
        kurum_adi = hedef.varsayilan_kurum_adi

        async with self._alan_kilidi_al(hedef.alan_adi):
            # KATMAN 1: DNS + HTTP Teknoloji Parmak İzi + GitHub OSINT (paralel)
            dns_sonuc, parmak_izi, github_sonuc = await asyncio.gather(
                self.dns_analizoru.analiz_et(hedef.alan_adi),
                self.parmak_izi_analizoru.analiz_et(hedef.alan_adi),
                self.github_ajani.analiz_et(hedef.alan_adi, hedef.github_org),
            )
            hatalar.extend(dns_sonuc.hatalar)
            hatalar.extend(parmak_izi.hatalar)
            hatalar.extend(github_sonuc.hatalar)

            # KATMAN 2: Maliyet Duyarlı Şelale Zenginleştirme
            iletisim_kaydi, catch_all = await self.selale_motoru.calistir(
                alan_adi=hedef.alan_adi,
                hedef_kisi=hedef.hedef_kisi,
                baglam={
                    "mx_kayitlari": dns_sonuc.mx_kayitlari,
                    "github_epostalar": github_sonuc.katki_saglayan_epostalar,
                },
            )

            # KATMAN 3: Otonom Çok Sayfalı Web Keşif ve Çıkarım
            web_kesif = await self.kesif_ajani.tara_ve_analiz_et(
                alan_adi=hedef.alan_adi,
                kurum_adi=kurum_adi,
                llm_kullan=llm_kullan,
            )
            hatalar.extend(web_kesif.hatalar)

            altyapi = AltyapiIstihbarati(
                eposta_saglayici=dns_sonuc.eposta_saglayici,
                mx_kayitlari=dns_sonuc.mx_kayitlari,
                spf_kaydi=dns_sonuc.spf_kaydi,
                dmarc_kaydi=dns_sonuc.dmarc_kaydi,
                catch_all_durumu=catch_all,
                web_teknolojileri=parmak_izi.web_teknolojileri,
                sunucu_bilgisi=parmak_izi.sunucu_bilgisi,
                cdn_waf=parmak_izi.cdn_waf,
                github_organizasyonu=github_sonuc.organizasyon_url,
                github_baskin_diller=github_sonuc.baskin_diller,
                github_bagimliliklar=github_sonuc.bagimliliklar,
                github_son_90_gun_aktif_repo=github_sonuc.son_90_gun_aktif_repo,
            )

            # KATMAN 4: Sinyal Sentezi, Uyum Skorlaması ve Erişim Taslağı
            sentez = await self.sentez_ajani.sentezle(
                kurum_adi=kurum_adi,
                alan_adi=hedef.alan_adi,
                hedef_kisi=hedef.hedef_kisi,
                altyapi=altyapi,
                web_kesif=web_kesif,
                llm_kullan=llm_kullan,
            )

            tum_yigin = list(
                dict.fromkeys(
                    web_kesif.tespit_edilen_teknoloji_yigini
                    + github_sonuc.baskin_diller
                    + parmak_izi.web_teknolojileri
                )
            )

            ajan_analizi = AjanAnalizi(
                ozet=web_kesif.ozet or (parmak_izi.meta_aciklama or ""),
                tespit_edilen_teknoloji_yigini=tum_yigin,
                acik_teknik_pozisyonlar=web_kesif.acik_teknik_pozisyonlar,
                aktif_arge_sinyali=web_kesif.aktif_arge_sinyali,
                uyum_skoru=sentez.uyum_skoru,
                skor_gerekcesi=sentez.skor_gerekcesi,
                taranan_sayfalar=web_kesif.taranan_sayfalar,
            )

            return IstihbaratRaporu(
                kurum_adi=kurum_adi,
                alan_adi=hedef.alan_adi,
                altyapi_istihbarati=altyapi,
                iletisim_kaydi=iletisim_kaydi,
                ajan_analizi=ajan_analizi,
                erisim_taslagi=sentez.erisim_taslagi,
                hatalar=hatalar,
            )

    async def toplu_tara(
        self,
        hedefler: list[HedefGirdi],
        es_zamanlilik: int | None = None,
        llm_kullan: bool = True,
        ilerleme_goster: bool = True,
    ) -> list[IstihbaratRaporu]:
        """Birden fazla hedefi semafor kontrolüyle asenkron olarak tarar."""
        limit = es_zamanlilik or self.yapilandirma.genel.es_zamanli_hedef_sayisi
        semafor = asyncio.Semaphore(max(1, limit))
        raporlar: list[IstihbaratRaporu | None] = [None] * len(hedefler)

        async def _calistir(indeks: int, hedef: HedefGirdi, ilerleme_callback) -> None:
            async with semafor:
                try:
                    raporlar[indeks] = await self.tekil_hedef_tara(hedef, llm_kullan=llm_kullan)
                except Exception as exc:
                    raporlar[indeks] = IstihbaratRaporu(
                        kurum_adi=hedef.varsayilan_kurum_adi,
                        alan_adi=hedef.alan_adi,
                        hatalar=[f"Beklenmeyen boru hattı hatası: {exc}"],
                    )
                finally:
                    ilerleme_callback()

        if ilerleme_goster and hedefler:
            with Progress(
                SpinnerColumn(),
                TextColumn("[bold cyan]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                transient=True,
            ) as progress:
                gorev = progress.add_task("akinci-ajan tarama yapıyor...", total=len(hedefler))
                await asyncio.gather(
                    *(
                        _calistir(i, h, lambda: progress.advance(gorev, 1))
                        for i, h in enumerate(hedefler)
                    )
                )
        else:
            await asyncio.gather(*(_calistir(i, h, lambda: None) for i, h in enumerate(hedefler)))

        return [r for r in raporlar if r is not None]


def csv_hedefleri_yukle(dosya_yolu: str | Path) -> list[HedefGirdi]:
    """CSV dosyasından HedefGirdi listesi okur (en az 'alan_adi' sütunu zorunludur)."""
    yol = Path(dosya_yolu)
    if not yol.exists():
        raise FileNotFoundError(f"Girdi CSV dosyası bulunamadı: {yol}")

    hedefler: list[HedefGirdi] = []
    with yol.open("r", encoding="utf-8-sig", newline="") as f:
        okuyucu = csv.DictReader(f)
        if not okuyucu.fieldnames or "alan_adi" not in okuyucu.fieldnames:
            raise ValueError("Girdi CSV dosyasında 'alan_adi' sütunu bulunmalıdır.")
        for satir in okuyucu:
            alan = (satir.get("alan_adi") or "").strip()
            if not alan:
                continue
            hedefler.append(
                HedefGirdi(
                    alan_adi=alan,
                    kurum_adi=(satir.get("kurum_adi") or "").strip() or None,
                    hedef_kisi=(satir.get("hedef_kisi") or "").strip() or None,
                    github_org=(satir.get("github_org") or "").strip() or None,
                )
            )
    return hedefler


def ozet_tablo_yazdir(konsol: Console, raporlar: list[IstihbaratRaporu]) -> None:
    tablo = Table(title="akinci-ajan İstihbarat Özeti", show_lines=True)
    tablo.add_column("Kurum / Alan Adı", style="bold cyan")
    tablo.add_column("E-Posta / Kaynak", style="green")
    tablo.add_column("Teknoloji Yığını", style="magenta")
    tablo.add_column("Uyum Skoru", justify="right", style="bold yellow")
    tablo.add_column("Maliyet ($)", justify="right")

    for r in raporlar:
        iletisim = (
            f"{r.iletisim_kaydi.eposta} ({r.iletisim_kaydi.bulunan_kaynak})"
            if r.iletisim_kaydi.eposta
            else f"- ({r.iletisim_kaydi.dogrulama_durumu})"
        )
        teknolojiler = ", ".join(r.ajan_analizi.tespit_edilen_teknoloji_yigini[:4]) or "-"
        tablo.add_row(
            f"{r.kurum_adi}\n[dim]{r.alan_adi}[/dim]",
            iletisim,
            teknolojiler,
            f"{r.ajan_analizi.uyum_skoru}/100",
            f"${r.iletisim_kaydi.harcanan_maliyet_usd:.3f}",
        )
    konsol.print(tablo)


def arguman_ayristirici_olustur() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="akinci-ajan",
        description="Maliyet duyarlı Şelale Zenginleştirme ve Otonom OSINT motoru.",
    )
    parser.add_argument("--girdi", type=str, help="Hedeflerin bulunduğu CSV dosyası")
    parser.add_argument("--cikti", type=str, help="Çıktı dosya yolu (.csv, .json, .jsonl, .parquet, .sqlite)")
    parser.add_argument(
        "--cikti-formati",
        type=str,
        choices=["json", "jsonl", "csv", "parquet", "sqlite"],
        default=None,
        help="Çıktı formatı (tekil modda stdout JSON yazdırmak için 'json')",
    )
    parser.add_argument("--tekil-alan-adi", type=str, help="Hızlı tekil tarama için hedef alan adı")
    parser.add_argument("--kurum-adi", type=str, default=None, help="Tekil tarama için opsiyonel kurum adı")
    parser.add_argument("--hedef-kisi", type=str, default=None, help="Tekil tarama için opsiyonel hedef kişi")
    parser.add_argument("--github-org", type=str, default=None, help="Opsiyonel GitHub organizasyon adı")
    parser.add_argument("--es-zamanlilik", type=int, default=None, help="Eşzamanlı hedef sayısı")
    parser.add_argument(
        "--sadece-ucretsiz",
        action="store_true",
        help="Tüm ücretli API adımlarını devre dışı bırakarak 0.00$ OSINT modunda çalışır",
    )
    parser.add_argument(
        "--llm-kapali",
        action="store_true",
        help="LLM çağrısı yapmadan yalnızca hızlı sezgisel analiz motorunu kullanır",
    )
    parser.add_argument(
        "--yapilandirma",
        type=str,
        default="yapilandirma.yaml",
        help="Yapılandırma YAML dosyası yolu",
    )
    parser.add_argument("--webhook", type=str, default=None, help="Sonuçların gönderileceği webhook URL")
    return parser


async def _async_main(argumanlar: argparse.Namespace) -> int:
    konsol = Console(stderr=bool(argumanlar.cikti_formati == "json" and not argumanlar.cikti))
    yapilandirma = yapilandirma_yukle(
        dosya_yolu=argumanlar.yapilandirma,
        sadece_ucretsiz=argumanlar.sadece_ucretsiz,
    )

    if argumanlar.tekil_alan_adi:
        hedefler = [
            HedefGirdi(
                alan_adi=argumanlar.tekil_alan_adi,
                kurum_adi=argumanlar.kurum_adi,
                hedef_kisi=argumanlar.hedef_kisi,
                github_org=argumanlar.github_org,
            )
        ]
    elif argumanlar.girdi:
        hedefler = csv_hedefleri_yukle(argumanlar.girdi)
    else:
        konsol.print("[bold red]Hata:[/bold red] --girdi veya --tekil-alan-adi parametresi gereklidir.")
        return 2

    orkestrator = AkinciOrkestrator(yapilandirma=yapilandirma)
    raporlar = await orkestrator.toplu_tara(
        hedefler=hedefler,
        es_zamanlilik=argumanlar.es_zamanlilik,
        llm_kullan=not argumanlar.llm_kapali,
        ilerleme_goster=not (argumanlar.cikti_formati == "json" and not argumanlar.cikti),
    )

    if argumanlar.cikti:
        yazilan = DisaAktarici.otomatik_yaz(
            raporlar=raporlar,
            dosya_yolu=argumanlar.cikti,
            format_adi=argumanlar.cikti_formati,
        )
        konsol.print(f"[bold green]✓ Rapor kaydedildi:[/bold green] {yazilan}")
        ozet_tablo_yazdir(konsol, raporlar)
    elif argumanlar.cikti_formati == "json":
        veri = [r.model_dump(mode="json") for r in raporlar]
        cikti = veri[0] if len(veri) == 1 else veri
        print(json.dumps(cikti, ensure_ascii=False, indent=2))
    else:
        ozet_tablo_yazdir(konsol, raporlar)

    if argumanlar.webhook:
        durum = await DisaAktarici.webhook_gonder(raporlar, argumanlar.webhook)
        konsol.print(f"[bold green]✓ Webhook teslim edildi:[/bold green] HTTP {durum}")

    return 0


def main(argv: list[str] | None = None) -> None:
    parser = arguman_ayristirici_olustur()
    argumanlar = parser.parse_args(argv)
    kod = asyncio.run(_async_main(argumanlar))
    sys.exit(kod)


if __name__ == "__main__":
    main()
