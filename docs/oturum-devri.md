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
  Gemini'den, model `gemini-3.5-flash-lite` (karar 25).
- Asistan artık **kapsamını söylüyor** (ör. "gürültü verisi olan 20 buzdolabı arasında") ve
  **ölçülüyor**: `greenchoice eval-chat` 7 sabit soruyu sorar, doğru cevabı veritabanından kodla
  hesaplar. Dört ölçüm yapıldı; son ölçümde **doğru ürün 21/21, kapsam 6/9** (bölüm 3.3).
- Ölçüm sırasında 3 hata bulunup düzeltildi: tablo sırası bozuluyordu, cevaplar çıktı sınırında
  kesilip kullanıcıya yarım JSON gidiyordu, ölçüm raporu JSON'a yazılamıyordu.
- Arayüzde 4 hata düzeltildi; "Nasıl kullanılır?" rehberi yeni tasarıma geçti.

## 2. Git durumu (19.12.2026)

`main` = `31d9c09`: `ruff` temiz, **378 test**, arayüz derleniyor. Açık iş dalı
`ali/asistan-dogrulama`: **411 test**, `ruff` temiz; **PR henüz açılmadı**, Atahan'ın incelemesi
bekleniyor: https://github.com/bulutat/SeniorDesignProject2/compare/main...ali/asistan-dogrulama

| PR | İçerik |
|---|---|
| #25 | Trendyol kategori sayfaları (karar 21), adayları listeye ekleme (karar 22) |
| #26 | Trendyol fotoğraflı yorumlar (karar 23), n11 ikinci mağaza (karar 24) |
| #27 | Alışveriş asistanı ilk sürüm (karar 25) |
| #28 | Asistan doğruluk iyileştirmeleri ve varsayılan model; rehber tasarımı |
| #29 | Bu devir dosyası; `AGENTS.md` önce bunu gösteriyor |
| (açılacak) | `ali/asistan-dogrulama`: kapsam uyarısı, `eval-chat`, tablo sırası ve kesilen cevap düzeltmeleri, ölçüm sonuçları (9 commit) |

`ali/asistan-dogrulama` dalındaki commit'ler, sırayla:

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
| `greenchoice fetch-reviews` (`products.csv` = v6) | 634 yeni yorum: n11 339 (113 ürün), Trendyol fotoğraflı 295 (95 ürün). Toplam 5.343. Yorumsuz ürün 5 |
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

## 6. Sıradaki işler (öncelik sırasıyla)

| # | İş | Neden / kanıt | Sahibi |
|---|---|---|---|
| 1 | **`ali/asistan-dogrulama` PR'ını incele ve birleştir** | Bölüm 2. Asistan kuralları ve `eval-chat` A'nın açıklanabilirlik işine de değiyor | A inceler |
| 2 | **Asistan tasarımı: koşulları kod uygulasın** (öneri) | Ölçümlerde kalan yanlışların çoğu sayısal süzme ve sıralamaydı (20.005 TL'yi "20.000 altı" saymak, koşula bakmadan en yüksek skoru seçmek). Model yalnızca soruyu yapılandırılmış koşullara çevirse, süzme ve sıralamayı kod yapsa bu hata sınıfı ortadan kalkar. Önce tasarım, sonra `eval-chat` ile önce/sonra ölçümü. **İki kişinin onayı gerekir** | B, A onayı |
| 3 | **Buzdolabı kapasitesi** yalnızca 20/200 üründe var (çamaşır makinesi 136/200) | Kapsam satırı hesaplanırken görüldü. Ürün sayfasından litre okunmuyor olabilir; iş 5 ile birlikte incelenebilir. Önce gerçek sayfayı ve fixture'ı incele | B |
| 4 | **Etiket dengesizliği.** Buzdolabında 13 "Önerilir" / 187 "Nötr", çamaşır makinesinde 189 / 11, hiç "Önerilmez" yok | Sabit eşik (70/45) ve A sınıfı yığılması. Öneri: kategori içinde göreli etiket ve 5'ten az yorumlu ürüne "Az veri". Yorumsuz ürünlerin yorum kriterleri medyanla dolduğu için avantajlı kalıyorlar. **Skorlama değişikliği, iki kişinin onayı ve karar kaydı gerekir** | B, A onayı |
| 5 | **Kapasite hatası.** `ty-957250711` (Altus AL CM 81050): adında "8 kg", verimizde kapasite 11 | Tek ürün mü, ürün sayfası ayrıştırmasında genel bir hata mı, bakılmadı | B |
| 6 | **Karar 18'i güncelle:** eşik 30 → 10, marka sınırı 12 → 50, hedef 200 | Seçim bu değerlerle yapıldı, karar kaydında yok | B |
| 7 | **`import-reviews` `data/interim/reviews.csv`'nin üzerine yazıyor** (varsayılan `--out`) | Çalıştırılırsa `fetch-reviews` ile gelen yorumlar kaybolur. Düzeltilene kadar çalıştırmayın | A (yorum toplama A'nın modülü) |
| 8 | **EPREL API anahtarı** | Ömür boyu maliyet yalnızca 35/200 buzdolabında hesaplanabiliyor (kWh yok). Başvuru formu dolduruldu, beyan e-imza istiyor. Alternatif: `ENER-EPREL-HELPDESK@ec.europa.eu`'ya e-posta. Kullanım koşulları limitleri aşmayı yasaklıyor | B |
| 9 | **Şüpheli birinci ürün:** Altus ALK471XE490L buzdolabı skor 85,1 ile ilk sırada; A sınıfı satıcının girdiği bilgi (`energy_source = shop`) | EPREL ile doğrulanmadan raporda örnek olarak kullanmayın | B |
| 10 | Küçük veri işleri | Ürün sayfası okunamayan 4 ürün (`n11-62314693`, `n11-38721857` ağ hatası; `ty-475812436`, `ty-848139403` sayfada ürün verisi yok); `model_kodu_kontrol.csv`'de elle bakılacak 3 ürün | B |
| 11 | **Doğrulama setini genişlet** (isteğe bağlı) | 7 soru az; Samsung/Bosch sorusunda yalnızca marka denetleniyor | B |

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
