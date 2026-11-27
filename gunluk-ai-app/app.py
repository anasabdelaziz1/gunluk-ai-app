import os
from datetime import datetime, timedelta, timezone
import streamlit as st
from dotenv import load_dotenv
from supabase import create_client, Client
from google import genai
from google.genai import types

# ==========================================
# 1. YAPILANDIRMA VE ORTAM DEĞİŞKENLERİ
# ==========================================
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PRIMARY_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODELS = [PRIMARY_MODEL, "gemini-3.8-flash", "gemini-3.5-flash"]

st.set_page_config(
    page_title="AI Günlük & Mod Analizi",
    page_icon="📔",
    layout="wide"
)


# ==========================================
# 2. YARDIMCI FONKSİYONLAR (SUPABASE & AI)
# ==========================================
def get_supabase_client() -> Client:
    """Kullanıcı oturum token'ı ile yetkilendirilmiş Supabase istemcisi döndürür."""
    client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    if "access_token" in st.session_state and "refresh_token" in st.session_state:
        client.auth.set_session(
            st.session_state["access_token"],
            st.session_state["refresh_token"]
        )
    return client


@st.cache_resource
def get_gemini_client():
    """Gemini API istemcisini önbelleğe alarak tekrar bağlanma gecikmesini önler."""
    return genai.Client(api_key=GEMINI_API_KEY)


def stream_weekly_mood(notes_list: list):
    """Son 7 günlük notları düşünme gecikmesi olmadan (thinking_budget=0) anlık akışla analiz eder."""
    formatted_notes = "\n".join([
        f"- {n['created_at'][:10]} | Mod: {n.get('mood_score', 3)}/5 | {n['content']}"
        for n in notes_list
    ])

    prompt = f"""
    Aşağıdaki son 7 günlük notları analiz et ve yanıtını kısa, öz ve net şekilde şu 3 başlık altında ver:

    ### 📊 Haftalık Genel Mod
    (Tek cümlelik özet başlık ve en fazla 2 cümlelik açıklama.)

    ### 🔍 Duygu Değişimi ve Öne Çıkan Temalar
    (En fazla 3 kısa madde.)

    ### 💡 Kişisel Tavsiyeler
    (En fazla 3 kısa, uygulanabilir madde.)

    Notlar:
    {formatted_notes}
    """

    client = get_gemini_client()
    config = types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(thinking_budget=0),
        max_output_tokens=600,
        temperature=0.5,
    )

    for model_name in dict.fromkeys(FALLBACK_MODELS):
        try:
            response_stream = client.models.generate_content_stream(
                model=model_name,
                contents=prompt,
                config=config,
            )
            for chunk in response_stream:
                if chunk.text:
                    yield chunk.text
            return
        except Exception:
            continue

    raise RuntimeError("Yapay zekâ modelleri şu an yoğun, lütfen birkaç saniye sonra tekrar deneyin.")


def filter_last_7_days(notes: list) -> list:
    """Son 7 gün içinde oluşturulan notları filtreler."""
    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    return [
        n for n in notes
        if datetime.fromisoformat(n["created_at"].replace("Z", "+00:00")) >= seven_days_ago
    ]


# ==========================================
# 3. KİMLİK DOĞRULAMA EKRANI (GİRİŞ / KAYIT)
# ==========================================
def render_auth_screen(supabase: Client):
    st.title("📔 AI Destekli Günlük & Mod Analizi")
    st.caption("Kişisel notlarınızı güvenle saklayın ve yapay zekâ ile haftalık duygu durumunuzu analiz edin.")

    tab_login, tab_signup = st.tabs(["🔑 Giriş Yap", "📝 Kayıt Ol"])

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("E-posta")
            password = st.text_input("Şifre", type="password")
            if st.form_submit_button("Giriş Yap", type="primary"):
                try:
                    res = supabase.auth.sign_in_with_password({"email": email, "password": password})
                    st.session_state["user"] = res.user
                    st.session_state["access_token"] = res.session.access_token
                    st.session_state["refresh_token"] = res.session.refresh_token
                    st.rerun()
                except Exception as e:
                    st.error(f"Giriş başarısız: {e}")

    with tab_signup:
        with st.form("signup_form"):
            new_email = st.text_input("E-posta")
            new_password = st.text_input("Şifre (en az 6 karakter)", type="password")
            if st.form_submit_button("Kayıt Ol"):
                try:
                    supabase.auth.sign_up({"email": new_email, "password": new_password})
                    st.success("Kayıt başarılı! Şimdi 'Giriş Yap' sekmesinden giriş yapabilirsiniz.")
                except Exception as e:
                    st.error(f"Kayıt başarısız: {e}")


# ==========================================
# 4. ANA UYGULAMA EKRANI
# ==========================================
def render_main_app(supabase: Client):
    # Sol Kenar Çubuğu (Sidebar)
    with st.sidebar:
        st.title("📔 Günlük")
        st.caption("Oturum Açık:")
        st.write(f"**{st.session_state['user'].email}**")
        st.divider()
        if st.button("🚪 Çıkış Yap", use_container_width=True):
            supabase.auth.sign_out()
            st.session_state.clear()
            st.rerun()

    # Veritabanından notları çek ve istatistikleri hesapla
    notes_res = supabase.table("journal_entries").select("*").order("created_at", desc=True).execute()
    all_notes = notes_res.data or []
    recent_notes = filter_last_7_days(all_notes)

    if recent_notes:
        avg_mood = sum(n.get("mood_score") or 3 for n in recent_notes) / len(recent_notes)
        avg_mood_str = f"{avg_mood:.1f} / 5"
    else:
        avg_mood_str = "- / 5"

    # Üst Başlık ve 3'lü Metrik Kartları
    st.title("Hoş Geldiniz 👋")
    col1, col2, col3 = st.columns(3)
    col1.metric("📄 Toplam Not Sayısı", len(all_notes))
    col2.metric("🗓️ Son 7 Gündeki Notlar", len(recent_notes))
    col3.metric("😊 Haftalık Ortalama Mod", avg_mood_str)

    st.write("")

    # 3 Sekmeli Yapı
    tab_notes, tab_new, tab_ai = st.tabs(["📚 Notlarım", "✍️ Yeni Not Ekle", "🧠 Haftalık AI Analiz"])

    # --- SEKME 1: NOTLARIM ---
    with tab_notes:
        st.subheader("Geçmiş Günlük Notlarınız")
        if not all_notes:
            st.info("Henüz hiç not eklemediniz. 'Yeni Not Ekle' sekmesinden ilk notunuzu yazabilirsiniz.")
        else:
            for item in all_notes:
                date_str = item["created_at"][:16].replace("T", " ")
                score = item.get("mood_score") or 3
                with st.expander(f"🗓️ {date_str}  |  Mod Puanı: {score}/5", expanded=True):
                    st.write(item["content"])

    # --- SEKME 2: YENİ NOT EKLE ---
    with tab_new:
        st.subheader("Bugün Neler Hissettiniz?")
        with st.form("new_note_form", clear_on_submit=True):
            mood_score = st.slider("Bugünkü Mod Puanınız (1: Çok Kötü - 5: Harika)", 1, 5, 3)
            note_content = st.text_area("Günlük notunuzu buraya yazın...", height=150)
            if st.form_submit_button("💾 Notu Kaydet", type="primary"):
                if note_content.strip():
                    try:
                        supabase.table("journal_entries").insert({
                            "content": note_content.strip(),
                            "mood_score": mood_score
                        }).execute()
                        st.success("Notunuz ve mod puanınız başarıyla kaydedildi!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Not kaydedilirken hata oluştu: {e}")
                else:
                    st.warning("Lütfen boş not kaydetmeyin.")

    # --- SEKME 3: HAFTALIK AI ANALİZ ---
    with tab_ai:
        st.subheader("🤖 Haftalık Yapay Zekâ Mod Analizi ve Tavsiyeler")
        st.caption("Son 7 günde yazdığınız notlar tek bir bağlamda değerlendirilerek haftalık duygu durumunuz, öne çıkan temalar ve size özel uygulanabilir tavsiyeler üretilir.")
        st.write(f"**Analize dahil edilecek not sayısı (Son 7 gün):** {len(recent_notes)}")

        if st.button("✨ Haftalık Mod Analizini Başlat", type="primary"):
            if not recent_notes:
                st.warning("Son 7 güne ait analiz edilecek not bulunamadı.")
            else:
                try:
                    st.divider()
                    st.subheader("📋 Güncel Analiz Sonucu")
                    result = st.write_stream(stream_weekly_mood(recent_notes))
                    supabase.table("weekly_analyses").insert({
                        "analysis_text": result,
                        "notes_count": len(recent_notes)
                    }).execute()
                    st.success("Haftalık analiz oluşturuldu ve geçmişinize kaydedildi!")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

        analyses_res = supabase.table("weekly_analyses").select("*").order("created_at", desc=True).execute()
        analyses = analyses_res.data or []

        if analyses:
            st.divider()
            st.subheader("📋 Güncel Analiz Sonucu")
            st.info(analyses[0]["analysis_text"])

            if len(analyses) > 1:
                st.subheader("🕒 Geçmiş Analizleriniz")
                for old in analyses[1:]:
                    a_date = old["created_at"][:16].replace("T", " ")
                    with st.expander(f"📅 {a_date} ({old['notes_count']} not analiz edildi)"):
                        st.write(old["analysis_text"])


# ==========================================
# 5. UYGULAMA BAŞLANGICI
# ==========================================
def main():
    supabase = get_supabase_client()
    if "user" not in st.session_state:
        render_auth_screen(supabase)
    else:
        render_main_app(supabase)


if __name__ == "__main__":
    main()