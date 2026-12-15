"""CSV, JSON, JSONL, Parquet, SQLite ve Webhook dışa aktarım modülü."""

from __future__ import annotations

import csv
import hashlib
import hmac
import json
import os
import sqlite3
from pathlib import Path

import httpx

from semalar.istihbarat_semasi import IstihbaratRaporu


class DisaAktarici:
    """Doğrulanmış IstihbaratRaporu listelerini hedef formatlara yazar veya webhook'a gönderir."""

    @staticmethod
    def json_yaz(raporlar: list[IstihbaratRaporu], dosya_yolu: str | Path) -> Path:
        yol = Path(dosya_yolu)
        yol.parent.mkdir(parents=True, exist_ok=True)
        veri = [r.model_dump(mode="json") for r in raporlar]
        icerik = veri[0] if len(veri) == 1 else veri
        yol.write_text(json.dumps(icerik, ensure_ascii=False, indent=2), encoding="utf-8")
        return yol

    @staticmethod
    def jsonl_yaz(raporlar: list[IstihbaratRaporu], dosya_yolu: str | Path) -> Path:
        yol = Path(dosya_yolu)
        yol.parent.mkdir(parents=True, exist_ok=True)
        with yol.open("w", encoding="utf-8") as f:
            for rapor in raporlar:
                f.write(rapor.model_dump_json() + "\n")
        return yol

    @staticmethod
    def csv_yaz(raporlar: list[IstihbaratRaporu], dosya_yolu: str | Path) -> Path:
        yol = Path(dosya_yolu)
        yol.parent.mkdir(parents=True, exist_ok=True)
        duz_satirlar = [r.duzlestir() for r in raporlar]
        if not duz_satirlar:
            yol.write_text("", encoding="utf-8")
            return yol
        alanlar = list(duz_satirlar[0].keys())
        with yol.open("w", encoding="utf-8-sig", newline="") as f:
            yazici = csv.DictWriter(f, fieldnames=alanlar)
            yazici.writeheader()
            yazici.writerows(duz_satirlar)
        return yol

    @staticmethod
    def sqlite_yaz(
        raporlar: list[IstihbaratRaporu],
        dosya_yolu: str | Path,
        tablo_adi: str = "istihbarat_raporlari",
    ) -> Path:
        yol = Path(dosya_yolu)
        yol.parent.mkdir(parents=True, exist_ok=True)
        baglanti = sqlite3.connect(str(yol))
        try:
            baglanti.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {tablo_adi} (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alan_adi TEXT NOT NULL,
                    kurum_adi TEXT NOT NULL,
                    tarama_zamani TEXT NOT NULL,
                    hedef_kisi TEXT,
                    eposta TEXT,
                    dogrulama_durumu TEXT,
                    bulunan_kaynak TEXT,
                    harcanan_maliyet_usd REAL,
                    uyum_skoru INTEGER,
                    aktif_arge_sinyali INTEGER,
                    ham_json TEXT NOT NULL
                )
                """
            )
            for rapor in raporlar:
                baglanti.execute(
                    f"""
                    INSERT INTO {tablo_adi} (
                        alan_adi, kurum_adi, tarama_zamani, hedef_kisi, eposta,
                        dogrulama_durumu, bulunan_kaynak, harcanan_maliyet_usd,
                        uyum_skoru, aktif_arge_sinyali, ham_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rapor.alan_adi,
                        rapor.kurum_adi,
                        rapor.tarama_zamani.isoformat(),
                        rapor.iletisim_kaydi.hedef_kisi,
                        rapor.iletisim_kaydi.eposta,
                        rapor.iletisim_kaydi.dogrulama_durumu,
                        rapor.iletisim_kaydi.bulunan_kaynak,
                        rapor.iletisim_kaydi.harcanan_maliyet_usd,
                        rapor.ajan_analizi.uyum_skoru,
                        1 if rapor.ajan_analizi.aktif_arge_sinyali else 0,
                        rapor.model_dump_json(),
                    ),
                )
            baglanti.commit()
        finally:
            baglanti.close()
        return yol

    @staticmethod
    def parquet_yaz(raporlar: list[IstihbaratRaporu], dosya_yolu: str | Path) -> Path:
        try:
            import pyarrow as pa  # type: ignore[import-not-found]
            import pyarrow.parquet as pq  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "Parquet çıktısı için 'pyarrow' paketi gereklidir: pip install pyarrow"
            ) from exc

        yol = Path(dosya_yolu)
        yol.parent.mkdir(parents=True, exist_ok=True)
        duz_satirlar = [r.duzlestir() for r in raporlar]
        tablo = pa.Table.from_pylist(duz_satirlar)
        pq.write_table(tablo, str(yol))
        return yol

    @classmethod
    def otomatik_yaz(
        cls,
        raporlar: list[IstihbaratRaporu],
        dosya_yolu: str | Path,
        format_adi: str | None = None,
    ) -> Path:
        yol = Path(dosya_yolu)
        uzanti = (format_adi or yol.suffix.lstrip(".") or "json").lower()
        if uzanti == "csv":
            return cls.csv_yaz(raporlar, yol)
        if uzanti == "jsonl":
            return cls.jsonl_yaz(raporlar, yol)
        if uzanti in ("sqlite", "sqlite3", "db"):
            return cls.sqlite_yaz(raporlar, yol)
        if uzanti == "parquet":
            return cls.parquet_yaz(raporlar, yol)
        return cls.json_yaz(raporlar, yol)

    @staticmethod
    async def webhook_gonder(
        raporlar: list[IstihbaratRaporu],
        webhook_url: str,
        gizli_anahtar: str | None = None,
    ) -> int:
        """Sonuçları n8n / Make / özel webhook ucuna HMAC imzalı JSON olarak gönderir."""
        govde_bytes = json.dumps(
            [r.model_dump(mode="json") for r in raporlar], ensure_ascii=False
        ).encode("utf-8")
        basliklar = {"Content-Type": "application/json"}
        anahtar = gizli_anahtar if gizli_anahtar is not None else os.getenv("WEBHOOK_SECRET", "")
        if anahtar:
            imza = hmac.new(anahtar.encode("utf-8"), govde_bytes, hashlib.sha256).hexdigest()
            basliklar["X-Akinci-Signature"] = f"sha256={imza}"

        async with httpx.AsyncClient(timeout=15.0) as istemci:
            yanit = await istemci.post(webhook_url, content=govde_bytes, headers=basliklar)
            yanit.raise_for_status()
            return yanit.status_code
