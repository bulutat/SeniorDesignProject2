# Oturum devri: son çalışma oturumu ve sıradaki işler

**Oturum:** 17–19.12.2026 · **Hazırlayan:** Ali Rubar (Kişi B) · **Okuyacak:** Atahan (Kişi A) ve
onun yapay zekâ asistanı · Kurallar: [AGENTS.md](../AGENTS.md)

> **Bu dosyayı okuyan yapay zekâ için:** Önce `AGENTS.md` kuralları geçerli (uydurma yok, önce
> test, `main`'e doğrudan commit yok). Buradaki sayılar Ali'nin bilgisayarındaki gerçek veriyle
> 19.12.2026'da ölçüldü; veri git'te değil (bölüm 4). Bir sayıyı kullanmadan önce kendi
> verinle yeniden ölç. Sıradaki işler bölüm 6'da, öncelik sırasıyla; etiketleme, AHP ve danışman gibi ortak işler ve
> açık sorular bölüm 6A'da. Bir işe başlamadan önce
> kullanıcıya hangisini seçtiğini söyle; skorlama ve sözleşme değişiklikleri iki kişinin onayını
> ister. Oturum bitince bu dosyayı güncelle (eski hali git geçmişinde kalır).

## 0. 23.12.2026 eki: asistan (karar 36)

Aşağıdaki bölümler 17-19.12 oturumuna aittir. Sonradan asistan genişletildi: tüketim, su, garanti, yorum sayısı,
dayanıklılık, servis ve ürün adında kelime araması eklendi; uygulayamadığı isteği söylüyor. Dondurulmuş 100 yeni
soruda **95 doğru** (`asistan-olcumu.md`; soruları ve kodu aynı model yazdı, sınırlar orada). Kalan üç hata:
bütçeyi sıralama sanma, ad içinde fazla uzun kelime arama ("inverter motor"), "basit" gibi bir isteği ad kelimesi
sayma. Yorum analizi değişince `greenchoice eval-chat --questions new100` ile tekrar ölçülür.

## 1. Kısa özet

- Ürün sayısı **192 → 400** (kategori başına 200). Trendyol ve n11 kategori sayfaları otomatik
  okunuyor (kararlar 21–24).
- Yorumlar **5.343** satır toplandı, temizlikten sonra **5.221** yorum modele giriyor.
- Siteye **alışveriş asistanı** eklendi: hızlı işlemler kendi verimizden, serbest sorular Google
  Gemini'den, model `gemini-3.5-flash-lite` (karar 25).
- Asistan artık **kapsamını söylüyor** (ör. "gürültü verisi olan 20 buzdolabı arasında") ve
  **ölçülüyor**: `greenchoice eval-chat` 7 sabit soruyu sorar, doğru cevabı veritabanından kodla
  hesaplar. Dört ölçüm yapıldı; son ölçümde **doğru ürün 21/21, kapsam 6/9** (bölüm 3.3).
- Ölçüm sırasında 3 hata bulunup düzeltildi: tablo sırası bozuluyordu, cevaplar çıktı sınırında
  kesilip kullanıcıya yarım JSON gidiyordu, ölçüm raporu JSON'a yazılamıyordu.
- Arayüzde 4 hata düzeltildi; "Nasıl kullanılır?" rehberi yeni tasarıma geçti.

## 2. Git durumu (19.12.2026)

`main` = `f4f127c` (PR #31): `ruff` temiz, **411 test**, arayüz derleniyor; kod PR #30'daki
ile aynı (#31 yalnızca bu dosyayı düzeltti). Bu oturumun bütün işi `main`'de; açık PR yok. Kalan:
kodun birleşmiş haliyle gözden geçirilmesi (bölüm 6, iş 1) ve ortak işler (bölüm 6A).

| PR | İçerik |
|---|---|
| #25 | Trendyol kategori sayfaları (karar 21), adayları listeye ekleme (karar 22) |
| #26 | Trendyol fotoğraflı yorumlar (karar 23), n11 ikinci mağaza (karar 24) |
| #27 | Alışveriş asistanı ilk sürüm (karar 25) |
| #28 | Asistan doğruluk iyileştirmeleri ve varsayılan model; rehber tasarımı |
| #29 | Bu devir dosyası; `AGENTS.md` önce bunu gösteriyor |
| #30 | Kapsam uyarısı, `eval-chat`, tablo sırası ve kesilen cevap düzeltmeleri, ölçüm sonuçları (dal `ali/asistan-dogrulama`, 9 commit) |
| #31 | Bu dosyanın git durumu düzeltmesi (yalnızca belge) |

PR #30'daki commit'ler, sırayla:

1. Kapsam, eşitlik ve konu dışı soru kuralları; API modele tek fonksiyonla sorar (`answer.prompt_for`)
2. `eval-chat` komutu (`chat/eval_cases.py`, `chat/evaluate.py`)
3. `eval-chat` her cevabı geldiği anda yazar
4. Ölçüm raporu JSON'a yazılırken çıkan numpy `bool` hatası
5. Ürün eşleştirmesi yalnızca marka ve model koduyla; tablo skor sırasını korur
6. Kesilen cevap (`MAX_TOKENS`) hata olur; çıktı sınırı 4096; ömür boyu maliyet kontrolü tasarıma uyar
7. Üçüncü ölçümden sonra "en düşük/en yüksek" satırı geri alındı
8. Ölçüm sonucu belgelere yazıldı
9. Bu devir dosyası yeniden yazıldı

## 3. Bu oturumda yapılanlar

### 3.1 Ürün sayısı (danışmanın isteği)

Komutlar `README.md`'de; kurallar karar 21–24'te. Ali'nin çalıştırdığı sıra ve sonuçları:

| Adım | Sonuç |
|---|---|
| `greenchoice crawl-trendyol` | 1.214 aday |
| `greenchoice crawl-n11` | 1.093 aday (772 buzdolabı, 321 çamaşır makinesi) |
| `greenchoice select-candidates --target 200 --brand-cap 50 --min-ratings 10` (iki mağaza) | 108 buzdolabı + 100 çamaşır makinesi seçildi, eksik 0 |
| `greenchoice add-candidates --existing data/raw/pilot_products_v5.csv --crawled data/interim/trendyol_adaylar.csv data/interim/n11_adaylar.csv --out data/raw/pilot_products_v6.csv --fetch-details` | Toplam 400 ürün. Model kodu: başlıktan 109, yok 96, elle kontrol 3. Ürün sayfası okundu 204, okunamadı 4 |
| `greenchoice fetch-reviews` (`products.csv` = v6) | 634 yeni yorum: n11 339 (113 ürün), Trendyol fotoğraflı 295 (95 ürün). Toplam 5.343. `fetch-reviews` 5 yorumsuz ürün bildirdi (Trendyol). Hepsiburada'dan yorum çekilmediği için 7 ürün daha yorumsuz: verideki toplam **12** (5 Trendyol + 7 Hepsiburada, 19.12.2026'da `reviews.csv` ile sayıldı) |
| `greenchoice build --source interim --eprel data/raw/eprel_manual.csv` | 400 ürün, EPREL eşleşmesi 48, yorum 5.221 |

Enerji sınıfının kaynağı: mağaza 271, EPREL 48, etiket 23, başlık 19, **yok 39**.

**Dikkat:** Seçimde en az değerlendirme eşiği 30'dan **10'a**, marka sınırı 12'den **50'ye**
indi. Karar 18'de hâlâ 30 ve 12 yazıyor; bu değişiklik henüz belgelenmedi (iş 6).

### 3.2 Alışveriş asistanı (karar 25)

- **Hızlı işlemler** (`src/greenchoice/chat/quick.py`): enerji skoru yüksek, kullanıcı puanı
  yüksek, fiyat/performans, iki ürünü karşılaştır, 15.000 TL altı, A sınıfı, 4,8+ puan. Kendi
  verimizden sabit kurallarla en çok 3 ürün seçer. Anahtar olmadan çalışır.
- **Serbest soru** (`chat/answer.py`, `chat/llm.py`): kategorinin bütün ürünleri bir tablo olarak
  Gemini'ye gider (fiyat, enerji sınıfı, kapasite, gürültü, skor, etiket, puan, ömür boyu maliyet;
  "-" = bilinmiyor). Tablonun üstünde, her sütunda kaç ürünün değeri bilindiğini **kod sayar**
  (kapsam satırı). Soruda markası ya da model kodu geçen ürünler tablonun başına gelir; her grup
  skora göre sıralıdır. Model yalnızca bu tablodan JSON ile cevaplar; tabloda olmayan ürün
  numaraları atılır. Sıcaklık 0, `thinkingLevel: LOW`, çıktı sınırı 4096.
- **Kurallar:** tabloda olmayan bilgiyi uydurmaz ve başka bir soruyu cevaplamaz; ad ve model
  kodunu aynen yazar; soru marka veriyorsa yalnızca o markayı önerir; eksik verili bir sütuna göre
  sıralıyorsa kaç üründe veri olduğunu, eşitlik varsa kaç ürünün eşit olduğunu rakamla söyler;
  konu dışı soruda kibarca örnek bir soru verir.
- **Hatalar:** cevap çıktı sınırında kesilirse (`finishReason` `MAX_TOKENS`) kullanıcı yarım metin
  görmez, "cevap yarıda kesildi" (502) mesajı alır. Zaman aşımı 504, kota 429.
- **Durum rozeti:** "Çevrimiçi" yalnızca Google anahtarı gerçekten kabul ederse görünür
  (`models.get` kontrolü); kesilen ya da yavaş bir cevap rozeti çevrimdışı yapmaz.
- **API:** `GET /api/chat/status`, `POST /api/chat` (`docs/api.md`).
- **Model seçimi** (19.12.2026, aynı tablolu soru): `gemini-3.5-flash-lite` 1,4 sn doğru
  (**varsayılan**); `gemini-3.1-flash-lite` 1,7 sn doğru; `gemini-3.8-flash` 60–70 sn;
  `gemini-3.5/3.6-flash` 30 sn'de cevap yok; `gemini-3.7-flash` 503.

### 3.3 Asistan doğrulaması: `greenchoice eval-chat` (danışmanın isteği)

Sabit 7 soru (`chat/eval_cases.py`): 20.000 TL altı A sınıfı çamaşır makinesi, en sessiz
buzdolabı, en sessiz çamaşır makinesi, Samsung mu Bosch mu, İngilizce en düşük ömür boyu maliyet,
Bitcoin, var olmayan Arçelik ZX9000. İki ölçü:

- **Doğru ürün:** önerilen ürünler koşula uyuyor mu, ilk ürün gerçekten en iyisi ya da en düşüğü
  mü; konu dışı ve var olmayan üründe hiç ürün önerilmemeli.
- **Kapsam:** en düşük değer sorularında cevap, verisi olan ürün sayısını ve eşit ürün sayısını
  rakamla yazıyor mu.

| Ölçüm (gerçek veri, 19.12.2026) | Doğru ürün | Kapsam | Değişiklik ve bulgu |
|---|---|---|---|
| 1 | 5/7 | 2/3 | İlk sürüm. Tablo skor sırasını kaybetmişti: "çamaşır", "makinesi", "sınıfı" gibi kelimeler ürün adı sayılıyordu; uygun en iyi ürün 36. satırdaydı |
| 2 | 17/21 | 6/9 | Sıra düzeltildi (yalnızca marka ve model kodu). 3 cevap çıktı sınırında kesildi; 1 yanlış kontrolün kendi hatasıydı |
| 3 | 17/21 | 3/9 | En düşük/en yüksek değer satırı denendi; eşitlik iyileşmedi, yanlışlar tam bu satırdaki en yüksek skorları seçti. **Geri alındı** |
| 4 | **21/21** | **6/9** | Kesilme ve kontrol düzeltmeleriyle. Kapsamdaki 3 yanlışın üçü de eşit ürün sayısını söylememek |

Raporda sınırlar yazılmalı: set küçük (7 soru); sıcaklık 0 olsa da aynı soru farklı ölçümlerde
farklı cevap alabiliyor; kontroller cümlenin anlamını değil ürünleri ve sayıları denetliyor.
Çalıştırma: bölüm 5, adım 5. Ağ istediği için `pytest`'e girmez; kontroller sahte modelle test edilir.

### 3.4 Arayüz

- **Liste yalnızca 100 ürün gösteriyordu** (API'nin varsayılan `limit`'i). Düzeltildi.
- **Telefonda sayfa yana taşıyordu** (grid sütunu içerikten dar olamıyordu). Düzeltildi.
- Asistandan "Ürünü incele" / "Bu ikisini karşılaştır" pencereyi kapatıp sayfayı detaya ya da
  tabloya kaydırıyor. Dil değişince eski sohbet mesajları da yeni dilde görünüyor.
- "Nasıl kullanılır?" rehberi Stitch tasarımına geçti; içerik aynı (bölüm 7'deki kurala bakın).

## 4. Yerel veri (git'te yok)

`AGENTS.md` gereği veri commit'lenmez; yorum metinleri herkese açık repoya girmemeli. Ali'nin
bilgisayarında güncel olanlar:

- `data/raw/pilot_products_v6.csv`: 400 ürünlük liste; `data/interim/products.csv`: onun kopyası
- `data/interim/reviews.csv` (5.343 satır) ve `data/interim/reviews.onceki.csv` (yedek)
- `data/interim/trendyol_adaylar.csv`, `data/interim/n11_adaylar.csv`, `data/interim/model_kodu_kontrol.csv`
- `data/raw/eprel_manual.csv`, `data/processed/greenchoice.db`
- `data/processed/chat_eval.json`: dördüncü ölçümün sonuçları ve cevap metinleri

Atahan için iki yol var: Ali bu dosyaları özel olarak (zip) paylaşır, ya da bölüm 3.1'deki
komutlar baştan çalıştırılır. Baştan çalıştırmak saatler sürer ve mağazalardaki ürünler değiştiği
için sonuç birebir aynı çıkmaz.

## 5. Gemini kurulumu (her kişi kendi anahtarıyla)

1. https://aistudio.google.com/apikey adresinden kendi anahtarını al.
2. `Copy-Item .env.example .env` ile `.env` dosyasını oluştur, anahtarı `GEMINI_API_KEY=`
   satırının sonuna yaz ve kaydet. **Anahtar `.env.example`'a yazılmaz:** o dosya repoya girer.
   Bu oturumda iki kez oraya yapıştırıldı, commit'ten önce yakalandı.
3. API'yi proje ana klasöründe başlat: `uvicorn greenchoice.api.main:app --reload --env-file .env`.
   `.env` ve yeni kod yalnızca başlarken okunur: anahtar ya da asistan kuralları değişince
   uvicorn'u Ctrl+C ile durdurup yeniden başlat.
4. Sohbet penceresinde rozet "Çevrimiçi" olmalı. Değilse altında nedeni yazar.
5. Doğruluk ölçümü (aynı `.env`'i okur, anahtarı yazdırmaz; uvicorn açık olmak zorunda değil):
   `greenchoice eval-chat --repeat 3 --out data/processed/chat_eval.json`.
   Her cevap geldikçe bir satır yazar; sorular arasında 6 sn bekler (varsayılan 10/dk), 21 soru
   yaklaşık 2,5 dk sürer. Ücretsiz kota dolarsa satırda `error rate_limited` görünür; kota
   yenilenince yeniden çalıştır. Kotayı korumak için önce `--repeat 1` ile dene.

## 5A. Atahan'ın oturumu (19.12.2026, dal `atahan/sonuc-guvenilirligi`)

Kararlar 26-29. Göreli etiket ve "Az veri" (**23.12'de onaylandı**), kapasite düzeltmesi, Altus
enerji sınıfı, Trendyol ürün sayfası yorumları. Yukarıdaki yorum ve etiket sayıları (5.221 yorum,
13/187, 189/11) bu oturumdan önceki veriye aittir; yenileri kararlarda. Yeni `reviews.csv` git'te
değil: ya özelden paylaşılır ya da `crawl-trendyol` ve `add-page-reviews` çalıştırılır.

Yeni bulgu: 400 ürünün içinde **aynı model birden çok mağazadan** girmiş (36 çift). `select-candidates`
model kodu olmayan eski ürünlerle (Beko, Arçelik, Altus, Grundig) eşleştirme yapamadığı için.
Rapordaki "400 ürün" ifadesi "400 ilan" olmalı ya da tekrarlar değiştirilmeli.

## 5B. Asistan yeniden tasarımı (19.12.2026, dal `atahan/asistan-kosullar`, karar 30)

- Gemini yalnızca soruyu koşullara çevirir; süzme, sıralama, sayım ve cevap metni kodda.
- `eval-chat` 25 soruya çıktı. Ölçüm (25 soru × 2): doğru ürün 42/50 → 50/50, kapsam sayıları 2/8 → 8/8.
  Eski tasarım `1582cdb` commit'inde. Cevaplar yerelde: `data/processed/chat_eval_eski_tasarim.json` ve
  `chat_eval_yeni_tasarim.json`.
- **Ali'den istenen:** istemi ve soru setini görmeden 10 yeni soru yazması. %100 yalnızca bu sete ait.
- Almanca cevap cümleleri anadili Almanca olan biri tarafından kontrol edilmedi.

## 5C. Skor hesabı, kendi maliyetin, paylaşma (19.12.2026, dal `atahan/skor-aciklama`, karar 31)

- Ürün detayında skorun hesabı tablo olarak: değer × ağırlık = katkı, toplamı skor.
- Kendi elektrik/su fiyatı ve haftalık yıkama sayısı toplam maliyeti yeniden hesaplar, skoru değiştirmez.
- Karşılaştırma bağlantıyla paylaşılır veya tarayıcının yazdırma penceresinden PDF kaydedilir. Bağlantı,
  site yalnızca kendi bilgisayarımızda çalıştığı sürece başka bilgisayarda açılmaz.
- Düzeltilen hata: önem dereceleri değişince detay ve karşılaştırma eski skoru gösteriyordu.
- Yeni arayüz metinlerinin Almancası anadili Almanca olan biri tarafından kontrol edilmedi.

## 5D. Raporun değerlendirme bölümü (19.12.2026, dal `atahan/degerlendirme`)

- Taslak: `docs/rapor/evaluation-section.md` (İngilizce). Veri kapsamı, skorlar, duyarlılık ve asistan ölçüldü.
- "NOT MEASURED YET" yazan yerler: yorum analizi (kappa, F1), insan değerlendirmesiyle uyum, eğitilmiş
  model için SHAP, kullanıcı çalışması. Hepsi önce etiketleme veya katılımcı istiyor; tahmin yazılmaz.
- **Raporun 3.2.3 bölümü eski:** etiketler için 70/45 sabit eşiklerini anlatıyor. Karar 26 23.12'de onaylandı, bölüm artık güncellenmeli.

## 5E. Yeni arayüz: skor şeridi ve asistan paneli (22.12.2026, dal `ali/arayuz-skor-seridi`, karar 33)

- Listede her ürünün skoru kriterlerine bölünmüş bir şerit olarak görünür; verisi olmayan kriter taralı.
- API'ye alan eklendi, var olan alan değişmedi: `points`, `imputed`, `n_reviews`, `total_cost_tl`
  (`ProductSummary`), `lifetime_years` (`Category`). Kendi tarife artık listedeki toplamı da değiştirir.
- `styles.css` dört dosyaya bölündü (`frontend/src/styles/`). Yazı tipi depoda, `npm install` gerekmez.
- Karar 31'deki hesap tablosu duruyor; "Ağırlık" sütunu "13,4 / 25" biçiminde "Skora katkı"ya girdi.
- Asistanın yalnızca görünümü değişti; soru okuma ve cevap üretme kodu (karar 30) aynı.
- 505 test. Tarayıcı kontrolleri: 3 dil, 360–1366 px, paylaşma, yazdırma, klavye. Eski veritabanıyla çalışır.
- Yeni Almanca metinler anadili Almanca olan biri tarafından kontrol edilmedi.
- **Uçtan uca test (22.12.2026, Ali'nin bilgisayarı, canlı Gemini):** 400 ürünün skoru, sırası, toplam
  maliyeti ve eksik veri işaretleri ham veriden bağımsız hesapla aynı; listedeki 400 satır API ile aynı;
  soru setinde olmayan 14 serbest sorunun 14'ü doğru. Cevap süresi 0,7–14,8 sn arasında oynadı.
- **Veritabanını yeniden üretin.** Karar 26'dan önce üretilmiş bir `greenchoice.db` eski 70/45 etiketlerini
  taşır (çamaşır makinesinde 189 Önerilir), arayüz ise %25 kuralını anlatır.
- Testte bulunan küçük konular düzeltildi (dal `ali/kucuk-duzeltmeler`, 514 test): `/api/score` bilinmeyen
  kriteri ve eksi ağırlığı artık 422 ile reddeder; iki model sorulunca, ilanları çok olsa da, her modelin en
  üstteki ilanı ve karşılaştırma düğmesi gelir; paylaşılan bağlantıda artık olmayan ürünler çıkarılır, kalanlar
  karşılaştırılır.
- Güncel veri (8.731 temiz yorum) artık iki bilgisayarda da aynı; "Az veri" ürün sayısı 221 → 93.

## 5F. Etiketçi dağılımı (23.12.2026, dal `ali/yz-etiketci`, karar 34)

- Ali'nin tablosu 100 ortak test yorumuna indi. 150 eğitim yorumunu Claude etiketledi (`etiketleme_claude.csv`,
  `data/interim/etiketleme_v2/`; git'te yok, elden paylaşılır). `collect-labels` onu kendiliğinden okur.
- Ali 100 yorumu bitirince iki tablo aynı klasöre konur ve `greenchoice collect-labels` çalıştırılır.
- Raporda açıkça yazılacak: eğitim etiketlerinin yarısı model etiketidir; ölçüm yalnızca elle etiketlenen 100 yorumladır.

## 5G. Ayrıntılı karşılaştırma (23.12.2026, dal `ali/ayrintili-karsilastirma`, karar 35)

- Karşılaştırma penceresinde "Özet / Ayrıntılı" düğmesi var. Özet eski tablodur, değişmedi.
- Yalnızca arayüz değişti; API, veritabanı ve skor aynı, yeni paket yok. Hesaplar `frontend/src/compareDetails.ts` ve
  `priceScore.ts` içinde saf fonksiyon; görünüm `components/compare/`, stil `styles/compare.css`, metinler üç dilde.
- Sunum laptoptan yapılacak: düzen 701-1920 piksel arasında 10 genişlikte denendi (Windows %100-150 ölçekleme, 1024
  piksel projeksiyon). Liste daralınca skor şeridi ürün adının altına iner.
- Dikkat: `/api/products` sınır verilmezse 100 ürün döndürür. Kategori geneli sayı çıkarırken `limit=500` kullanın.

## 6. Sıradaki işler (öncelik sırasıyla)

| # | İş | Neden / kanıt |
|---|---|---|
| 1 | **PR #30'u (birleşti) `main`'de gözden geçir** | PR zaten birleşti, yeni PR açmaya gerek yok. Bir sorun görürsen yeni dalda düzelt. Asistan kuralları ve `eval-chat` açıklanabilirlik işine de değiyor. Gözden geçirme gerekir |
| 2 | **Asistan tasarımı: koşulları kod uygulasın** (yapıldı ve ölçüldü; bkz. 5B) | Ölçümlerde kalan yanlışların çoğu sayısal süzme ve sıralamaydı (20.005 TL'yi "20.000 altı" saymak, koşula bakmadan en yüksek skoru seçmek). Model yalnızca soruyu yapılandırılmış koşullara çevirse, süzme ve sıralamayı kod yapsa bu hata sınıfı ortadan kalkar. Önce tasarım, sonra `eval-chat` ile önce/sonra ölçümü. **İki kişinin onayı gerekir** |
| 3 | **(Yapıldı, karar 27: 140/200)** **Buzdolabı kapasitesi** yalnızca 20/200 üründe var (çamaşır makinesi 136/200) | Kapsam satırı hesaplanırken görüldü. Ürün sayfasından litre okunmuyor olabilir; iş 5 ile birlikte incelenebilir. Önce gerçek sayfayı ve fixture'ı incele |
| 4 | **(Uygulandı, karar 26; 23.12'de onaylandı)** **Etiket dengesizliği.** Buzdolabında 13 "Önerilir" / 187 "Nötr", çamaşır makinesinde 189 / 11, hiç "Önerilmez" yok | Sabit eşik (70/45) ve A sınıfı yığılması. Öneri: kategori içinde göreli etiket ve 5'ten az yorumlu ürüne "Az veri". Yorumsuz ürünlerin yorum kriterleri medyanla dolduğu için avantajlı kalıyorlar. **Skorlama değişikliği, iki kişinin onayı ve karar kaydı gerekir** |
| 5 | **(Yapıldı: genel hataydı, 8 ürün, karar 27)** **Kapasite hatası.** `ty-957250711` (Altus AL CM 81050): adında "8 kg", verimizde kapasite 11 | Tek ürün mü, ürün sayfası ayrıştırmasında genel bir hata mı, bakılmadı |
| 6 | **Karar 18'i güncelle:** eşik 30 → 10, marka sınırı 12 → 50, hedef 200 | Seçim bu değerlerle yapıldı, karar kaydında yok |
| 7 | **(Yapıldı)** `import-reviews` yorum dosyasının üzerine yazıyordu | Artık eski yorumlar korunur, yalnızca yeniler eklenir, her çalıştırmada numaralı yedek alınır. Yorum modülü olduğu için sahibinin PR onayı gerekir |
| 8 | **EPREL API anahtarı** | Ömür boyu maliyet yalnızca 35/200 buzdolabında hesaplanabiliyor (kWh yok). Başvuru formu dolduruldu, beyan e-imza istiyor. Alternatif: `ENER-EPREL-HELPDESK@ec.europa.eu`'ya e-posta. Kullanım koşulları limitleri aşmayı yasaklıyor |
| 9 | **(Yapıldı: üretici E diyor, karar 28)** **Şüpheli birinci ürün:** Altus ALK471XE490L buzdolabı skor 85,1 ile ilk sırada; A sınıfı satıcının girdiği bilgi (`energy_source = shop`) | EPREL ile doğrulanmadan raporda örnek olarak kullanmayın |
| 10 | Küçük veri işleri | Ürün sayfası okunamayan 4 ürün (`n11-62314693`, `n11-38721857` ağ hatası; `ty-475812436`, `ty-848139403` sayfada ürün verisi yok); `model_kodu_kontrol.csv`'de elle bakılacak 3 ürün |
| 11 | **(Yapıldı, 25 soru)** Doğrulama setini genişlet | Bağımsız sorular hâlâ gerekiyor (bkz. 5B) |

## 6A. Ortak işler ve açık sorular (etiketleme, AHP, danışman, 19.12.2026)

Bu bölüm bölüm 6'daki teknik işlere ek. **Görev dağılımı esnek:** işler kişiye bağlı değil. O an
çalışan kişi yapar; kimse diğerini beklemez. Aynı işe iki kişi başlamasın diye başlarken kısa bir
mesaj yeter. Aşağıdaki işler görev olarak verildi.
Planlanan tarihler `docs/gorev-dagilimi.md`'den; hepsi geçti.

| İş | Plan | Durum (19.12) | Yapılacak |
|---|---|---|---|
| **Yorum etiketleme** (O2.1): 250 yorum kişi başı, 100'ü ortak; aspect başına Cohen's kappa | 10–20.11 | **22.12: Atahan bitirdi (A, 250/250); B tablosunun 100 ortak test yorumu bekleniyor; 150 eğitim yorumu model etiketli (karar 34, bölüm 5F).** Yeni havuz `data/interim/etiketleme_v2/` (karar 32), tablolar boş. Doldurmak için `greenchoice label-tool --sheet data/interim/etiketleme_v2/etiketleme_A.csv` (Ali `_B`). Ali'nin tablosu zip ile gidecek | Bitene kadar etiketler paylaşılmaz; sonra `greenchoice collect-labels` |
| **Ürün etiketleme** (O3.1): 150–200 ürün, "Önerilir / Nötr / Önerilmez" | 05–12.12 | `product_labels.csv` boş; başlanmadı | **Şimdi başla, o an çalışan kişi yapar:** eksik olan ürün etiketlemesini yap. Uzlaşmış etiket için ikinci kişi, ilkinin etiketlerine bakmadan, bağımsız etiketler. ML karşılaştırması ve SHAP buna bağlı |
| **AHP formu** (B3.1) | 05–14.12 | Doldurulmuş form yok; `data/annotations/ahp/` yalnızca README. Şablon: `data/templates/ahp_karsilastirma.yaml` | Formu doldur: `data/annotations/ahp/<ad>.yaml` (2 kategori × 15 karşılaştırma, CR < 0,1). Her katılımcı kendi dosyasını doldurur; ağırlıklar bu görüşlerden hesaplanır |
| **BERTurk** (A2.1) | 18.11–02.12 | Kod ve notebook var (`nlp/transformer.py`, `03_A_berturk_egitim.ipynb`); eğitilmiş model ve etiketli veri repoda yok; sınıf testle kapsanmıyor (torch kurulu değil) | **Açık soru:** hangi veriyle, nerede eğitildi, sonuç var mı? Yorum etiketleri gelince eğitimi ve ölçümü bu etiketlerle yap |
| **SHAP** (A3.1) | 15–31.12 | `src/` içinde SHAP kodu yok; `explain/` yalnızca şablon metin | Girdi: eğitilmiş ML modeli ve özellik matrisi (plandaki teslim tarihi **20.12**). Mevcut `main` ile üret; skorlama değişirse yeniden çalışacak tek komut olarak yaz |
| **Danışman istekleri** | belirsiz | Bilinen ikisi yapıldı: 400 ürün, LLM doğrulaması (`eval-chat`) | **Açık soru:** başka istek ve tarih var mı? Öğrenilince bu tabloya yaz |
| **EPREL e-postası** | bu hafta | Atılmadı. Ömür boyu maliyet 400 üründen 71'inde var (bir ölçümde; önceki ölçüm 35/200 buzdolabı; bu oturumda yeniden sayılmadı) | `ENER-EPREL-HELPDESK@ec.europa.eu` adresine API erişimi için e-posta gönder. Kullanım koşulları limitleri aşmayı yasaklıyor |
| **Eski dallar** `ali/komutlar`, `ali/toplanan-veri` | | `toplanan-veri` zaten `komutlar`'ın içinde. 4 commit birleşmemiş: `data/toplanan/` yedeği (karar 19), `fetch-trendyol --out`, `append-selection`, `*.zip` ignore (zaten `main`'de). `append-selection` işi sonradan yazılan `crawl-*` ve `add-candidates` akışıyla örtüşüyor | Karar ver; büyük olasılıkla kapat. Silinirse commit'ler GitHub'da kalır |

**Veri paylaşımı.** 400 ürünlük veri git'te değil, yalnızca çalıştırıp toplayan kişinin
bilgisayarında (bölüm 4). Veritabanı 10 Kasım'daki 80 ürünlük sürümde kalan kişi, güncel olanı
özelden (zip) ister: `greenchoice.db`, `reviews.csv`, `products.csv`, `pilot_products_v6.csv`,
`eprel_manual.csv`, `model_kodu_kontrol.csv`, `chat_eval.json`. Yorum metinleri herkese açık
depoya girmez; `.env` zip'e girmez.

**Bağımlılık sırası:** yorum etiketi → BERTurk eğitimi ve ölçümü · ürün etiketi → ML karşılaştırma
→ SHAP · ML modeli ve özellik matrisi → SHAP · AHP → `weighted` ağırlıkları.

## 7. Çalışma notları (bu oturumda öğrenilenler)

- **Tasarımlar yalnızca fikir.** Stitch ekranları görünüm için örnektir. Metin, sayı ve davranış
  her zaman projedeki gerçek veriye ve koda dayanır. Tasarımdaki uydurma açıklamalar alınmaz
  (ör. rehber taslağı dayanıklılığı "gövde kalitesi, garanti" diye anlatıyordu, oysa bizde yorum
  analizine dayanıyor).
- **Asistan kuralını ölçmeden değiştirme.** Bir kural ya da istem (prompt) değişikliğinden sonra
  `eval-chat` ile ölç ve sonucu karar 25'e yaz. Bu oturumda mantıklı görünen bir ekleme (en
  düşük/en yüksek satırı) ölçümde zararlı çıktı ve geri alındı. Yanlış bir cevabı incelerken
  `chat_eval.json`'daki cevap metnine bak ve doğru cevabı veritabanından kendin hesapla.
- **PR otomatik açılmaz.** Push yalnızca dala gider. `main`'e geçmesi için
  `https://github.com/bulutat/SeniorDesignProject2/compare/main...<dal>` adresinden PR açılıp
  birleştirilir. PR birleşmeden önce aynı dala gönderilen commit'ler aynı PR'a eklenir; birleştikten
  sonra gelenler için yeni PR gerekir.
- **Yapay zekâ GitHub'a gönderemiyor.** Claude GitHub uygulaması bu depoya yüklü değil; Ali'nin
  oturumunda değişiklikler yama (`.patch`) olarak İndirilenler'e bırakıldı, Ali `git apply` ile
  uygulayıp commit ve push yaptı.
- **`git apply` ve git komutları proje ana klasöründe çalıştırılır.** `frontend/` içinden
  çalıştırılınca klasör dışındaki dosyaları sessizce atlıyor.
- **Windows PowerShell:** komutlar `;` ile zincirlenir. Sanal ortam: `.\.venv\Scripts\Activate.ps1`.
  Arayüz: `cd frontend; npm run dev` (ayrı terminalde).
- Gemini'ye bağlanamayan bir yapay zekâ oturumu, ağ isteyen işi kullanıcının bilgisayarında
  çalışan bir komutla yaptırabilir (ör. `eval-chat`); anahtar hiçbir çıktıya yazılmamalı.
- **Görev dağılımı esnek.** İşleri kişi adına bağlama; görev olarak yaz. O an kim çalışıyorsa alır,
  başlarken kısa bir mesaj atar; kimse diğerini beklemez. `docs/gorev-dagilimi.md` hâlâ eski kişi bazlı planı gösteriyor;
  ekip isterse oradaki sahiplik sütunu ayrıca güncellenir.
