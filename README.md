# AI Asistan Uygulamaları Yorum Analizi

Yapay zekâ asistanı uygulamalarının (ChatGPT, Claude, Gemini, Chat AI) Google Play
yorumlarını toplayan, LLM ile kategorilere ayıran ve "kullanıcılar neyden şikayet ediyor,
bu model değişiklikleriyle nasıl değişiyor" sorusuna veriyle cevap arayan bir proje.

## Kurulum

Gereksinimler: Python 3.11+, Docker.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # şifreyi, GEMINI_API_KEY'i ve isteğe bağlı fiyatları düzenle
docker compose up -d
python scripts/init_schema.py
python scripts/check_db.py
```

## Kullanım

```bash
# 1. Yorumları çek (aynı komutu tekrar çalıştırmak kayıtları çoğaltmaz)
python scripts/fetch_reviews.py com.openai.chatgpt --count 500

# 2. Etiketle (yorum + prompt sürümü + model başına bir kez; prompt değişince yeniden etiketlenir)
python scripts/label_batch.py --batches 5 --batch-size 20

# 3. Değerlendirme setini etiketle ve ölç
python scripts/label_batch.py --eval --batches 10
python scripts/eval_labels.py
```

Değerlendirme setini az örnekli kategorilere doğru genişletmek için:

```bash
python scripts/extend_eval_set.py --dry-run           # hangi kategorilerin eksik olduğunu gösterir
python scripts/extend_eval_set.py --count 60          # eval_set.csv sonuna etiketsiz satır ekler
```

Eklenen satırların `kategori_*` ve `duygu_*` sütunları elle doldurulur. Etiketsiz satırlar
ölçümde yok sayılır.

## Mimari

- **Veritabanı:** Tek Postgres 16 + pgvector. Yorumlar (`reviews`), etiketler
  (`review_labels`, `review_categories`) ve LLM çağrı logları (`llm_calls`) aynı yerde.
- **Toplama:** `google-play-scraper`, `review_id` üzerinden `ON CONFLICT` ile idempotent yazma.
- **Etiketleme:** Gemini, sabit alanlı JSON çıktısı, 13 kategori ve kategori başına duygu.
  Önbellek anahtarı yorum ID'si + prompt sürümü (prompt metninin hash'i) + model.
- **Loglama:** Her çağrı token, süre ve (fiyat tanımlıysa) USD maliyetle `llm_calls`'a yazılır.
- **Ölçüm:** `eval/eval_set.csv` elle etiketli set; `scripts/eval_labels.py` Jaccard,
  tam eşleşme, duygu uyumu ve kategori bazında precision/recall/F1 hesaplar.

## Testler

```bash
pytest                       # tümü (Docker çalışırken)
pytest -m "not integration"  # sadece birim testleri
ruff check .
```

## Durum

| Aşama | Konu | Durum |
|---|---|---|
| 0 | İskelet, Postgres + pgvector, CI | Tamamlandı |
| 1 | Veri toplama (idempotent) | Tamamlandı; geçmişe doğru sayfalama eksik |
| 2 | LLM ile etiketleme, çağrı logları | Tamamlandı |
| 3 | Etiketleme doğruluğu | Devam ediyor: set 120 → 150-200, ilk ölçüm tablosu |
| 4 | Zaman içindeki şikayet analizi, embedding kümeleme | Başlamadı |
| 5 | Sohbet katmanı (SQL tool'ları + vektör arama) | Başlamadı |
| 6 | Streamlit paneli | Başlamadı |

## Bilinen eksikler

- `fetch_reviews.py` yalnızca en yeni N yorumu çekiyor; zaman analizi için sayfalama gerekecek.
- Değerlendirme setinin çoğu "siniflandirilamaz"; kategori bazındaki skorlar az örneğe dayanıyor.
- pgvector kurulu ama embedding'ler henüz üretilmiyor.
