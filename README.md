# Panorama Studio

**Yandex Panorama ve Google Street View görüntülerinden sade, paylaşılabilir yol tarifi görselleri hazırlamak için açık kaynak macOS uygulaması.**

Panorama Studio, tek bir panorama adresinden görüntü almanıza; 360° görünümde bakış açısı ve kadraj belirlemenize; ok, çember, dikdörtgen ve yazı eklemenize yardımcı olur. **Toplu indirme, otomatik arşiv veya erişim engellerini aşma özelliği yoktur.**

> **Durum:** İlk önizleme sürümü (v0.1.0). Apple Silicon (M1/M2/M3/M4) Mac'ler hedeflenmiştir. Uygulama şu anda Apple tarafından noter onaylı veya geliştirici sertifikasıyla imzalı değildir.

## 📥 Mac'e indir ve çalıştır

1. **[GitHub Releases — Son sürüm](https://github.com/R3dc0D4/panorama-studio/releases)** sayfasına girin.
2. İlgili sürümün **Assets** bölümünden `Panorama-Studio-macOS-Apple-Silicon.dmg` dosyasını indirin.
3. DMG'yi açın ve **Panorama Studio.app** simgesini **Applications / Uygulamalar** kısayoluna sürükleyin.
4. İlk açılışta macOS, uygulama imzasız olduğu için uyarı gösterebilir. Kaynağa güveniyorsanız **Sistem Ayarları → Gizlilik ve Güvenlik → Yine de Aç** yolundan izin verebilirsiniz.

**Not:** Releases sayfasında DMG görünmüyorsa sürüm derlemesi henüz tamamlanmamış olabilir. Bu durumda **Actions** sekmesindeki *macOS Uygulama Paketi* çalışmasını kontrol edin veya aşağıdaki kaynak koddan derleme yöntemini kullanın.

## ✨ Özellikler

- Yandex Maps panorama bağlantısını veya koordinatlarını yapıştırarak **tek panorama** indirme
- Google Maps / Street View bağlantısından, API anahtarı olmadan **kullanıcının başlattığı tek görüntü** indirmesi
- Çözünürlük ve kayıt dizini seçimi
- 360° panoramada fareyle bakış yönü değiştirme ve tekerlekle yakınlaşma
- Perspektif görünümü, kadraj ve kırpma
- Ok, çember, dikdörtgen ve metin ekleme
- İşaretleri seçme, taşıma, boyutlandırma, silme; renk, çizgi ve yazı boyutu ayarları
- Geri al / yinele; PNG ve JPEG dışa aktarma; macOS panosuna kopyalama
- Orijinal dosyayı değiştirmeyen düzenleme; perspektif dışa aktarmada azami 3840 piksel genişlik

## 🧭 Kullanım

1. Yandex Panorama veya Google Street View'da istediğiniz konumu açın.
2. Tarayıcının adres çubuğundaki tam bağlantıyı kopyalayıp uygulamadaki **bağlantı** alanına yapıştırın.
3. **Panoramayı İndir** düğmesiyle tek görüntüyü kaydedin.
4. **Görsel Düzenle** ile görüntüyü açın. **Bakış** aracını sürükleyin, tekerlekle yakınlaşın; **Kadraj** ve işaretleme araçlarını kullanın.
5. Görüntüyü PNG/JPEG olarak kaydedin veya panoya kopyalayın.

**Google bağlantıları:** Tam Google Maps bağlantısında `@enlem,boylam` koordinatları bulunmalıdır. Koordinat içermeyen kısa bağlantı veya yalnızca panorama kimliği bu sürümde doğrudan indirilemeyebilir.

## 🛠 Kaynak koddan derleme

Apple Silicon macOS ve [Homebrew](https://brew.sh) gereklidir:

```sh
git clone https://github.com/R3dc0D4/panorama-studio.git
cd panorama-studio
zsh build_macos.sh
```

İlk derlemede Python, Tkinter ve Python bağımlılıkları yüklenebilir. Derleme sonunda `dist/Panorama Studio.app` oluşur.

Kaynak koddan çalıştırmak için:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-build.txt
.venv/bin/python -m pip install --no-deps streetlevel==0.13.0
.venv/bin/python yandex_panorama_gui.py
```

Testler:

```sh
python3 -m unittest discover -s tests -v
```

## ⚖️ Lisans, görsel hakları ve sorumluluk

Bu projenin **kaynak kodu MIT lisanslıdır**. MIT lisansı, Google veya Yandex'e ait harita ve panorama görsellerine hak vermez. Üçüncü taraf sağlayıcıların telif, kullanım ve atıf kurallarına uyulmalıdır. Kullanıcı, düzenlediği ya da paylaştığı görüntüler için gerekli haklara sahip olmalıdır. Sorumluluk reddi metni tek başına kullanım izni oluşturmaz.

`streetlevel` bağımsız bir üçüncü taraf kütüphanesidir; proje Google veya Yandex ile bağlantılı ya da onlar tarafından destekleniyor değildir.

## 🤝 Katkıda bulunun

Hata veya geliştirme önerileri için **Issues**, katkı göndermek için **Pull Requests** bölümünü kullanabilirsiniz.

Planlanan geliştirmeler: indirme ilerlemesi ve önizleme, kaynak atfı, dışa aktarma şablonları, daha akıcı görüntüleyici ve diğer işletim sistemleri için paketleme.
