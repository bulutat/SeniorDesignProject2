# Etiketleme kılavuzu (taslak)

Sorumlu: Kişi A taslak hazırlar, 07–10.11.2026 arasında birlikte kesinleştirilir.
Etiketleme başladıktan sonra kural değişirse önceki etiketler de güncellenir.

## 1. Yorum etiketleme (aspect + duygu)

Her yorum için içinde geçen **her aspect'i** ve duygusunu (`pos` / `neg`) işaretleyin.
Bir yorumda birden çok aspect olabilir. Hiçbiri yoksa yorumu boş etiketle geçin.

Etiketlemede **yalnızca metne bakın**. Yıldız puanı etiket değildir: 5 yıldızlı bir yorum
"makine çok sesli" diyorsa `noise:neg` olur.

| Aspect | Olumlu (pos) | Olumsuz (neg) | Neyi kapsar |
|---|---|---|---|
| `durability` dayanıklılık | "2 yıldır sorunsuz çalışıyor", "çok sağlam yapılmış" | "3 ayda bozuldu", "kapağı kırıldı", "kısa sürede paslandı" | Ürünün zamana ve kullanıma dayanması |
| `energy` enerji tüketimi | "faturam düştü", "az elektrik yakıyor", "enerji tasarrufu çok iyi" | "çok elektrik harcıyor", "faturam arttı" | Elektrik tüketimi ve fatura etkisi, su tasarrufu dahil |
| `service` servis | "servis hemen geldi", "kurulum ekibi çok ilgiliydi" | "servis gelmedi", "parça yok", "servis çözemedi" | Yetkili servis, kurulum, tamir, garanti işlemi |
| `failure` arıza | — | "hata kodu verdi", "soğutmuyor", "ürün bozuk çıktı" | Çalışmayı etkileyen belirli bir kusur. Olumlu karşılığı yoktur |
| `noise` gürültü | "çok sessiz", "sesi hiç yok" | "gürültülü", "uğultu yapıyor", "titreşiyor" | Çalışma sesi ve titreşim |
| `performance` performans | "çok temiz yıkıyor", "lekeleri çıkarıyor", "iyi soğutuyor" | "temiz yıkamıyor", "iyi sıkmıyor", "soğutması zayıf" | Ürün çalışırken asıl işini ne kadar iyi yaptığı: yıkama, leke, sıkma, kurutma, soğutma, dondurma. Yalnızca etiketlenir, skora girmez (karar 32) |

### Temel kurallar

1. **Açık ifade şartı.** Yorumcu söylemiyorsa çıkarım yapmayın. "Güzel ürün", "tavsiye ederim",
   "2 aydır kullanıyoruz, güzel cihaz" hiçbir aspect değildir.
2. **Yorum düzeyinde etiket.** Aynı (aspect, polarity) bir yorumda bir kez yazılır. Bir aspect için
   iki yön de geçiyorsa ikisi de yazılır: "kurulum hızlıydı ama arızayı çözemediler" →
   `service:pos` + `service:neg`.
3. **Olumsuzlama:** "hiç bozulmadı" → `durability:pos`; "sessiz değil" → `noise:neg`.
4. **Beklenti ve tahmin etiketlenmez:** "inşallah uzun ömürlü olur", "bozuk galiba" gibi kesin
   olmayan ifadeler yazılmaz. Bu cümledeki başka kesin bilgiler yine yazılır.
5. **Yalnızca bu ürün:** Eski makine, başka marka veya başkalarının yorumları etiketlenmez.
   "Eskisini 15 yıl kullandım" dayanıklılık değildir.
6. **Zamanla değişen deneyim:** Son durum esas alınır. "İlk yıl sorunsuzdu, sonra bozuldu" →
   `durability:neg` + `failure:neg`.

### Sık karışan durumlar

Pilot denemede (01.11.2026, zor durumlar seçilerek 32 gerçek yorum) çıkan kararlar. Örnekler
uydurmadır; gerçek yorumlar repoya yazılmaz.

| Durum | Örnek | Etiket |
|---|---|---|
| Teslimat övgüsü | "Sorunsuz ve sağlam geldi" | Yok. Ürünün dayanıklılığı değil |
| Kısa süre, sorunsuz | "Şimdilik sorunsuz", "yeni aldık sorun yok" | Yok. Açık süre belirtilmemiş |
| Süre + sorunsuz | "6 aydır sorunsuz çalışıyor" | `durability:pos` (alt süre: aşağıdaki açık soru) |
| Süre + arıza | "2 ayda 3 kez arızalandı" | `failure:neg` + `durability:neg` |
| Süre olmadan arıza | "Makine hata kodu veriyor" | `failure:neg` |
| Görsel hasar | "Yan tarafı göçük geldi", "kapağı çizik" | Yok. Çalışmayı etkilemiyorsa nakliye hasarıdır |
| Kırık parça | "Sepet kolu ilk haftada kırıldı" | `durability:neg` |
| Kusur + ses | "Ürün bozuk, çok yüksek ses çıkarıyor" | `failure:neg` + `noise:neg` |
| Yalnızca ses | "Biraz sesli çalışıyor" | `noise:neg` |
| Servis işlemi anılmış, yorum yok | "Servis kaydı açtık", "servis kurdu" | Yok. Olumlu veya olumsuz değerlendirme gerekir |
| Kurulum övgüsü | "Servis aynı gün gelip kurdu, çok ilgiliydiler" | `service:pos` |
| Satıcı veya kargo ilgisi | "Satıcı çok ilgiliydi", "kargocu kaba" | Yok |
| Teslimat ve kurulum tek cümlede | "Hızlı teslimat ve kurulum oldu" | `service:pos` (kurulum kısmı için) |
| Enerjiyle ilgisiz sözcük | "Elektrik kablosu kısa", "faturayı yanlış kesmişler" | Yok |
| Yıkama sonucu | "Az su alıyor, temiz yıkamıyor" | `performance:neg`. Kaynak tasarrufundan söz edilmediği için enerji değil |
| Hiç çalışmıyor ya da yalnızca zayıf | "Hiç soğutmuyor" / "Soğutması biraz zayıf" | `failure:neg` / `performance:neg` |
| Program süresi | "Programlar çok uzun sürüyor" | Yok |
| Marka veya mağaza adı | "XYZ Dayanıklı Tüketim'den aldım" | Yok |

Etiketlenmeyen konular: fiyat, iade, fatura, kapasite, ölçü, tasarım, program süresi.
Emin değilseniz boş bırakmayın: `note` sütununa yazın, haftalık toplantıda karar verip bu tabloya
ekleyin.

### Açık sorular

- [x] **Dayanıklılık için alt süre (karar 32: en az 6 ay):** "1 aydır sorunsuz" sayılsın mı? Öneri: en az 6 ay. Pilot
  yorumların çoğu yeni ürünlerden geldiği için `durability:pos` çok az kalabilir.
  - Sayım (07.11, 3.386 temiz yorum, düzenli ifadeyle kaba sayım): süre ifadesi ve "sorunsuz,
    arızasız, bozulmadı" gibi bir sözcük birlikte 112 yorumda geçiyor. Süreye göre: 1 aydan az 65
    (çoğu "2 günde geldi" gibi teslimat), 1–3 ay 13, 3–6 ay 6, 6–12 ay 3, 1 yıl ve üstü 25.
  - Sonuç: 6 ay sınırıyla bütün veride yaklaşık 28 yorum `durability:pos` olur, 400'lük havuzda
    birkaç tane. 1 ay sınırıyla yaklaşık 47.
  - Öneri: **6 ay kalsın.** Dayanıklılık uzun süreli kullanımı anlatır; birkaç haftalık "sorunsuz"
    ilk izlenimdir. Az örnek bir bulgudur ve raporda yazılır. Daha kısa süreli olumlu yorumlar
    etiketsiz kalır, `note` kolonuna "kısa süre" yazılabilir.
- [x] **Performans aspect'i (karar 32: eklendi, skora girmez):** Yıkama ve soğutma yorumları çok sık, ama beş aspect'in dışında kalıyor.
  Hepsiburada kriterlerinde de var (Yıkama, Soğutma). Eklensin mi?
  - Sayım: yıkama, leke, sıkma, kurutma, soğutma, dondurma sözcükleri 352 yorumda (%10,4) geçiyor:
    buzdolabında 143, çamaşır makinesinde 209. Enerji (13 aday) ve servisten (18) çok daha sık.
  - Öneri: **`performance` etiketi şimdi eklensin, skora şimdilik girmesin** (enerjideki gibi).
    Etiketlemeden sonra eklemek 400 yorumu yeniden okumayı gerektirir; şimdi eklemek ucuz. Skora
    girip girmeyeceği NLP sonuçlarından sonra B3'te kararlaştırılır.
- [x] **Enerji:** Enerji kriteri yorumlardan beslenmez (karar 16). `energy` etiketi yine yazılır,
  ama skora girmez; yalnızca analiz ve raporlama içindir.

### Etiketlenecek yorumların seçimi

Rastgele seçimde enerji, arıza ve gürültü yorumları çok az çıkar. 400 yorumluk havuz iki parça olur:

- **Test (100 yorum):** Tamamen rastgele. P/R/F1 yalnızca bununla raporlanır, çünkü gerçek dağılımı
  yansıtır. Ortak 100 yorum olarak bu set kullanılır.
- **Eğitim (300 yorum):** Bilerek zenginleştirilmiş: anahtar sözcükle bulunan enerji, arıza, servis
  ve gürültü adayları ile düşük puanlı yorumlar, kalanı rastgele.

Seçim komutu: `greenchoice annotation-pool` (`src/greenchoice/nlp/pool.py`, sabit tohum 491).

- Eğitimde her nadir aspect için en fazla 40 anahtar sözcük adayı (önce enerji, sonra arıza,
  gürültü, servis), en fazla 60 düşük puanlı (3 ve altı) yorum alınır, kalan rastgele doldurulur
  ve kategoriler sırayla seçilir. Bir üründen en fazla 30 eğitim yorumu girer.
- Eğitim yorumları A ve B arasında yarı yarıya bölünür. Her etiketçi 250 yorumluk bir tablo alır:
  ortak 100 test yorumu ve kendi 150 eğitim yorumu, karışık sırada. Tabloda yorumun neden
  seçildiği, test mi eğitim mi olduğu ve yıldız puanı yoktur; etiket yalnızca metinden verilir.
- Aynı metin havuza bir kez girer. Aynı yorum, aynı modelin başka mağazalardaki ilanlarına da
  kopyalandığı için bütün veride 866 tekrar var; tekrar, test ile eğitim arasında sızıntı olurdu.
- `pool.csv` yalnızca kimlikleri tutar. Tablolar yorum metni içerdiği için `data/interim/etiketleme_v2/`
  altında kalır, repoya girmez, ikimiz arasında elden paylaşılır.
- Etiketleme başladıktan sonra havuz yeniden seçilmez; komut var olan havuzun üstüne `--force`
  olmadan yazmaz.
- 1.460 pilot yorumla deneme: anahtar sözcükle enerji 1, servis 6, arıza 14 aday bulundu, gürültü
  178. Yani zenginleştirme sınırlı kaldı, 300 eğitim yorumunun 180'i rastgele. 80 ürünün yorumları
  gelince komut yeniden çalıştırılır.
- **Yeniden seçim (21.12.2026, karar 32):** İlk havuz 80 ürünlük veriden seçilmişti ve hiç
  etiketlenmemişti. Yeni havuz 400 ürünün temizlenmiş 8.731 yorumundan seçildi:
  `data/interim/etiketleme_v2/`. Test 100 yorum, 76 ürün; eğitim 300 yorum, 166 ürün. Eğitimde anahtar
  sözcükle enerji 18 (bulunan adayların hepsi), arıza, servis ve gürültü 40'ar, düşük puanlı 60,
  rastgele 102. Eski klasör `data/interim/etiketleme/` silinmedi, kullanılmaz.

- **Etiketçiler (23.12.2026, karar 34):** Ali yalnızca ortak 100 test yorumunu etiketler. Ona düşen 150
  eğitim yorumunu dil modeli etiketledi: `etiketleme_claude.csv`, etiketçi adı `claude`. Bu dosya test
  yorumu içeremez; Ali kendi 100 yorumunu bitirmeden açmaz.

### Tabloyu doldurma

**Tıklayarak (önerilen):** proje klasöründe

```powershell
greenchoice label-tool --sheet data/interim/etiketleme_v2/etiketleme_A.csv
```

(Ali `_B`). Tarayıcıda bir sayfa açılır: yorum metni ve her konu için Yok / Olumlu / Olumsuz /
İkisi de düğmeleri. "Kaydet ve sonraki" (veya Enter) satırı aynı CSV'ye yazar ve `checked` kolonunu
işaretler; ara verip komutu yeniden çalıştırınca ilk bitmemiş yorumdan devam eder. Sayfa yalnızca
bu bilgisayardan açılır, yıldız puanını ve ürünü göstermez. Her açılışta tablo
`etiketleme_A.yedek<N>.csv` adıyla kopyalanır. Tablo Excel'de açıkken kaydedilemez.

**Excel ile:** `data/interim/etiketleme_v2/etiketleme_A.csv` (veya `_B`) dosyası Excel'de açılır.

- Aspect kolonlarına (`durability`, `energy`, `service`, `failure`, `noise`, `performance`) `pos`, `neg` veya ikisi
  birden geçiyorsa `pos,neg` yazılır. `failure` yalnızca `neg` olabilir. Aspect yoksa hücre boş kalır.
- Bitirilen her satırın `checked` kolonuna `x` yazılır. Boş ama `checked` işaretli satır "hiç aspect
  yok" demektir; `checked` boşsa satır henüz etiketlenmemiş sayılır ve altın etikete girmez.
- `note` serbesttir (ör. "kısa süre", "emin değilim").
- Dosya **CSV UTF-8** olarak kaydedilir, adı ve kolonları değiştirilmez.
- Etiketleme bitince (veya ara verirken): `greenchoice collect-labels`. Komut değer hatalarını satır
  numarasıyla bildirir, kappa tablosunu ve anlaşmazlık dosyasını yazar.
- Anlaşmazlıklar `uzlasma.csv` dosyasında konuşulur; `decision` kolonuna `pos`, `neg`, `pos,neg` veya
  `yok` yazılır, komut yeniden çalıştırılır.

### Uyum ölçümü

- Ortak 100 test yorumunu (tablolarda diğerleriyle karışık) ikiniz ayrı ayrı etiketleyin. Aspect
  bazında Cohen's kappa `collect-labels` ile hesaplanır (`data/annotations/kappa.csv`).
- Kappa < 0.6 olan aspect'lerde tanımı netleştirip o 100 yorumu yeniden konuşun.

## 2. Ürün etiketleme (ground truth)

Her ürün için: **Önerilir / Nötr / Önerilmez** (`recommended / neutral / not_recommended`).

Soru: *"Fiyatı, enerji tüketimi, uzun vadeli maliyeti ve kullanıcı deneyimleri birlikte
düşünüldüğünde, bu ürünü benzer ürünler arasında bilinçli bir tercih olarak önerir miydim?"*

- **Komut:** `greenchoice label-products --sheet data/interim/urun_etiketleme_v2/urun_etiket_A.csv` (öteki kişi
  `_B`). Sayfa fiyatı, enerji bilgisini, bilinen maliyeti, puanı ve yorumları gösterir; skoru, etiketi ve yorum
  analizinin sonucunu göstermez. `urunler.json` tabloyla aynı klasörde olmalı.
- **Seçim:** `greenchoice product-pool` (tohum 491), 75 buzdolabı ve 75 çamaşır makinesi. En az 5 yorumu olan
  ürünlerden rastgele, skora bakılmadan; aynı modelin yalnızca en çok yorumlu ilanı. Etiketleme başladıktan sonra yeniden seçilmez.
- **Bölüşme:** Kişi başı 100 ürün. İlk 50 ortaktır (25 + 25) ve ayrı ayrı etiketlenir; sonraki 50 her kişinin
  kendisine aittir. Kişiler arası uyum yalnızca ortak 50 ürünle hesaplanır. Kimin neyi etiketlediği: `urun_havuzu.csv`.
- **Önerilir:** önerirdim. **Nötr:** iyi ve kötü yanları dengede. **Önerilmez:** benzer ürünler arasında başka bir ürüne
  bakılmasını söylerdim. Belli bir dağılım hedeflenmez. "Bilinmiyor" iyi ya da kötü sayılmaz.
- Etiketlerken GreenChoice sitesi açılmaz; ikisi de bitene kadar etiketler paylaşılmaz.
- Ürün sayfası, enerji etiketi bilgisi ve yorumların bir örneği birlikte değerlendirilir.
  Sistem skorunu **görmeden** etiketleyin.
- Ortak ürünleri iki kişi bağımsız etiketler, sonra uyuşmazlıklar konuşulup uzlaşılmış etiket belirlenir.
- İkisi de bitince `greenchoice collect-product-labels` uyumu hesaplar ve farklı etiketlenen ürünleri
  `urun_uzlasma.csv` dosyasına yazar. Birlikte konuşup `decision` sütununa Önerilir, Nötr veya Önerilmez yazılır,
  komut yeniden çalıştırılır. Uyum her zaman konuşmadan önceki etiketlerle hesaplanır.
- Birleşik dosya (iki kişi de bitince): `data/annotations/product_labels.csv` → `product_id, annotator, label, note`
