"""Katman 1: Asenkron DNS (A, MX, TXT, SPF, DMARC) ve e-posta altyapı tespiti."""

from __future__ import annotations

import asyncio

import dns.exception
import dns.resolver

from semalar.istihbarat_semasi import DnsAnalizSonucu

EPOSTA_SAGLAYICI_IMZALARI: list[tuple[str, str]] = [
    ("google.com", "Google Workspace"),
    ("googlemail.com", "Google Workspace"),
    ("aspmx.l.google.com", "Google Workspace"),
    ("outlook.com", "Microsoft 365"),
    ("protection.outlook.com", "Microsoft 365"),
    ("yandex.net", "Yandex 360"),
    ("yandex.ru", "Yandex 360"),
    ("protonmail.ch", "Proton Mail"),
    ("zoho.com", "Zoho Mail"),
    ("zoho.eu", "Zoho Mail"),
    ("amazonses.com", "Amazon SES"),
    ("mimecast.com", "Mimecast"),
    ("pphosted.com", "Proofpoint"),
    ("messagingengine.com", "Fastmail"),
    ("cloudflare.net", "Cloudflare Email Routing"),
    ("mailgun.org", "Mailgun"),
    ("secureserver.net", "GoDaddy Workspace"),
    ("yahoodns.net", "Yahoo Business Mail"),
    ("turkticaret.net", "TürkTicaret Kurumsal"),
    ("natrohost.com", "Natro Kurumsal"),
    ("guzel.net.tr", "Güzel Hosting"),
]


def eposta_saglayici_tespit_et(mx_kayitlari: list[str], spf_kaydi: str | None = None) -> str | None:
    """MX kayıtları ve SPF üzerinden kurumsal e-posta altyapısını belirler."""
    if not mx_kayitlari and not spf_kaydi:
        return None

    birincil_mx = mx_kayitlari[0] if mx_kayitlari else ""
    for mx in mx_kayitlari:
        mx_kucuk = mx.lower()
        for imza, saglayici in EPOSTA_SAGLAYICI_IMZALARI:
            if imza in mx_kucuk:
                return f"{saglayici} ({birincil_mx})"

    if spf_kaydi:
        spf_kucuk = spf_kaydi.lower()
        if "_spf.google.com" in spf_kucuk:
            return f"Google Workspace ({birincil_mx or 'SPF'})"
        if "spf.protection.outlook.com" in spf_kucuk:
            return f"Microsoft 365 ({birincil_mx or 'SPF'})"

    if birincil_mx:
        return f"Özel / Kurum İçi Sunucu ({birincil_mx})"
    return None


class DnsAnalizoru:
    """Asenkron DNS kayıt çözümleyici ve e-posta altyapı parmak izi modülü."""

    def __init__(self, zaman_asimi_sn: float = 5.0, ad_sunuculari: list[str] | None = None) -> None:
        self.zaman_asimi_sn = zaman_asimi_sn
        self.ad_sunuculari = ad_sunuculari

    def _cozumleyici_olustur(self) -> dns.resolver.Resolver:
        cozumleyici = dns.resolver.Resolver()
        cozumleyici.lifetime = self.zaman_asimi_sn
        cozumleyici.timeout = self.zaman_asimi_sn
        if self.ad_sunuculari:
            cozumleyici.nameservers = self.ad_sunuculari
        return cozumleyici

    def _senkron_sorgula(self, alan_adi: str, kayit_tipi: str) -> list[str]:
        cozumleyici = self._cozumleyici_olustur()
        try:
            yanit = cozumleyici.resolve(alan_adi, kayit_tipi)
        except dns.exception.Timeout:
            if not self.ad_sunuculari:
                cozumleyici.nameservers = ["1.1.1.1", "8.8.8.8"]
                yanit = cozumleyici.resolve(alan_adi, kayit_tipi)
            else:
                raise
        if kayit_tipi == "MX":
            sirali = sorted(yanit, key=lambda r: r.preference)
            return [str(r.exchange).rstrip(".").lower() for r in sirali]
        if kayit_tipi == "TXT":
            sonuclar: list[str] = []
            for r in yanit:
                parcalar = [
                    p.decode("utf-8", errors="ignore") if isinstance(p, bytes) else str(p)
                    for p in r.strings
                ]
                sonuclar.append("".join(parcalar))
            return sonuclar
        return [str(r) for r in yanit]

    async def _guvenli_sorgula(
        self, alan_adi: str, kayit_tipi: str, hatalar: list[str]
    ) -> list[str]:
        try:
            return await asyncio.to_thread(self._senkron_sorgula, alan_adi, kayit_tipi)
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.resolver.NoNameservers):
            return []
        except dns.exception.Timeout:
            hatalar.append(f"DNS {kayit_tipi} zaman aşımı ({alan_adi})")
            return []
        except Exception as exc:
            hatalar.append(f"DNS {kayit_tipi} hatası ({alan_adi}): {exc}")
            return []

    async def analiz_et(self, alan_adi: str) -> DnsAnalizSonucu:
        """Alan adının A, MX, TXT, SPF ve DMARC kayıtlarını paralel çözer."""
        hatalar: list[str] = []
        a_kayit, mx_kayit, txt_kayit, dmarc_txt = await asyncio.gather(
            self._guvenli_sorgula(alan_adi, "A", hatalar),
            self._guvenli_sorgula(alan_adi, "MX", hatalar),
            self._guvenli_sorgula(alan_adi, "TXT", hatalar),
            self._guvenli_sorgula(f"_dmarc.{alan_adi}", "TXT", hatalar),
        )

        spf_kaydi = next((t for t in txt_kayit if t.lower().startswith("v=spf1")), None)
        dmarc_kaydi = next((t for t in dmarc_txt if t.lower().startswith("v=dmarc1")), None)
        saglayici = eposta_saglayici_tespit_et(mx_kayit, spf_kaydi)

        return DnsAnalizSonucu(
            alan_adi=alan_adi,
            a_kayitlari=a_kayit,
            mx_kayitlari=mx_kayit,
            txt_kayitlari=txt_kayit,
            spf_kaydi=spf_kaydi,
            dmarc_kaydi=dmarc_kaydi,
            eposta_saglayici=saglayici,
            hatalar=hatalar,
        )
