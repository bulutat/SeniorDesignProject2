# API sözleşmesi (v0)

Kodda karşılığı: `src/greenchoice/schemas.py` (Python) ve `frontend/src/types.ts` (TypeScript).
API çalışırken etkileşimli dokümantasyon: http://localhost:8000/docs

| Metot | Yol | Açıklama | Yanıt |
|---|---|---|---|
| GET | `/api/health` | Servis ve veritabanı durumu | `{status, db_exists}` |
| GET | `/api/categories` | Kategoriler, kriterler, varsayılan ağırlıklar | `Category[]` |
| GET | `/api/products` | Ürün listesi | `ProductSummary[]` |
| GET | `/api/products/{id}` | Ürün detayı, alt skorlar, açıklamalar | `ProductDetail` |
| GET | `/api/products/{id}/explain` | Yalnızca açıklamalar | `Explanation[]` |
| GET | `/api/compare?ids=a,b,c` | 2–4 ürünün detayı | `ProductDetail[]` |
| POST | `/api/score` | Kullanıcı ağırlıklarıyla yeniden skorlama | `ProductSummary[]` |
| GET | `/api/chat/status` | Serbest sorular şu an kullanılabilir mi | `{state, reason, model}` |
| GET | `/api/cost-options` | Standart tarifeler, kaynakları ve yıkama sayısı (karar 31) | `CostOptions` |
| POST | `/api/chat` | Alışveriş asistanı: hızlı işlem veya serbest soru (karar 25, 30) | `ChatResponse` |

**Dil (`lang`).** Her uç nokta isteğe bağlı `?lang=tr|en|de` alır (`/api/score` için sorgu
parametresi olarak, gövde değişmez). Etkilediği alanlar: `Category.name`, `Criterion.name`,
`label_text`, `Explanation.criterion_name` ve `Explanation.text`. Skorlar, sıralama, ürün adı, marka,
fiyat (TL) ve diğer veriler dilden bağımsızdır. Parametre verilmezse yanıt Türkçedir ve eskisiyle
birebir aynıdır; desteklenmeyen dil 422 döner. Karar 20 (`decisions.md`).

`/api/products` sorgu parametreleri: `category`, `q` (ad/marka araması), `label`,
`sort` (`score` | `price` | `tco`), `limit` (1–500).

`ProductSummary.low_data`: ürünün 5'ten az yorumu var. Bu durumda `label` hep `neutral` olur ve arayüz
"Az veri" gösterir (karar 26).

`ProductSummary.points`: her kriterin skora kattığı puan (toplamı skor; skor ağırlıklı toplam değilse
boş `{}`), `imputed`: verisi olmayıp kategori medyanıyla doldurulan kriterler, `n_reviews`: analiz
edilen yorum sayısı, `total_cost_tl`: ömür boyu maliyet (bilinmiyorsa `null`). `Category.lifetime_years`
bu maliyetin kaç yıl için hesaplandığıdır (karar 33). `/api/products` ve `/api/score` da isteğe bağlı
`electricity_price`, `water_price`, `washes_per_week` alır: yalnızca `total_cost_tl` değişir.

`/api/score` gövdesi:

```json
{ "category": "refrigerator",
  "weights": { "energy_efficiency": 0.5, "price_advantage": 0.1 } }
```

Verilmeyen kriterler varsayılan ağırlığını korur; ağırlıklar toplamı 1 olacak şekilde ölçeklenir.
Bilinmeyen kriter, eksi ağırlık ve hepsi sıfır olan ağırlıklar 422 döner.

`/api/products/{id}`, `/api/products/{id}/explain` ve `/api/compare` isteğe bağlı kişisel değerler alır
(karar 31): `weights` (`kriter:ağırlık,...`; skoru, etiketi ve açıklamayı değiştirir),
`electricity_price` (TL/kWh), `water_price` (TL/m³), `washes_per_week` (yalnızca `cost` alanını
değiştirir, skoru değiştirmez). Geçersiz değer 422 döner. `ProductDetail.breakdown` skorun hesabıdır
(değer × ağırlık = puan; puanların toplamı skordur), `ProductDetail.cost` toplam maliyetin
parçalarıdır (enerji verisi yoksa `null`). `tco_tl` her zaman standart tarifeyle hesaplanır.
`ProductDetail.shop` ilanın mağazasıdır. `ProductDetail.other_listings` aynı ürünün başka mağazalardaki ilanlarıdır (karar 47): `id`, `shop`,
`price_tl`, `score`, `label`, `low_data`. Skor ve etiket, istekteki `weights` ile hesaplanır; yoksa boş liste.

`/api/chat` gövdesi: `action` **ya da** `message` (ikisinden yalnızca biri), isteğe bağlı `category`.

```json
{ "action": "energy", "category": "refrigerator" }
{ "message": "Hangisi en sessiz?", "category": "washing_machine" }
```

`action`: `energy` | `rating` | `value` | `compare` | `under_15000` | `class_a` | `rating_48`.
`message` en çok 500 karakter. Yanıt `ChatResponse`: `{source: "data"|"llm", action, reply, products:
ProductSummary[], compare}`. Hızlı işlemde `reply` boştur (metni arayüz kendi dilinde yazar).
Serbest soruda Gemini yalnızca soruyu koşullara çevirir; ürünleri ve `reply` metnini kod üretir. Soruda
adı geçen kategori `category` alanından önce gelir; iki model sorulup ikisi de bulunursa `compare: true`
olur ve her modelin sıralamada en üstteki ilanı döner. Hata
kodları: 422 (geçersiz gövde), 404 (bilinmeyen kategori), 503 (serbest soru ama `GEMINI_API_KEY`
yok ya da asistan çevrimdışı), 429 (dakikalık sınır, Gemini kotası veya biten kredi), 504 (zaman aşımı), 502
(Gemini'nin diğer hataları).

`/api/chat/status`: `state` = `online` (Google bu anahtarla cevap veriyor) | `offline` (anahtar var
ama reddedildi ya da Google'a ulaşılamıyor) | `no_key` (sunucuda anahtar yok, yalnızca hızlı
işlemler). `reason` yalnızca `offline` iken dolu: `auth` | `model` | `timeout` | `rate_limited` |
`unavailable`. Kontrol `models.get` ile yapılır ve önbellekte tutulur (çalışırken 5 dk, değilken 1 dk).

Örnek `ProductDetail` (kısaltılmış):

```json
{
  "id": "s-rf-01", "name": "Kuzey NF480 No-Frost Buzdolabı 480 L", "category": "refrigerator",
  "price_tl": 38999, "energy_class": "C", "score": 78.4,
  "label": "recommended", "label_text": "Önerilir", "low_data": false,
  "n_reviews": 4, "points": { "energy_efficiency": 22.8, "...": 0 }, "total_cost_tl": 45551,
  "annual_kwh": 182, "tco_tl": 45551, "lifetime_years": 12,
  "sub_scores": { "energy_efficiency": 91.0, "lifetime_cost": 88.2, "durability": 85.7, "...": 0 },
  "imputed": [],
  "explanations": [
    { "criterion": "energy_efficiency", "criterion_name": "Enerji verimliliği",
      "direction": "positive", "impact": 7.9,
      "text": "Enerji verimliliği benzer ürünlerden iyi (enerji sınıfı C, yılda ~182 kWh)." }
  ],
  "review_stats": { "n_reviews": 4, "rating_avg": 4.6, "rating_count": 812,
                    "aspects": { "durability": { "pos": 3, "neg": 0 } } },
  "method": "weighted_v0"
}
```

(Örnekteki sayılar temsilidir.)
