"""Katman 2: MX çözümleme, Catch-All tespiti ve RCPT TO SMTP el sıkışma motoru."""

from __future__ import annotations

import asyncio
import os
import re
import secrets
import smtplib
import socket
import time
import unicodedata
from collections import deque

from semalar.istihbarat_semasi import SmtpDogrulamaSonucu

TURKCE_DONUSUM = str.maketrans(
    {
        "ç": "c",
        "ğ": "g",
        "ı": "i",
        "İ": "i",
        "ö": "o",
        "ş": "s",
        "ü": "u",
        "Ç": "c",
        "Ğ": "g",
        "Ö": "o",
        "Ş": "s",
        "Ü": "u",
    }
)


def metni_ascii_yap(metin: str) -> str:
    """Türkçe ve aksanlı karakterleri temiz ASCII küçük harflere dönüştürür."""
    cevrilmis = metin.translate(TURKCE_DONUSUM).lower().strip()
    norm = unicodedata.normalize("NFKD", cevrilmis)
    sadece_ascii = norm.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9\s-]", "", sadece_ascii).strip()


def eposta_permutasyonlari_uret(hedef_kisi: str, alan_adi: str) -> list[str]:
    """Kişi adı ve alan adından en olası kurumsal e-posta permütasyonlarını üretir."""
    temiz_ad = metni_ascii_yap(hedef_kisi)
    parcalar = [p for p in re.split(r"[\s-]+", temiz_ad) if p]
    if not parcalar:
        return []

    alan = alan_adi.strip().lower()
    ad = parcalar[0]
    if len(parcalar) == 1:
        return [f"{ad}@{alan}"]

    soyad = parcalar[-1]
    adaylar = [
        f"{ad}.{soyad}@{alan}",
        f"{ad[0]}.{soyad}@{alan}",
        f"{ad}@{alan}",
        f"{ad}_{soyad}@{alan}",
        f"{ad}{soyad}@{alan}",
        f"{ad[0]}{soyad}@{alan}",
        f"{soyad}.{ad}@{alan}",
    ]
    # Tekilleştirerek sırayı koru
    return list(dict.fromkeys(adaylar))


class _DakikalikKota:
    """SMTP RBL/itibar koruması için asenkron kayan pencere (sliding window) hız sınırlayıcı."""

    def __init__(self, dakikalik_limit: int = 30) -> None:
        self.dakikalik_limit = max(1, dakikalik_limit)
        self._zamanlar: deque[float] = deque()
        self._kilit = asyncio.Lock()

    async def izin_al(self) -> None:
        async with self._kilit:
            simdi = time.monotonic()
            while self._zamanlar and simdi - self._zamanlar[0] >= 60.0:
                self._zamanlar.popleft()
            if len(self._zamanlar) >= self.dakikalik_limit:
                bekleme = 60.0 - (simdi - self._zamanlar[0]) + 0.05
                if bekleme > 0:
                    await asyncio.sleep(bekleme)
                simdi = time.monotonic()
                while self._zamanlar and simdi - self._zamanlar[0] >= 60.0:
                    self._zamanlar.popleft()
            self._zamanlar.append(time.monotonic())


class SmtpDogrulayici:
    """Ücretsiz SMTP permütasyon doğrulayıcı ve Catch-All tespit motoru."""

    def __init__(
        self,
        zaman_asimi_sn: float = 8.0,
        dakikalik_limit: int = 30,
        helo_alan_adi: str | None = None,
        gonderen_eposta: str | None = None,
        catch_all_atla: bool = True,
    ) -> None:
        self.zaman_asimi_sn = zaman_asimi_sn
        self.kota = _DakikalikKota(dakikalik_limit=dakikalik_limit)
        self.helo_alan_adi = helo_alan_adi or os.getenv("SMTP_HELO_DOMAIN", "akinci-ajan.local")
        self.gonderen_eposta = gonderen_eposta or os.getenv(
            "SMTP_MAIL_FROM", "dogrulama@akinci-ajan.local"
        )
        self.catch_all_atla = catch_all_atla

    def _tekil_rcpt_sorgula(self, mx_sunucu: str, hedef_eposta: str) -> tuple[int, str]:
        """SMTP sunucusuna MAIL FROM / RCPT TO gönderir; mesaj iletmeden bağlantıyı kapatır."""
        with smtplib.SMTP(timeout=self.zaman_asimi_sn) as sunucu:
            sunucu.connect(mx_sunucu, 25)
            sunucu.ehlo_or_helo_if_needed()
            sunucu.mail(self.gonderen_eposta)
            kod, mesaj = sunucu.rcpt(hedef_eposta)
            try:
                sunucu.rset()
            except smtplib.SMTPException:
                pass
            mesaj_str = mesaj.decode("utf-8", errors="ignore") if isinstance(mesaj, bytes) else str(mesaj)
            return kod, mesaj_str

    async def _rcpt_test(self, mx_sunucu: str, hedef_eposta: str) -> tuple[int | None, str]:
        await self.kota.izin_al()
        try:
            return await asyncio.to_thread(self._tekil_rcpt_sorgula, mx_sunucu, hedef_eposta)
        except (smtplib.SMTPException, socket.timeout, OSError) as exc:
            return None, str(exc)

    async def catch_all_kontrol_et(self, mx_sunucu: str, alan_adi: str) -> bool | None:
        """Rastgele var olmayan bir adresle sunucunun Catch-All (Accept-All) davranışını ölçer."""
        rastgele_adres = f"akinci-test-{secrets.token_hex(6)}@{alan_adi}"
        kod, _ = await self._rcpt_test(mx_sunucu, rastgele_adres)
        if kod is None:
            return None
        return kod in (250, 251)

    async def dogrula(
        self,
        alan_adi: str,
        hedef_kisi: str | None,
        mx_kayitlari: list[str],
    ) -> SmtpDogrulamaSonucu:
        """Catch-All kontrolü sonrası üretilen permütasyonları SMTP el sıkışmasıyla test eder."""
        if not mx_kayitlari:
            return SmtpDogrulamaSonucu(
                dogrulama_durumu="no_mx_records",
                detay="Alan adı için MX kaydı bulunamadı.",
            )

        birincil_mx = mx_kayitlari[0]
        catch_all = await self.catch_all_kontrol_et(birincil_mx, alan_adi)

        if not hedef_kisi or not hedef_kisi.strip():
            return SmtpDogrulamaSonucu(
                dogrulama_durumu="skipped_no_person",
                catch_all_durumu=catch_all,
                mx_sunucusu=birincil_mx,
                detay="Hedef kişi belirtilmedi; yalnızca Catch-All kontrolü yapıldı.",
            )

        adaylar = eposta_permutasyonlari_uret(hedef_kisi, alan_adi)

        if catch_all is True and self.catch_all_atla:
            return SmtpDogrulamaSonucu(
                dogrulama_durumu="catch_all_skipped",
                catch_all_durumu=True,
                mx_sunucusu=birincil_mx,
                denenen_adresler=[],
                detay="Alan adı Catch-All yapılandırmasına sahip; yanlış pozitifleri önlemek için atlandı.",
            )

        denenenler: list[str] = []
        greylisted = False

        for aday in adaylar:
            denenenler.append(aday)
            kod, mesaj = await self._rcpt_test(birincil_mx, aday)
            if kod is None:
                # Port 25 engelli veya sunucu erişilemezse diğer permütasyonları zorlama
                return SmtpDogrulamaSonucu(
                    dogrulama_durumu="smtp_unreachable",
                    catch_all_durumu=catch_all,
                    mx_sunucusu=birincil_mx,
                    denenen_adresler=denenenler,
                    detay=f"SMTP bağlantısı kurulamadı: {mesaj}",
                )
            if kod in (250, 251):
                durum = "catch_all_risk" if catch_all else "valid_smtp_handshake"
                return SmtpDogrulamaSonucu(
                    eposta=aday,
                    dogrulama_durumu=durum,
                    catch_all_durumu=catch_all,
                    mx_sunucusu=birincil_mx,
                    denenen_adresler=denenenler,
                    detay=f"SMTP {kod}: {mesaj}",
                )
            if kod in (450, 451, 452):
                greylisted = True

        return SmtpDogrulamaSonucu(
            dogrulama_durumu="greylisted" if greylisted else "not_found",
            catch_all_durumu=catch_all,
            mx_sunucusu=birincil_mx,
            denenen_adresler=denenenler,
            detay="Hiçbir permütasyon SMTP sunucusunca doğrulanmadı.",
        )
