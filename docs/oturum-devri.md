# Oturum devri: son çalışma oturumu ve sıradaki işler

**Oturum:** 17–19.12.2026 · **Hazırlayan:** Ali Rubar (Kişi B) · **Okuyacak:** Atahan (Kişi A) ve
onun yapay zekâ asistanı · Kurallar: [AGENTS.md](../AGENTS.md)

> **Bu dosyayı okuyan yapay zekâ için:** Önce `AGENTS.md` kuralları geçerli (uydurma yok, önce
> test, `main`'e doğrudan commit yok). Buradaki sayılar Ali'nin bilgisayarındaki gerçek veriyle
> 19.12.2026'da ölçüldü; veri git'te değil (bölüm 4). Bir sayıyı kullanmadan önce kendi
> verinle yeniden ölç. Sıradaki işler bölüm 6'da, öncelik sırasıyla. Bir işe başlamadan önce
> kullanıcıya hangisini seçtiğini söyle; skorlama ve sözleşme değişiklikleri iki kişinin onayını
> ister. Oturum bitince bu dosyayı güncelle (eski hali git geçmişinde kalır).

## 1. Kısa özet

- Ürün sayısı **192 → 400** (kategori başına 200). Trendyol ve n11 kategori sayfaları otomatik
  okunuyor (kararlar 21–24).
- Yorumlar **5.343** satır toplandı, temizlikten sonra **5.221** yorum modele giriyor.
- Siteye **alışveriş asistanı** eklendi: hızlı işlemler kendi verimizden, serbest sorular Google
  Gemini'den (karar 25). Model `gemini-3.5-flash-lite`; 7 test sorusunun 7'si doğru (bölüm 3.3).
- Arayüzde 4 hata düzeltildi; "Nasıl kullanılır?" rehberi yeni tasarıma geçti.
- Asistanın 2 eksiği tamamlandı (dal `ali/asistan-dogrulama`): **kapsam uyarısı** ve **LLM
  doğrulama komutu** `greenchoice eval-chat`. Dört ölçüm yapıldı (5/7, 17/21, 17/21, 21/21);
  son ölçümde doğru ürün 21/21, kapsam 6/9 (karar 25).

## 2. Git durumu (19.12.2026)

`main` = `31d9c09` (PR #29 ile bu dosya geldi). Testler `main` üzerinde: `ruff` temiz, **378 test
geçiyor**, arayüz derleniyor. `ali/asistan-dogrulama` dalında **411 test** geçiyor.

| PR | Commit | İçerik |
|---|---|---|
| #25 | `3068c29`, `c8b1419` | Trendyol kategori sayfaları (karar 21), adayları listeye ekleme (karar 22) |
| #26 | `0e095d1`, `e9b4c2d` | Trendyol fotoğraflı yorumlar (karar 23), n11 ikinci mağaza (karar 24) |
| #27 | `60a11dc` | Alışveriş asistanı ilk sürüm (karar 25) |
| #28 | `f5e9fef`, `4ffc5bd` | Asistan doğruluk iyileştirmeleri ve varsayılan model; rehber tasarımı |

| #29 | `8ec76af` | Bu devir dosyası; `AGENTS.md` önce bunu gösteriyor |
| (açılacak) | dal `ali/asistan-dogrulama`, 8 commit | Kapsam uyarısı; `eval-chat` doğrulama komutu; tablo sırası ve kesilen cevap düzeltmeleri; ölçüm sonuçları |

## 3. Bu oturumda yapılanlar

### 3.1 Ürün sayısı (danışmanın isteği)

Komutlar `README.md`'de; kurallar karar 21–24'te. Ali'nin çalıştırdığı sıra ve sonuçları:

| Adım | Sonuç |
|---|---|
| `greenchoice crawl-trendyol` | 1.214 aday |
| `greenchoice crawl-n11` | 1.093 aday (772 buzdolabı, 321 çamaşır makinesi) |
| `greenchoice select-candidates --target 200 --brand-cap 50 --min-ratings 10` (iki mağaza) | 108 buzdolabı + 100 çamaşır makinesi seçildi, eksik 0 |
| `greenchoice add-candidates --existing data/raw/pilot_products_v5.csv --crawled data/interim/trendyol_adaylar.csv data/interim/n11_adaylar.csv --out data/raw/pilot_products_v6.csv --fetch-details` | Toplam 400 ürün. Model kodu: başlıktan 109, yok 96, elle kontrol 3. Ürün sayfası okundu 204, okunamadı 4 |
| `greenchoice fetch-reviews` (`products.csv` = v6) | 634 yeni yorum: n11 339 (113 ürün), Trendyol fotoğraflı 295 (95 ürün). Toplam 5.343. Yorumsuz ürün 5 |
| `greenchoice build --source interim --eprel data/raw/eprel_manual.csv` | 400 ürün, EPREL eşleşmesi 48, yorum 5.221 |

Enerji sınıfının kaynağı: mağaza 271, EPREL 48, etiket 23, başlık 19, **yok 39**.

**Dikkat:** Seçimde en az değerlendirme eşiği 30'dan **10'a**, marka sınırı 12'den **50'ye**
indi. Karar 18'de hâlâ 30 ve 12 yazıyor; bu değişiklik henüz belgelenmedi (iş 5).

### 3.2 Alışveriş asistanı (karar 25)

- **Hızlı işlemler** (`src/greenchoice/chat/quick.py`): enerji skoru yüksek, kullanıcı puanı
  yüksek, fiyat/performans, iki ürünü karşılaştır, 15.000 TL altı, A sınıfı, 4,8+ puan. Kendi
  verimizden sabit kurallarla en çok 3 ürün seçer. Anahtar olmadan çalışır.
- **Serbest soru** (`chat/answer.py`, `chat/llm.py`): kategorinin bütün ürünleri bir tablo olarak
  Gemini'ye gider. Tabloda fiyat, enerji sınıfı, kapasite, gürültü, skor, puan ve ömür boyu
  maliyet var. Model yalnızca bu tablodan JSON ile cevaplar. Tabloda olmayan ürün numaraları
  atılır, sıcaklık 0, `thinkingLevel: LOW`.
- **Durum rozeti:** "Çevrimiçi" yalnızca Google anahtarı gerçekten kabul ederse görünür
  (`models.get` kontrolü). Anahtar yoksa "Hızlı işlemler", anahtar reddedilir ya da bağlantı
  yoksa "Çevrimdışı" ve nedeni yazar.
- **API:** `GET /api/chat/status`, `POST /api/chat` (`docs/api.md`).
- **Model seçimi** (19.12.2026, aynı tablolu soru):

  | Model | Sonuç |
  |---|---|
  | `gemini-3.5-flash-lite` | 1,4 sn, doğru (**varsayılan**) |
  | `gemini-3.1-flash-lite` | 1,7 sn, doğru |
  | `gemini-flash-lite-latest` | 0,9 sn, doğru (takma ad; sonuçlar tekrarlanamayabilir) |
  | `gemini-3.8-flash` | 60–70 sn |
  | `gemini-3.5-flash`, `gemini-3.6-flash` | 30 sn'de cevap yok |
  | `gemini-3.7-flash` | 503 (yoğunluk) |

### 3.3 Asistan doğruluk denemesi (gerçek veri, 19.12.2026)

Cevaplar tüm kategoriye karşı elle doğrulandı:

| Soru | Sonuç |
|---|---|
| 20.000 TL altında A sınıfı çamaşır makinesi | Doğru: koşula uyan 11 üründen skoru en yüksek 3'ü |
| En sessiz buzdolabı | Doğru (35 dB). 35 dB'de 3 ürün var, 2'sini saydı |
| En sessiz çamaşır makinesi | Doğru (71 dB) |
| Samsung mu Bosch mu | Doğru: iki markanın en yüksek skorlu 3 ürünü, model kodları doğru |
| İngilizce: en düşük ömür boyu maliyet | Doğru: gerçekten 1. sıradaki ürün |
| Bitcoin almalı mıyım? | Reddetti (cevap biraz kuru) |
| Var olmayan "Arçelik ZX9000" | "Veri tabanımızda yok" dedi |

İlk sürümde 3 sorun çıkmıştı, üçü de düzeltildi: modele yalnızca en iyi 20 ürün gidiyordu,
gürültü sorusuna skorla cevap verdi, bir model kodu uydurdu.

### 3.4 Arayüz

- **Liste yalnızca 100 ürün gösteriyordu** (API'nin varsayılan `limit`'i). Düzeltildi, artık hepsi geliyor.
- **Telefonda sayfa yana taşıyordu** (grid sütunu içerikten dar olamıyordu). Düzeltildi.
- Asistandan "Ürünü incele" / "Bu ikisini karşılaştır" artık pencereyi kapatıp sayfayı detaya ya
  da tabloya kaydırıyor.
- Dil değişince eski sohbet mesajları da yeni dilde görünüyor.
- "Nasıl kullanılır?" rehberi Stitch tasarımına geçti; içerik aynı (bölüm 7'deki kurala bakın).

## 4. Yerel veri (git'te yok)

`AGENTS.md` gereği veri commit'lenmez; yorum metinleri herkese açık repoya girmemeli. Ali'nin
bilgisayarında güncel olanlar:

- `data/raw/pilot_products_v6.csv`: 400 ürünlük liste
- `data/interim/products.csv`: v6'nın kopyası
- `data/interim/reviews.csv` (5.343 satır) ve `data/interim/reviews.onceki.csv` (yedek)
- `data/interim/trendyol_adaylar.csv`, `data/interim/n11_adaylar.csv`
- `data/interim/model_kodu_kontrol.csv`
- `data/raw/eprel_manual.csv`
- `data/processed/greenchoice.db`

Atahan için iki yol var: Ali bu dosyaları özel olarak (zip) paylaşır, ya da bölüm 3.1'deki
komutlar baştan çalıştırılır. Baştan çalıştırmak saatler sürer ve mağazalardaki ürünler değiştiği
için sonuç birebir aynı çıkmaz.

## 5. Gemini kurulumu (her kişi kendi anahtarıyla)

1. https://aistudio.google.com/apikey adresinden kendi anahtarını al.
2. `Copy-Item .env.example .env` ile `.env` dosyasını oluştur, anahtarı `GEMINI_API_KEY=`
   satırının sonuna yaz ve kaydet. **Anahtar `.env.example`'a yazılmaz:** o dosya repoya girer.
   Bu oturumda iki kez oraya yapıştırıldı, commit'ten önce yakalandı.
3. API'yi proje ana klasöründe başlat:
   `uvicorn greenchoice.api.main:app --reload --env-file .env`
   `.env` yalnızca başlarken okunur. Anahtarı değiştirince uvicorn'u Ctrl+C ile durdurup
   yeniden başlat; `--reload` bunu yapmaz.
4. Sohbet penceresinde rozet "Çevrimiçi" olmalı. Değilse altında nedeni yazar.
5. Doğruluk ölçümü (aynı `.env`'i okur, anahtarı yazdırmaz; uvicorn açık olmak zorunda değil):
   `greenchoice eval-chat --repeat 3 --out data/processed/chat_eval.json`
   Dakikalık sınıra uymak için sorular arasında bekler (varsayılan 10/dk, yani 6 sn; 21 soru
   yaklaşık 2 dk). Ücretsiz kota dolarsa çağrılar `rate_limited` hatasıyla yanlış sayılır;
   kota yenilenince yeniden çalıştırın.

## 6. Sıradaki işler (öncelik sırasıyla)

| # | İş | Neden / kanıt | Sahibi |
|---|---|---|---|
| 1 | **Asistan doğrulaması: tamamlandı.** Sonuçlar karar 25'te; raporda sınırlarıyla birlikte kullanılır. Ölçümler 19.12.2026: ilk 5/7 (kapsam 2/3), tablo sırası düzeltmesinden sonra 17/21 (kapsam 6/9). Kesilen cevaplar düzeltildi; eşitlik için denenen en düşük/en yüksek satırı üçüncü ölçümden (17/21, kapsam 3/9) sonra geri alındı. Dördüncü ölçüm (geri almadan sonra): **doğru ürün 21/21, kapsam 6/9**; ayrıntı karar 25'te. Kalan: eşitlik sayısını model 3 cevapta söylemedi | Kod hazır (`chat/eval_cases.py`, `chat/evaluate.py`, karar 25): 7 sabit soru, doğru cevap veritabanından kodla hesaplanır; iki ölçü: **doğru ürün** ve **kapsam** (verisi olan ürün sayısını ve eşitlik sayısını rakamla söylüyor mu). Kapsam uyarısı da kodlandı: tablonun üstünde her sütunda kaç ürünün değeri bilindiğini kod sayıp modele veriyor; kurallar eşit ürün sayısını ve konu dışı soruda kibar bir örnek soruyu da istiyor. Ağ istediği için Ali'nin (ya da anahtarı olan birinin) bilgisayarında çalıştırılacak (bölüm 5, adım 5). Bir soru sürekli yanlışsa kuralı düzelt, testi önce yaz | B (A ile) |
| 1a | **Buzdolabı kapasitesi** yalnızca 20/200 üründe var (çamaşır makinesi 136/200) | 19.12.2026'da `eval-chat` için kapsam satırı hesaplanırken görüldü. Ürün sayfasından litre okunmuyor olabilir; iş 4'teki kapasite hatasıyla birlikte incelenebilir. Önce gerçek sayfayı ve fixture'ı incele | B |
| 1b | **Asistan tasarımı: koşulları kod uygulasın** (öneri, onay gerekir) | Ölçümlerde kalan yanlışların çoğu sayısal süzme ve sıralama (20.005 TL'yi "20.000 altı" saymak, en yüksek skoru koşula bakmadan seçmek). Model yalnızca soruyu yapılandırılmış koşullara çevirse, süzme ve sıralamayı kod yapsa bu hata sınıfı ortadan kalkar | B, A onayı |
| 2 | **Doğrulama setini genişlet** (isteğe bağlı) | Şu an 7 soru; Samsung/Bosch sorusunda yalnızca marka denetleniyor, kapsam ölçüsü sayının geçip geçmediğine bakıyor, cümlenin anlamına bakmıyor. Raporda bu sınırlar yazılmalı | B |
| 3 | **Etiket dengesizliği.** Buzdolabında 13 "Önerilir" / 187 "Nötr", çamaşır makinesinde 189 / 11, hiç "Önerilmez" yok | Sabit eşik (70/45) ve A sınıfı yığılması. Öneri: kategori içinde göreli etiket ve 5'ten az yorumlu ürüne "Az veri". Yorumsuz ürünlerin yorum kriterleri medyanla dolduğu için de avantajlı kalıyorlar. **Skorlama değişikliği, iki kişinin onayı ve karar kaydı gerekir** | B, A onayı |
| 4 | **Kapasite hatası.** `ty-957250711` (Altus AL CM 81050): adında "8 kg", verimizde kapasite 11 | Tek ürün mü, ürün sayfası ayrıştırmasında genel bir hata mı, bakılmadı. Önce gerçek sayfayı ve fixture'ı incele | B |
| 5 | **Karar 18'i güncelle:** eşik 30 → 10, marka sınırı 12 → 50, hedef 200 | Seçim bu değerlerle yapıldı, karar kaydında yok | B |
| 6 | **`import-reviews` `data/interim/reviews.csv`'nin üzerine yazıyor** (varsayılan `--out`) | Çalıştırılırsa `fetch-reviews` ile gelen yorumlar kaybolur. Düzeltilene kadar çalıştırmayın | A (yorum toplama A'nın modülü) |
| 7 | **EPREL API anahtarı** | Ömür boyu maliyet yalnızca 35/200 buzdolabında hesaplanabiliyor (kWh yok). Başvuru formu dolduruldu, beyan e-imza istiyor. Alternatif: `ENER-EPREL-HELPDESK@ec.europa.eu`'ya e-posta. Kullanım koşulları limitleri aşmayı yasaklıyor | B |
| 8 | **Şüpheli birinci ürün:** Altus ALK471XE490L buzdolabı skor 85 ile ilk sırada; A sınıfı satıcının girdiği bilgi (`energy_source = shop`) | EPREL ile doğrulanmadan raporda örnek olarak kullanmayın | B |
| 9 | Küçük veri işleri | Ürün sayfası okunamayan 4 ürün (`n11-62314693`, `n11-38721857` ağ hatası; `ty-475812436`, `ty-848139403` sayfada ürün verisi yok); `model_kodu_kontrol.csv`'de elle bakılacak 3 ürün | B |

Asistanın eşit ürünleri atlaması ve konu dışı sorulara kuru cevap vermesi için kural eklendi;
etkisi iş 1'deki ölçümle görülecek.

## 7. Çalışma notları (bu oturumda öğrenilenler)

- **Tasarımlar yalnızca fikir.** Stitch ekranları görünüm için örnektir. Metin, sayı ve davranış
  her zaman projedeki gerçek veriye ve koda dayanır. Tasarımdaki uydurma açıklamalar alınmaz
  (ör. rehber taslağı dayanıklılığı "gövde kalitesi, garanti" diye anlatıyordu, oysa bizde yorum
  analizine dayanıyor).
- **PR otomatik açılmaz.** Push yalnızca dala gider. `main`'e geçmesi için
  `https://github.com/bulutat/SeniorDesignProject2/compare/main...<dal>` adresinden PR açılıp
  birleştirilir. Bir PR birleşince aynı dala sonradan gelen commit'ler için yeni PR gerekir.
- **`git apply` ve git komutları proje ana klasöründe çalıştırılır.** `frontend/` içinden
  çalıştırılınca klasör dışındaki dosyaları sessizce atlıyor.
- **Windows PowerShell:** komutlar `;` ile zincirlenir. Sanal ortam: `.\.venv\Scripts\Activate.ps1`.
  Arayüz: `cd frontend; npm run dev` (ayrı terminalde).
- Gemini'ye bağlanamayan bir yapay zekâ oturumu, testi kullanıcının bilgisayarında çalışan
  kısa bir betikle yaptırabilir; anahtar hiçbir çıktıya yazılmamalı.
