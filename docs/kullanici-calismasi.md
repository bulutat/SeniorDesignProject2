# Kullanıcı çalışması (A4.1 taslağı)

Sorumlu: Kişi A. Durum: **ekran ve Google Form betiği hazır** (karar 39 ve 51), çiftler 26.12.2026'da son skorlarla seçildi, oturum yapılmadı. Danışmanla konuşulacak noktalar en sonda.
Ürün çiftleri skorlama kararları (B3) verildikten sonra son skorlarla seçilecek.

## Amaç

Proje önerisindeki değerlendirme ölçütü: "üretilen açıklamaların kullanıcı tarafından
anlaşılabilirliği". Çalışma iki soruya cevap arar:

1. **Anlaşılabilirlik:** Açıklamalar, kullanıcının skorun neden o değerde olduğunu doğru
   anlamasını sağlıyor mu?
2. **Güven ve karar:** Açıklama gösterildiğinde kullanıcı skora daha çok (veya daha yerinde) güveniyor
   mu, kararından daha emin oluyor mu?

Çalışma küçük ölçeklidir (10–15 kişi). Sonuçlar keşif niteliğindedir; genelleme iddiası taşımaz.

## Tasarım

- **Katılımcı içi (within-subjects):** Her katılımcı iki koşulu da görür.
  - **Koşul S (skor):** Ürün kartında yalnızca GreenChoice skoru ve etiketi.
  - **Koşul A (açıklamalı):** Skor, etiket, kriter kırılımı ve metin açıklamaları
    (ör. "12 yıllık toplam kullanım maliyeti benzer ürünlerden düşük").
- Her koşulda 4 görev (2 buzdolabı, 2 çamaşır makinesi), toplam 8 görev. Her görev bir kategoride iki ürün arasında seçimdir.
- **Sıra dengelemesi:** Katılımcıların yarısı önce S sonra A, diğer yarısı tersi. Ürün çiftleri iki
  set halinde (Set 1, Set 2) hazırlanır ve setlerin koşullara atanması da dengelenir:

| Grup | Önce | Sonra |
|---|---|---|
| 1 | S + Set 1 | A + Set 2 |
| 2 | S + Set 2 | A + Set 1 |
| 3 | A + Set 1 | S + Set 2 |
| 4 | A + Set 2 | S + Set 1 |

Katılımcılar sırayla gruplara atanır (1, 2, 3, 4, 1, …). Program bunu kendisi yapar. İki araştırmacı aynı gün
çalıştığı için A araştırmacısı 1. gruptan, B araştırmacısı 3. gruptan başlar.

## Ürün çiftleri

Gerçek veriden 8 çift: iki set, her sette 2 buzdolabı ve 2 çamaşır makinesi çifti. Kurallar:

- Skor farkı 3–10 puan: seçim apaçık olmasın.
- Çiftteki iki ürünü ayıran ana kriter farklı olsun (ör. birinde düşük fiyat, diğerinde düşük
  toplam maliyet), böylece açıklama gerçekten bilgi taşır.
- Fiyatı daha yüksek olan ürün en az birkaç çiftte daha yüksek skorlu olsun (fiyat tek ipucu kalmasın).
- Herhangi bir kriteri eksik (medyanla doldurulmuş) ya da "Az veri" olan ürün çiftlere alınmaz.
- Kapasite farkı en çok %20; ana neden, ikinci nedenden en az 2 puan önde; aynı model iki kez kullanılmaz.
- Marka adları gösterilir (gerçekçilik için), ama aynı marka bir çiftte iki kez yer almaz.

Komut: `greenchoice study-pairs` (tohum 492). Çiftleri `data/interim/kullanici_calismasi/ciftler.csv`,
ekranda gösterilen her şeyi `calisma.json` dosyasına yazar. **Son skorlardan sonra bir kez** çalıştırılır, iki
araştırmacı aynı dosyayı kullanır. İki koşulda da ad, fiyat, kapasite ve enerji sınıfı görünür.

## Akış (katılımcı başına yaklaşık 20 dakika)

1. Bilgilendirme ve onam (aşağıda), 2 dakika.
2. Ön sorular (aşağıda), 1 dakika.
3. Kısa tanıtım: "GreenChoice ürünleri enerji, uzun vadeli maliyet, dayanıklılık ve kullanıcı
   yorumlarına göre puanlar." Örnek bir ürün kartı gösterilir, 2 dakika.
4. Birinci koşul: 4 görev, her görevden sonra görev soruları, ~6 dakika.
5. Birinci koşul sonu soruları, 1 dakika.
6. İkinci koşul: 4 görev ve sorular, ~6 dakika.
7. İkinci koşul sonu soruları ve karşılaştırma soruları, 2 dakika.

Komut: `greenchoice study-tool --who A` (öteki araştırmacı `B`, prova `deneme`). Bütün sorular bu ekrandadır, ayrı
form yoktur. Cevaplar yalnızca sonda kaydedilir; "Çalışmayı bırak" denirse hiçbir şey kaydedilmez.

Oturumlar yüz yüze veya ekran paylaşımıyla yapılır; araştırmacı yönlendirme yapmaz, yalnızca
arayüzle ilgili teknik soruları cevaplar.

## Çevrimiçi uygulama: Google Form (karar 51)

Katılımcılar çalışmayı tek bir bağlantıdan, kendi başlarına doldurur. Çevrimiçi doldurulduğu için **kısa sürüm** kullanılır
(cevap görülmeden kısaltıldı):

| | Yüz yüze ekran | Google Form |
|---|---|---|
| Karşılaştırma | 8 (koşul başına 4) | **4** (koşul başına 1 buzdolabı, 1 çamaşır makinesi: C1, C3 ve C5, C7) |
| Her karşılaştırmada | Seçim, eminlik, ana neden | Seçim, ana neden |
| Koşul sonunda | K1-K7 | **K1, K4, K5** |
| Diğer | 3 ön soru, 1 tercih, 2 açık uçlu | 2 ön soru, 1 tercih, 1 açık uçlu |
| Toplam cevap (onam ve grup sorusu dahil) | 45 | **20** |

İki setin ana nedenleri aynıdır (buzdolabında enerji, çamaşır makinesinde uzun vadeli maliyet), yani zorlukları benzerdir. Analiz
aynı testlerle yapılır; Holm düzeltmesi sorulan 3 maddeye uygulanır. Koşul başına yalnızca 2 anlama sorusu olduğu için kişi
düzeyinde ölçüm kabadır; mümkünse 20 ve üzeri katılımcı hedeflenir. Form ve yüz yüze cevaplar birlikte analiz edilmez.

- `greenchoice study-form`: `data/interim/kullanici_calismasi/google_form/form_kur.gs` dosyasını yazar. Bu betik
  script.google.com'da bir kez çalıştırılınca formu ekipten birinin Google hesabında kurar. Ürün kartları resimdir.
- **Grup ataması:** doğum ayının hangi üçlüye girdiği sorulur (ayın kendisi sorulmaz). Gruplar eşit büyüklükte çıkmayabilir;
  grup sayıları raporda verilir.
- `greenchoice study-form-import --csv <indirilen dosya>`: cevapları `sonuclar_F.csv` dosyasına çevirir (F01, F02, …). Zaman
  damgası alınmaz. Sonra `study-report` çalıştırılır.
- **Deneme cevapları** çalışma başlamadan formdan silinir. Form yayına girdikten sonra sorular değiştirilmez.
- **Sınırlar (raporda yazılır):** araştırmacı yanında değildir; katılımcı geri dönüp cevap değiştirebilir, yarıda bırakanların
  sayısı bilinmez, hesap istenmediği için aynı kişinin iki kez doldurması engellenemez. Formu kimlerin dolduracağı ekibin
  çevresine bağlıdır.

## Ölçümler

### Her görevden sonra

1. Hangi ürünü seçerdiniz? (Ürün X / Ürün Y)
2. Kararınızdan ne kadar eminsiniz? (1 Hiç emin değilim – 5 Çok eminim)
3. **Anlama sorusu (nesnel):** "Ürün X'in skoru daha yüksek. Bunun ana nedeni sizce nedir?" Dört seçenek, biri doğru (sistemin en büyük katkılı kriteri), biri "Bilmiyorum".
   Koşul S'de de sorulur; burada doğru cevap oranı tahmin düzeyine yakın olmalı.

### Her koşulun sonunda (1 Kesinlikle katılmıyorum – 5 Kesinlikle katılıyorum)

Maddeler bu çalışma için yazılmıştır. Kavramlar, açıklama memnuniyeti (Hoffman ve diğ., 2018) ve
otomasyona güven (Jian ve diğ., 2000) çalışmalarındaki boyutlardan esinlenir; bu maddeler o
ölçeklerin kendisi veya geçerlenmiş çevirisi **değildir**.

| Kod | Madde | Boyut |
|---|---|---|
| K1 | Skorun nasıl oluştuğunu anladım. | Anlaşılabilirlik |
| K2 | Bir ürünün neden daha yüksek puan aldığını kendi cümlelerimle anlatabilirim. | Anlaşılabilirlik |
| K3 | Gösterilen bilgiler karar vermem için yeterliydi. | Yeterlilik |
| K4 | Gösterilen bilgiler karar vermemi kolaylaştırdı. | Fayda |
| K5 | Sistemin puanlarına güvenirim. | Güven |
| K6 | Sistemin puanı kendi değerlendirmemle çelişseydi, puanı sorgulardım. *(ters değil; yerinde güven)* | Yerinde güven |
| K7 | Bu sistemi gerçek bir alışverişte kullanmak isterim. | Kullanım niyeti |

### Sonda (yalnızca bir kez)

- "Hangi gösterimi tercih edersiniz?" (Yalnızca skor / Skor ve açıklama / Fark etmez)
- Açık uçlu: "Açıklamalarda anlaşılmayan veya eksik bulduğunuz bir şey oldu mu?"
- Açık uçlu: "Bir ürünü seçerken en çok neye baktınız?"

### Ön sorular (kişisel veri toplanmaz)

- Yaş aralığı (18–24 / 25–34 / 35–49 / 50+)
- Son 3 yılda beyaz eşya aldınız mı veya alımına katıldınız mı? (Evet / Hayır)
- Alışverişte enerji sınıfına ne kadar dikkat edersiniz? (1–5)

İsim, e-posta, okul numarası **sorulmaz**. Katılımcılar A01, A02, … ve B01, B02, …
(araştırmacıya göre) diye numaralanır.

## Kayıt

Sonuçlar araştırmacı başına bir tabloya yazılır: `data/interim/kullanici_calismasi/sonuclar_A.csv` ve
`sonuclar_B.csv` (repoya girmez). Her satır bir görevdir.
Kolonlar: `katilimci, grup, kosul, sira, gorev, cift_id, secim, eminlik, anlama_cevap,
anlama_dogru, K1 … K7, tercih, acik_1, acik_2, yas_araligi, beyaz_esya, enerji_dikkat`.
Açık uçlu cevaplarda kişiyi tanıtan bir şey varsa analizden önce silinir.

## Analiz planı (A4.3)

- **Ana karşılaştırma:** Katılımcı başına koşul ortalamaları; S ve A arasında **Wilcoxon işaretli
  sıralar testi** (eşleştirilmiş, sıralı veri, küçük örneklem). Medyan, çeyrekler arası aralık ve etki
  büyüklüğü (r: eşleştirilmiş sıra-iki serili korelasyon, −1 ile 1 arası, A yüksekse artı) raporlanır.
  Farkı sıfır olan katılımcı teste girmez. Yedi madde için ayrı test yapıldığından p değerleri Holm düzeltmesiyle
  verilir.
- **Anlama:** Doğru cevap oranı S ve A'da (katılımcı başına 4 sorudan); aynı test.
- **Sıra etkisi:** Önce S görenlerle önce A görenler ayrı ayrı da gösterilir; n küçük olduğu için test
  edilmez, yalnızca tabloda verilir.
- **Açık uçlu cevaplar:** Kısa tema listesi (ör. "maliyet hesabı anlaşılmadı", "yorum sayısı merak
  edildi"); açıklama metinlerini iyileştirmek için kullanılır.
- 10–15 kişiyle küçük farklar istatistiksel olarak görünmeyebilir; anlamlı çıkmayan sonuç "fark yok"
  diye yorumlanmaz.

Komut: `greenchoice study-report` (`src/greenchoice/study_analysis.py`, ilk oturumdan önce yazıldı). `sonuclar_A.csv` ve
`sonuclar_B.csv` dosyalarını okur, `analiz.json` ve `analiz.csv` yazar; deneme kayıtlarını okumaz.

## Bilgilendirme ve onam metni (taslak)

Ekrandaki metin buna 18 yaş şartını, bırakınca kayıt yapılmadığını ve isimsiz cevapların sonradan silinemeyeceğini
ekler (`src/greenchoice/study.py`).

> Bu çalışma, MEF Üniversitesi COMP 492 bitirme projesi kapsamında geliştirilen GreenChoice ürün
> değerlendirme prototipinin anlaşılabilirliğini ölçmek için yapılmaktadır. Yaklaşık 20 dakika
> sürecek; ekranda gösterilen ürünler arasında seçim yapıp kısa sorular cevaplayacaksınız. Doğru veya
> yanlış cevap yoktur; değerlendirilen siz değil, sistemdir. Adınız veya iletişim bilginiz
> kaydedilmez, cevaplarınız yalnızca toplu olarak raporlanır. Katılım gönüllüdür; istediğiniz anda
> gerekçe göstermeden bırakabilirsiniz. Sorularınız için: Atahan Bulut, Ali Rubar Kal (proje
> ekibi), danışman: Tuna Çakar.
>
> Devam ederek katılmayı kabul ediyorum. ☐

## Hazırlık listesi

- [ ] Skorlama kararları (B3) ve son skorlar
- [ ] Danışmandan etik kurul cevabı (cevap gelmeden katılımcıyla oturum yapılmaz)
- [x] Son skorlarla `greenchoice study-pairs` (26.12.2026, tohum 492)
- [x] Google Form'u kurmak (26.12.2026, Atahan'ın hesabında)
- [ ] Formu 2 kişiyle denemek, deneme cevaplarını silmek
- [x] İki gösterim, sorular ve sonuç tablosu: `greenchoice study-tool`
- [ ] 2 kişilik pilot oturum, süre ve anlaşılmayan soruların düzeltilmesi
- [ ] Katılımcı bulma (10–15 kişi; ekip üyeleri katılmaz)

## Danışmana sorulacaklar

1. Bu ölçekte (anonim, 15 kişiden az, düşük riskli) bir kullanıcı çalışması için etik kurul onayı
   gerekiyor mu? Gerekiyorsa başvuru süresi takvime sığar mı (çalışma Ocak ortasında)?
2. Katılımcı içi tasarım ve Wilcoxon testi yeterli mi, yoksa yalnızca betimsel sonuç mu bekleniyor?
3. Katılımcılar öğrenci olabilir mi, yoksa beyaz eşya alan farklı yaş gruplarından mı olmalı?

## Kaynaklar

- Hoffman, R. R., Mueller, S. T., Klein, G., Litman, J. (2018). Metrics for Explainable AI:
  Challenges and Prospects. arXiv:1812.04608. https://arxiv.org/abs/1812.04608
- Jian, J.-Y., Bisantz, A. M., Drury, C. G. (2000). Foundations for an Empirically Determined Scale of
  Trust in Automated Systems. International Journal of Cognitive Ergonomics, 4(1), 53–71.
