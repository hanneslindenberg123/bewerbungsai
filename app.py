import streamlit as st
import requests
import json
import re
from fpdf import FPDF
from datetime import date

# ══════════════════════════════════════════════════════
#  SEITE EINRICHTEN
# ══════════════════════════════════════════════════════
st.set_page_config(
    page_title="BewerbungsAI",
    page_icon="🎓",
    layout="wide"
)

# ══════════════════════════════════════════════════════
#  KONFIGURATION — hier deinen Webhook eintragen
# ══════════════════════════════════════════════════════
MAKE_WEBHOOK_URL = "https://hook.eu1.make.com/qi6xr0902ffemvx0ayte1pvez7g96je9"  # später ersetzen
GROQ_API_KEY     = "DEIN_GROQ_KEY"               # oder aus Sidebar

# ══════════════════════════════════════════════════════
#  SESSION STATE
# ══════════════════════════════════════════════════════
if "registriert"  not in st.session_state:
    st.session_state.registriert  = False
if "free_count"   not in st.session_state:
    st.session_state.free_count   = 0
if "versionen"    not in st.session_state:
    st.session_state.versionen    = {}
if "nutzer"       not in st.session_state:
    st.session_state.nutzer       = {}

FREE_LIMIT = 3

# ══════════════════════════════════════════════════════
#  HILFSFUNKTIONEN
# ══════════════════════════════════════════════════════
def sende_webhook(daten: dict):
    """Sendet Nutzerdaten an den Make.com Webhook → Notion."""
    try:
        requests.post(MAKE_WEBHOOK_URL, json=daten, timeout=10)
    except Exception:
        pass  # Fehler still ignorieren — Tool soll trotzdem starten


def groq_anfrage(prompt: str, api_key: str) -> str | None:
    """Ruft Groq auf und gibt den Text zurück."""
    try:
        r = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 2000,
                "temperature": 0.7
            },
            timeout=30
        )
        if r.status_code == 401:
            st.error("❌ Groq API Key ungültig.")
            return None
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        st.error(f"❌ Fehler: {e}")
        return None


def erstelle_pdf(titel: str, inhalt: str) -> bytes:
    """Erstellt eine PDF-Datei und gibt sie als Bytes zurück."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_margins(25, 25, 25)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, titel, ln=True)
    pdf.ln(5)
    pdf.set_font("Helvetica", "", 11)
    for zeile in inhalt.split("\n"):
        if zeile.strip() == "":
            pdf.ln(4)
        else:
            pdf.multi_cell(0, 7, zeile.strip())
    return bytes(pdf.output())


def version_speichern(kategorie: str, name: str, inhalt: str):
    if kategorie not in st.session_state.versionen:
        st.session_state.versionen[kategorie] = {}
    st.session_state.versionen[kategorie][name] = inhalt


def versionen_anzeigen(kategorie: str):
    v = st.session_state.versionen.get(kategorie, {})
    if v:
        with st.expander(f"📂 Gespeicherte Versionen ({len(v)})"):
            for name, inhalt in v.items():
                c1, c2 = st.columns([4, 1])
                c1.markdown(f"**{name}**")
                if c2.button("Laden", key=f"laden_{kategorie}_{name}"):
                    st.session_state[f"geladen_{kategorie}"] = inhalt
                    st.rerun()


# ══════════════════════════════════════════════════════
#  ANMELDEFORMULAR  (wird nur angezeigt wenn nicht registriert)
# ══════════════════════════════════════════════════════
if not st.session_state.registriert:

    # Beta-Banner
    st.markdown("""
    <div style='background:#4F8BF9;padding:12px 20px;border-radius:10px;margin-bottom:20px'>
        <span style='color:white;font-size:16px;font-weight:600'>
            🎉 Beta-Phase — aktuell komplett kostenlos!
        </span>
        <span style='color:#d0e4ff;font-size:13px;margin-left:12px'>
            Registriere dich jetzt und nutze alle Features gratis.
        </span>
    </div>
    """, unsafe_allow_html=True)

    st.title("🎓 BewerbungsAI")
    st.subheader("Kostenlos registrieren und sofort loslegen")
    st.caption("Deine Daten werden vertraulich behandelt und nicht weitergegeben.")
    st.divider()

    with st.form("anmeldung"):
        col1, col2 = st.columns(2)

        with col1:
            r_name    = st.text_input("Dein Name *", placeholder="z.B. Max Mustermann")
            r_email   = st.text_input("E-Mail Adresse *", placeholder="z.B. max@gmail.com")
            r_schule  = st.text_input("Deine Schule *", placeholder="z.B. Gymnasium Muster")

        with col2:
            r_klasse  = st.text_input("Klasse *", placeholder="z.B. 10b")
            r_zweck   = st.selectbox(
                "Wofür brauchst du das Tool? *",
                ["Praktikum", "Ausbildungsbewerbung", "Beides"]
            )
            r_bundes  = st.selectbox("Bundesland *", [
                "Baden-Württemberg", "Bayern", "Berlin", "Brandenburg",
                "Bremen", "Hamburg", "Hessen", "Mecklenburg-Vorpommern",
                "Niedersachsen", "Nordrhein-Westfalen", "Rheinland-Pfalz",
                "Saarland", "Sachsen", "Sachsen-Anhalt",
                "Schleswig-Holstein", "Thüringen"
            ])

        r_quelle = st.selectbox(
            "Wie hast du BewerbungsAI gefunden?",
            ["TikTok", "Instagram", "Freund / Bekannter empfohlen",
             "Google", "Schule / Lehrer", "Sonstiges"]
        )

        st.caption("Mit dem Klick auf 'Registrieren' stimmst du zu, dass wir dich per E-Mail über Updates informieren dürfen.")

        abschicken = st.form_submit_button(
            "🚀 Kostenlos registrieren & starten",
            type="primary",
            use_container_width=True
        )

    if abschicken:
        if not (r_name and r_email and r_schule and r_klasse):
            st.error("Bitte alle Pflichtfelder (*) ausfüllen.")
        elif "@" not in r_email:
            st.error("Bitte eine gültige E-Mail-Adresse eingeben.")
        else:
            # Nutzerdaten in Session speichern
            st.session_state.nutzer = {
                "name":      r_name,
                "email":     r_email,
                "schule":    r_schule,
                "klasse":    r_klasse,
                "zweck":     r_zweck,
                "bundesland": r_bundes,
                "quelle":    r_quelle,
                "datum":     str(date.today())
            }

            # An Make.com Webhook senden → landet in Notion
            sende_webhook(st.session_state.nutzer)

            st.session_state.registriert = True
            st.success(f"Willkommen, {r_name}! Du wirst weitergeleitet…")
            st.rerun()

# ══════════════════════════════════════════════════════
#  HAUPTTOOL  (nur wenn registriert)
# ══════════════════════════════════════════════════════
else:
    nutzer   = st.session_state.nutzer
    ist_pro  = False  # später durch echte Zahlung ersetzen

    # ── Sidebar ───────────────────────────────────────
    with st.sidebar:
        st.markdown(f"👋 Hallo, **{nutzer.get('name','').split()[0]}**!")
        st.divider()
        api_key = st.text_input("🔑 Groq API Key", type="password", placeholder="gsk_...")
        st.caption("Kostenlos: console.groq.com")
        st.divider()

        # Beta-Hinweis
        st.markdown("""
        <div style='background:#fff3cd;padding:10px;border-radius:8px;font-size:13px'>
            🎉 <b>Beta-Phase</b><br>
            Alle Features sind aktuell kostenlos.<br>
            Nach der Beta: Pro Plan für €4,99/Monat.
        </div>
        """, unsafe_allow_html=True)

        st.divider()
        if st.button("🚪 Abmelden", use_container_width=True):
            st.session_state.registriert = False
            st.rerun()

    # ── Titel + Beta-Banner ───────────────────────────
    st.markdown("""
    <div style='background:#4F8BF9;padding:10px 20px;border-radius:10px;margin-bottom:16px'>
        <span style='color:white;font-size:14px;font-weight:600'>
            🎉 Beta-Phase — alle Features kostenlos!
        </span>
        <span style='color:#d0e4ff;font-size:12px;margin-left:8px'>
            Endet in ca. 2 Monaten.
        </span>
    </div>
    """, unsafe_allow_html=True)

    st.title("🎓 BewerbungsAI")
    st.caption("Bewerbungsschreiben, Lebenslauf und Praktikumsbericht — in Sekunden.")

    tab1, tab2, tab3 = st.tabs([
        "📝 Bewerbungsschreiben",
        "📄 Lebenslauf",
        "🏢 Praktikumsbericht"
    ])

    # ══════════════════════════════════════════════════
    #  TAB 1 — BEWERBUNGSSCHREIBEN
    # ══════════════════════════════════════════════════
    with tab1:
        st.header("Bewerbungsschreiben erstellen")

        col1, col2 = st.columns(2)
        with col1:
            b_name      = st.text_input("Dein Name", value=nutzer.get("name",""), key="b_name")
            b_schule    = st.text_input("Schule", value=nutzer.get("schule",""), key="b_schule")
            b_klasse    = st.text_input("Klasse", value=nutzer.get("klasse",""), key="b_klasse")
            b_firma     = st.text_input("Firma / Unternehmen *", placeholder="z.B. Rewe Markt Köln", key="b_firma")
        with col2:
            b_beruf     = st.text_input("Stelle / Ausbildungsberuf *", placeholder="z.B. Kaufmann im Einzelhandel", key="b_beruf")
            b_staerken  = st.text_input("Deine Stärken", placeholder="z.B. teamfähig, pünktlich, motiviert", key="b_staerken")
            b_erfahrung = st.text_input("Erfahrung (optional)", placeholder="z.B. Ferienjob, Schülerpraktikum", key="b_erfahr")
            b_grund     = st.text_area("Warum diese Firma? *", placeholder="z.B. Ich schätze die freundliche Atmosphäre…", height=80, key="b_grund")

        versionen_anzeigen("bewerbung")

        b_btn = st.button(
            "✍️ Bewerbungsschreiben erstellen",
            type="primary",
            disabled=not bool(b_firma and b_beruf and b_grund and api_key),
            key="b_btn"
        )

        if b_btn:
            with st.spinner("Bewerbungsschreiben wird geschrieben…"):
                prompt = f"""Schreibe ein professionelles Bewerbungsschreiben auf Deutsch für einen Schüler.

Angaben:
- Name: {b_name}
- Schule: {b_schule}, Klasse {b_klasse}
- Bewirbt sich bei: {b_firma}
- Stelle: {b_beruf}
- Stärken: {b_staerken or 'nicht angegeben'}
- Erfahrung: {b_erfahrung or 'keine'}
- Begründung: {b_grund}

Regeln:
- Vollständiger Brief mit Absender, Datum, Empfänger, Betreff, Anrede, 3 Absätzen, Grußformel
- Professionell aber jugendlich und authentisch
- Datum: {date.today().strftime('%d.%m.%Y')}
- Maximal 400 Wörter
- Nur den Brief ausgeben"""

                ergebnis = groq_anfrage(prompt, api_key)
                if ergebnis:
                    st.session_state["letztes_bewerbung"] = ergebnis

        if "letztes_bewerbung" in st.session_state:
            ergebnis = st.session_state["letztes_bewerbung"]
            st.divider()
            st.subheader("✅ Dein Bewerbungsschreiben")
            st.text_area("Text (zum Kopieren):", value=ergebnis, height=400, key="b_out")

            c1, c2 = st.columns(2)
            with c1:
                pdf = erstelle_pdf("Bewerbungsschreiben", ergebnis)
                st.download_button("📥 Als PDF herunterladen", data=pdf,
                    file_name=f"Bewerbung_{b_firma.replace(' ','_')}.pdf",
                    mime="application/pdf", key="b_pdf")
            with c2:
                vn = st.text_input("Version speichern als:", placeholder="z.B. Bewerbung Rewe", key="b_vn")
                if st.button("💾 Speichern", key="b_save") and vn:
                    version_speichern("bewerbung", vn, ergebnis)
                    st.success("Gespeichert!")

    # ══════════════════════════════════════════════════
    #  TAB 2 — LEBENSLAUF
    # ══════════════════════════════════════════════════
    with tab2:
        st.header("Lebenslauf erstellen")

        col1, col2 = st.columns(2)
        with col1:
            l_name     = st.text_input("Name *", value=nutzer.get("name",""), key="l_name")
            l_geburt   = st.text_input("Geburtsdatum *", placeholder="z.B. 15.03.2009", key="l_geb")
            l_adresse  = st.text_input("Adresse *", placeholder="z.B. Musterstr. 1, 50667 Köln", key="l_adr")
            l_telefon  = st.text_input("Telefon", key="l_tel")
            l_email    = st.text_input("E-Mail", value=nutzer.get("email",""), key="l_email")
        with col2:
            l_schule   = st.text_input("Schule *", value=nutzer.get("schule",""), key="l_schule")
            l_abschluss= st.text_input("Angestrebter Abschluss", placeholder="z.B. Abitur 2027", key="l_abs")
            l_praktika = st.text_area("Praktika / Jobs", placeholder="z.B. Praktikum bei Rewe (2024)", height=80, key="l_prak")
            l_staerken = st.text_input("Stärken & Hobbys", placeholder="z.B. Sport, Musik, Teamarbeit", key="l_st")
            l_sprachen = st.text_input("Sprachen", placeholder="z.B. Deutsch, Englisch B2", key="l_spr")

        versionen_anzeigen("lebenslauf")

        l_btn = st.button("📄 Lebenslauf erstellen", type="primary",
            disabled=not bool(l_name and l_geburt and l_adresse and l_schule and api_key),
            key="l_btn")

        if l_btn:
            with st.spinner("Lebenslauf wird erstellt…"):
                prompt = f"""Erstelle einen strukturierten Lebenslauf auf Deutsch für einen Schüler.

Daten:
- Name: {l_name}, Geburtsdatum: {l_geburt}
- Adresse: {l_adresse}, Telefon: {l_telefon}, E-Mail: {l_email}
- Schule: {l_schule}, Abschluss: {l_abschluss}
- Praktika/Jobs: {l_praktika or 'keine'}
- Stärken/Hobbys: {l_staerken}, Sprachen: {l_sprachen}

Abschnitte: Persönliche Daten, Schulbildung, Praktische Erfahrung, Kenntnisse, Sprachen, Interessen.
Nur den Lebenslauf ausgeben."""

                ergebnis = groq_anfrage(prompt, api_key)
                if ergebnis:
                    st.session_state["letzter_lv"] = ergebnis

        if "letzter_lv" in st.session_state:
            ergebnis = st.session_state["letzter_lv"]
            st.divider()
            st.subheader("✅ Dein Lebenslauf")
            st.text_area("Text (zum Kopieren):", value=ergebnis, height=400, key="l_out")
            c1, c2 = st.columns(2)
            with c1:
                pdf = erstelle_pdf("Lebenslauf", ergebnis)
                st.download_button("📥 Als PDF herunterladen", data=pdf,
                    file_name=f"Lebenslauf_{l_name.replace(' ','_')}.pdf",
                    mime="application/pdf", key="l_pdf")
            with c2:
                vn = st.text_input("Version speichern als:", placeholder="z.B. Lebenslauf v1", key="l_vn")
                if st.button("💾 Speichern", key="l_save") and vn:
                    version_speichern("lebenslauf", vn, ergebnis)
                    st.success("Gespeichert!")

    # ══════════════════════════════════════════════════
    #  TAB 3 — PRAKTIKUMSBERICHT
    # ══════════════════════════════════════════════════
    with tab3:
        st.header("Praktikumsbericht erstellen")

        col1, col2 = st.columns(2)
        with col1:
            p_name     = st.text_input("Dein Name *", value=nutzer.get("name",""), key="p_name")
            p_schule   = st.text_input("Schule & Klasse *", value=f"{nutzer.get('schule','')} {nutzer.get('klasse','')}".strip(), key="p_schule")
            p_firma    = st.text_input("Betrieb *", placeholder="z.B. Rewe Markt Köln", key="p_firma")
            p_branche  = st.text_input("Branche *", placeholder="z.B. Einzelhandel", key="p_branche")
        with col2:
            p_zeitraum = st.text_input("Zeitraum *", placeholder="z.B. 03.02.–14.02.2025", key="p_zeit")
            p_betreuer = st.text_input("Betreuer (optional)", placeholder="z.B. Herr Müller", key="p_bet")
            p_aufgaben = st.text_area("Was hast du gemacht? *", placeholder="z.B. Regale einräumen, Kasse, Kundenberatung", height=90, key="p_aufg")
            p_gelernt  = st.text_area("Was hast du gelernt? *", placeholder="z.B. Umgang mit Kunden, Teamarbeit", height=90, key="p_gel")

        p_fazit = st.text_area("Persönliches Fazit (optional)", height=70, key="p_faz")

        versionen_anzeigen("praktikum")

        p_btn = st.button("🏢 Praktikumsbericht erstellen", type="primary",
            disabled=not bool(p_name and p_firma and p_branche and p_zeitraum and p_aufgaben and p_gelernt and api_key),
            key="p_btn")

        if p_btn:
            with st.spinner("Praktikumsbericht wird geschrieben…"):
                prompt = f"""Schreibe einen vollständigen, schulkonformen Praktikumsbericht auf Deutsch.

Angaben:
- Name: {p_name}, Schule: {p_schule}
- Betrieb: {p_firma}, Branche: {p_branche}
- Zeitraum: {p_zeitraum}, Betreuer: {p_betreuer or 'nicht angegeben'}
- Tätigkeiten: {p_aufgaben}
- Gelernt / Erlebt: {p_gelernt}
- Fazit: {p_fazit or 'bitte selbst erstellen basierend auf den Angaben'}

Struktur: 1. Deckblatt-Infos, 2. Inhaltsverzeichnis, 3. Einleitung,
4. Betriebsvorstellung, 5. Tätigkeitsbeschreibung,
6. Persönliche Erfahrungen, 7. Fazit und Ausblick.
Ca. 500–700 Wörter. Nur den Bericht ausgeben."""

                ergebnis = groq_anfrage(prompt, api_key)
                if ergebnis:
                    st.session_state["letzter_pb"] = ergebnis

        if "letzter_pb" in st.session_state:
            ergebnis = st.session_state["letzter_pb"]
            st.divider()
            st.subheader("✅ Dein Praktikumsbericht")
            st.text_area("Text (zum Kopieren):", value=ergebnis, height=500, key="p_out")
            c1, c2 = st.columns(2)
            with c1:
                pdf = erstelle_pdf("Praktikumsbericht", ergebnis)
                st.download_button("📥 Als PDF herunterladen", data=pdf,
                    file_name=f"Praktikumsbericht_{p_firma.replace(' ','_')}.pdf",
                    mime="application/pdf", key="p_pdf")
            with c2:
                vn = st.text_input("Version speichern als:", placeholder="z.B. Bericht Rewe", key="p_vn")
                if st.button("💾 Speichern", key="p_save") and vn:
                    version_speichern("praktikum", vn, ergebnis)
                    st.success("Gespeichert!")
