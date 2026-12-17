import streamlit as st
from google import genai
from google.genai import types
from PIL import Image
import pandas as pd
import math

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="Ingénieur Procédés, Four Verrier & Atomisation",
    page_icon="🔥",
    layout="wide"
)

st.title("🏭 L'Ingénieur de Poche — Procédés, Four Verrier & Mélanges Aqueux")
st.caption("Expert en Génie des Procédés, Four Rotatif Verrier, Mélanges Aqueux, Atomisation, Contrôle Qualité, Instrumentation & Sécurité.")

# --- BARRE LATÉRALE : CONFIGURATION, MICRO & DOCUMENTS ---
with st.sidebar:
    st.header("🔑 Configuration IA")
    api_key = st.text_input("Clé API Google Gemini", type="password", help="Clé gratuite sur Google AI Studio")
    
    domaine = st.selectbox(
        "Focus technique actif",
        [
            "Polyvalent (Tous domaines industriels)",
            "Conduite de Four Rotatif Verrier (Thermique, Vitrification, Réfractaires)",
            "Mélanges Aqueux, Barbotines & Rhéologie (Dispersion, Défloculation)",
            "Atomiseur & Séchage par pulvérisation",
            "Contrôle Qualité (Blancheur, Refus, Résidu à sec, pH, Densité)",
            "Instrumentation & Régulation (P, T, Débit, Vannes Auto/TOR, Pompes)",
            "Génie des Procédés & Chimie industrielle",
            "Mécanique des fluides & Mécanique des solides",
            "Sécurité des procédés (ATEX, Haute Température, Risques chimiques)"
        ]
    )

    st.divider()
    st.header("🎙️ Commande Vocale")
    audio_value = st.audio_input("Posez votre question à voix haute")

    st.divider()
    st.header("📸 Photo ou Document")
    uploaded_file = st.file_uploader(
        "Prendre une photo ou joindre un fichier (PDF, Excel, CSV, Image)",
        type=["png", "jpg", "jpeg", "webp", "pdf", "csv", "xlsx", "xls"],
        help="Sur téléphone, cliquez ici pour prendre une photo en direct ou importer un rapport/FDS."
    )
    if uploaded_file:
        if uploaded_file.type.startswith("image/"):
            st.image(uploaded_file, caption="Photo prête pour analyse", use_container_width=True)
        else:
            st.success(f"📄 Fichier prêt : {uploaded_file.name}")

    st.divider()
    if "messages" in st.session_state and len(st.session_state.messages) > 1:
        rapport_md = "# Note Technique - Ingénieur de Poche\n\n"
        for m in st.session_state.messages:
            auteur = "Opérateur / Ingénieur" if m["role"] == "user" else "Ingénieur de Poche"
            rapport_md += f"### {auteur} :\n{m['content']}\n\n---\n\n"
        
        st.download_button(
            label="📥 Exporter la note (.md)",
            data=rapport_md,
            file_name="rapport_procede_verrier.md",
            mime="text/markdown"
        )

    if st.button("🗑️ Réinitialiser le chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_audio = None
        st.rerun()

# --- ONGLETS PRINCIPAUX ---
tab_chat, tab_calc, tab_memo = st.tabs([
    "💬 Assistant Ingénieur", 
    "🧮 Calculateurs Four, Mélanges & Qualité", 
    "📐 Aide-Mémoire Industriel"
])

# ==========================================
# ONGLET 1 : ASSISTANT CONVERSATIONNEL, VOCAL & MULTIMÉDIA
# ==========================================
with tab_chat:
    SYSTEM_PROMPT = f"""
    Tu es "L'Ingénieur de Poche", un ingénieur industriel senior de terrain et de bureau d'études.
    Focus prioritaire sélectionné : {domaine}.

    Tu maîtrises parfaitement l'ensemble des domaines suivants et leurs interactions en usine :
    1. **Conduite de Four Rotatif Verrier** : Profil thermique (préchauffage, décarbonatation, fusion/vitrification, affinage), flamme/combustion (excès d'air, O2, CO, NOx), tirage, vitesse de rotation (tr/min), inclinaison, temps de séjour, usure réfractaire, points chauds virole, collage/anneaux, viscosité du verre fondu.
    2. **Mélanges Aqueux & Barbotines** : Formulation, dilution, extrait sec, rhéologie, potentiel Zêta, défloculants (silicate, polyacrylates), contrôle du pH pour stabiliser la suspension avant pompage/atomisation, agitation sans vortex/air.
    3. **Atomisation (Spray Drying)** : Bilans matière et thermique, buses HP vs turbine, T_entrée/T_sortie, point de rosée, débit d'évaporation, collage en tour, granulométrie.
    4. **Contrôle Qualité** : Résidu à sec (%ES/%MS), densité (°Baumé), pH, blancheur (L*a*b*, CIE, ISO), refus au tamis (%, ppm, colmatage).
    5. **Équipements & Instrumentation** : Pompes (centrifuges, volumétriques, NPSH, cavitation), vannes de régulation auto (Kv) et vannes TOR (NF/NO), capteurs (Pression, Température PT100/thermocouples, Débit).
    6. **Mécanique des fluides, Mécanique des solides, Mathématiques & Chimie**.
    7. **Sécurité industrielle** : Risques haute température, choc thermique réfractaire, zones ATEX (poussières atomiseur, gaz), compatibilité chimique (FDS), consignation LOTO.

    Règles de réponse :
    - Sois concret, pragmatique et orienté terrain.
    - Si l'utilisateur parle via audio, reformule brièvement en une phrase la question comprise avant de répondre.
    - Si une photo ou un document (PDF, tableau de données) est joint, analyse-le méthodiquement.
    - Structure : **Diagnostic / Hypothèses** -> **Formules & Bilans (LaTeX)** -> **Calculs (unités SI)** -> **Vigilance Sécurité / Qualité**.
    """
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Bonjour ! Posez-moi votre question par écrit, à la **voix (micro)**, ou en joignant une **photo / PDF / fichier Excel** dans le menu à gauche."}
        ]
    if "last_audio" not in st.session_state:
        st.session_state.last_audio = None

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    text_prompt = st.chat_input("Écrivez votre question ici, ou utilisez le micro à gauche...")
    new_audio = False
    if audio_value is not None:
        audio_bytes = audio_value.getvalue()
        if audio_bytes != st.session_state.last_audio:
            new_audio = True
            st.session_state.last_audio = audio_bytes

    if text_prompt or new_audio:
        if not api_key:
            st.warning("⚠️ Veuillez renseigner votre clé API Gemini dans la barre latérale à gauche.")
            st.stop()

        user_display = "🎙️ *[Question vocale envoyée]*" if new_audio else text_prompt
        if uploaded_file:
            user_display += f"\n\n📎 *[Fichier joint : {uploaded_file.name}]*"

        st.session_state.messages.append({"role": "user", "content": user_display})
        with st.chat_message("user"):
            st.markdown(user_display)

        with st.chat_message("assistant"):
            with st.spinner("Analyse des données et calculs en cours..."):
                try:
                    client = genai.Client(api_key=api_key)
                    current_parts = []

                    # 1. Ajout de l'audio ou du texte
                    if new_audio:
                        current_parts.append(
                            types.Part.from_bytes(
                                data=st.session_state.last_audio,
                                mime_type=audio_value.type or "audio/wav"
                            )
                        )
                        current_parts.append(types.Part.from_text(text="Écoute cette question technique et réponds-y en tant qu'Ingénieur de Poche."))
                    else:
                        current_parts.append(types.Part.from_text(text=text_prompt))

                    # 2. Ajout de la photo ou du document (PDF / CSV / Excel)
                    if uploaded_file is not None:
                        fname = uploaded_file.name.lower()
                        if uploaded_file.type.startswith("image/"):
                            img = Image.open(uploaded_file)
                            current_parts.append(img)
                        elif fname.endswith(".pdf"):
                            current_parts.append(
                                types.Part.from_bytes(
                                    data=uploaded_file.getvalue(),
                                    mime_type="application/pdf"
                                )
                            )
                        elif fname.endswith(".csv"):
                            df = pd.read_csv(uploaded_file)
                            current_parts.append(types.Part.from_text(text=f"\nVoici les données du fichier CSV ({uploaded_file.name}) :\n{df.to_markdown(index=False)}"))
                        elif fname.endswith((".xlsx", ".xls")):
                            df = pd.read_excel(uploaded_file)
                            current_parts.append(types.Part.from_text(text=f"\nVoici les données du fichier Excel ({uploaded_file.name}) :\n{df.to_markdown(index=False)}"))

                    # 3. Historique de conversation
                    contents = []
                    for m in st.session_state.messages[:-1]:
                        contents.append(
                            types.Content(
                                role="user" if m["role"] == "user" else "model",
                                parts=[types.Part.from_text(text=m["content"])]
                            )
                        )
                    contents.append(types.Content(role="user", parts=current_parts))

                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=contents,
                        config=types.GenerateContentConfig(
                            system_instruction=SYSTEM_PROMPT,
                            temperature=0.2,
                        )
                    )
                    
                    reponse_texte = response.text
                    st.markdown(reponse_texte)
                    st.session_state.messages.append({"role": "assistant", "content": reponse_texte})
                    
                except Exception as e:
                    st.error(f"Erreur technique : {e}")

# ==========================================
# ONGLET 2 : CALCULATRICES FOUR, MÉLANGES & QUALITÉ
# ==========================================
with tab_calc:
    st.subheader("Calculateurs Rapides Atelier, Four & Laboratoire")
    col1, col2 = st.columns(2)

    # Calculateur 1 : Mélange Aqueux / Dilution
    with col1:
        with st.container(border=True):
            st.markdown("### 💧 Mélange Aqueux & Ajustement Extrait Sec")
            m_init = st.number_input("Masse actuelle de mélange/barbotine (kg)", value=1000.0, min_value=1.0)
            es_init = st.number_input("Extrait sec initial (%)", value=65.0, min_value=1.0, max_value=99.0)
            es_cible = st.number_input("Extrait sec cible souhaité (%)", value=58.0, min_value=1.0, max_value=99.0)

            if es_cible < es_init:
                eau_a_ajouter = m_init * ((es_init / es_cible) - 1.0)
                masse_finale = m_init + eau_a_ajouter
                st.metric("Eau à ajouter", f"{eau_a_ajouter:,.1f} kg (ou L)".replace(",", " "))
                st.write(f"**Masse totale finale :** `{masse_finale:,.1f} kg`".replace(",", " "))
            elif es_cible > es_init:
                solide_sec = m_init * (es_init - es_cible) / (es_cible - 100.0)
                st.metric("Matière sèche (100% ES) à ajouter", f"{solide_sec:,.1f} kg".replace(",", " "))
            else:
                st.info("L'extrait sec cible est identique à l'initial.")

    # Calculateur 2 : Temps de séjour Four Rotatif
    with col2:
        with st.container(border=True):
            st.markdown("### 🔥 Four Rotatif : Temps de séjour (Formule USBM)")
            L_four = st.number_input("Longueur utile du four (m)", value=12.0, min_value=0.5)
            D_four = st.number_input("Diamètre interne réfractaire (m)", value=1.8, min_value=0.2)
            N_rpm = st.number_input("Vitesse de rotation (tr/min)", value=1.5, min_value=0.05, step=0.1)
            pente_pct = st.number_input("Inclinaison / Pente du four (%)", value=3.0, min_value=0.1, step=0.1)

            pente_deg = math.degrees(math.atan(pente_pct / 100.0))
            t_sejour_min = (11.2 * L_four) / (pente_deg * D_four * N_rpm)

            st.metric("Temps de séjour estimé", f"{t_sejour_min:.1f} min ({t_sejour_min/60:.2f} h)")
            st.caption(f"Inclinaison équivalente : {pente_deg:.2f}° (estimation pour talus moyen ~35°).")
    st.divider()
    col3, col4, col5 = st.columns(3)

    # Calculateur 3 : Bilan Matière Atomiseur
    with col3:
        with st.container(border=True):
            st.markdown("### 🌪️ Bilan Atomiseur")
            q_alim = st.number_input("Débit alimentation (kg/h)", value=1000.0, min_value=1.0)
            es_in = st.number_input("Résidu à sec entrée (%)", value=45.0, min_value=0.1, max_value=99.9)
            es_out = st.number_input("Résidu à sec sortie (%)", value=96.0, min_value=1.0, max_value=100.0)

            if es_out > es_in:
                q_poudre = q_alim * (es_in / es_out)
                q_eau_evap = q_alim - q_poudre
                st.metric("Eau évaporée", f"{q_eau_evap:,.1f} kg/h".replace(",", " "))
                st.write(f"**Production poudre :** `{q_poudre:,.1f} kg/h`".replace(",", " "))
            else:
                st.error("ES sortie doit être > ES entrée.")

    # Calculateur 4 : Contrôle Qualité (Refus & Densité)
    with col4:
        with st.container(border=True):
            st.markdown("### 🧪 Qualité (Refus & Densité)")
            m_echantillon = st.number_input("Masse échantillon (g)", value=100.0, min_value=0.1)
            m_refus = st.number_input("Masse refus tamis (g)", value=0.25, min_value=0.0, format="%.3f")

            pct_refus = (m_refus / m_echantillon) * 100
            st.metric("Taux de refus", f"{pct_refus:.3f} % ({pct_refus*10000:,.0f} ppm)")

            densite = st.number_input("Densité mesurée (d)", value=1.35, min_value=0.5, max_value=3.0, step=0.01)
            baume = 145 - (145 / densite) if densite >= 1 else 0
            st.write(f"**Masse vol. :** `{densite * 1000:.0f} kg/m³` | **{baume:.1f} °Bé**")

    # Calculateur 5 : Hydraulique & Pompes
    with col5:
        with st.container(border=True):
            st.markdown("### ⚙️ Hydraulique & Pompes")
            q_m3h = st.number_input("Débit volumique (m³/h)", value=12.0, min_value=0.0)
            d_mm = st.number_input("Diamètre interne DN (mm)", value=50.0, min_value=1.0)
            rho = st.number_input("Masse volumique (kg/m³)", value=1350.0, min_value=1.0)
            mu_cp = st.number_input("Viscosité (cP / mPa·s)", value=15.0, min_value=0.1)

            q_m3s = q_m3h / 3600.0
            section = 3.14159265 * ((d_mm / 1000.0) ** 2) / 4.0
            vitesse = q_m3s / section
            re = (rho * vitesse * (d_mm / 1000.0)) / (mu_cp / 1000.0)

            st.metric("Vitesse conduite", f"{vitesse:.2f} m/s")
            st.write(f"**Reynolds (Re) :** `{re:,.0f}`".replace(",", " "))

# ==========================================
# ONGLET 3 : AIDE-MÉMOIRE INDUSTRIEL
# ==========================================
with tab_memo:
    st.subheader("Repères Terrain : Four Verrier, Mélanges Aqueux & Instrumentation")
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("""
        **🔥 Conduite de Four Rotatif Verrier :**
        * **Zones thermiques clés :**
          1. *Séchage / Préchauffage* ($100 - 500^\\circ\\text{C}$)
          2. *Décarbonatation* ($600 - 900^\\circ\\text{C}$ : départ $CO_2$ des carbonates)
          3. *Fusion / Vitrification* ($1100 - 1500^\\circ\\text{C}$ selon composition)
          4. *Affinage / Coulée* (homogénéisation, dégazage)
        * **Combustion & Fumées :** Surveiller le taux d'$O_2$ résiduel (typiquement $1,5\\% \\text{ à } 3\\%$ sur fumées sèches) pour limiter les pertes thermiques sans générer d'imbrûlés ($CO$).
        * **Thermocouples haute température :** Type K (jusqu'à $1100^\\circ\\text{C}$), Type S ou R (Platine/Rhodium, jusqu'à $1600^\\circ\\text{C}$), Type B (jusqu'à $1700^\\circ\\text{C}$) + pyromètre optique sur la charge/virole.
        * **Vigilance réfractaires :** Éviter les montées/descentes en température trop rapides (choc thermique) et surveiller la température de peau (virole) par thermographie IR.

        **💧 Mélanges Aqueux & Barbotines :**
        * **Rôle du pH et des défloculants :** Ajuster le pH éloigne les particules de leur point isoélectrique (augmente la répulsion électrostatique) -> chute de viscosité à extrait sec constant.
        * **Piège de l'air :** Éviter les vortex lors de l'agitation (les micro-bulles augmentent la viscosité, faussent la densité et créent des défauts en atomisation ou fusion).
        """)

    with c2:
        st.markdown("""
        **🎛️ Instrumentation, Vannes & Pompes :**
        * **Boucle $4-20\\text{ mA}$ :** $0\\text{ mA}$ = défaut capteur/câble coupé.
        * **Vanne TOR :** Vérifier la position de sécurité en manque d'air/courant (**NF** = Normalement Fermée / *Fail Close* | **NO** = Normalement Ouverte / *Fail Open*).
        * **Vanne de régulation (Auto) :** $Q = K_v \\sqrt{\\frac{\\Delta P}{d}}$ ($K_v$ en $\\text{m}^3/\\text{h}$, $\\Delta P$ en $\\text{bar}$).
        * **Pompes sur fluides chargés/visqueux :** Préférer les pompes volumétriques (à vis excentrée type PCM/Netzsch ou à membrane) pour les barbotines denses afin d'éviter le cisaillement et l'usure rapide.
        * **Condition anti-cavitation :** $\\text{NPSH}_{\\text{disponible}} > \\text{NPSH}_{\\text{requis}} + 0,5\\text{ m}$.

        **🧪 Contrôle Qualité & Sécurité :**
        * **Résidu à sec :** $\\%\\text{ES} = \\frac{m_{\\text{sec}}}{m_{\\text{humide}}} \\times 100$.
        * **Blancheur CIE $L^*a^*b^*$ :** $L^*$ (clarté $0\\to100$), $a^*$ (vert/rouge), $b^*$ (bleu/jaune — un verre ou une poudre qui « jaunit » voit son $b^*$ augmenter).
        * **Sécurité :** EPI aluminisés + visière IR devant le four ; vigilance **ATEX** sur les poussières fines d'atomiseur.
        """)
