# Duyarlılık analizi (B3.3)

07.11.2026, Kişi A (Kişi B'nin görevi). Komut: `greenchoice sensitivity` (`scoring/sensitivity.py`).
Girdi: gerçek veriyle üretilen veritabanı (80 ürün, `weighted_v0`, kural tabanlı NLP; bkz.
`gercek-veri-ilk-calisma.md`). Her senaryoda yalnızca bir varsayım değişir; TCO, kriterler ve skor
aynı ürün verisinden yeniden hesaplanır ve kategori içindeki sıralama temel durumla karşılaştırılır.

## Sıralama ne kadar değişiyor?

Kendall tau (1 = sıralama aynı), ilk 10 ürünün örtüşmesi ve etiketi değişen ürün sayısı (40 üründen):

| Senaryo | Buzdolabı tau | Çamaşır m. tau | İlk 10 (B / Ç) | Etiket değişen (B / Ç) |
|---|---|---|---|---|
| Elektrik -%50 | 0,997 | 0,998 | 10 / 10 | 1 / 0 |
| Elektrik +%50 | 0,983 | 0,997 | 10 / 10 | 1 / 0 |
| Elektrik yüksek kademe (4,321 TL/kWh) | 0,986 | 0,997 | 10 / 10 | 1 / 0 |
| Ömür 8 yıl | 0,998 | 0,997 | 10 / 10 | 1 / 0 |
| Ömür 15 yıl | 0,990 | 0,998 | 10 / 10 | 1 / 0 |
| Dayanıklılık ağırlığı -%50 | 0,891 | 0,894 | 9 / 9 | 5 / 1 |
| Uzun vadeli maliyet ağırlığı -%50 | 0,904 | 0,943 | 9 / 10 | 7 / 2 |
| Fiyat ağırlığı -%50 | 0,905 | 0,936 | 8 / 10 | 3 / 0 |
| Enerji ağırlığı -%50 | 0,944 | 0,982 | 10 / 10 | 13 / 2 |
| Servis ağırlığı ±%50 | 0,988–0,994 | 0,983–0,991 | 10 / 10 | 4–8 / 1–3 |
| Memnuniyet ağırlığı ±%50 | 0,985–0,990 | 0,989–0,990 | 10 / 10 | 3–5 / 0–2 |
| Eşit ağırlıklar | 0,887 | 0,886 | 9 / 7 | 19 / 0 |

Bütün senaryolar: komutun çıktısı (yukarıdaki tablo bir seçkidir; ağırlıkların +%50 hâli de vardır).

**Sonuçlar:**

- **Elektrik fiyatı ve ömür sıralamayı neredeyse hiç değiştirmiyor** (tau ≥ 0,98, ilk 10 aynı). Toplam
  maliyette fiyat farkları, enerji maliyeti farklarından çok büyük (aşağıda).
- **Sıralama en çok ağırlıklara duyarlı**, özellikle dayanıklılık, toplam maliyet ve fiyat. Bunlar
  ürünler arasında en çok değişen kriterler. Ağırlıkların gerekçesi (AHP, B3.1) bu yüzden önemli.
- **Servis ve memnuniyet ağırlığını değiştirmek sıralamayı değiştirmiyor**: iki kriter de ürünler
  arasında neredeyse sabit (`gercek-veri-ilk-calisma.md`, madde 2).
- **Etiketler sıralamadan daha kırılgan**, özellikle buzdolabında: buzdolaplarının çoğu 70 eşiğinin
  hemen altında olduğu için küçük ağırlık değişiklikleri etiketi değiştiriyor (enerji ağırlığı yarıya
  inince 13 ürün). Mutlak eşik yerine kategori içi sıralamayla etiket bu kırılganlığı azaltır.
  (19.12.2026: uygulandı, karar 26. 400 üründe, en kötü senaryoda etiketi değişen buzdolabı 82'den
  11'e indi; çamaşır makinesinde 17 ve 18, yani aynı kaldı.)

## Ucuz ama verimsiz ürün ne zaman pahalıya gelir?

Aynı kategoride, ucuz olanın daha çok enerji tükettiği her ürün çifti için iki ürünün ömür boyu
maliyetini eşitleyen elektrik fiyatı (su maliyeti dahil). Yalnızca yıllık kWh bilinen ürünler
(buzdolabında 20, çamaşır makinesinde 28):

| Kategori | Çift | Bugünkü fiyatla (2,919 TL/kWh) verimli olan zaten ucuza geliyor | +%50 fiyatla | Başabaş fiyatın medyanı |
|---|---|---|---|---|
| Buzdolabı | 76 | 1 | 3 | 49,45 TL/kWh |
| Çamaşır makinesi | 104 | 7 | 7 | 103,81 TL/kWh |

- Çiftlerin büyük çoğunluğunda verimli ürünün fiyat farkı, 12 yıllık elektrik tasarrufuyla
  kapanmıyor. Bunun için elektriğin bugünkünün yaklaşık 17 katına (buzdolabı) veya 35 katına
  (çamaşır makinesi) çıkması gerekiyor (medyan).
- Yani bu veride "verimli ürün uzun vadede kendini öder" genel olarak doğru değil; fiyat farkı
  çoğunlukla verimlilikten değil marka, kapasite ve özelliklerden geliyor. Enerji kriterinin değeri
  maliyetten çok çevresel etki tarafında. Raporda bu şekilde yazılmalı.
- Sınırlar: elektrik fiyatı vergiler hariç (karar 14); fiyat artışları ve indirim oranı (para değerinin
  zamanla değişimi) modellenmedi; kWh'ı olmayan 32 ürün dahil değil; kapasite farkı (ör. 9 kg ile
  10 kg) dikkate alınmadı.

## Öneri etiketinin sınırları (karar 26, 23.12.2026)

Komut: `greenchoice label-rule` (`scoring/label_rule.py`). Girdi: 400 ürün, 8.731 temiz yorum, kural tabanlı NLP.
"Doğru etiket" bilinmediği için bu analiz ideal sınırı **kanıtlamaz**; sınırın ne kadar tutarlı olduğunu ölçer.
İnsan etiketleri (`product_labels.csv`) gelince sınır onlarla da karşılaştırılmalı.

**1. Gruplar ne kadar büyük olmalı?** Yukarıdaki senaryolarda (elektrik fiyatı, ömür, ağırlıklar)
"Önerilir" veya "Önerilmez" alan ürünlerin ne kadarı etiketini koruyor (ortalama / en kötü senaryo) ve iki grubun
sınır skorları arasında kaç puan var:

| Pay | Buzdolabı korunan | Buzdolabı fark | Çamaşır m. korunan | Çamaşır m. fark |
|---|---|---|---|---|
| %10 | %92,9 / %78,6 | 10,8 | %94,1 / %84,4 | 12,1 |
| %15 | %94,6 / %76,2 | 8,7 | %93,4 / %82,7 | 9,4 |
| %20 | %94,7 / %83,1 | 6,3 | %96,6 / %89,2 | 7,7 |
| **%25** | **%96,7 / %90,3** | **5,2** | **%96,1 / %88,0** | **6,0** |
| %30 | %94,1 / %82,8 | 3,6 | %95,4 / %86,3 | 4,7 |
| %35 | %94,7 / %83,3 | 2,2 | %96,0 / %88,2 | 3,3 |
| %40 | %94,6 / %86,4 | 1,2 | %97,2 / %90,9 | 2,0 |

**Sonuç: %25 kalıyor.** İki kategorinin ortalamasında en kararlı değer (%96,4). Farklar küçük, yani %20 de
savunulabilir; %30'dan sonra "Önerilir" ile "Önerilmez" arasında birkaç puan kalıyor ve etiket anlamını yitiriyor.

**2. Kaç yorum yeterli?** En az 30 yorumu olan ürünler (32 buzdolabı, 50 çamaşır makinesi) kendi yorumlarından
rastgele n tanesiyle yeniden değerlendirildi (500 çekiliş). Bütün yorumlarıyla aldığı etiketi alma oranı,
skordaki ortalama kayma ve bu sınırda hüküm verilmeyen ürün sayısı (400 üründen):

| Yorum | Buzdolabı aynı etiket | Kayma | Çamaşır m. aynı etiket | Kayma | "Az veri" ürün |
|---|---|---|---|---|---|
| 3 | %61 | -3,6 | %42 | -4,7 | 25 |
| **5** | **%65** | **-3,3** | **%46** | **-4,4** | **93** |
| 10 | %72 | -2,8 | %53 | -3,6 | 142 |
| 20 | %83 | -1,8 | %69 | -2,4 | 217 |

**Sonuç: sınırı yükseltmek sorunu çözmüyor.** 10'a çıkarmak 49 ürünü daha hükümsüz bırakıyor, kazanç 7 puan.
Kaymanın hep eksi olması asıl nedeni gösteriyor: hata rastlantı değil.

**3. Bulgu: skor, yorumu çok olan ürünü kayırıyor.** Yorum sayısı ile skorun sıra ilişkisi (Spearman)
buzdolabında 0,36, çamaşır makinesinde 0,41; dayanıklılık dengesiyle 0,53 ve 0,58. 40 ve üzeri yorumlu ürünlerin
%67'si (buzdolabı) ve %59'u (çamaşır makinesi) "Önerilir"; 5-9 yorumlularda %15 ve %6.
Nedeni: dayanıklılık puanı `(olumlu - olumsuz) / (olumlu + olumsuz + 2)`. Yorumlarda 305 olumlu, yalnızca 7 olumsuz
dayanıklılık bahsi var (214 üründe hiç yok). Bu durumda formül dayanıklılığı değil, kaç yorumda bahsedildiğini ölçüyor.

**Seçenek (uygulanmadı, iki kişinin kararı gerekir):** az bahisli ürünü sıfıra değil kategorisinin kendi dengesine
çekmek: `(olumlu - olumsuz + 2 × kategori dengesi) / (olumlu + olumsuz + 2)`. Denemede yorum-skor ilişkisi 0,36 → 0,17 ve
0,41 → 0,06'ya indi; 5 yorumla aynı etiketi alma oranı %65 → %99 ve %46 → %90'a çıktı. Bedeli: 7 olumsuz bahisle
dayanıklılık kriteri ürünleri neredeyse hiç ayırmaz (bu yüksek oranların bir nedeni de budur). BERTurk daha çok olumsuz
yorum bulursa kriter yeniden bilgi taşır.
