"""Katman 2/3: Kurumsal GitHub organizasyonları, bağımlılıklar ve commit OSINT tarayıcısı."""

from __future__ import annotations

import base64
import json
import os
import re
import tomllib
from collections import Counter
from datetime import datetime, timedelta, timezone

import httpx

from semalar.istihbarat_semasi import GithubIstihbaratSonucu

BAGIMLILIK_DOSYALARI: tuple[str, ...] = (
    "requirements.txt",
    "pyproject.toml",
    "package.json",
    "Cargo.toml",
    "CMakeLists.txt",
)


def bagimlilik_dosyasi_ayristir(dosya_adi: str, icerik: str) -> list[str]:
    """requirements.txt, package.json, Cargo.toml, pyproject.toml veya CMakeLists.txt içinden paket çıkarır."""
    bulunanlar: list[str] = []
    ad = dosya_adi.lower()

    if ad == "requirements.txt":
        for satir in icerik.splitlines():
            temiz = satir.split("#")[0].strip()
            if not temiz or temiz.startswith("-"):
                continue
            paket = re.split(r"[=<>!~;\[\s]", temiz)[0].strip()
            if paket:
                bulunanlar.append(paket)

    elif ad == "package.json":
        try:
            veri = json.loads(icerik)
            for bolum in ("dependencies", "devDependencies"):
                if isinstance(veri.get(bolum), dict):
                    bulunanlar.extend(list(veri[bolum].keys()))
        except json.JSONDecodeError:
            pass

    elif ad == "cargo.toml":
        icinde = False
        for satir in icerik.splitlines():
            s = satir.strip()
            if s.startswith("["):
                icinde = "dependencies" in s.lower()
                continue
            if icinde and "=" in s and not s.startswith("#"):
                paket = s.split("=")[0].strip().strip('"')
                if paket:
                    bulunanlar.append(paket)

    elif ad == "pyproject.toml":
        try:
            veri = tomllib.loads(icerik)
            proje_bag = veri.get("project", {}).get("dependencies", [])
            for d in proje_bag:
                paket = re.split(r"[=<>!~;\[\s]", str(d))[0].strip()
                if paket:
                    bulunanlar.append(paket)
            poetry_bag = veri.get("tool", {}).get("poetry", {}).get("dependencies", {})
            if isinstance(poetry_bag, dict):
                for paket in poetry_bag.keys():
                    if paket.lower() != "python":
                        bulunanlar.append(paket)
        except tomllib.TOMLDecodeError:
            pass

    elif ad == "cmakelists.txt":
        for eslesme in re.findall(r"find_package\(\s*([A-Za-z0-9_+-]+)", icerik, flags=re.I):
            bulunanlar.append(eslesme)

    return list(dict.fromkeys(bulunanlar))[:25]


class GithubIstihbaratAjani:
    """Hedef kurumun GitHub organizasyonunu, dillerini, bağımlılıklarını ve commit e-postalarını tarar."""

    API_TABAN = "https://api.github.com"

    def __init__(
        self,
        github_token: str | None = None,
        kullanici_ajani: str = "AkinciAjan-OSINT/1.0",
        zaman_asimi_sn: float = 12.0,
    ) -> None:
        self.token = github_token if github_token is not None else os.getenv("GITHUB_TOKEN", "")
        self.kullanici_ajani = kullanici_ajani
        self.zaman_asimi_sn = zaman_asimi_sn

    def _basliklar(self) -> dict[str, str]:
        basliklar = {
            "Accept": "application/vnd.github+json",
            "User-Agent": self.kullanici_ajani,
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token and self.token.strip():
            basliklar["Authorization"] = f"Bearer {self.token.strip()}"
        return basliklar

    def _aday_org_isimleri(self, alan_adi: str, github_org: str | None) -> list[str]:
        adaylar: list[str] = []
        if github_org and github_org.strip():
            temiz = github_org.strip().rstrip("/").split("/")[-1]
            adaylar.append(temiz)
        kok = alan_adi.split(".")[0].lower()
        for varyant in (kok, kok.replace("-", ""), kok.replace("_", "-")):
            if varyant and varyant not in adaylar:
                adaylar.append(varyant)
        return adaylar

    async def _org_bul(
        self, istemci: httpx.AsyncClient, alan_adi: str, github_org: str | None
    ) -> dict | None:
        for aday in self._aday_org_isimleri(alan_adi, github_org):
            try:
                yanit = await istemci.get(f"{self.API_TABAN}/orgs/{aday}")
                if yanit.status_code == 200:
                    return yanit.json()
            except httpx.HTTPError:
                continue
        return None

    async def _repo_bagimliliklari_tara(
        self, istemci: httpx.AsyncClient, tam_ad: str
    ) -> list[str]:
        bulunanlar: list[str] = []
        for dosya in BAGIMLILIK_DOSYALARI:
            try:
                yanit = await istemci.get(f"{self.API_TABAN}/repos/{tam_ad}/contents/{dosya}")
                if yanit.status_code != 200:
                    continue
                veri = yanit.json()
                if veri.get("encoding") == "base64" and veri.get("content"):
                    icerik = base64.b64decode(veri["content"]).decode("utf-8", errors="ignore")
                    bulunanlar.extend(bagimlilik_dosyasi_ayristir(dosya, icerik))
            except (httpx.HTTPError, ValueError):
                continue
        return bulunanlar

    async def _repo_commit_osint(
        self, istemci: httpx.AsyncClient, tam_ad: str
    ) -> tuple[list[str], list[str]]:
        epostalar: list[str] = []
        katkicilar: list[str] = []
        try:
            yanit = await istemci.get(
                f"{self.API_TABAN}/repos/{tam_ad}/commits", params={"per_page": 10}
            )
            if yanit.status_code != 200:
                return epostalar, katkicilar
            for commit in yanit.json():
                yazar = (commit.get("commit") or {}).get("author") or {}
                eposta = (yazar.get("email") or "").strip().lower()
                ad = (yazar.get("name") or "").strip()
                if eposta and "noreply" not in eposta and "@" in eposta:
                    epostalar.append(eposta)
                if ad and "[bot]" not in ad.lower():
                    katkicilar.append(ad)
        except httpx.HTTPError:
            pass
        return epostalar, katkicilar

    async def analiz_et(
        self,
        alan_adi: str,
        github_org: str | None = None,
    ) -> GithubIstihbaratSonucu:
        """Kurumun GitHub organizasyonunu, baskın dillerini, bağımlılıklarını ve commit sinyallerini çıkarır."""
        hatalar: list[str] = []
        async with httpx.AsyncClient(
            timeout=self.zaman_asimi_sn, headers=self._basliklar()
        ) as istemci:
            org_veri = await self._org_bul(istemci, alan_adi, github_org)
            if not org_veri:
                return GithubIstihbaratSonucu(hatalar=hatalar)

            org_login = org_veri.get("login", "")
            org_url = org_veri.get("html_url") or f"https://github.com/{org_login}"

            try:
                repo_yanit = await istemci.get(
                    f"{self.API_TABAN}/orgs/{org_login}/repos",
                    params={"sort": "pushed", "direction": "desc", "per_page": 15},
                )
                repolar = repo_yanit.json() if repo_yanit.status_code == 200 else []
            except httpx.HTTPError as exc:
                hatalar.append(f"GitHub depo listesi hatası: {exc}")
                repolar = []

            doksan_gun_once = datetime.now(timezone.utc) - timedelta(days=90)
            dil_sayaci: Counter[str] = Counter()
            aktif_repo_sayisi = 0

            for repo in repolar:
                if repo.get("fork"):
                    continue
                dil = repo.get("language")
                if dil:
                    dil_sayaci[dil] += 1
                pushed = repo.get("pushed_at")
                if pushed:
                    try:
                        tarih = datetime.fromisoformat(pushed.replace("Z", "+00:00"))
                        if tarih >= doksan_gun_once:
                            aktif_repo_sayisi += 1
                    except ValueError:
                        pass

            # En güncel 3 açık depoda bağımlılık ve commit OSINT taraması (rate-limit dostu)
            en_aktif_repolar = [r.get("full_name") for r in repolar if not r.get("fork")][:3]
            tum_bagimliliklar: list[str] = []
            tum_epostalar: list[str] = []
            tum_katkicilar: list[str] = []

            for tam_ad in en_aktif_repolar:
                if not tam_ad:
                    continue
                bagimliliklar = await self._repo_bagimliliklari_tara(istemci, tam_ad)
                epostalar, katkicilar = await self._repo_commit_osint(istemci, tam_ad)
                tum_bagimliliklar.extend(bagimliliklar)
                tum_epostalar.extend(epostalar)
                tum_katkicilar.extend(katkicilar)

            return GithubIstihbaratSonucu(
                organizasyon_adi=org_login,
                organizasyon_url=org_url,
                aciklama=org_veri.get("description"),
                toplam_acik_repo=int(org_veri.get("public_repos") or len(repolar)),
                son_90_gun_aktif_repo=aktif_repo_sayisi,
                baskin_diller=[dil for dil, _ in dil_sayaci.most_common(6)],
                bagimliliklar=list(dict.fromkeys(tum_bagimliliklar))[:20],
                katki_saglayan_epostalar=list(dict.fromkeys(tum_epostalar))[:20],
                cekirdek_katkicilar=list(dict.fromkeys(tum_katkicilar))[:10],
                hatalar=hatalar,
            )
