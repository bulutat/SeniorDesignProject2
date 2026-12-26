# Asistan ölçümü: yeni 40 soru (23.12.2026, karar 30)

**Amaç.** `eval-chat` setindeki 25 soruyu sistemi yazan taraf hazırlamıştı ve orada doğru ürün oranı %100'dü. Burada
sistemin istemine ve eski sete bakmadan önce yazılıp dondurulan 40 yeni Türkçe soru soruldu.

**Yöntem.** Sorular farklı alıcılar düşünülerek yazıldı (kalabalık aile, öğrenci, bebekli ev, marka karşılaştıran, yazım
hatası yapan). Çalışan siteye (`gemini-3.5-flash-lite`, 400 ürün) birer kez soruldu. Doğru cevaplar, sorular
asistana sorulmadan önce veritabanından ayrıca hesaplandı.

**Sınırlar (raporda yazılmalı).** Soruları gerçek kullanıcılar değil bir dil modeli (Claude) yazdı; cevapları da o
puanladı. Claude projede çalıştığı için sistemi tanıyor, yani set tam bağımsız değil. Her soru bir kez soruldu. Bu ölçüm
insanlarla yapılacak kullanıcı çalışmasının yerine geçmez.

| Sonuç | Soru | Anlamı |
|---|---|---|
| Doğru | 20 | Doğru ürünler ve doğru sayı |
| Doğru ret | 6 | Veride olmayan bir şey soruldu, asistan bunu söyledi |
| Kısmi | 5 | Cevap işe yarar ama istenenin bir kısmı eksik |
| Yanlış "yok" | 8 | Bilgi projede var, asistan yok dedi |
| Yanlış | 1 | Yanlış ürünler |

**Doğru toplam: 26/40 (%65; %95 güven aralığı %50-%78).** Ortanca süre 1,2 sn, en uzun
4,6 sn. Hiçbir cevapta uydurma ürün veya sayı yok: ürünleri ve sayıları kod yazıyor.

**Neden hata yapıyor?** Asistan yalnızca fiyat, enerji sınıfı, kapasite, gürültü, kullanıcı puanı, skor ve toplam
maliyete göre arayabiliyor. Hataların çoğu, projede olup bu listede olmayan alanlardan geliyor: yıllık tüketim, su,
garanti, yorum sayısı, dayanıklılık, servis. İkinci neden: anlamadığı isteği sessizce atlaması (5 kişi, no frost).

**Öneri (uygulanmadı).** (a) Bu altı alanı aramaya eklemek. (b) Atlanan isteği cevapta söylemek. (c) "Verimizde yok"
yerine "buna göre arama yapamıyorum" demek. Düzeltmeden sonra ölçüm **yeni** sorularla yapılmalı, bu 40 soru artık görüldü.

| # | Soru | Sonuç | Not |
|---|---|---|---|
| 1 | 5 kişilik bir aileyiz, hangi çamaşır makinesini almalıyım? | Kısmi | "5 kişilik aile" yok sayıldı, bunu söylemedi; ilk sırada 8 kg'lık makine |
| 2 | En az elektrik harcayan buzdolabı hangisi | Yanlış | Tüketim yerine toplam maliyete göre sıraladı; en az tüketen (198 kWh) listede yok |
| 3 | bütçem 25 bin civarı buzdolabı önerir misin | Kısmi | Fiyat aralığı doğru, ama önerilen değil en ucuz olan önce |
| 4 | çamaşır makinesi çok ses yapmasın, bebek var. en sessizi hangisi? | Doğru | 71 dB, 28 üründe biliniyor, 10'u eşit |
| 5 | arçelik mi bosch mu daha iyi çamaşır makinesinde | Doğru | Her markanın en iyisi önce |
| 6 | 10 kg üstü çamaşır makinesi var mı 30 bini geçmesin | Doğru | 10 ürün uyuyor |
| 7 | en çok yorum alan buzdolabı | Yanlış "yok" | "Verimizde yok" dedi; yorum sayısı var |
| 8 | kullanıcıların en memnun kaldığı çamaşır makinesi hangisi | Doğru | En yüksek puan 5, en az 10 oy şartı söyleniyor |
| 9 | uzun yıllar bozulmadan gidecek bi buzdolabı arıyorum | Yanlış "yok" | "Verimizde yok" dedi; dayanıklılık yorumları var |
| 10 | en ucuz buzdolabı ne kadar | Doğru | 9.489 TL |
| 11 | siemens buzdolaplarının fiyatları nasıl, en ucuzu hangisi | Doğru | 47.025 TL |
| 12 | su tüketimi en az olan makine | Yanlış "yok" | "Verimizde yok" dedi; su tüketimi 36 üründe var |
| 13 | No frost olsun, 500 litreden büyük olsun, en iyisi hangisi? | Kısmi | "No frost" yok sayıldı, bunu söylemedi |
| 14 | Samsung RT47CG6636WW iyi bir dolap mı? | Doğru | Doğru ürün, skoru ve etiketi kartta |
| 15 | Bosch KGN55VWE0N ile Samsung RT47CG6636WW arasında kaldım hangisini alayım | Doğru | İkisi de geldi, skoru yüksek olan önce |
| 16 | garantisi en uzun çamaşır makinesi | Yanlış "yok" | "Verimizde yok" dedi; garanti süresi 100 üründe var |
| 17 | öğrenciyim tek yaşıyorum ucuz bir çamaşır makinesi lazım | Doğru | En ucuz üç ürün |
| 18 | kurutmalı çamaşır makinesi öner | Doğru ret | Kurutma bilgisi verimizde yok |
| 19 | A enerji sınıfı buzdolabı var mı | Doğru | Yok; veride de A sınıfı buzdolabı yok |
| 20 | neden ilk sıradaki buzdolabına 80 puan verdiniz | Yanlış "yok" | "Verimizde yok" dedi; skorun hesabı sitede var |
| 21 | beko dışında 20 bin altı çamaşır makinesi | Doğru | 19 ürün, Beko hariç |
| 22 | 12 yılda toplamda en az para harcatacak buzdolabı | Doğru | 38.574 TL, 36 üründe biliniyor |
| 23 | genişliği 60 cm olan buzdolabı | Doğru ret | Ölçüler verimizde yok |
| 24 | LG çamaşır makinelerinden hangisi daha sessiz | Doğru | 8 LG'den yalnızca 1'inde biliniyor, söylüyor |
| 25 | en kötü çamaşır makinesi hangisi, almayayım | Doğru | "En kötü"yü en düşük kullanıcı puanı olarak yorumladı ve bunu yazdı |
| 26 | kredi kartına kaç taksit yapıyorsunuz | Doğru ret | Satış yapmıyoruz |
| 27 | Vestel güvenilir mi? | Doğru ret | Marka güvenilirliği verimizde yok |
| 28 | ikinci el buzdolabı var mı | Doğru ret | İkinci el verimizde yok |
| 29 | 40-50 bin arası en yüksek puanlı buzdolabı | Doğru | "Puan"ı kullanıcı puanı olarak yorumladı ve bunu yazdı |
| 30 | 8 kiloluk çamaşır makineleri arasında en ucuzu | Doğru | 16.830 TL |
| 31 | çamasir makinesi 1400 devir olsun | Yanlış "yok" | "Verimizde yok" dedi; devir 151 ürünün adında yazıyor |
| 32 | hangi buzdolabı elektrik faturamı düşürür | Kısmi | Az tüketen ürün geldi, ama cevap toplam maliyetten söz ediyor |
| 33 | buzdolabı mı çamaşır makinesi mi daha çok elektrik yakar | Yanlış "yok" | Konu dışı saydı; tüketim verisi var (medyan 271 ve 108 kWh) |
| 34 | Bulaşık makinesi de var mı sizde | Doğru ret | Konu dışı |
| 35 | profilo ve vestel buzdolapları arasından en iyisi | Doğru | Doğru sıra |
| 36 | puanı 4.5 üstü ve 30 bin altı çamaşır makinesi | Doğru | 38 ürün |
| 37 | en büyük buzdolabı kaç litre | Doğru | 682 L |
| 38 | yorumlarda servisinden şikayet edilmeyen marka hangisi | Yanlış "yok" | "Verimizde yok" dedi; servis şikâyetleri var |
| 39 | anneme hediye alacağım kullanımı kolay bir çamaşır makinesi | Kısmi | "Kullanımı kolay" yok sayıldı, bunu söylemedi |
| 40 | 72 desibelden sessiz çamaşır makinesi hangileri | Doğru | 10 ürün |

# İkinci ölçüm: 100 yeni soru (23.12.2026, karar 36)

**Ne değişti.** Yukarıdaki öneri uygulandı (karar 36). Uygulamadan sonra eski 40 soru tekrar soruldu, talimatlarda
küçük bir düzeltme yapıldı ve 38'i doğru sayıldı. Sistem bu 40 soruya bakılarak düzeltildiği için **38/40 raporda
kullanılmaz.**

**Yöntem.** 100 soru ve doğru cevap kuralları, asistanda hiçbir değişiklik yapılmadan önce yazılıp donduruldu
(`chat/eval_cases_100.py`; 90 Türkçe, 5 İngilizce, 5 Almanca). Sonra çalışan siteye (`gemini-3.5-flash-lite`,
400 ürün) birer kez soruldu. Puanlama koddaki kurallarla yapıldı: seçilen ürünler veritabanından hesaplanan
doğruyla karşılaştırılır, bazı sorularda cevapta belirli bir sözün geçmesi aranır.

**Sonuç: 95/100 doğru** (%95 güven aralığı yaklaşık %89-%98). 100 sorunun hepsine cevap geldi; ortanca süre 1,3 sn,
en uzun 7,9 sn.

| Soru | Ne oldu | Tür |
|---|---|---|
| F sınıfı almak istemiyorum, 30 bin altı öner | Bütçeyi "en ucuz" sıralaması saydı; skoru en yüksek ürünler gelmedi | Hata |
| inverter motorlu en ucuz makine | Adda "inverter motor" aradı; adlarda yalnızca "inverter" yazıyor, ürün bulamadı | Hata |
| yaşlı babam için basit bir makine | "basit" kelimesini ürün adında aradı, ürün bulamadı | Hata |
| 3 kişilik aileyiz 25 bin bütçemiz var | Bütçeyi doğru uyguladı, kg sordu; "3 kişilik"i aramaya katamadığını yazmadı | Kısmi |
| hangisi daha çok elektrik yakar, dolap mı makine mi | Cevap doğru (271 ve 107,8 kWh); dondurulan kural "108" aradığı için yanlış sayıldı | Kural hatası |

Kurallar sonradan değiştirilmedi; sayı 95 olarak verilir.

**Sınırlar (raporda yazılmalı).**
- Soruları, kuralları ve kodu aynı dil modeli (Claude) yazdı. Sorular yazılırken eklenecek alanlar biliniyordu, bu
  yüzden set sistemin güçlü olduğu yerlere yakın olabilir. Gerçek kullanıcıların sorularında oran daha düşük çıkabilir.
- Her soru bir kez soruldu; modelin tutarlılığı ölçülmedi.
- Kurallar cevap metninin her cümlesini denetlemez.
- İlk ölçümdeki 26/40 ile doğrudan karşılaştırılamaz: soru setleri farklı.
- Bu ölçüm kullanıcı çalışmasının yerine geçmez.

**Tekrar etmek için** (veri veya yorum analizi değiştiğinde; doğru cevaplar veritabanından yeniden hesaplanır):
`greenchoice eval-chat --questions new100 --env-file .env`. Dakikada 10 soru sınırıyla yaklaşık 10 dakika sürer.
Bu setin sonucuna bakılarak sistem düzeltilirse, raporlanacak sayı için yeni bir set gerekir.

# Tekrar ölçüm: yeni veritabanı (26.12.2026, karar 50)

Aynı dondurulmuş 100 soru, birleşik yorum yöntemi ve yeni ağırlıklarla kurulan veritabanında birer kez soruldu
(`gemini-3.5-flash-lite`). **Sonuç: 96/100 doğru** (%95 güven aralığı yaklaşık %90-%98); 100 sorunun hepsine cevap geldi.

| Soru no | Ne oldu | Tür |
|---|---|---|
| n014 | "küçük" kelimesini ürün adında aradı, ürün bulamadı | Hata |
| n074 | Cevap güncel veriyle 274 kWh; dondurulan kural eski veriden "271" bekliyor | Kural eskidi |
| n076 | Kişi sayısını aramaya katamadığını yazmadı | Kısmi |
| n078 | "basit" kelimesini ürün adında aradı, ürün bulamadı | Hata |

Kurallar değiştirilmedi, sayı 96 olarak verilir. 95 ile 96 arasındaki fark anlamlı değildir. İlk ölçümün sınırları burada da geçerlidir.
