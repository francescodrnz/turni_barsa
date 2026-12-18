import streamlit as st
import requests
from main import (
    read_shift_table,
    extract_shifts_for_person,
    write_shifts_to_pdf,
    sort_days,
    has_giardini_castello,
    format_day_for_display,
    normalize_day_name,
    table_debug_rows,
    output_filename,
    week_period,
    week_start,
    notes_with_labels,
    llm_notes,
    LLM_PROVIDERS,
    readable_note,
    format_day_for_display as _day,
)
from archivio import Archive, ArchiveError, blob_sha
from datetime import date, timedelta
import hmac
import tempfile
import time
import os
import re
import pandas as pd
import base64
from PIL import Image, ImageDraw
import io
import pymupdf

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Turnizio Bar.S.A.", 
    page_icon="📅", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS for Professional Dark Look ─────────────────────────────────────
st.markdown("""
    <style>
    /* Dark Theme Core */
    .stApp {
        background-color: #0f172a;
        color: #f8fafc;
    }
    
    /* Global Text visibility */
    h1, h2, h3, h4, p, label, .stMarkdown {
        color: #f8fafc !important;
    }
    
    /* Headers specific */
    h1 {
        font-weight: 800;
        letter-spacing: -0.02em;
        margin-bottom: 1.5rem !important;
        text-shadow: 0 2px 4px rgba(0,0,0,0.3);
    }
    
    /* Sidebar styling - Dark Slate */
    section[data-testid="stSidebar"] {
        background-color: #1e293b !important;
        border-right: 1px solid #334155;
    }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p, 
    section[data-testid="stSidebar"] label {
        color: #f8fafc !important;
        font-weight: 500;
    }
    
    /* Archivio: settimana, scarica ed elimina sempre sulla stessa riga */
    [class*="st-key-archive_row_"] {
        flex-wrap: nowrap !important;
        gap: 4px !important;
    }
    [class*="st-key-archive_row_"] > div:first-child {
        flex: 1 1 0 !important;
        min-width: 0 !important;
    }
    .st-key-archive_list {
        gap: 6px !important;
    }
    .st-key-archive_list button {
        text-transform: none !important;
        letter-spacing: normal !important;
        padding: 4px 8px !important;
        min-height: 36px;
    }
    .st-key-archive_list button p {
        font-size: 0.875rem;
        line-height: 1.25;
        white-space: normal !important;  /* più versioni o cambio d'anno: su due righe, non tagliata */
    }
    
    /* Tabs styling - Modern Dark */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #1e293b;
        padding: 8px;
        border-radius: 12px;
        border: 1px solid #334155;
    }
    .stTabs [data-baseweb="tab"] {
        height: 48px;
        border-radius: 8px;
        border: none;
        padding: 0px 24px;
        color: #94a3b8;
        background-color: transparent;
        transition: all 0.2s ease-in-out;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background-color: #334155;
        color: #f8fafc;
    }
    .stTabs [aria-selected="true"] {
        background-color: #3b82f6 !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px -2px rgba(59, 130, 246, 0.4);
        font-weight: 700;
    }
    
    /* Expanders & Forms - Dark Cards */
    div[data-testid="stExpander"], .stForm {
        border: 1px solid #334155 !important;
        border-radius: 12px !important;
        background-color: #1e293b !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);
    }
    div[data-testid="stExpander"] details summary {
        color: #f8fafc !important;
        font-weight: 600 !important;
        background-color: #1e293b;
        padding: 12px 16px;
        border-radius: 12px;
    }
    
    /* Widget Inputs - High Contrast Dark */
    .stTextInput input, .stSelectbox div[data-baseweb="select"], .stNumberInput input {
        background-color: #334155 !important;
        color: #f8fafc !important;
        border: 1px solid #475569 !important;
    }
    
    /* Data Editor Theme override */
    div[data-testid="stDataEditor"] {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 10px;
    }
    
    /* Buttons */
    .stButton>button {
        border-radius: 8px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
    }
    .stButton>button[kind="primary"] {
        background-color: #3b82f6;
        border: none;
    }
    .stButton>button[kind="primary"]:hover {
        background-color: #2563eb;
        transform: translateY(-1px);
    }
    
    /* Zoomable Container */
    .zoom-container {
        height: 600px;
        overflow: auto;
        border: 2px solid #334155;
        border-radius: 12px;
        background-color: #0f172a;
        cursor: grab;
    }
    .zoom-container:active {
        cursor: grabbing;
    }
    
    /* Footer */
    .footer {
        text-align: center;
        color: #94a3b8;
        font-size: 0.85rem;
        margin-top: 4rem;
        padding: 2rem 0;
        border-top: 1px solid #334155;
        background-color: #0f172a;
    }
    </style>
    """, unsafe_allow_html=True)


# ── Helpers ──────────────────────────────────────────────────────────────────

import json
import urllib.parse

def download_adobe_pdf(adobe_url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        # 1. Fetch the Adobe Acrobat share page
        response = requests.get(adobe_url, headers=headers)
        if response.status_code != 200:
            return None, None
            
        # 2. Extract the JSON configuration embedded in the page
        match = re.search(r'<script id="dc_data" type="application/json">(.*?)</script>', response.text)
        if not match:
            return None, None
            
        data = json.loads(match.group(1))
        
        # 3. Find the direct S3/Adobe download URL
        download_url = data.get('data', {}).get('file', {}).get('assetURLs', {}).get('download_url')
        
        if not download_url:
            return None, None
            
        # Extract filename from download_url query params
        filename = "Link_Adobe_Acrobat.pdf"
        parsed_url = urllib.parse.urlparse(download_url)
        query = urllib.parse.parse_qs(parsed_url.query)
        disposition = query.get('response-content-disposition', [''])[0]
        if disposition:
            name_match = re.search(r'filename="?([^"]+)"?', disposition)
            if name_match:
                filename = urllib.parse.unquote(name_match.group(1))

        # 4. Download the actual PDF file
        pdf_response = requests.get(download_url, headers=headers, stream=True)
        if pdf_response.status_code == 200:
            return pdf_response.content, filename
            
    except Exception as e:
        print(f"Error downloading from Adobe: {e}")
        
    return None, None

def display_pdf(pdf_bytes, title=None, filename=None, show_download=False, highlight_text=None, use_zoom=False):
    if show_download and filename:
        c1, c2, c3 = st.columns([1, 1, 1])
        with c2:
            st.download_button(
                label="⬇️ SCARICA PDF GENERATO",
                data=pdf_bytes,
                file_name=filename,
                mime="application/pdf",
                type="primary",
                width="stretch"
            )
        st.markdown("---")

    # Create a container for the PDF images so we can place the slider below it
    pdf_container = st.container()

    # Zoom Controller - placed BELOW the PDF container in terms of variable usage, 
    # but we'll use the value inside the container above it.
    zoom_val = 100
    if use_zoom:
        zoom_val = st.slider("Livello Zoom (%)", 100, 400, 100, step=10, key=f"zoom_{hash(pdf_bytes)}")

    if title:
        st.caption(f"**{title}**")

    try:
        def normalize_token(s):
            s = s.strip()
            s = re.sub(r"[^\wÀ-ÖØ-öø-ÿ]+", "", s, flags=re.UNICODE)
            return s.lower()

        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        dpi = 150 if use_zoom else 200 
        mat = pymupdf.Matrix(dpi / 72.0, dpi / 72.0)
        
        target_tokens = []
        if highlight_text:
            target_tokens = [normalize_token(t) for t in highlight_text.strip().split() if normalize_token(t)]

        html_images = []
        for i in range(doc.page_count):
            page = doc.load_page(i)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            mode = "RGB" if pix.n < 4 else "RGBA"
            img = Image.frombytes(mode, [pix.width, pix.height], pix.samples)
            
            if target_tokens:
                overlay = Image.new("RGBA", img.size, (255, 255, 255, 0))
                draw = ImageDraw.Draw(overlay)
                words = page.get_text("words")
                found_any = False
                
                first_token = target_tokens[0]
                n, m = len(words), len(target_tokens)
                for idx in range(n - m + 1):
                    if all(normalize_token(words[idx + k][4]) == target_tokens[k] for k in range(m)):
                        found_any = True
                        x0 = min(words[idx + k][0] for k in range(m))
                        y0 = min(words[idx + k][1] for k in range(m))
                        x1 = max(words[idx + k][2] for k in range(m))
                        y1 = max(words[idx + k][3] for k in range(m))
                        rect = pymupdf.Rect(x0, y0, x1, y1) * mat
                        draw.rectangle([rect.x0, rect.y0, rect.x1, rect.y1], fill=(255, 230, 0, 150))

                if not found_any:
                    for w in words:
                        if normalize_token(w[4]) == first_token:
                            rect = pymupdf.Rect(w[0], w[1], w[2], w[3]) * mat
                            draw.rectangle([rect.x0, rect.y0, rect.x1, rect.y1], fill=(255, 230, 0, 150))
                
                img = Image.alpha_composite(img.convert("RGBA"), overlay)

            buffered = io.BytesIO()
            img.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            html_images.append(f'<img src="data:image/png;base64,{img_str}" style="width:100%; margin-bottom:10px; border-radius:4px; display:block;">')
        
        doc.close()
        
        # Displaying the PDF inside the container (which is above the slider and title in the UI)
        pdf_container.markdown(f"""
            <div class="zoom-container">
                <div style="width: {zoom_val}%; min-width: 100%; margin: 0 auto;">
                    {''.join(html_images)}
                </div>
            </div>
        """, unsafe_allow_html=True)

    except Exception as e:
        st.error(f"Errore visualizzazione PDF: {str(e)}")



def init_session_state():
    defaults = {
        'shifts': None,
        'pdf_processed': False,
        'output_filename': None,
        'input_pdf_bytes': None,
        'surname': None,
        'generated_pdf_bytes': None,
        'need_regenerate': True,
        'table': None,
        'warnings': [],
        'last_processed_key': None,
        'notes': None,
        'notes_source': "",
        'pdf_warning': None,
        'notes_run': 0,
        'archive_open': False,    # password dell'archivio già data in questa sessione
        'archive_pick': None,     # foglio dell'archivio usato come input
        'archived': set(),        # fogli già passati all'archivio: uno eliminato non rientra da solo
        'sheet_only': None,       # motivo per cui di un foglio dell'archivio si vede solo l'originale
        'upload_run': 0,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def shifts_to_df(shifts):
    data = []
    for s in shifts:
        data.append({
            "Giorno": format_day_for_display(s[0]),
            "Data": s[1],
            "Luogo": s[2],
            "Orario": s[3],
            "Pulizia Bagni": s[4] if len(s) > 4 else ""
        })
    return pd.DataFrame(data)


def df_to_shifts(df):
    # Le righe aggiunte nel data_editor hanno le celle vuote a None/NaN
    def cell(value):
        return "" if pd.isna(value) else str(value).strip()

    shifts = []
    for _, row in df.iterrows():
        giorno, data, luogo, orario, pulizia = (cell(row[c]) for c in ["Giorno", "Data", "Luogo", "Orario", "Pulizia Bagni"])
        if not any((giorno, data, luogo, orario, pulizia)):
            continue
        shifts.append((normalize_day_name(giorno), data, luogo, orario, pulizia))
    return shifts


def generate_pdf_bytes(shifts, out_path, surname, period, notes):
    """Byte del PDF generato e l'eventuale avviso di write_shifts_to_pdf."""
    output_name, warning = write_shifts_to_pdf(shifts, out_path, surname, period, notes)
    with open(output_name, "rb") as f:
        pdf_bytes = f.read()
    if os.path.exists(output_name):
        os.remove(output_name)
    return pdf_bytes, warning


def llm_settings():
    """Chiavi e modelli (Groq, Gemini) dai Secrets; senza secrets.toml st.secrets solleva."""
    names = [n for _, key, model, _ in LLM_PROVIDERS for n in (key, model)]
    try:
        return {n: st.secrets.get(n) for n in names}
    except Exception:
        return {}


@st.cache_data(show_spinner=False, max_entries=20)
def cached_llm(request_json, settings):
    # Solleva sugli errori: st.cache_data non mette in cache le eccezioni, così un
    # errore passeggero (429, rete) non resta in memoria per tutti.
    return llm_notes(request_json, settings)


def archive_settings():
    """(token, repo, password) dai Secrets; None se ne manca uno: senza, l'archivio non c'è."""
    try:
        values = tuple(str(st.secrets.get(n) or "") for n in ("ARCHIVE_TOKEN", "ARCHIVE_REPO", "ARCHIVE_PASSWORD"))
    except Exception:
        return None
    return values if all(values) else None


@st.cache_data(show_spinner=False, ttl=300)
def archive_list(repo, _archive):
    return _archive.list()


@st.cache_data(show_spinner=False, max_entries=10)
def archive_read(repo, sha, _archive):
    return _archive.read(sha)


def archive_sheet(archive, pdf_data, table):
    """Mette in archivio il foglio appena letto. Un errore qui non ferma i turni."""
    sha = blob_sha(pdf_data)
    if sha in st.session_state.archived:
        return
    start = week_start(table)
    if start is None:
        st.warning("Foglio non archiviato: la settimana non è certa.")
        return
    try:
        saved = archive.save(pdf_data, start, start + timedelta(len(table["days"]) - 1),
                             table.get("creato") or date.today())
    except ArchiveError as e:
        st.warning(f"Foglio non archiviato: {e}")
        return
    st.session_state.archived.add(sha)
    if saved:
        archive_list.clear()
        st.toast("Foglio aggiunto all'archivio", icon="🗂️")


def pick_sheet(sheet):
    """Il foglio dell'archivio diventa l'input: file e link si svuotano (chiavi nuove)."""
    st.session_state.archive_pick = sheet
    st.session_state.last_processed_key = None
    st.session_state.upload_run += 1


def drop_pick():
    st.session_state.archive_pick = None


def full_label(sheet):
    """Etichetta con l'anno, per quando non c'è il menu dell'anno accanto."""
    if sheet["start"].year != sheet["end"].year:
        return sheet["label"]
    week, sep, version = sheet["label"].partition(" · ")
    return f"{week} {sheet['end'].year}{sep}{version}"


@st.dialog("Eliminare il foglio?")
def confirm_delete(sheet, archive):
    st.write(f"Settimana **{full_label(sheet)}**")
    if st.button("🗑️ Elimina", type="primary", width="stretch"):
        try:
            archive.delete(sheet)
        except ArchiveError as e:
            st.error(f"Non eliminato: {e}")
            return
        archive_list.clear()
        st.rerun()


def show_archive(archive, password):
    """Sezione Archivio della barra laterale. Ritorna il foglio di cui si è chiesta l'eliminazione."""
    st.markdown("### 🗂️ Archivio")
    if not st.session_state.archive_open:
        with st.form("archive_login", border=False):
            typed = st.text_input("Password dell'archivio", type="password", placeholder="Password",
                                  label_visibility="collapsed")
            if st.form_submit_button("Apri archivio", width="stretch"):
                if hmac.compare_digest(typed.encode(), password.encode()):
                    st.session_state.archive_open = True
                    st.rerun()
                time.sleep(1)
                st.error("Password sbagliata.")
        return None

    try:
        sheets = archive_list(archive.repo, archive)
    except ArchiveError as e:
        st.error(f"Archivio non disponibile: {e}")
        return None
    if not sheets:
        st.caption("Ancora vuoto: i fogli caricati finiscono qui.")
        return None

    years = sorted({s["start"].year for s in sheets}, reverse=True)
    year = st.selectbox("Anno", years, label_visibility="collapsed")
    to_delete = None
    picked = st.session_state.archive_pick
    with st.container(height=330, border=False, key="archive_list"):
        for s in (s for s in sheets if s["start"].year == year):
            with st.container(horizontal=True, gap="small", key=f"archive_row_{s['sha']}"):
                st.button(s["label"], key=f"pick_{s['sha']}", width="stretch", on_click=pick_sheet, args=(s,),
                          type="primary" if picked and picked["sha"] == s["sha"] else "secondary")
                st.download_button("", data=lambda sha=s["sha"]: archive_read(archive.repo, sha, archive),
                                   file_name=f"Servizio custodia {s['start']} - {s['end']}.pdf",
                                   mime="application/pdf", icon=":material/download:", help="Scarica", type="tertiary",
                                   key=f"get_{s['sha']}", on_click="ignore")
                if st.button("", icon=":material/delete:", help="Elimina", type="tertiary", key=f"del_{s['sha']}"):
                    to_delete = s
    return to_delete


def describe_rules(note):
    """A quali turni va l'etichetta di un'indicazione, in parole."""
    if note.get("pulizia"):
        return "Pulizia bagni (etichetta ambra dal colore delle celle)"
    if not note.get("regole"):
        return "Nessun turno: solo testo"
    parts = []
    for rule in note["regole"]:
        if rule.get("ripiego") and len(note["regole"]) > 1:
            parts.append("altri turni indicati dal testo: «" + note["etichetta"] + "»")
            continue
        text = rule["luogo"]
        if rule.get("orari"):
            text += " " + ", ".join(rule["orari"])
        if rule.get("giorni"):
            text += " (" + ", ".join(_day(d)[:3] for d in rule["giorni"]) + ")"
        if rule.get("etichetta"):
            text += f": «{rule['etichetta']}»"
        parts.append(text)
    return "; ".join(parts)


# ── App Logic ────────────────────────────────────────────────────────────────

init_session_state()
archive_conf = archive_settings()
archive = Archive(*archive_conf[:2]) if archive_conf else None
sheet_to_delete = None

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://www.barsa.it/wp-content/uploads/2024/05/barsalogo.png", width=180)
    # Su Streamlit Cloud l'app sta in una cornice da cui Firefox Android non scarica: /~/+/ la apre senza.
    host = st.context.headers.get("host", "")
    agent = st.context.headers.get("user-agent", "")
    if host.endswith(".streamlit.app") and "Android" in agent and "Firefox" in agent:
        st.link_button("Firefox Android: apri qui per scaricare", f"https://{host}/~/+/",
                       icon=":material/open_in_new:", width="stretch")
    st.markdown("### 📥 Caricamento")
    
    input_method = st.radio("Metodo di caricamento", ["File PDF", "Link Adobe Acrobat"], label_visibility="collapsed")
    
    uploaded_file = None
    adobe_url = ""
    
    if input_method == "File PDF":
        uploaded_file = st.file_uploader("Scegli il PDF dei turni", type="pdf", label_visibility="collapsed",
                                         key=f"upload_{st.session_state.upload_run}", on_change=drop_pick)
    else:
        adobe_url = st.text_input("Inserisci il link Adobe Acrobat", placeholder="https://acrobat.adobe.com/id/...",
                                  key=f"adobe_{st.session_state.upload_run}", on_change=drop_pick)
        
    surname_input = st.text_input("Cognome da cercare", placeholder="Es: Rossi", value=st.session_state.surname if st.session_state.surname else "Crudele Francesco")
    
    st.markdown("---")
    
    # ── Processing Trigger Logic ─────────────────────────────────────────────
    current_proc_key = None
    pdf_data = None
    file_name_display = "-"
    
    picked = st.session_state.archive_pick
    if (picked or uploaded_file or adobe_url) and surname_input:
        if picked:
            current_proc_key = f"archivio_{picked['sha']}_{surname_input}"
            file_name_display = full_label(picked)
        elif uploaded_file:
            current_proc_key = f"{uploaded_file.name}_{surname_input}_{len(uploaded_file.getvalue())}"
            pdf_data = uploaded_file.getvalue()
            file_name_display = uploaded_file.name
        elif adobe_url:
            current_proc_key = f"{adobe_url}_{surname_input}"
            file_name_display = "Link_Adobe_Acrobat.pdf"
            
    should_auto_trigger = (
        current_proc_key is not None and 
        st.session_state.get("last_processed_key") != current_proc_key and
        (uploaded_file is not None or picked is not None)
    )
    
    btn_disabled = not ((picked is not None or uploaded_file is not None or adobe_url.strip() != "") and surname_input.strip() != "")
    btn_clicked = st.button("🚀 GENERA TURNI", type="primary", width="stretch", disabled=btn_disabled)
    
    if btn_clicked or should_auto_trigger:
        st.session_state.sheet_only = None
        with st.spinner("Scaricamento ed estrazione dati..." if adobe_url else "Estrazione dati..."):
            if picked:
                st.session_state.last_processed_key = current_proc_key  # se fallisce non riprova a ogni clic
                try:
                    pdf_data = archive_read(archive.repo, picked["sha"], archive)
                except ArchiveError as e:
                    st.error(f"Foglio non scaricato dall'archivio: {e}")
            elif adobe_url and not uploaded_file:
                pdf_data, extracted_filename = download_adobe_pdf(adobe_url)
                if not pdf_data:
                    st.error("Errore nel download del PDF dal link fornito. Assicurati che sia un link valido.")
                elif extracted_filename:
                    file_name_display = extracted_filename
            
            if pdf_data:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(pdf_data)
                    tmp_path = tmp.name
                
                try:
                    table = read_shift_table(tmp_path)
                except ValueError as e:
                    table = None
                    if picked:  # es. una scansione: i turni non si estraggono, il foglio si guarda
                        st.session_state.sheet_only = str(e)
                        st.session_state.input_pdf_bytes = pdf_data
                        st.session_state.pdf_processed = False
                    else:
                        st.error(str(e) + (" Foglio non archiviato." if archive else ""))
                finally:
                    os.remove(tmp_path)
                if table:
                    extracted, warnings = extract_shifts_for_person(table, surname_input)
                    st.session_state.table = table
                    st.session_state.warnings = warnings
                    st.session_state.shifts = sort_days(extracted)
                    st.session_state.pdf_processed = True
                    st.session_state.output_filename = output_filename(table, surname_input)
                    st.session_state.input_pdf_bytes = pdf_data
                    st.session_state.surname = surname_input
                    st.session_state.need_regenerate = True
                    st.session_state.last_processed_key = current_proc_key
                    settings = llm_settings()
                    st.session_state.notes, st.session_state.notes_source = notes_with_labels(
                        table, settings, call=cached_llm)
                    st.session_state.notes_run += 1  # tabella delle indicazioni nuova: niente modifiche vecchie
                    st.toast(f"Trovati {len(extracted)} turni!", icon="✅")
                    if archive and not picked:
                        archive_sheet(archive, pdf_data, table)

    if st.session_state.pdf_processed:
        st.markdown("---")
        st.caption(f"📁 File: {file_name_display}")
        st.caption(f"👤 Persona: {st.session_state.surname}")

    if archive:
        st.markdown("---")
        sheet_to_delete = show_archive(archive, archive_conf[2])

if sheet_to_delete:
    confirm_delete(sheet_to_delete, archive)

# ── Main Area ────────────────────────────────────────────────────────────────
st.title("📅 Turnizio Bar.S.A.")

if st.session_state.sheet_only:
    st.warning(f"{st.session_state.sheet_only} Qui sotto c'è il foglio originale.")
    display_pdf(st.session_state.input_pdf_bytes, use_zoom=True)

elif not st.session_state.pdf_processed:
    st.info("👋 Benvenuto! Carica il PDF dei turni nella barra laterale a sinistra per iniziare.")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        ### Come usare l'app:
        1. **Carica** il file PDF ufficiale.
        2. **Inserisci** il tuo cognome.
        3. **Clicca** su Genera Turni.
        4. **Verifica** e scarica il tuo PDF pulito!
        """)
    with col2:
        st.image("https://cdn-icons-png.flaticon.com/512/3394/3394866.png", width=200)

else:
    tab1, tab2, tab4, tab3 = st.tabs(["📄 PDF GENERATO", "✏️ MODIFICA TURNI", "📌 INDICAZIONI", "🔍 LETTURA PDF"])

    # ── TAB 1: PDF GENERATO ──────────────────────────────────────────────────
    with tab1:
        for w in st.session_state.warnings:
            st.warning(w)
        if st.session_state.need_regenerate or st.session_state.generated_pdf_bytes is None:
            with st.spinner("Generazione file..."):
                st.session_state.generated_pdf_bytes, st.session_state.pdf_warning = generate_pdf_bytes(
                    st.session_state.shifts,
                    st.session_state.output_filename,
                    st.session_state.surname,
                    week_period(st.session_state.table),
                    st.session_state.notes,
                )
                st.session_state.need_regenerate = False
        if st.session_state.pdf_warning:
            st.warning(st.session_state.pdf_warning)

        display_pdf(
            st.session_state.generated_pdf_bytes,
            filename=st.session_state.output_filename,
            show_download=True
        )

    # ── TAB 2: MODIFICA TURNI ────────────────────────────────────────────────
    with tab2:
        st.subheader("📋 Gestione Turni Estratti")
        
        # Add new shift form (Compact)
        with st.expander("➕ Aggiungi un nuovo turno manualmente", expanded=False):
            with st.form("new_shift_form", clear_on_submit=True):
                c1, c2, c3 = st.columns([1, 1, 1])
                with c1:
                    d_day = st.selectbox("Giorno", ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"])
                    d_num = st.text_input("Data (Giorno)", placeholder="Es: 15")
                with c2:
                    d_loc = st.text_input("Luogo", placeholder="Es: Giardini del Castello")
                    d_time = st.text_input("Orario", placeholder="Es: 08:00-14:00")
                with c3:
                    st.write("") # Spacer
                    st.write("")
                    d_pul = st.checkbox("Pulizia Bagni")
                    add_btn = st.form_submit_button("AGGIUNGI ORA", width="stretch")
                
                if add_btn:
                    if d_loc:
                        new_s = (normalize_day_name(d_day), d_num, d_loc, d_time, "Sì" if d_pul else "No")
                        st.session_state.shifts.append(new_s)
                        st.session_state.shifts = sort_days(st.session_state.shifts)
                        st.session_state.need_regenerate = True
                        st.rerun()
        
        st.markdown("#### Tabella Modifica Rapida")
        st.caption("Puoi modificare i testi direttamente nella tabella qui sotto. Ricordati di cliccare Salva.")
        
        # Shift data editor (Compact & Modern)
        edited_shifts_df = st.data_editor(
            shifts_to_df(st.session_state.shifts),
            num_rows="dynamic",
            width="stretch",
            column_config={
                "Giorno": st.column_config.SelectboxColumn("Giorno", options=["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"], required=True),
                "Data": st.column_config.TextColumn("Data", width="small"),
                "Luogo": st.column_config.TextColumn("Luogo", width="large"),
                "Orario": st.column_config.TextColumn("Orario", width="medium"),
                "Pulizia Bagni": st.column_config.SelectboxColumn("Pulizia", options=["", "No", "Sì", "19:00", "Mattina"], width="small"),
            }
        )
        
        c_save, c_empty = st.columns([1, 2])
        with c_save:
            if st.button("💾 SALVA MODIFICHE E RIGENERA PDF", width="stretch", type="primary"):
                st.session_state.shifts = df_to_shifts(edited_shifts_df)
                st.session_state.need_regenerate = True
                st.success("Modifiche salvate con successo!")
                st.rerun()

    # ── TAB 4: INDICAZIONI ───────────────────────────────────────────────────
    with tab4:
        st.subheader("📌 Indicazioni della settimana")
        st.caption(st.session_state.notes_source)
        notes = st.session_state.notes or []
        if not notes:
            st.info("Nessuna indicazione accanto alla tabella in questo PDF.")
        else:
            st.caption("Il testo intero va sempre in fondo al PDF. Qui si cambia l'etichetta accanto ai turni "
                       "o la si toglie (Attiva). Le etichette per turno di Gemini sono nella colonna Turni; "
                       "un'etichetta cambiata qui vale per tutti i turni della nota. "
                       "Le modifiche valgono solo per questa elaborazione.")
            linked = [n for n in notes if n.get("regole")]
            text_only = [n for n in notes if not n.get("regole")]
            notes_df = pd.DataFrame([{
                "N": n["n"],
                "Attiva": n.get("attiva", True),
                "Etichetta": n["etichetta"],
                "Turni": describe_rules(n),
                "Testo": readable_note(n["testo"]),
            } for n in linked], columns=["N", "Attiva", "Etichetta", "Turni", "Testo"])
            edited_notes = st.data_editor(
                notes_df,
                hide_index=True,
                width="stretch",
                disabled=["N", "Turni", "Testo"],
                column_config={
                    "N": st.column_config.NumberColumn("N", width="small"),
                    "Attiva": st.column_config.CheckboxColumn("Attiva", width="small"),
                    "Etichetta": st.column_config.TextColumn("Etichetta", width="medium", max_chars=45),
                    "Turni": st.column_config.TextColumn("Turni", width="medium"),
                    "Testo": st.column_config.TextColumn("Testo", width="large"),
                },
                key=f"notes_editor_{st.session_state.notes_run}",
            )
            if text_only:
                st.caption("Senza etichetta sui turni (solo testo in fondo al PDF):")
                st.dataframe(pd.DataFrame([{"N": n["n"], "Turni": describe_rules(n), "Testo": readable_note(n["testo"])}
                                           for n in text_only]), hide_index=True, width="stretch")
            if st.button("💾 SALVA INDICAZIONI E RIGENERA PDF", type="primary"):
                changes = {int(r["N"]): r for _, r in edited_notes.iterrows()}
                updated = []
                for n in notes:
                    row = changes.get(n["n"])
                    if row is not None:
                        label = "" if pd.isna(row["Etichetta"]) else str(row["Etichetta"]).strip()
                        label = label or f"Nota {n['n']}"
                        if label != n["etichetta"]:  # etichetta scritta a mano: vale per tutti i turni
                            n = dict(n, regole=[dict(r, etichetta=None) for r in n["regole"]])
                        n = dict(n, etichetta=label, attiva=bool(row["Attiva"]))
                    updated.append(n)
                st.session_state.notes = updated
                st.session_state.need_regenerate = True
                st.success("Indicazioni salvate!")
                st.rerun()

    # ── TAB 3: LETTURA PDF ───────────────────────────────────────────────────
    with tab3:
        st.subheader("🔍 Come è stato letto il PDF")
        st.caption("Luogo e orario che il programma ha assegnato a ogni riga della tabella. "
                   "Se un turno è sbagliato, qui si vede se è sbagliata la lettura; la correzione si fa in Modifica turni.")
        st.dataframe(table_debug_rows(st.session_state.table), width="stretch", height=600, hide_index=True)

    # ── PDF Input Preview (Bottom) ───────────────────────────────────────────
    st.markdown("---")
    display_pdf(
        st.session_state.input_pdf_bytes,
        title="📄 Visualizza PDF Originale (Input)",
        highlight_text=st.session_state.surname,
        use_zoom=True
    )

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div class='footer'>Turnizio Bar.S.A. v4.2 | Realizzato per efficienza e precisione</div>",
    unsafe_allow_html=True
)
