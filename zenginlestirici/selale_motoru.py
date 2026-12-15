"""Katman 2: Maliyet ve öncelik tabanlı sıralı Şelale Zenginleştirme (Waterfall) Motoru."""

from __future__ import annotations

from typing import Any

from boru_hatti.yapilandirma import SelalePolitikasi
from semalar.istihbarat_semasi import IletisimKaydi
from zenginlestirici.kaynaklar.apollo_kaynak import ApolloKaynagi
from zenginlestirici.kaynaklar.base_kaynak import BaseKaynak, KaynakSonucu
from zenginlestirici.kaynaklar.hunter_kaynak import HunterKaynagi
from zenginlestirici.smtp_dogrulayici import SmtpDogrulayici, metni_ascii_yap


class GithubOsintKaynagi(BaseKaynak):
    """GitHub commit geçmişinden kurumsal alan adına ait geliştirici e-postası eşleştirir (0.00$)."""

    kaynak_adi = "github_osint"
    maliyet_usd = 0.0

    async def zenginlestir(
        self,
        alan_adi: str,
        hedef_kisi: str | None = None,
        baglam: dict[str, Any] | None = None,
    ) -> KaynakSonucu:
        baglam = baglam or {}
        epostalar: list[str] = baglam.get("github_epostalar") or []
        kurumsal = [e for e in epostalar if e.lower().endswith(f"@{alan_adi.lower()}")]
        if not kurumsal:
            return KaynakSonucu(kaynak_adi=self.kaynak_adi, dogrulama_durumu="not_found")

        if hedef_kisi:
            parcalar = [p for p in metni_ascii_yap(hedef_kisi).split() if len(p) > 1]
            for eposta in kurumsal:
                yerel = eposta.split("@")[0].lower()
                if any(p in yerel for p in parcalar):
                    return KaynakSonucu(
                        bulundu=True,
                        eposta=eposta,
                        dogrulama_durumu="github_commit_verified",
                        kaynak_adi=self.kaynak_adi,
                        harcanan_maliyet_usd=0.0,
                    )

        # Hedef kişi eşleşmezse ama kişi verilmemişse ilk kurumsal mühendislik adresini döndür
        if not hedef_kisi:
            return KaynakSonucu(
                bulundu=True,
                eposta=kurumsal[0],
                dogrulama_durumu="github_org_commit_email",
                kaynak_adi=self.kaynak_adi,
                harcanan_maliyet_usd=0.0,
            )

        return KaynakSonucu(kaynak_adi=self.kaynak_adi, dogrulama_durumu="not_found")


class SmtpPermutasyonKaynagi(BaseKaynak):
    """Ücretsiz SMTP permütasyon ve Catch-All doğrulama kaynağı (0.00$)."""

    kaynak_adi = "smtp_permutasyon"
    maliyet_usd = 0.0

    def __init__(self, dogrulayici: SmtpDogrulayici) -> None:
        self.dogrulayici = dogrulayici

    async def zenginlestir(
        self,
        alan_adi: str,
        hedef_kisi: str | None = None,
        baglam: dict[str, Any] | None = None,
    ) -> KaynakSonucu:
        baglam = baglam or {}
        mx_kayitlari: list[str] = baglam.get("mx_kayitlari") or []
        sonuc = await self.dogrulayici.dogrula(
            alan_adi=alan_adi,
            hedef_kisi=hedef_kisi,
            mx_kayitlari=mx_kayitlari,
        )
        return KaynakSonucu(
            bulundu=bool(sonuc.eposta),
            eposta=sonuc.eposta,
            dogrulama_durumu=sonuc.dogrulama_durumu,
            kaynak_adi=self.kaynak_adi,
            harcanan_maliyet_usd=0.0,
            catch_all_durumu=sonuc.catch_all_durumu,
            ek_veri={"mx": sonuc.mx_sunucusu, "denenenler": sonuc.denenen_adresler},
        )


class SelaleMotoru:
    """Maliyet bütçesini aşmadan kaynakları sırayla deneyen şelale zenginleştirme çekirdeği."""

    def __init__(
        self,
        politika: SelalePolitikasi,
        kaynak_kayitlari: dict[str, BaseKaynak] | None = None,
    ) -> None:
        self.politika = politika
        if kaynak_kayitlari is not None:
            self.kaynaklar = kaynak_kayitlari
        else:
            smtp_dogrulayici = SmtpDogrulayici(
                zaman_asimi_sn=politika.smtp_zaman_asimi_sn,
                dakikalik_limit=politika.smtp_dakikalik_limit,
                catch_all_atla=politika.catch_all_alan_adlarini_atla,
            )
            self.kaynaklar = {
                "github_osint": GithubOsintKaynagi(),
                "smtp_permutasyon": SmtpPermutasyonKaynagi(smtp_dogrulayici),
                "hunter_io": HunterKaynagi(),
                "apollo_io": ApolloKaynagi(),
            }

    async def calistir(
        self,
        alan_adi: str,
        hedef_kisi: str | None = None,
        baglam: dict[str, Any] | None = None,
    ) -> tuple[IletisimKaydi, bool | None]:
        """Şelale adımlarını sırayla çalıştırır; iletişim kaydını ve Catch-All bilgisini döner."""
        toplam_maliyet = 0.0
        denenenler: list[str] = []
        catch_all_durumu: bool | None = None
        son_durum = "not_found"

        for adim in self.politika.adimlar:
            if not adim.aktif:
                continue

            kaynak = self.kaynaklar.get(adim.kaynak)
            if kaynak is None or not kaynak.aktif_mi():
                continue

            # Maliyet sınırı kontrolü: Bu adımı çalıştırmak bütçeyi aşacaksa atla
            if toplam_maliyet + adim.maliyet_usd > self.politika.satir_basi_maksimum_maliyet_usd + 1e-9:
                continue

            denenenler.append(adim.kaynak)
            sonuc = await kaynak.zenginlestir(
                alan_adi=alan_adi,
                hedef_kisi=hedef_kisi,
                baglam=baglam,
            )

            toplam_maliyet = round(toplam_maliyet + sonuc.harcanan_maliyet_usd, 6)
            if sonuc.catch_all_durumu is not None:
                catch_all_durumu = sonuc.catch_all_durumu
            son_durum = sonuc.dogrulama_durumu

            if sonuc.bulundu and sonuc.eposta:
                return (
                    IletisimKaydi(
                        hedef_kisi=hedef_kisi,
                        eposta=sonuc.eposta,
                        dogrulama_durumu=sonuc.dogrulama_durumu,
                        bulunan_kaynak=sonuc.kaynak_adi,
                        harcanan_maliyet_usd=toplam_maliyet,
                        denenen_kaynaklar=denenenler,
                    ),
                    catch_all_durumu,
                )

        return (
            IletisimKaydi(
                hedef_kisi=hedef_kisi,
                eposta=None,
                dogrulama_durumu=son_durum,
                bulunan_kaynak=None,
                harcanan_maliyet_usd=toplam_maliyet,
                denenen_kaynaklar=denenenler,
            ),
            catch_all_durumu,
        )
