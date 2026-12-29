
# 🦅 akinci-ajan

> *“İnsan bu dünyaya ilim ve dua vasıtasıyla tekemmül etmek için gelmiştir.”*  
> — **Bediüzzaman Said Nursî**

**akinci-ajan**, hedef kurumların, alan adlarının ve açık kaynak ekosistemlerinin dijital izlerini otonom olarak süren; dağınık web verilerini maliyet duyarlı **Şelale Zenginleştirme (Waterfall Enrichment)** ve **Yerel Yapay Zekâ Ajanları (Agentic OSINT)** ile yapılandırılmış teknik ve ticari istihbarata dönüştüren açık kaynaklı bir veri mühendisliği motorudur.

> *"Yüzeydeki statik ve bayat veritabanlarıyla yetinme; canlı sahaya sız, sinyali kaynağında yakala ve ham bilgiyi rafine istihbarata dönüştür."*

[![Lisans: MIT](https://img.shields.io/badge/Lisans-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Yerel LLM](https://img.shields.io/badge/LLM-Ollama%20%7C%20vLLM%20%7C%20OpenAI-00A67E.svg)](#)
[![Kazıma Motoru](https://img.shields.io/badge/Crawler-Crawl4AI%20%2B%20Playwright-orange.svg)](#)
[![Durum](https://img.shields.io/badge/Mimari-Asenkron%20%7C%20Mod%C3%BCler-success.svg)](#)

---

## 📑 İçindekiler

1. [Vizyon ve Temel Felsefe](#-vizyon-ve-temel-felsefe)
2. [Kapalı Kutu Araçlara Karşı Mimari Üstünlük](#-kapalı-kutu-araçlara-karşı-mimari-üstünlük)
3. [4 Katmanlı Akın Mimarisi](#-4-katmanlı-akın-mimarisi)
4. [Gücünü Aldığı Açık Kaynak Ekosistem](#-gücünü-aldığı-açık-kaynak-ekosistem)
5. [Çekirdek Modüller ve Teknik Derinlik](#-çekirdek-modüller-ve-teknik-derinlik)
6. [Proje Dizin Yapısı](#-proje-dizin-yapısı)
7. [Kurulum ve Ortam Hazırlığı](#-kurulum-ve-ortam-hazırlığı)
8. [Yapılandırma Rehberi (yapilandirma.yaml)](#-yapılandırma-rehberi-yapilandirmayaml)
9. [Kullanım Senaryoları ve CLI Komutları](#-kullanım-senaryoları-ve-cli-komutları)
10. [Çıktı Veri Şeması ve Skorlama Mantığı](#-çıktı-veri-şeması-ve-skorlama-mantığı)
11. [Performans, Rate-Limit ve Anti-Bot Stratejileri](#-performans-rate-limit-ve-anti-bot-stratejileri)
12. [Geliştirme Yol Haritası (Roadmap)](#-geliştirme-yol-haritası-roadmap)
13. [Katkıda Bulunma](#-katkıda-bulunma)
14. [Yasal Uyarı ve Etik İlkeler](#-yasal-uyarı-ve-etik-ilkeler)

---

## 🎯 Vizyon ve Temel Felsefe

Modern B2B büyüme (Go-To-Market), teknik işe alım, yatırımcı araştırması ve pazar istihbaratı süreçleri uzun süredir **kapalı kutu veri komisyoncuları** ve **kredi sömürüsüne dayalı SaaS platformları** tarafından domine edilmektedir. Bu araçlar kullanıcıları hem satır başına hem de yapay zekâ aksiyonu başına katlanan maliyetlere hapsederken, sundukları verilerin büyük çoğunluğu aylar öncesinden kalma statik listelerden oluşur.

**akinci-ajan**, GTM ve istihbarat mühendisliğini bir **sistem mühendisliği problemi** olarak ele alır ve şu beş temel ilke üzerine inşa edilmiştir:

1. **Sıfır Kredi Kilidi (Zero Credit Lock-in):** Hiçbir platforma aylık abonelik veya işlem başına yapay kredi ödemezsiniz. Yerel GPU üzerinde çalışan açık kaynaklı modellerle (`Ollama`, `vLLM`) sıfır çıkarım maliyetiyle çalışabilir, isterseniz kendi bulut API anahtarlarınızı takabilirsiniz.
2. **Maliyet Duyarlı Şelale (Cost-Aware Waterfall):** Bir veriyi bulmak için doğrudan en pahalı API'ye gitmez. Önce maliyeti `0.00$` olan OSINT kaynaklarını (DNS/MX kayıtları, SMTP el sıkışması, GitHub açık kaynak depoları, web arşivleri) tüketir; yalnızca eksik kalan sinyaller için üst katmandaki ücretli sağlayıcılara geçer.
3. **Canlı Sahadan Sinyal Toplama (Live Signal Intelligence):** Statik veritabanları yerine hedefin *o an* yayında olan web mimarisini, kariyer ilanlarını, teknik dokümantasyonlarını, sürüm notlarını ve açık kaynak commit geçmişini canlı okur.
4. **Deterministik Çıktı ve Katı Şema:** Yapay zekâ ajanlarının serbest metin halüsinasyonlarını engellemek için tüm web kazıma ve analiz çıktıları **Pydantic v2** tabanlı katı JSON şemalarına zorlanır.
5. **Tam Veri Egemenliği (Data Sovereignty):** Taranan hedef listeleri, çıkarılan teknik analizler ve iletişim taslakları üçüncü taraf bulut sunucularında saklanmaz; doğrudan kendi yerel diskinize (`Parquet`, `CSV`, `SQLite`) veya kurum içi veritabanınıza (`PostgreSQL`) yazılır.

---

## ⚔️ Kapalı Kutu Araçlara Karşı Mimari Üstünlük

| Özellik / Boyut | Geleneksel B2B Veritabanları | Kapalı Kutu AI Tablo Araçları | **akinci-ajan (Açık Kaynak)** |
| :--- | :--- | :--- | :--- |
| **Veri Tazeliği** | Statik (3–12 ay gecikmeli güncellemeler) | Karma (Statik DB + sınırlı web tarama) | **%100 Canlı (Anlık web, DNS ve kod taraması)** |
| **Maliyet Modeli** | Yüksek yıllık lisans + koltuk başı ücret | Çift kredi kesintisi (Veri + Ajan aksiyonu) | **Yerel GPU ile sıfır çıkarım maliyeti** |
| **E-Posta Keşfi** | Hazır liste (yüksek bounce / geri dönme oranı) | Ücretli sağlayıcı şelalesi | **Ücretsiz SMTP Permütasyon + GitHub OSINT + API Yedeği** |
| **Teknik Derinlik** | Genel sektör etiketi ("Yazılım", "Bilişim") | Yüzeysel web özeti | **Mimari parmak izi, repo dilleri, Ar-Ge ilan analizi** |
| **Genişletilebilirlik** | Yok (Kapalı sistem) | Sadece sunulan entegrasyonlar | **Tam modüler Python sınıfları ve özel OSINT betikleri** |
| **Veri Gizliliği** | Sorgular platform sunucularında loglanır | Tüm tablolar ve promptlar bulutta tutulur | **Tamamen kendi sunucunuzda / lokal makinenizde** |

---

## 🏗️ 4 Katmanlı Akın Mimarisi

**akinci-ajan**, her bir hedef satırı dört aşamalı asenkron bir istihbarat hattından geçirir. Her katman bir sonraki katmana zenginleştirilmiş bağlam aktarır:

```text
          [ GİRDİ: Alan Adı (Domain) / Kurum Adı / Hedef Kişi / GitHub Org ]
                                          │
                                          ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│ KATMAN 1: Keşif ve Altyapı Parmak İzi (Recon & Infrastructure Fingerprinting)     │
│  • DNS (A, MX, TXT, SPF, DMARC) ve WHOIS Çözümleme                               │
│  • HTTP Header, CDN, WAF, Bulut Sağlayıcı ve Teknoloji Yığını Tespiti            │
└─────────────────────────────────────────┬────────────────────────────────────────┘
                                          │
                                          ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│ KATMAN 2: Maliyet Duyarlı Şelale Zenginleştirme (Cost-Aware Waterfall)           │
│  [1. GitHub Commit OSINT] ──▶ [2. SMTP Permütasyon Testi] ──▶ [3. Harici API]   │
│         (0.00$)                       (0.00$)                  (Yalnızca Eksikse)│
└─────────────────────────────────────────┬────────────────────────────────────────┘
                                          │
                                          ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│ KATMAN 3: Otonom Web & Doküman Kazıma Ajanı (Agentic Crawler & Extractor)        │
│  • Crawl4AI Headless Tarama (Ana Sayfa + Hakkımızda + Kariyer + Blog/Docs)       │
│  • Gürültü Temizleme (HTML -> Saf Markdown) + Yerel LLM Yapısal Çıkarımı         │
└─────────────────────────────────────────┬────────────────────────────────────────┘
                                          │
                                          ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│ KATMAN 4: Sinyal Sentezi, Skorlama ve Erişim Üretimi (Synthesis & Outreach)      │
│  • Kriter Bazlı Teknik Uyum Skorlaması (0 - 100 Puan)                            │
│  • Şablonsuz, Doğrudan Teknik Bulgulara Dayalı Erişim Taslağı Üretimi            │
└─────────────────────────────────────────┬────────────────────────────────────────┘
                                          │
                                          ▼
          [ ÇIKTI: JSON / Parquet / CSV / PostgreSQL / NocoDB / Webhook ]
```

---

## 🧰 Gücünü Aldığı Açık Kaynak Ekosistem

**akinci-ajan**, açık kaynak dünyasının kendi alanında kendini kanıtlamış en güçlü projelerini tek bir asenkron orkestrasyon çekirdeğinde birleştirir:

| Katman | Açık Kaynak Teknoloji | Mimari Rolü ve Sağladığı Avantaj |
| :--- | :--- | :--- |
| **Web Kazıma** | `unclecode/crawl4ai` + `Playwright` | JavaScript tabanlı SPA siteleri render eder, reklam/navigasyon gürültüsünü ayıklar ve LLM bağlam penceresini şişirmeden temiz Markdown üretir. |
| **Yerel Çıkarım (LLM)** | `ollama/ollama` / `vllm` (`Qwen2.5`, `Llama-3.1`) | Harici token ücreti ödemeden yerel GPU donanımında yüksek hızlı veri çıkarımı ve metin sentezi sağlar. |
| **Yapısal Çıktı** | `Pydantic v2` + `Instructor` | Dil modelinin çıktılarını kesin tipli veri modellerine kilitler; şema ihlallerinde otomatik doğrulama döngüsü çalıştırır. |
| **Ağ ve DNS Keşfi** | `dnspython` + `httpx` | Asenkron MX kaydı sorgulama, SPF/DMARC üzerinden kullanılan e-posta altyapısını (Google Workspace, M365 vb.) tespit etme. |
| **Altyapı Parmak İzi** | `Wappalyzer` Açık Kaynak Kuralları | Hedef alan adının kullandığı backend/frontend teknolojilerini, sunucu başlıklarını ve analitik araçlarını çıkarır. |
| **Asenkron Kuyruk** | `asyncio` + `tenacity` + `rich` | Alan adı bazlı hız sınırlaması (rate-limiting), üstel geri çekilme (exponential backoff) ve canlı terminal telemetrisi sunar. |
| **Görsel Tablo (Opsiyonel)** | `nocodb/nocodb` & `n8n-io/n8n` | Komut satırı yerine tarayıcı üzerinden Excel/Airtable benzeri canlı tablo yönetimi ve webhook tetikleme altyapısı sağlar. |

---

## 🔬 Çekirdek Modüller ve Teknik Derinlik

### 1. Ücretsiz SMTP Permütasyon ve MX Doğrulayıcı (`smtp_dogrulayici.py`)
Ücretli e-posta bulucu API'lere gitmeden önce hedef kişinin adı, soyadı ve kurum alan adından en olası kurumsal formatları (`ad.soyad@`, `a.soyad@`, `ad@`, `ad_soyad@`) üretir.
* Hedef alan adının MX sunucularını çözer.
* Sunucunun **Catch-All (Accept-All)** yapılandırmasına sahip olup olmadığını rastgele bir adres test ederek tespit eder (yanlış pozitifleri önler).
* `RCPT TO` seviyesinde SMTP el sıkışması yaparak geçerli adresi sıfır maliyetle doğrular.

### 2. GitHub & Açık Kaynak İstihbarat Modülü (`github_istihbarat.py`)
Teknoloji ve Ar-Ge odaklı şirketler için en temiz istihbarat kaynağı kendi açık kaynak depolarıdır.
* Hedef kurumun GitHub organizasyonunu ve halka açık depolarını tarar.
* En aktif kullanılan programlama dillerini, son 90 gündeki commit frekansını ve bağımlılık dosyalarını (`requirements.txt`, `Cargo.toml`, `package.json`, `CMakeLists.txt`) analiz eder.
* Açık kaynak katkısı yapan çekirdek mühendislik ekibinin kamuya açık profillerini haritalar.

### 3. Çok Sayfalı Otonom Web Keşif Ajanı (`kesif_ajani.py`)
Sadece ana sayfaya bakıp yüzeysel özet çıkarmaz; hedef alan adındaki iç bağlantıları (internal links) akıllı filtreleme ile takip eder:
* **Öncelikli Hedef Rotalar:** `/hakkimizda` (`/about`), `/kariyer` (`/careers`, `/jobs`), `/urunler` (`/products`), `/teknoloji` (`/technology`), `/blog` ve `/docs`.
* **Kariyer İlanı Madenciliği:** Şirketin açık iş ilanlarındaki teknik gereksinimleri okuyarak içeride hangi projelerin büyüdüğünü veya hangi altyapı geçişlerinin (örneğin *monolith -> mikroservis* veya *bulut -> edge AI*) yapıldığını tespit eder.

### 4. Bağlam Duyarlı Sentez ve Erişim Üretici (`sentez_ajani.py`)
Toplanan tüm teknik sinyalleri birleştirerek hedef kişiye özel iletişim taslağı oluşturur:
* *"Şirketinizin yenilikçi çözümlerini inceledim"* gibi klişe yapay zekâ kalıpları yasaklanmıştır.
* Doğrudan somut bir teknik sinyale referans verir (örneğin: *"Kariyer sayfanızda ROS2 ve C++20 tabanlı otonom navigasyon ekibinizi büyüttüğünüzü ve GitHub üzerindeki açık kaynak simülasyon deponuzu inceledim..."*).

---

## 📂 Proje Dizin Yapısı

```text
akinci-ajan/
├── ajanlar/
│   ├── __init__.py
│   ├── kesif_ajani.py          # Crawl4AI / httpx + LLM tabanlı çok sayfalı otonom web analizörü
│   ├── github_istihbarat.py    # Kurumsal GitHub organizasyonları ve bağımlılık tarayıcısı
│   ├── llm_istemcisi.py        # Ollama, OpenAI ve Anthropic uyumlu Pydantic v2 LLM istemcisi
│   └── sentez_ajani.py         # Teknik sinyalleri skora ve erişim metnine dönüştüren ajan
├── zenginlestirici/
│   ├── __init__.py
│   ├── selale_motoru.py        # Maliyet ve öncelik tabanlı sıralı veri zenginleştirme çekirdeği
│   ├── smtp_dogrulayici.py     # MX çözümleme, Catch-All tespiti ve SMTP el sıkışma motoru
│   └── kaynaklar/
│       ├── base_kaynak.py      # Tüm veri sağlayıcılar için soyut temel sınıf (ABC)
│       ├── hunter_kaynak.py    # Hunter.io yedek API bağdaştırıcısı
│       └── apollo_kaynak.py    # Apollo.io yedek API bağdaştırıcısı
├── kesif/
│   ├── __init__.py
│   ├── dns_analiz.py           # MX, TXT (SPF/DMARC) ve e-posta altyapı tespiti
│   └── teknoloji_parmak_izi.py # HTTP başlıkları ve HTML üzerinden teknoloji yığını çıkarımı
├── boru_hatti/
│   ├── __init__.py
│   ├── orkestrator.py          # Asenkron görev yöneticisi, semafor ve hata toleransı
│   ├── disa_aktarici.py        # CSV, Parquet, JSONL, SQLite ve Webhook aktarıcıları
│   ├── yapilandirma.py         # YAML ve .env yapılandırma doğrulayıcısı
│   └── api_sunucu.py           # n8n/Make entegrasyonları için FastAPI mikroservisi
├── semalar/
│   ├── __init__.py
│   └── istihbarat_semasi.py    # Pydantic v2 veri doğrulama modelleri
├── testler/
│   ├── test_selale.py
│   ├── test_smtp.py
│   └── test_kesif_ve_ajanlar.py
├── veri/
│   └── ornek_hedefler.csv      # Örnek giriş veri seti
├── yapilandirma.yaml           # Şelale sırası, model seçimi ve istihbarat soruları
├── .env.example                # Opsiyonel harici API anahtarları şablonu
├── requirements.txt            # Python bağımlılık listesi
├── LICENSE                     # MIT Lisansı
└── README.md
```

---

## ⚙️ Kurulum ve Ortam Hazırlığı

### Ön Gereksinimler
* **Python:** `3.11` veya üzeri
* **Donanım (Yerel LLM için):** Minimum 8 GB VRAM'e sahip NVIDIA GPU (veya Apple Silicon Mac) önerilir. Donanım yetersizse yapılandırmadan bulut API sağlayıcılarına geçilebilir.

### Adım Adım Kurulum

```bash
# 1. Depoyu klonlayın
git clone https://github.com/bahattinyunus/akinci-ajan.git
cd akinci-ajan

# 2. Sanal ortam oluşturun ve etkinleştirin
python -m venv venv
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate         # Windows PowerShell / CMD

# 3. Temel bağımlılıkları yükleyin
pip install --upgrade pip
pip install -r requirements.txt

# 4. Crawl4AI ve Playwright headless tarayıcı bileşenlerini kurun
crawl4ai-setup
playwright install chromium

# 5. Çevre değişkenleri dosyasını oluşturun
cp .env.example .env
```

### Yerel LLM Kurulumu (Sıfır Maliyetli Çalışma İçin)

```bash
# Ollama kuruluysa önerilen yapısal çıkarım modellerinden birini indirin:
ollama pull qwen2.5:14b         # Yüksek doğruluklu JSON ve Türkçe/İngilizce analiz için önerilen
# veya daha hafif donanımlar için:
ollama pull qwen2.5:7b
```

---

## 🔧 Yapılandırma Rehberi (`yapilandirma.yaml`)

Tüm şelale kuralları, maliyet limitleri ve ajanın hedef sitelerde arayacağı özel istihbarat soruları tek bir YAML dosyasından yönetilir:

```yaml
genel:
  es_zamanli_hedef_sayisi: 5
  alan_adi_bekleme_suresi_sn: 2.0
  kullanici_ajani: "AkinciAjan-OSINT/1.0 (+https://github.com/bahattinyunus/akinci-ajan)"

selale_politikasi:
  satir_basi_maksimum_maliyet_usd: 0.02
  catch_all_alan_adlarini_atla: true
  adimlar:
    - kaynak: "github_osint"
      aktif: true
      maliyet_usd: 0.0
    - kaynak: "smtp_permutasyon"
      aktif: true
      maliyet_usd: 0.0
    - kaynak: "hunter_io"
      aktif: false               # .env içinde HUNTER_API_KEY tanımlıysa true yapın
      maliyet_usd: 0.01
    - kaynak: "apollo_io"
      aktif: false
      maliyet_usd: 0.02

kesif_ajani:
  saglayici: "ollama"            # Seçenekler: ollama, openai, anthropic
  model: "qwen2.5:14b"
  base_url: "http://localhost:11434/v1"
  sicaklik: 0.1                  # Deterministik çıkarım için düşük sıcaklık
  maksimum_sayfa_derinligi: 4
  oncelikli_yollar:
    - "/about"
    - "/hakkimizda"
    - "/careers"
    - "/kariyer"
    - "/technology"
    - "/products"
  istihbarat_sorulari:
    - "Kurumun geliştirdiği temel ürünler ve uzmanlaştığı mühendislik alanları nelerdir?"
    - "Açık iş ilanlarında veya teknik sayfalarda hangi yazılım dilleri, donanımlar ve altyapılar geçiyor?"
    - "Aktif bir Ar-Ge yatırımı, yeni ürün lansmanı veya büyüme sinyali mevcut mu?"

sentez_ve_skorlama:
  hedef_kriterler:
    - "Otonom sistemler, gömülü yazılım, yapay zekâ veya savunma/havacılık teknolojileri geliştiriyor olması"
    - "Aktif mühendislik ekibi büyütme sinyali (açık teknik ilanlar) bulunması"
  erisim_metni_uret: true
  erisim_dili: "tr"
  maksimum_kelime: 90
```

---

## 💻 Kullanım Senaryoları ve CLI Komutları

### 1. Standart Toplu Tarama (CSV -> Zenginleştirilmiş CSV)
`veri/ornek_hedefler.csv` dosyasında en az `alan_adi` sütununun bulunması yeterlidir (`kurum_adi` ve `hedef_kisi` sütunları opsiyoneldir):

```bash
python -m boru_hatti.orkestrator \
  --girdi veri/ornek_hedefler.csv \
  --cikti veri/istihbarat_raporu.csv \
  --es-zamanlilik 5
```

### 2. Tekil Alan Adı Üzerinde Hızlı Derin Keşif (CLI Test Modu)
Bir listeyi beklemeksizin tek bir hedef şirket üzerinde tüm katmanları anlık çalıştırmak için:

```bash
python -m boru_hatti.orkestrator \
  --tekil-alan-adi "ornekteknoloji.com.tr" \
  --hedef-kisi "Mehmet Kaya" \
  --cikti-formati json
```

### 3. Yalnızca Ücretsiz OSINT Katmanlarını Çalıştırma (Sıfır API Modu)
Harici hiçbir ücretli API anahtarı kullanmadan sadece DNS, SMTP permütasyon, GitHub OSINT ve yerel LLM ajanını çalıştırmak için:

```bash
python -m boru_hatti.orkestrator \
  --girdi veri/hedefler.csv \
  --cikti veri/osint_raporu.parquet \
  --sadece-ucretsiz
```

---

## 📊 Çıktı Veri Şeması ve Skorlama Mantığı

**akinci-ajan**, her bir hedef için aşağıdaki doğrulanmış JSON yapısını üretir (CSV çıktısında iç içe alanlar düzleştirilir):

```json
{
  "kurum_adi": "Anka Otonom Sistemler A.Ş.",
  "alan_adi": "ankaotonom.com.tr",
  "tarama_zamani": "2026-12-15T15:30:00Z",
  "altyapi_istihbarati": {
    "eposta_saglayici": "Google Workspace (aspmx.l.google.com)",
    "catch_all_durumu": false,
    "web_teknolojileri": ["Cloudflare", "Next.js", "FastAPI", "Docker"],
    "github_organizasyonu": "https://github.com/anka-otonom",
    "github_baskin_diller": ["C++", "Python", "CUDA"]
  },
  "iletisim_kaydi": {
    "hedef_kisi": "Mehmet Kaya",
    "eposta": "mehmet.kaya@ankaotonom.com.tr",
    "dogrulama_durumu": "valid_smtp_handshake",
    "bulunan_kaynak": "smtp_permutasyon",
    "harcanan_maliyet_usd": 0.0
  },
  "ajan_analizi": {
    "ozet": "İnsansız hava ve kara araçları için gerçek zamanlı görüntü işleme ve uçtan uca otonomi yazılımları geliştiren Ar-Ge firması.",
    "tespit_edilen_teknoloji_yigini": ["ROS2", "C++20", "TensorRT", "NVIDIA Jetson", "Linux RTOS"],
    "acik_teknik_pozisyonlar": [
      "Kıdemli Gömülü Yazılım Mühendisi (C++/RTOS)",
      "Bilgisayarlı Görü ve Edge-AI Mühendisi"
    ],
    "aktif_arge_sinyali": true,
    "uyum_skoru": 94,
    "skor_gerekcesi": "Doğrudan Edge-AI ve otonom sistemler üzerine çalışıyor; C++ ve TensorRT tarafında aktif mühendis arayışı mevcut."
  },
  "erisim_taslagi": "Merhaba Mehmet Bey, Anka Otonom'un NVIDIA Jetson üzerinde TensorRT ve ROS2 tabanlı gerçek zamanlı görüntü işleme mimarisini ölçeklendirdiğini ve gömülü sistemler ekibinizi büyüttüğünüzü gördüm. Edge-AI model sıkıştırma ve düşük gecikmeli çıkarım hatları üzerine geliştirdiğimiz açık kaynak çözümlerle ilgili kısa bir teknik fikir alışverişi yapmak ister misiniz?"
}
```

---

## 🛡️ Performans, Rate-Limit ve Anti-Bot Stratejileri

Gerçek dünya taramalarında engellenmemek ve kararlı veri toplamak için çekirdek motorda şu koruma mekanizmaları yer alır:

* **Alan Adı Bazlı Semafor (Per-Domain Concurrency Control):** Aynı alan adına aynı saniyede onlarca istek atarak sunucuyu yormaz; farklı alan adlarına paralel giderken aynı alan adının alt sayfalarını sıralı ve insani gecikmelerle (jitter) tarar.
* **SMTP İtibar Koruması:** Tek bir IP üzerinden dakikada yüzlerce SMTP el sıkışması yaparak kara listeye (RBL) düşmemek için dakikalık sorgu kotası ve opsiyonel SOCKS5 proxy desteği içerir.
* **Akıllı İçerik Budama (Smart Context Pruning):** 150 KB'lık ham HTML kodunu doğrudan LLM'e gönderip hem VRAM hem hız kaybetmek yerine, `Crawl4AI` sezgisel filtreleri ile yalnızca ana içerik bloklarını çıkarır.

---

## 🗺️ Geliştirme Yol Haritası (Roadmap)

### Faz 1: Çekirdek Motor (Tamamlandı / Aktif)
- [x] Maliyet duyarlı çok katmanlı şelale (Waterfall) mimarisi
- [x] `Crawl4AI` + `Playwright` asenkron web kazıma entegrasyonu
- [x] `Ollama` ve OpenAI uyumlu API'ler üzerinden `Pydantic` yapısal çıkarım motoru

### Faz 2: Derin OSINT ve Teknik İstihbarat (Aktif)
- [x] **GitHub & Paket Deposu Analizörü:** Şirket organizasyonlarındaki `commit` yazarlarından geliştirici e-postası ve aktif kütüphane bağımlılıklarını çıkarma
- [x] **Asenkron SMTP Permütasyon Doğrulayıcı:** Greylisting toleranslı ve Catch-All tespitli ücretsiz e-posta bulucu
- [ ] **PDF / Teknik Rapor Kazıyıcı:** Hedef sitelerdeki ürün katalogları, beyaz bültenler (whitepaper) ve ihale dokümanlarını okuyup özetleyen ajan

### Faz 3: Otomasyon Ekosistemi ve Arayüz
- [x] **FastAPI Sunucu & Webhook Modu:** `n8n` veya `Make` iş akışlarından HTTP isteğiyle tetiklenebilen mikroservis yapısı (`uvicorn boru_hatti.api_sunucu:app`)
- [ ] **NocoDB Çift Yönlü Senkronizasyon:** Veritabanındaki yeni bir satır eklendiğinde otomatik tetiklenen canlı tablo deneyimi
- [ ] **VLM (Görsel Dil Modeli) Desteği:** Hedef ürün arayüzlerinin ekran görüntüsünden mimari ve ürün olgunluğu analizi

---

## 🤝 Katkıda Bulunma

**akinci-ajan** tamamen topluluk odaklı ve modüler bir açık kaynak projesidir. Yeni bir OSINT veri kaynağı bağdaştırıcısı, farklı bir sektöre özel analiz ajanı veya performans iyileştirmesi eklemek için:

1. Depoyu fork'layın (`https://github.com/bahattinyunus/akinci-ajan/fork`).
2. Yeni bir özellik dalı oluşturun (`git checkout -b ozellik/yeni-osint-kaynagi`).
3. Yeni veri kaynağınızı `zenginlestirici/kaynaklar/base_kaynak.py` arayüzünden türeterek ekleyin.
4. Testleri çalıştırın (`pytest testler/`).
5. Değişikliklerinizi commit'leyip Pull Request açın.

---

## ⚠️ Yasal Uyarı ve Etik İlkeler

**akinci-ajan**, yalnızca internet üzerinde herkese açık olarak yayınlanan verilerin (OSINT) analiz edilmesi, kurumsal pazar araştırması, teknik ekosistem haritalama ve meşru B2B iş geliştirme süreçlerini otomatize etmek amacıyla tasarlanmıştır.

* Bu yazılım; kimlik doğrulama duvarlarının aşılması, yetkisiz sistem erişimi veya kişisel verilerin hukuka aykırı biçimde işlenmesi amacıyla **kullanılamaz**.
* Kullanıcılar, hedef web sitelerinin `robots.txt` yönergelerine, kullanım koşullarına ve yürürlükteki veri koruma mevzuatlarına (**KVKK**, **GDPR** vb.) tam uyum sağlamaktan kendileri sorumludur.

---

## 📄 Lisans

Bu proje **MIT Lisansı** altında lisanslanmıştır. Özgürce kullanabilir, değiştirebilir ve kendi projelerinize entegre edebilirsiniz. Detaylar için `LICENSE` dosyasına göz atabilirsiniz.

---

<p align="center">
  <em>“İnsan bu dünyaya ilim ve dua vasıtasıyla tekemmül etmek için gelmiştir.”</em><br>
  <sub>— Bediüzzaman Said Nursî</sub>
</p>
