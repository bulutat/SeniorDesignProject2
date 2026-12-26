# Oturum devri: bugünkü durum ve sıradaki işler

**Son oturum:** 26.12.2026 · **Teslim:** 25.01.2027 · Kurallar: [AGENTS.md](../AGENTS.md)

> **Bu dosyayı okuyan yapay zekâ için.** Kullanıcı "devam" derse **bölüm 0**'daki adımları sırayla yap.
> `AGENTS.md` kuralları geçerli: uydurma yok, önce test, `main`'e doğrudan commit yok. Skorlama ve sözleşme değişiklikleri
> iki kişinin onayını ister. Etiketlere kendin karar verme. **EPREL taraması, API ya da model kodu işi önerme** (Ali'de).
> Bölüm 0 ve A–F günceldir, 1–5L geçmiş kayıttır; çelişki varsa bölüm 0 geçerlidir. Oturum bitince 0 ve A–F'yi güncelle.

## 0. Buradan başla (26.12.2026 gece)

**Son değişiklik:** ikinci yorum testi bitti ve site **birleşik yönteme** geçti (karar 49 ve 50). Bütün ölçümler yeni
veritabanıyla yenilendi (bölüm A).

**Adım 1. Güncelle ve veriyi doğrula** (PowerShell, proje ana klasörü, sanal ortam açık):

```powershell
git checkout main; git pull
pip install -e ".[dev,ml,nlp]"
Get-FileHash data\interim\products.csv, data\interim\reviews.csv, data\raw\eprel_manual.csv
```

| Dosya | SHA256 başlangıcı | İçerik |
|---|---|---|
| `data/interim/products.csv` | `EF5652982463` | 400 ilan |
| `data/interim/reviews.csv` | `DB2060851A50` | yorumlar (temizlikten sonra 8.731) |
| `data/raw/eprel_manual.csv` | `36FDD77A7CB2` | 124 satır EPREL kaydı |

Tutmayan dosya varsa kullanıcıya söyle; dosya özelden istenir, Git'e eklenmez.

**Adım 2. Veritabanını al ya da kur.** `models/berturk_v1` klasörü (yaklaşık 420 MB) Git'te yoktur, Atahan'dan özelden alınır.
Modeli kurmak istemeyen hazır `data/processed/greenchoice.db` dosyasını (6 MB) alabilir; site için o yeter.

```powershell
greenchoice build --source interim --eprel data/raw/eprel_manual.csv --nlp hybrid --nlp-model models/berturk_v1
uvicorn greenchoice.api.main:app --reload --env-file .env
```

Kurulum ekran kartı olmadan yaklaşık 6-12 dakika sürer. Beklenen: 83 önerilir, 251 nötr, 66 önerilmez, 3.431 bahis. `--nlp`
yazılmazsa eski kurallar kullanılır ve site eski yönteme döner. `frontend` klasöründe `npm run dev`. Arayüz testleri (`npm test`)
Node 20'de `.ts` dosyalarını açamadığı için başlamaz; daha yeni Node gerekir.

**Adım 3. Sonrası** (sırayla): yorum alıntısı (bölüm D, iş 8) → SHAP açıklamaları (iş 7) → `study-pairs` ve kullanıcı
çalışması (iş 9) → rapor, sunum, video (iş 11) → yayına alma (iş 10).

**İkinci test artık görüldü:** kural ya da model bu sonuçlara bakılarak değiştirilirse yeni bir test gerekir.

**Bekleyenler:** kullanıcı çalışması için danışmana etik izin sorulmadı · karar 51 (Google Form) için Ali'nin onayı · skor modelinin sonucu değişti (bölüm A),
raporda nasıl yazılacağına iki kişi karar vermeli · karar 37, 38, 39 ve 44 için Ali'nin yazılı onayı.

## A. Durum özeti (25.12.2026)

| Konu | Durum |
|---|---|
| Veri | 400 ilan (200 + 200), 8.731 temiz yorum. İki bilgisayarda aynı olmalı (19.12 verisi) |
| Yorum analizi | Sitede **birleşik yöntem** (`hybrid_v0`) çalışıyor (karar 50) |
| **Eğitilmiş model** | Atahan'ın bilgisayarında `models/berturk_v1/` (Colab, 320 + 80 yorum), `models/tfidf_lr_v2.joblib`, `models/scorer_etiket_hybrid/`, `models/scorer_yeni_hybrid/`. İkinci test sonucu aşağıda |
| Yorum etiketleri | **Birleşti (25.12).** Ortak 100 yorumda 18 farklı etiket birlikte karara bağlandı, kararsız 0. Uyum: `data/annotations/kappa.csv` |
| Ürün etiketleri | **Birleşti (25.12).** 150 ürün: 74 önerilir, 66 nötr, 10 önerilmez. Ortak 50 üründe aynı etiket %36, ağırlıklı kappa **0,17 (zayıf)**; 32 ürüne birlikte karar verildi. Raporda yazılmalı |
| EPREL | **Bitti (25.12).** 62 satır tarayıcıdan (karar 40), 8 satır API'den (karar 41). `eprel_matched` 117; tüketim 141 üründe biliniyor (65 buzdolabı, 76 çamaşır makinesi). `eprel_manual.csv` 124 satır, özelden gönderilir |
| Enerji etiketleri | **25.12 (karar 42):** ilan fotoğraflarındaki etiketlerden 126 satır. Tüketim artık **267 / 400** üründe (131 buzdolabı, 136 çamaşır makinesi), sınıf 382. **26.12 (karar 46):** 9 üretici etiketinden 13 satır daha; tüketim **280 / 400** (133 buzdolabı, 147 çamaşır makinesi), sınıf 385, dağılım 91 önerilir, 248 nötr, 61 önerilmez. Karar 48 sonrası: 91 / 249 / 60 |
| Skor | Ağırlıklı toplam; dayanıklılık %10 (karar 49). Dağılım 83 önerilir, 251 nötr, 66 önerilmez. Eğitilmiş modeller sitede kullanılmıyor |
| Asistan | Yeni veritabanıyla 100 soruda **96 doğru** (26.12) |
| Arayüz | Skor şeridi, ayrıntılı karşılaştırma, laptop düzeni; üç dil. 24.12: tanıtım paneli, yeni açılır menüler, solma ve kayma geçişleri (`frontend/src/motion.ts`), karşılaştırma açılırken donma giderildi. Yalnızca arayüz |
| Test | 633 test ve 33 arayüz testi geçiyor (26.12). `ruff` 0.16.9 `tests/test_sheets.py:74` için bir uyarı veriyor (DTZ001, eski dosya); düzeltilmedi |

### 25.12 ölçümleri (Atahan)

**Yorum yöntemleri**, 100 test yorumu (43 etiket):

| | P (mikro) | R (mikro) | F1 (mikro) | F1 (makro) |
|---|---|---|---|---|
| Kural tabanlı | 0,667 | 0,326 | 0,438 | 0,219 |
| TF-IDF + LR | 0,366 | 0,698 | 0,480 | 0,282 |
| BERTurk | bu testte ölçülmez (karar 45) | | | |

Makro değer, yöntemin bulduğu ya da testte geçen etiketlerin ortalamasıdır. Testte dayanıklılık hiç geçmiyor, enerji ve arıza
ikişer kez geçiyor; bu konular için sonuç çıkarılamaz. Kural tabanlı yöntem 22 servis etiketinin hiçbirini bulmuyor.
Düzeltilen iki ölçüm hatası: `eval-nlp` yalnızca "performans" etiketli yorumları testten atıyordu; `train-nlp` öğrenilmeyen
"performans" etiketini puana katıyordu.

### İkinci yorum testi (26.12, karar 45)

100 yeni rastgele yorum, 40 etiket. İki kişi ayrı ayrı etiketledi, 9 fark birlikte karara bağlandı. Her yöntem **bir kez** ölçüldü;
bundan sonra kural ya da model bu sonuçlara bakılarak değiştirilmez. **Raporun ana sonucu bu tablodur.**

| | P (mikro) | R (mikro) | F1 (mikro) | F1 %95 aralık | F1 (makro) |
|---|---|---|---|---|---|
| **Birleşik (`hybrid`)** | 0,825 | 0,825 | **0,825** | 0,72–0,91 | 0,556 |
| BERTurk (`berturk_v1`) | 0,762 | 0,800 | 0,780 | 0,67–0,87 | 0,426 |
| Genişletilmiş kurallar (`rule_v1`) | 0,857 | 0,600 | 0,706 | 0,57–0,82 | 0,336 |
| TF-IDF + LR (`tfidf_lr_v2`) | 0,525 | 0,775 | 0,626 | 0,50–0,74 | 0,371 |
| Eski kurallar (sitede) | 0,750 | 0,300 | 0,429 | 0,27–0,56 | 0,143 |

Aralıklar 10.000 yeniden örneklemeyle (bootstrap, yorum düzeyinde) hesaplandı. Birleşik yöntemin farkı: eski kurallara karşı +0,40
(0,25–0,55), BERTurk'e karşı +0,04 (0,01–0,09), genişletilmiş kurallara karşı +0,12 (0,00–0,25; sınırda).
**Sınırlar:** 40 etiketin 31'i gürültü (olumlu) ve servis (olumlu); dayanıklılık 3, enerji 2, olumsuz gürültü 1 kez geçiyor, arıza hiç
geçmiyor. Dayanıklılığı hiçbir yöntem bulamadı. Bu konular ve arıza için sonuç çıkarılamaz. Makro değerin paydası
yöntemden yönteme değişir. Etiket uyumu (kappa): servis 0,92, gürültü 0,96, performans 0,96, dayanıklılık 0,80, enerji 0,66, arıza 0
(2 işarete karşı 0). Dosyalar: `data/annotations/test_v2/`.

**Skor modelleri (26.12, birleşik yöntem ve karar 48-49 ile)**, 150 ürün, 5 × 5 çapraz doğrulama, makro F1 (standart sapma):

| | Etiketlerken görülen EPREL verisi (ana sonuç, karar 43) | Güncel veri (ek sonuç) |
|---|---|---|
| Rastgele orman | **0,525** (0,103) | 0,490 (0,106) |
| XGBoost | 0,495 (0,103) | **0,507** (0,110) |
| Lojistik regresyon | 0,449 (0,095) | 0,436 (0,096) |
| Şimdiki kural | 0,430 (0,073) | 0,475 (0,094) |
| Hep en sık etiket | 0,220 (0,004) | 0,220 (0,004) |

Ana sonuçta en iyi model ile kural arasındaki fark 0,095, yani yaklaşık bir standart sapma; güncel veride 0,032. Etiketler 150
ürünle sınırlı ve uyumları zayıf olduğu için kesin üstünlük söylenemez. Kuralın ana sonuçtaki değeri 25.12'de 0,471 idi.
Skorun insan etiketiyle sıra korelasyonu (Spearman): ana sonuçta buzdolabı 0,43, çamaşır makinesi 0,28; güncel veride 0,42
ve 0,28. SHAP'e göre en etkili kriter yine fiyat avantajı, ikinci sırada servis (ana sonuç) ve enerji (güncel veri).

### 25.12'de yapılanlar

- **B tablosu ve B'nin 100 ürünü** etiketlendi. Kararları etiketçi kendisi verdi; yorum tablosundaki `note` metinlerinin
  özetinde yapay zekâdan yardım aldı. Raporda yazılmalı.
- **EPREL (PR #53, karar 40):** 62 satır, yapay zekâ destekli tarayıcı aramasıyla. Eşleşen ürün 48 → 110.
- **Site kontrolü (yeni veriyle):** 400 ürünün sınıfı, tüketimi, maliyeti, skoru ve etiketi beklenen değerlerle aynı.
  Liste, filtre, karşılaştırma, tarife, öncelikler ve asistan çalışıyor; 1280, 1366 ve 1920 genişlikte taşma yok.
- **EPREL API taraması bitti (karar 41):** 252 barkoddan 1'i bulundu. Marka kataloglarıyla birlikte 8 satır eklendi,
  7'si eşleşiyor (110 → 117). Etiket dağılımı 93 önerilir, 247 nötr, 60 önerilmez (önce 95, 242, 63).
  Ali'nin veritabanı bu veriyle yeniden kuruldu.

### 23.12'de yapılanlar

| PR | İçerik | Nerede |
|---|---|---|
| #40 | Geçersiz ağırlık reddi, iki modeli en iyi ilanlarıyla karşılaştırma, kayıp ürünlü bağlantı | 5E |
| #41 | Model etiketçisi: 150 eğitim yorumu (karar 34) | 5F |
| #42 | Ayrıntılı karşılaştırma ve laptop düzeni (karar 35) | 5G |
| #43 | Karşılaştırma bölümleri kutu içinde. Ürün ayrıntısına "Kapat" düğmesi. Düzeltilen hata: karşılaştırmadan çıkarılan ürünün ayrıntısı ekranda kalıyordu. En çok 4 ürün uyarısı, tek kategori karşılaştırması | `components/compare/`, `ProductDetailPanel.tsx` |
| #44 | Yorum kutusu: renk açıklaması, olumlu oranı, az yorumda nokta; "söz" yerine "yorum" | `TopicOpinion.tsx`, `ReviewTopics.tsx` |
| #45 | Karar 26, 30 ve 31 iki kişi tarafından onaylandı | `decisions.md` |
| #46 | `greenchoice label-rule` ölçümü ve 40 soruluk asistan ölçümü (26/40) | `duyarlilik-analizi.md`, `asistan-olcumu.md` |
| #47 | Asistan: yeni arama alanları, ad içinde arama, uygulayamadığını söyleme; dondurulmuş 100 soru (karar 36) | `chat/`, `asistan-olcumu.md` |

### Ölçümlerden çıkanlar

- **Karar 26 (etiket sınırı):** %25'lik gruplar ve en az 5 yorum şartı kaldı; denenen sınırlar içinde en kararlısı %25.
- **Dayanıklılık puanı yorumu çok olan ürünü kayırıyor** (eski yöntemde; 26.12 ölçümü `duyarlilik-analizi.md` sonunda)**:** kural tabanlı yöntem 305 olumlu, 7 olumsuz bahis buluyor.
  Formül henüz değişmedi; karar 100 test yorumunun etiketinden sonra (iş 5).
- **Asistan:** 95/100, %95 güven aralığı yaklaşık %89–%98. Soruları, kuralları ve kodu aynı dil modeli (Claude) yazdı;
  raporda bu sınır yazılmalı. İlk 40 sorunun tekrar sonucu (38/40) kullanılmaz, sistem onlara bakılarak düzeltildi.
  Kalan hatalar: bütçeyi "en ucuz" sıralaması sanmak, adda "inverter motor" gibi uzun ifade aramak, "basit" isteğini ad
  kelimesi saymak, "3 kişilik" isteğini katamadığını yazmamak. Marka sıralaması yapılamaz.
  **Bu hataları 100 soruya bakarak düzeltirsen raporlanacak sayı için yeni soru seti gerekir.**

## B. Etiketleri birleştirme ve model eğitimi (adım adım)

**Körlük kuralı.** Yorum etiketleri iki tarafta da bitti, birleştirilebilir. **Ürün etiketlerinde kural sürüyor:** iki kişi de
kendi 100 ürününü bitirmeden B'nin ürün etiketleri A'yı etiketleyen kişiye gösterilmez ve söylenmez. Depo herkese açık:
`collect-labels` ve `collect-product-labels` çıktıları (`data/annotations/`) uzlaşma bitene kadar commit edilmez,
dağılımları PR'a yazılmaz. Yorum metni içeren dosyalar (`data/interim/`) hiçbir zaman commit edilmez.

Komutlar proje ana klasöründe ve sanal ortam açıkken çalışır. Model paketleri: `pip install -e ".[dev,ml]"`; BERTurk'ü
bilgisayarda çalıştırmak için ayrıca `nlp`.

**Adım 1. Yorum etiketlerini birleştir.** `data/interim/etiketleme_v2/` içinde şu dört dosya olmalı: `etiketleme_A.csv`,
`etiketleme_B.csv`, `etiketleme_claude.csv`, `pool.csv`.

```bash
greenchoice collect-labels      # uyum (kappa.csv), altın etiket (reviews_gold.csv), anlaşmazlıklar (uzlasma.csv)
```

**Adım 2. Uzlaşma.** Kolay yolu: `greenchoice decide --sheet data/interim/etiketleme_v2/uzlasma.csv` (ürünler için
`data/interim/urun_etiketleme_v2/urun_uzlasma.csv`); sayfa iki etiketi ve notları gösterir, kararı aynı dosyaya yazar. `data/interim/etiketleme_v2/uzlasma.csv` içindeki `decision` sütununu iki kişi birlikte doldurur, sonra aynı
komut tekrar çalışır. Çıktıdaki `undecided` 0 olmalı. Kappa ilk, bağımsız etiketlerden hesaplanır; uzlaşma onu değiştirmez.

**Adım 3. Üç yöntemi ölç.** Üçü de elle etiketlenen aynı 100 test yorumunda ölçülür.

```bash
greenchoice eval-nlp            # 1) kural tabanlı yöntem
greenchoice train-nlp           # 2) TF-IDF + LR -> models/tfidf_lr_v0.joblib (test sonucunu da yazar)
greenchoice export-nlp-data     # 3) BERTurk için train/val/test -> data/interim/nlp_egitim/
```

BERTurk `notebooks/03_A_berturk_egitim.ipynb` ile Colab'da (T4 GPU) eğitilir: üç CSV yüklenir, hücreler sırayla çalıştırılır,
inen `berturk_v0.zip` `models/berturk_v0/` altına açılır. Test hücresi yerine model bilgisayarda da ölçülebilir:
`greenchoice eval-nlp --nlp berturk --nlp-model models/berturk_v0` (`nlp` paketleri gerekir). **Test bir kez çalıştırılır**; ayar yapılacaksa yalnızca
doğrulama bölümüne bakılır. Üç tablo (P, R, F1) rapor için saklanır.

**Adım 4. Yöntemi seç ve veritabanını kur.** Seçim iki kişinin kararıdır ve `decisions.md`'ye yazılır. BERTurk seçilirse:

```bash
greenchoice build --source interim --eprel data/raw/eprel_manual.csv --nlp berturk --nlp-model models/berturk_v0
```

**Adım 5. Ürün etiketlerini birleştir.** İki kişi de 100 ürününü bitirince `urun_etiket_A.csv` ve `urun_etiket_B.csv`,
`urun_havuzu.csv` ile aynı klasörde (`data/interim/urun_etiketleme_v2/`) olur. A tablosu bitmediyse:
`greenchoice label-products --sheet data/interim/urun_etiketleme_v2/urun_etiket_A.csv`. `product-pool` yeniden çalıştırılmaz.

```bash
greenchoice collect-product-labels   # uyum ve urun_uzlasma.csv; decision doldurulur, tekrar çalıştırılır
```

**Adım 6. Skor modeli ve SHAP** (karar 38).

```bash
greenchoice train-scorer        # LR, RF, XGBoost ile şimdiki kuralı karşılaştırır, SHAP'i de hesaplar
```

Çıktılar `models/scorer/` altında (Git'e girmez): `report.json` karşılaştırma, `shap_values.csv` ürün başına SHAP,
`model.joblib` model. SHAP için ayrı komut yok. Eğitilen modelin kuralı geçememesi de geçerli bir sonuçtur, raporda yazılır.

- **Sıra önemli:** skor modelinin girdilerinden bir kısmı yorum analizinden gelir. Adım 4'te yöntem değişirse
  `train-scorer` yeni veritabanıyla yeniden çalıştırılır.
- **Karar gerekiyor (iki kişi):** ürünler etiketlenirken bazılarının tüketimi "Bilinmiyor" görünüyordu, EPREL
  güncellemelerinden sonra biliniyor (karar 40 ve 41). Model etiketleyenin gördüğü veriyle mi,
  güncel veriyle mi eğitilecek? Eski veriyi de deneyebilmek için **54 satırlık eski dosya `eprel_manual.yedek.csv` adıyla saklı olmalı**
  (özelden gelen pakette var; üzerine yazma). Sonra adım 4'teki yöntemle ayrı bir veritabanı kurulur
  (`build ... --eprel data/raw/eprel_manual.yedek.csv --db data/processed/greenchoice.etiket.db`) ve
  `train-scorer --db data/processed/greenchoice.etiket.db` ile kullanılır.

**Raporda yazılacak sınırlar:** 150 eğitim yorumunu bir dil modeli etiketledi (karar 34); 100 ürünün etiketi tek kişinin
görüşüdür (karar 37); en iyi model ölçüldüğü katmanlarla seçilir (karar 38).

## C. Git ile gelen ve gelmeyen

| Git ile gelir (`git pull`) | Özelden gönderilir | Her kişinin kendisinin |
|---|---|---|
| Bütün kod, testler, arayüz | `etiketleme_claude.csv` ve `etiketleme_B.csv` (25.12'de verildi) | `.env` (Gemini ve EPREL anahtarları; **EPREL anahtarı takım içinde de paylaşılmaz**) |
| 100 asistan sorusu ve kuralları (`chat/eval_cases_100.py`) | `urun_etiket_B.csv`: A tablosunun 100 ürünü bitince | |
| Kararlar, ölçümler, bu dosya | Eğitilince model klasörü | |
| | `eprel_manual.csv` (124 satır) ve `eprel_manual.yedek.csv` (54 satır), ikisi de `data/raw/` | |

Veriyi denetlemek için: `reviews` tablosu 8.731, `products` 400 satır olmalı. Farklıysa bölüm 4'teki dosyalar özelden istenir.
Eski veritabanıyla asistan ölçümünün sayıları farklı çıkar.

Çalıştırma: `uvicorn greenchoice.api.main:app --reload --env-file .env`, ayrı terminalde `cd frontend; npm run dev`,
site http://localhost:5173. **26.12'de `three` paketi eklendi:** `git pull` sonrası `frontend` klasöründe bir kez
`npm install`.

## D. Sıradaki işler

İşler kişiye bağlı değil: o an çalışan alır, başlarken kısa bir mesaj atar. Tek istisna 4. iş ve EPREL (Ali).

| # | İş | Beklediği | Takvim | Ayrıntı |
|---|---|---|---|---|
| 1 | ~~İkinci test ve BERTurk (karar 45)~~ | | Bitti 26.12 | Site birleşik yönteme geçti (karar 50) |
| 2 | ~~AHP formları~~ | | Bitti 25.12 | İki form tutarlı; ağırlıklar değişmedi (karar 44) |
| 3 | ~~A tablosunun 100 ürün etiketi~~ | | Bitti 25.12 | Karar 37, 38, 39 ve 44 için Ali'nin yazılı onayı eksik |
| 4 | **EPREL (Ali):** eşleştirmeyi artırma denemeleri, model kodu çıkarıcısındaki iki hata (önce test) | Yok | | Bölüm E, "Model kodu çıkarıcısı" |
| 5 | Dayanıklılık formülü kararı | 1 | | İnsanlar da az olumsuz bulursa sorun formülde; çok bulursa çıkarıcıda. Seçenekler `duyarlilik-analizi.md`. İki kişinin onayı |
| 6 | ~~ML karşılaştırması~~ | | Bitti 25.12 | Yorum yöntemi değişirse `train-scorer` yeniden çalıştırılır |
| 7 | SHAP açıklamaları | 6 | 31.12 | `train-scorer` bütün ürünler için yazar: `models/scorer/shap_values.csv` (Git'e girmez). Kriter sütunları `contributions` ile aynı biçimdedir. Siteye bağlanmadı |
| 8 | Açıklamaya kısa yorum alıntısı | 1 | 31.12 | `review_aspects.evidence` alanı var, API'de gösterilmiyor. Yazar adı alınmaz |
| 9 | Kullanıcı çalışması | Etik kurul cevabı, en az 20 cevap | Ocak | Ekran hazır (karar 39): son skorlardan sonra bir kez `greenchoice study-pairs`, sonra `greenchoice study-tool --who A` (Ali `B`). Plan: `kullanici-calismasi.md`, 10–15 kişi |
| 10 | Yayına alma | | 13–20.01 | Dağıtım dosyası yok |
| 11 | Rapor, sunum, demo videosu | | 25.01 | Bölüm 3.2.3 karar 26'ya göre güncellenecek; `rapor/evaluation-section.md` içindeki "NOT MEASURED YET" yerleri; asistanın yeni ölçümü. Demo Windows laptopta |
| 12 | ~~Enerji puanı kuralı~~ (26.12, karar 48) | | | Uygulandı. **`greenchoice build` yeniden çalıştırılmalı**; skorlardan ölçülen rapor sayıları yeni veritabanıyla yenilenmeli |

**Küçük işler:** aynı ürünün birden çok ilanı (26.12 ölçümü: adı birebir aynı 4 buzdolabı ve 7 çamaşır makinesi grubu,
12 fazla ilan, hepsi farklı mağazalardan; 2 çamaşır grubunda etiketler çelişiyor; ayrıntı panelinde diğer ilan
gösteriliyor, karar 47): raporda "400 ilan" yazılmalı veya tekrarlar
değiştirilmeli · karar 18'i güncelle (eşik 30 → 10, marka sınırı 12 → 50, hedef 200) · ~~buzdolabı ömrü için kaynak~~ (26.12, karar 12) ·
~~Nisan 2026'dan sonraki elektrik tarifesi~~ (26.12, karar 15; Ocak'ta yeniden bak) · Almanca metinlerin kontrolü · ürün sayfası okunamayan 4 ürün ve
`model_kodu_kontrol.csv`'deki 3 ürün · eski dallar `ali/komutlar`, `ali/toplanan-veri` için karar.

## E. Bekleyen dış konular

- **EPREL:** Yardım masası 23.12'de yanıtladı: basit dijital imza kabul, elle atılmış imza kabul değil, toplu veri dosyası
  verilmiyor. Tüketim (ve toplam maliyet) 141 üründe biliniyor (karar 40 ve 41).
  **API anahtarı 25.12'de geldi.** Doğrulananlar: `GET https://eprel.ec.europa.eu/api/products/<grup>`, başlık `x-api-key`,
  `modelIdentifier` kod başlangıcıyla da arar; alanlar `energyClass`, `energyConsAnnualV2` (buzdolabı),
  `energyConsPer100Cycle`, `waterCons`, `noise`. `collect/eprel.py` hâlâ eski taslaktır, bunlarla güncellenmedi.
  Sınır saniyede 5 istek; anahtar yalnızca birden çok model döndüren adreslerde kullanılır ve kimseyle paylaşılmaz.
  Tarama bitti: yanıtlar `data/raw/eprel_api/` altında (Git'e girmez). Tarama betiği depoda değil, Ali'nin
  bilgisayarında (`eprel_tara.py`). Marka adıyla aramada Arçelik, Profilo, Regal, Dijitsu, Uğur ve Besa için kayıt
  dönmedi; başka tedarikçi adıyla kayıtlı olup olmadıkları bakılmadı. Eşleşmeyen ürünlerin çoğunda model kodu yok.
- **Model kodu çıkarıcısı:** (1) `Bosch Kgn76cıe0n` adından kod `Kgn76c` diye kırpılıyor (noktasız ı);
  `eprel_manual.csv`'de KGN76CIE0N kaydı bu yüzden `Kgn76c` koduyla duruyor, **çıkarıcı düzelince satırın kodu da
  değiştirilmeli**. (2) `Electrolux EW6F9452T` için kod boş kalıyor; EPREL satırı dosyada hazır, kod gelince eşleşmeli.
- **n11'deki yıllık tüketim (öneri, karar verilmedi):** kaydedilmiş n11 sayfalarının özellik tablosunda, EPREL'de eşleşmeyen
  43 buzdolabı için sayı var. İki kaynakta da sayısı olan 7 buzdolabında değerler aynı. Sınıfıyla çelişen satırlar elenmeli.
  Çamaşır makinesinde alan güvenilir değil (yıllık ve 100 yıkamalık değerler karışık).
- **Danışman:** istekleri daha çok ürün, daha iyi arayüz ve LLM ile doğrulamaydı. Üçüncüsüyle tam olarak ne
  kastettiği (asistan ölçümü mü, skorların bir LLM ile denetlenmesi mi) **netleştirilmeli**.

## F. Bağımlılık sırası

Yorum etiketi → BERTurk ölçümü → son veritabanı · ürün etiketi → ML → SHAP · AHP → ağırlıklar · hepsi → kullanıcı
çalışması ve rapor. Yorum analizi değişince `greenchoice eval-chat --questions new100 --env-file .env` ile asistan
yeniden ölçülür; doğru cevaplar yeni veritabanından hesaplanır.

---

# Geçmiş kayıt (17–23.12.2026)

## 1. Kısa özet (19.12.2026)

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
kodun birleşmiş haliyle gözden geçirilmesi ve ortak işler (güncel liste: bölüm D).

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
indi. Karar 18'de hâlâ 30 ve 12 yazıyor; bu değişiklik henüz belgelenmedi (bölüm D, küçük işler).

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

## 5H. Site ve veri denetimi (26.12.2026)

**Denetlenen:** `main` (#60 sonrası) ile `ali/arcelik-etiketleri` birleşimi. 612 test ve ön yüz derlemesi geçti. Açık
sitedeki 400 ürünün skor, etiket, sınıf, fiyat, toplam maliyet, tüketim ve kapasitesi birleşik kodun kurduğu
veritabanıyla birebir aynı. Sınıf ile tüketim tutarlı (çamaşır, kWh/100 yıkama: A en çok 54, B 57–58, C 66–68, D 69–79,
E 90). Tüketimi bilinen 147 çamaşır makinesinin hepsinde su da biliniyor.

**Düzeltilen:** API aramasında büyük harf ve Türkçe harf; rehberdeki enerji kaynağı metni.

**Sonradan uygulandı (26.12, karar 48).** Denetim sırasında tüketim bilinmiyorsa enerji puanı yalnızca sınıftan hesaplanıyordu
(`scoring/criteria.py`). A sınıfında tüketimi bilinen 132 çamaşır makinesinin ortalaması 85, bilinmeyen 36'sının puanı
100; tam puanlı 37 üründen 36'sında tüketim yok ve kaynakları mağaza bilgisi ya da ilan başlığı. Denenen seçenek:
eksik tüketim puanını aynı kategori ve sınıfın medyanıyla doldurmak. Sonuç: 105 üründe skor değişiyor (en çok −2,5
çamaşır, +2,8 buzdolabı), 32 üründe etiket değişiyor (16'sı öneri yönünde yukarı, 16'sı aşağı), çamaşır ilk 10'undaki
tüketimsiz 2 ürün çıkıyor.

**Bilinen veri çelişkileri (değiştirilmedi):**
- Vestel NF52111: bir ilanda F (mağaza), diğerinde E (üretici etiketi). Vestel CMI 106321: B (mağaza) ve A (ilan etiketi).
- `hb-HBC0000ECIRB3` (Siemens WG52K2ZSTR): ilan adında "B Enerji Sınıfı", EPREL'de A; site adı olduğu gibi gösterir.
- `ty-1115205516`: 3 kg taşınabilir mini makine tam boy makinelerle aynı kategoride; "15.000 TL altı" yalnızca onu döndürür.
- "Fiyat/performans" hızlı işleminde ilk ürün (`ty-931326334`) için enerji sınıfı ve tüketim yok.
- `lifetime_cost`, tüketimi bilinip suyu bilinmeyen çamaşır makinesinde suyu 0 sayar. Bugün böyle ürün yok.

## 5I. Açılış sahnesi ve animasyonlar (26.12.2026, dal `ali/threejs`)

Yalnızca arayüz değişti; API, veritabanı ve skorlar aynı (400 ürünün verisi öncekiyle birebir).

- **Açılış sahnesi:** sekme başına bir kez, "Geç" düğmeli, yaklaşık 5 saniye. "Hareketi azalt" açıksa, WebGL yoksa,
  paylaşılan bağlantıda (adreste `?` varsa) ve tarayıcı depolaması kapalıysa gösterilmez. Tekrar görmek için yeni sekme.
- **Asistan:** karşılama ekranında küçük 3B işaret, cevap beklerken dönen yaprak, düğmede bir kez halka.
- **Rehber:** "Kriterler"de ağırlık çubuğu, "Sonuçları okuma"da örnek skor şeridi (gerçek ürün olmadığı yazılı).
- **Düzeltilen iki hata:** başka kategorinin ürünleri olan bağlantı onları karşılaştırmaya alıyordu; cevap beklerken
  "Sohbeti temizle"ye basılınca eski cevap temiz sohbete düşüyordu.
- **Veri kontrolü:** `eprel_manual.csv`'nin 124 satırından 118'i ham API yanıtlarında bulundu, sınıf, tüketim, su, gürültü
  ve model adı aynı. Kalan 6 satır tarayıcıdan toplanmıştı, API önbelleğinde yok. Eşleşen 117 üründe marka uyuşmazlığı yok.
- **Açık:** `ty-831279603` (Siemens KG55NVIE0N) kapasitesi ilan başlığından 530 L; EPREL'in net hacmi 483 L. Kapasite
  kaynağının önceliği değiştirilmedi.
- **Açık:** `npm audit` `vite` 5.4.10 için uyarı veriyor (geliştirme sunucusu). Sürüm yükseltme ayrı bir iş.

## 5J. Sahnelerin iyileştirilmesi ve rehber (26.12.2026, dal `ali/threejs-2`)

Yalnızca arayüz değişti; API, veritabanı ve skorlar aynı (400 ürünün verisi öncekiyle birebir). Yeni paket yok.
Aşağıdakiler 5I'deki "Asistan" ve "Rehber" maddelerinin yerine geçer.

- **Açılış sahnesi:** daha ayrıntılı buzdolabı (kapısı açılıp içi aydınlanıyor) ve çamaşır makinesi. İlk kare bu
  bilgisayarda (Intel UHD) 0,3–0,5 sn sürüyor; animasyon ilk kareden sonra başladığı için sıçrama olmuyor.
- **Kategori geçişi:** seçilen cihazın 2 saniyeden kısa sahnesi; tıklama ya da Esc atlar. Sohbetten yapılan geçişte,
  "hareketi azalt" açıkken ve WebGL yokken oynamaz.
- **Asistan:** 3B küre kaldırıldı; devre damarlı yaprak (SVG) karşılama ekranında, düğmede, panel başlığında ve cevap
  beklenirken görünüyor.
- **"GreenChoice nedir?":** fiyat, enerji ve yorumların skora aktığı küçük animasyon.
- **Rehber:** "Sonuçları okuma"da açık kategorinin skor dağılımı (etiket sayıları ve eşikler ekrandaki ürünlerden),
  "Veri ve sınırlar"da veri kaynakları, alan ve kriter başına veri miktarı, başlıklara ayrılmış sınırlar.
- **Testler:** `frontend` içinde `npm test` (11 test, Node 22.18+). CI şu an Node 20 kullanıyor ve bu testleri
  çalıştırmıyor; eklemek için CI'da Node 22 ve `npm test` adımı gerekir.
- **Kontrol:** pytest 612, `npm ci` + build, tarayıcıda açılış 16/16 ve geçiş 9/9 senaryo, üç dil.

## 5K. Asistan seçili ürünleri karşılaştırıyor (26.12.2026, dal `ali/asistan-secim`)

- Listede ürün seçiliyken "Asistana sor" artık seçilenlerle başlıyor: skorda önde olan ve farkı yaratan kriter, en
  düşük fiyat ve toplam maliyet, her ürünün en güçlü ve en zayıf kriteri, karşılaştırma tablosunu açan düğme. Tek
  üründe o ürünü özetliyor. Sunucuya istek gitmiyor, API değişmedi (`frontend/src/selectionSummary.ts`, 7 test).
- **Açık:** seçili ürün hakkında serbest soru ("bu sessiz mi?") cevaplanmıyor; `ChatRequest`'e ürün kimlikleri
  eklemeyi ve `chat/` mantığını gerektirir, iki kişinin onayı gerekir.
- Aynı gün düzeltme (dal `ali/asistan-takip`): PR #65 sonrası iki hata bulundu. Asistan açıkken yapılan seçim cevaba
  yansımıyordu; sohbetteki düğmeler "Karşılaştır / Karşılaştırmada" yazıyor ama yalnızca seçime ekleyip çıkarıyordu.
  Artık açık asistan seçimi takip ediyor (`selectionFeed.ts`, 6 test) ve düğmeler "Seçime ekle / Seçimden çıkar".
  Sohbet başka konuya geçtiyse tek ürün araya girmiyor, iki ve üzeri karşılaştırma sona ekleniyor.
- Bir soru cevap beklerken yapılan seçim, cevap geldikten sonra yansıyor.

## 5L. "Önceliklerim" testi ve iki düzeltme (26.12.2026, dal `ali/onceliklerim-duzeltme`)

Yalnızca arayüz; API, veritabanı ve skor kuralı aynı.

- **Düzeltildi:** hiçbir seçim değiştirilmeden "Yeniden sırala"ya basınca ürünlerin çoğunun sırası değişiyordu (200
  üründen buzdolabında 174, çamaşırda 181), çünkü paneldeki başlangıç seçimleri varsayılan ağırlıkların yuvarlanmış
  hâli. Artık değişmemiş seçimler varsayılan ağırlık demek (`weightLevels.ts`).
- **Düzeltildi:** asistan kartları öncelik seçiliyken varsayılan puanı gösteriyordu; artık listedeki puan, etiket ve
  şerit (`listedProducts.ts`).
- **Açık (iki kişi):** tek bir seçim değişince bütün ağırlıklar 0/1/2 oranlarına dönüyor; varsayılan oranlardan
  sıçrama büyük olabiliyor.
- **Açık:** asistanın hangi ürünleri seçeceği ve serbest sorunun cevap metni hâlâ varsayılan puana göre; istek
  ağırlıkları göndermiyor (API değişikliği, iki kişinin onayı).
- **Açık:** yalnızca "Servis ve arıza" seçilirse 200 buzdolabının 170'i 100 alıyor; sıralama anlamsız, herkes "Nötr".
- **Açık:** aynı ada sahip iki ilan listede ayrı görünüyor (4 buzdolabı, 2 çamaşır makinesi adı; Hepsiburada ve
  Trendyol). Aynı ürün olup olmadıklarına bakılmadı; bölüm D'deki tekrar ilan işine dahil.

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
