# 📔 AI Destekli Günlük ve Mod Analizi Uygulaması

Kullanıcıların günlük notlarını ve 1–5 arası ruh hali (mod) puanlarını güvenle kaydedebildiği, yapay zekânın ise son 7 günlük verileri analiz ederek haftalık duygu durumu raporu ve kişisel tavsiyeler ürettiği web uygulamasıdır.

## 🚀 Özellikler
- **Kullanıcı Kimlik Doğrulama:** Supabase Auth ile güvenli kayıt olma ve giriş yapma.
- **Günlük Not & Mod Takibi:** 1–5 arası mod puanı ile günlük not ekleme ve geçmiş notları görüntüleme.
- **Anlık İstatistikler:** Toplam not sayısı, son 7 günlük not sayısı ve haftalık ortalama mod puanı hesaplama.
- **Haftalık Yapay Zekâ Analizi:** Google Gemini API kullanılarak son 7 günün notlarından duygu değişimi, öne çıkan temalar ve kişisel tavsiyeler üretme.
- **Veri İzolasyonu (RLS):** PostgreSQL Row Level Security politikaları ile her kullanıcının yalnızca kendi verilerine erişebilmesi.

## 🛠️ Kullanılan Teknolojiler
- **Arayüz:** Python, Streamlit
- **Veritabanı & Kimlik Doğrulama:** Supabase (PostgreSQL + Auth)
- **Yapay Zekâ:** Google Gemini API (`google-genai`)

## ⚙️ Kurulum ve Çalıştırma

1. Gerekli kütüphaneleri yükleyin:
   `pip install -r requirements.txt`

2. `.env.example` dosyasını `.env` olarak kopyalayıp kendi API bilgilerinizi girin:
   - `SUPABASE_URL=proje_url_adresiniz`
   - `SUPABASE_ANON_KEY=supabase_anon_anahtariniz`
   - `GEMINI_API_KEY=gemini_api_anahtariniz`
   - `GEMINI_MODEL=gemini-3.5-flash-lite`

3. Uygulamayı başlatın:
   `streamlit run app.py`
