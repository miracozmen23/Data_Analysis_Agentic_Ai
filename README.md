# Data Analysis Agent

Bu proje, bir agentic AI iş akışı üzerine kurulmuş Streamlit tabanlı bir veri analizi ve web araştırma aracıdır. Uygulama, yalnızca tek seferlik bir analiz yapan bir araç değil; CSV verisini okuyup profilleyen, uygun web kaynaklarını arayan, içerikleri filtreleyip özetleyen, çıktıları birleştirerek PDF rapora dönüştüren ve tüm bu adımları uçtan uca bir görev akışı içinde yöneten bir yapıda çalışır.

## Özellikler

- CSV dosyası yükleyerek hızlı veri profilleme
- Eksik değer, sayısal özet, korelasyon ve anomali analizi
- Histogram, zaman serisi ve korelasyon ısı haritası üretimi
- Araştırma konusu girerek web araması yapma
- Kaynak seçimi, içerik çekme ve kalite filtresi uygulama
- Bulunan kaynaklardan metin çekme ve otomatik özet oluşturma
- CSV analizi + web özetlerini tek PDF raporda toplama
- Çıktıları `plots/` ve `reports/` klasörlerine kaydetme

## Agentic AI Akışı

Bu proje agentic AI mantığıyla çalışır; sistemin farklı parçaları bir görevi tamamlamak için sıralı biçimde işbirliği yapar.

1. Kullanıcı bir CSV yükler veya bir araştırma konusu girer.
2. CSV tarafında veri profilleme, anomali tespiti ve grafik üretimi otomatik yürütülür.
3. Web tarafında DuckDuckGo ve Wikipedia üzerinden kaynaklar aranır.
4. Bulunan sayfalar içerik kalitesi, uzunluk ve dil açısından filtrelenir.
5. Uygun kaynaklardan metin çekilir ve özetleme modeli ile kısa özetler üretilir.
6. Tüm çıktı, grafikler ve web özetleri tek bir raporda birleştirilir.

Bu yapı, uygulamanın sadece veri gösteren bir arayüz değil, veri ve web arasında karar veren, seçen, özetleyen ve raporlayan bir ajan gibi çalışmasını sağlar.

## Proje Yapısı

- `app.py`: Streamlit arayüzü ve uygulamanın ana akışı
- `tools/csv_analyzer.py`: CSV profilleme, anomali tespiti ve grafik üretimi
- `tools/web_scraper.py`: Web araması ve içerik çekme
- `tools/llm.py`: Metin özetleme katmanı
- `tools/report_generator.py`: PDF rapor oluşturma
- `tools/utils.py`: Yardımcı fonksiyonlar
- `plots/`: Üretilen grafikler
- `reports/`: Oluşturulan PDF raporlar

## Ekran Görüntüleri

Uygulama çalıştırıldığında oluşan örnek çıktılar aşağıdadır:

### Uygulama Arayüzü

![Uygulama arayüzü](2.41.PNG)

### Veri Analizi Grafikleri

![Histogramlar](2.0.PNG)

### PDF Rapor Örneği

![PDF rapor örneği](2.1.PNG)

### Histogram Görünümü

![Histogram görünümü](2.2.PNG)

### Web Araştırması Sonuçları

![Web araştırması sonuçları](2.3.PNG)

## Kurulum

Python 3.11 ortamı önerilir. Sanal ortam aktifken aşağıdaki paketleri kurun:

```bash
pip install streamlit pandas numpy matplotlib requests beautifulsoup4 duckduckgo-search reportlab transformers torch wikipedia lxml seaborn langdetect
```

Not: `langdetect` ve `seaborn` isteğe bağlıdır; eksik olursa uygulama temel işlevlerle çalışmaya devam eder, ancak bazı filtreleme ve görselleştirme adımları sınırlanabilir.

## Çalıştırma

```bash
streamlit run app.py
```

Uygulama açıldıktan sonra:

1. Bir CSV dosyası yükleyin.
2. Gerekirse yan panelden özetleme modelini ve arama ayarlarını değiştirin.
3. Araştırma konusu girip web araması yapın.
4. İsterseniz PDF raporu oluşturup indirebilirsiniz.

## Çıktılar

- Grafikler `plots/` klasörüne kaydedilir.
- PDF raporlar `reports/` klasörüne kaydedilir.

## Notlar

- Uygulama Türkçe arayüzle hazırlanmıştır.
- Web araştırması kısmı, sonuç kalitesini artırmak için `.tr` alanlarını ve Türkçe içerikleri önceleyen bir seçim mantığı kullanır.
- İçerik kalitesi ve erişilebilirlik, kaynak sitelere göre değişebilir.
- Özetleme işlemi CPU'da çalışabilecek hafif bir Hugging Face modeliyle tasarlanmıştır.

## Lisans

Bu projeye uygun bir lisans dosyası eklenmedi. GitHub'a yüklemeden önce ihtiyacınıza göre bir lisans belirleyebilirsiniz.
