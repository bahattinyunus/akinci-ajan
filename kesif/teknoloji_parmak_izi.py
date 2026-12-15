"""Katman 1: HTTP başlıkları ve HTML üzerinden Wappalyzer-benzeri teknoloji yığını tespiti."""

from __future__ import annotations

import re

import httpx
from bs4 import BeautifulSoup

from semalar.istihbarat_semasi import TeknolojiParmakIziSonucu

# (Teknoloji Adı, Başlık Anahtarı (küçük harf), Regex Deseni)
BASLIK_KURALLARI: list[tuple[str, str, str]] = [
    ("Cloudflare", "server", r"cloudflare"),
    ("Cloudflare", "cf-ray", r".+"),
    ("Nginx", "server", r"nginx"),
    ("Apache", "server", r"apache"),
    ("LiteSpeed", "server", r"litespeed"),
    ("Caddy", "server", r"caddy"),
    ("Microsoft IIS", "server", r"microsoft-iis"),
    ("Vercel", "x-vercel-id", r".+"),
    ("Vercel", "server", r"vercel"),
    ("Netlify", "server", r"netlify"),
    ("Netlify", "x-nf-request-id", r".+"),
    ("Amazon CloudFront", "x-amz-cf-id", r".+"),
    ("Amazon CloudFront", "via", r"cloudfront"),
    ("Fastly", "x-fastly-request-id", r".+"),
    ("Akamai", "x-akamai-transformed", r".+"),
    ("Next.js", "x-powered-by", r"next\.js"),
    ("Express.js", "x-powered-by", r"express"),
    ("PHP", "x-powered-by", r"php"),
    ("ASP.NET", "x-powered-by", r"asp\.net"),
    ("ASP.NET", "x-aspnet-version", r".+"),
    ("FastAPI", "server", r"uvicorn"),
    ("Gunicorn", "server", r"gunicorn"),
    ("Envoy Proxy", "server", r"envoy"),
]

CDN_WAF_ISIMLERI: set[str] = {
    "Cloudflare",
    "Amazon CloudFront",
    "Fastly",
    "Akamai",
    "Vercel",
    "Netlify",
}

# (Teknoloji Adı, HTML/Script/Meta Regex Deseni)
HTML_KURALLARI: list[tuple[str, str]] = [
    ("Next.js", r"/_next/static/|__NEXT_DATA__"),
    ("Nuxt.js", r"/_nuxt/|__NUXT__"),
    ("React", r"react(?:\.production\.min)?\.js|data-reactroot|__REACT"),
    ("Vue.js", r"vue(?:\.runtime)?(?:\.min)?\.js|data-v-[0-9a-f]{6,}"),
    ("Angular", r"ng-version=|angular(?:\.min)?\.js"),
    ("Svelte", r"svelte-[a-z0-9]+|__sveltekit"),
    ("Astro", r"astro-island|generator\" content=\"Astro"),
    ("WordPress", r"/wp-content/|/wp-includes/|content=\"WordPress"),
    ("Shopify", r"cdn\.shopify\.com|Shopify\.theme"),
    ("Webflow", r"webflow\.com|data-wf-site="),
    ("Wix", r"static\.wixstatic\.com|X-Wix-"),
    ("Drupal", r"Drupal\.settings|/sites/default/files/"),
    ("Django", r"csrfmiddlewaretoken|__admin_media_prefix__"),
    ("Laravel", r"laravel_session|XSRF-TOKEN"),
    ("Tailwind CSS", r"tailwindcss|class=\"[^\"]*(?:flex|grid)\s+[^\"]*(?:px-|py-|bg-slate|text-gray)"),
    ("Bootstrap", r"bootstrap(?:\.min)?\.(?:css|js)"),
    ("jQuery", r"jquery(?:-[0-9.]+)?(?:\.min)?\.js"),
    ("Google Tag Manager", r"googletagmanager\.com/gtm\.js"),
    ("Google Analytics", r"google-analytics\.com/|gtag\('config'"),
    ("Cloudflare Insights", r"static\.cloudflareinsights\.com"),
    ("Sentry", r"browser\.sentry-cdn\.com|sentry\.io"),
    ("HubSpot", r"js\.hs-scripts\.com|hubspot"),
    ("Intercom", r"widget\.intercom\.io"),
    ("Stripe", r"js\.stripe\.com"),
    ("reCAPTCHA", r"google\.com/recaptcha|grecaptcha"),
    ("Swagger / OpenAPI", r"swagger-ui|/openapi\.json"),
    ("FastAPI", r"fastapi|swagger-ui-bundle"),
]


def parmak_izi_cikar(
    alan_adi: str,
    basliklar: dict[str, str],
    html_icerik: str,
    erisim_url: str | None = None,
    durum_kodu: int | None = None,
) -> TeknolojiParmakIziSonucu:
    """Ham HTTP başlıkları ve HTML gövdesinden teknoloji yığını çıkarır (test edilebilir saf fonksiyon)."""
    kucuk_basliklar = {k.lower(): v for k, v in basliklar.items()}
    tespitler: list[str] = []
    cdn_waf: list[str] = []

    def _ekle(hedef: list[str], deger: str) -> None:
        if deger not in hedef:
            hedef.append(deger)

    for teknoloji, anahtar, desen in BASLIK_KURALLARI:
        deger = kucuk_basliklar.get(anahtar, "")
        if deger and re.search(desen, deger, flags=re.IGNORECASE):
            _ekle(tespitler, teknoloji)
            if teknoloji in CDN_WAF_ISIMLERI:
                _ekle(cdn_waf, teknoloji)

    # Çerez (Set-Cookie) üzerinden ek sinyaller
    cerez = kucuk_basliklar.get("set-cookie", "")
    if "laravel_session" in cerez.lower():
        _ekle(tespitler, "Laravel")
    if "csrftoken" in cerez.lower():
        _ekle(tespitler, "Django")
    if "phpsessid" in cerez.lower():
        _ekle(tespitler, "PHP")
    if "__cf_bm" in cerez.lower():
        _ekle(tespitler, "Cloudflare")
        _ekle(cdn_waf, "Cloudflare")

    sayfa_basligi: str | None = None
    meta_aciklama: str | None = None

    if html_icerik:
        for teknoloji, desen in HTML_KURALLARI:
            if re.search(desen, html_icerik, flags=re.IGNORECASE):
                _ekle(tespitler, teknoloji)

        soup = BeautifulSoup(html_icerik, "html.parser")
        if soup.title and soup.title.string:
            sayfa_basligi = soup.title.string.strip()[:200]
        meta_desc = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
        if meta_desc and meta_desc.get("content"):
            meta_aciklama = str(meta_desc["content"]).strip()[:400]
        meta_gen = soup.find("meta", attrs={"name": re.compile(r"^generator$", re.I)})
        if meta_gen and meta_gen.get("content"):
            gen_deger = str(meta_gen["content"]).strip()
            if gen_deger:
                _ekle(tespitler, gen_deger.split()[0])

    return TeknolojiParmakIziSonucu(
        alan_adi=alan_adi,
        erisim_url=erisim_url,
        durum_kodu=durum_kodu,
        sunucu_bilgisi=kucuk_basliklar.get("server"),
        cdn_waf=cdn_waf,
        web_teknolojileri=tespitler,
        sayfa_basligi=sayfa_basligi,
        meta_aciklama=meta_aciklama,
    )


class TeknolojiParmakIziAnalizoru:
    """Hedef alan adına asenkron HTTP isteği atarak altyapı ve teknoloji parmak izini çıkarır."""

    def __init__(
        self,
        kullanici_ajani: str = "AkinciAjan-OSINT/1.0",
        zaman_asimi_sn: float = 12.0,
    ) -> None:
        self.kullanici_ajani = kullanici_ajani
        self.zaman_asimi_sn = zaman_asimi_sn

    async def analiz_et(self, alan_adi: str) -> TeknolojiParmakIziSonucu:
        hatalar: list[str] = []
        basliklar = {
            "User-Agent": self.kullanici_ajani,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        }

        async with httpx.AsyncClient(
            timeout=self.zaman_asimi_sn,
            follow_redirects=True,
            headers=basliklar,
            verify=True,
        ) as istemci:
            for sema in ("https", "http"):
                url = f"{sema}://{alan_adi}"
                try:
                    yanit = await istemci.get(url)
                    sonuc = parmak_izi_cikar(
                        alan_adi=alan_adi,
                        basliklar=dict(yanit.headers),
                        html_icerik=yanit.text[:250_000],
                        erisim_url=str(yanit.url),
                        durum_kodu=yanit.status_code,
                    )
                    sonuc.hatalar.extend(hatalar)
                    return sonuc
                except httpx.HTTPError as exc:
                    hatalar.append(f"HTTP parmak izi hatası ({url}): {exc}")

        return TeknolojiParmakIziSonucu(alan_adi=alan_adi, hatalar=hatalar)
