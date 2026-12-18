# Turnizio Bar.S.A.

## A cosa serve
Dal PDF settimanale "servizio custodia e pulizia" di Bar.S.A. estrae i turni di
una persona (giorno, luogo, orario) e genera un PDF riassuntivo con solo quelli.
Due interfacce sullo stesso parser: l'app Streamlit (`app.py`, deploy da `main`
su Streamlit Cloud) e uno script interattivo da terminale (`main.py`).

## Com'è fatto
Qui c'è il percorso dei dati; soglie e casi particolari stanno nelle docstring
delle funzioni citate, i motivi nelle decisioni.

**Parser (`main.py`)** — decisione 0003
- `read_shift_table` prende, fra tutte le pagine, la tabella più lunga con
  l'header dei giorni ("lunedì 26") fra le prime tre righe. Internamente
  mercoledì si scrive `mercoledi'` (`normalize_day_name`).
- **Blocchi**: in colonna 0 Excel disegna un bordo orizzontale solo fra un
  blocco e l'altro. `_segments` divide le righe con quei bordi, `_text_in` legge
  il testo di un blocco intero: funziona con le celle unite vere e con quelle
  finte (testo nella cella centrale).
- **Luogo** = etichetta del blocco. Un'etichetta fatta solo di parole sui giorni
  (`is_qualifier`: "domenica", "dal Lun. al Sabato") eredita il luogo del blocco
  sopra; un blocco vuoto e senza orari lo azzera.
- **Orario** = testo delle colonne fra l'etichetta e il primo giorno: una
  ("turno", `8:00-14:00`) o due (`INIZIO` e `FINE`, dalla sett. 52 del 2026).
  Ogni colonna è segmentata allo stesso modo, i testi si uniscono e
  `normalize_time` li riporta a `HH:MM-HH:MM`. Un orario scritto nella cella del
  dipendente ha la precedenza.
- **Trappole di pdfplumber**: le celle unite allargano i bbox verso destra e
  verso il basso, quindi si usano solo i bordi sinistro e superiore. Se manca il
  bordo fra orario e lunedì il nome finisce nell'ultima colonna dell'orario: le
  colonne coperte si rileggono per posizione. La tabella trovata può arrivare
  fino alle indicazioni a destra, e le barrette della legenda partono proprio
  sul suo bordo: `_legend` tiene 2 pt di tolleranza.
- **Controlli**: PDF che non si apre, scansione, nessun header dei giorni, meno
  di `MIN_LOCATIONS` luoghi → `ValueError` con un messaggio.
- `extract_shifts_for_person(table, cognome)` ritorna `(turni, avvisi)`: un
  turno per ogni cella di un giorno che contiene il cognome. I luoghi "chiuso"
  diventano "Riposo - <luogo>", gli stati (`STATUS_LOCATIONS`) non hanno orario,
  i giorni senza il cognome sono "Riposo". Avvisi: riga senza luogo, luogo di
  lavoro senza orario, cognome assente, pulizia bagni dubbia.
- **Pulizia bagni** (decisione 0006), solo a Giardini del Castello: `_legend`
  legge dalla legenda a destra quali colori contano, `_cleaning_from_time` dà
  `19:00` o `Mattina` dall'orario del turno. Cella bianca = "No"; senza legenda
  il campo resta vuoto.
- **Periodo** (decisione 0005): `week_start` ricava la data dai giorni
  dell'intestazione e dalla data di creazione del PDF (se manca, oggi). La usano
  `output_filename`, `week_period` e l'archivio.

**Indicazioni della settimana (`main.py`)** — decisione 0008
- `_notes` legge i riquadri di testo a destra della tabella. Il testo intero va
  sempre nel PDF; la legenda della pulizia e le note ad asterisco restano testo.
- `link_notes` collega ogni altra nota al **primo** luogo che nomina, con
  l'etichetta "Nota N"; `_times_named_in` la restringe se il testo scrive un
  orario o una parte del giorno.
- `notes_with_labels`, se c'è una chiave, chiede a un modello un'etichetta per
  nota e una per turno. `apply_llm` accetta solo quello che sta dentro il luogo
  e gli orari già trovati; un turno che il modello salta tiene l'etichetta
  generale. Con qualunque errore restano le "Nota N" e un messaggio.
- `notes_for_shift` abbina note e turni quando si scrive il PDF, quindi segue le
  correzioni di Modifica turni.

**PDF generato (`main.py`)** — decisioni 0007 e 0008
- `write_shifts_to_pdf` scrive una pagina A4 con fpdf2 e il carattere Inter di
  `fonts/` (`uharfbuzz` serve per le cifre tabulari) e ritorna `(percorso,
  avviso)`. In alto nome, periodo e striscia dei sette giorni (`parts_of_day`);
  poi un blocco per giorno con le etichette (ambra per la pulizia, un colore per
  nota); in fondo le indicazioni, prima quelle dei propri turni.
- Le indicazioni hanno dimensione fissa e il corpo prende l'altezza che resta,
  con la scala più grande che ci sta. Se non basta si rimpiccioliscono le
  "altre" indicazioni; se non basta ancora, esce l'avviso.

**App (`app.py`)**
- Barra laterale: PDF da file, da link Adobe Acrobat (`download_adobe_pdf` legge
  il JSON `dc_data` della pagina) o dall'archivio, poi cognome e Genera turni.
- Tab *PDF generato* (avvisi, anteprima, download), *Modifica turni* e
  *Indicazioni* (correzioni che valgono **solo per la sessione**), *Lettura PDF*
  (luogo e orario assegnati a ogni riga: dice se un turno sbagliato viene da una
  lettura sbagliata).
- `cached_llm` tiene in cache solo le risposte riuscite dei modelli.
- `.streamlit/config.toml` fissa il tema scuro, per cui è scritto il CSS.

**Archivio (`archivio.py`)** — decisione 0009
- I fogli originali stanno nel repo privato `francescodrnz/turni_barsa_archivio`,
  in `fogli/<primo giorno>_<ultimo>_<creazione>_<sha8>.pdf`; l'elenco si ricava
  dai nomi. `archivio.py` non dipende da Streamlit.
- Ogni foglio letto bene si salva da solo; un doppione si riconosce dallo SHA
  git dei byte. Se il repo risulta pubblico, `save` si rifiuta.
- Un foglio scelto dall'archivio (`archive_pick`) ha la precedenza su file e
  link, che si svuotano cambiando chiave (`upload_run`); un nuovo caricamento
  annulla la scelta.

`old/` contiene script vecchi non più usati.

## Come si usa
- **App online**: si apre l'app su Streamlit Cloud, si carica il PDF (o si
  incolla il link Adobe), si scrive il cognome e si scarica il PDF. Se compare
  un avviso, si controlla la riga nella tab Lettura PDF e si corregge il turno
  nella tab Modifica turni.
- **In locale**: il `.venv` del repo è creato con `uv` e non ha `pip`; i
  pacchetti si installano con `uv pip install -p .venv/bin/python -r
  requirements.txt`. Per il solo parser e il PDF bastano `pdfplumber`, `fpdf2` e
  `uharfbuzz` (`requests` solo per i modelli); la vecchia `fpdf` va tolta (`uv pip uninstall -p
  .venv/bin/python fpdf`) perché usa lo stesso nome di modulo. Si lancia `main.py` da una cartella che contiene il PDF: il
  programma propone tutti i PDF della cartella tranne quelli che iniziano con
  "Turni ", chiede il cognome, stampa avvisi e turni e scrive il PDF nella
  cartella corrente.
- **In locale, app**: dopo i requisiti, `.venv/bin/streamlit run app.py`.
- **Archivio**: si apre con la password, in fondo alla barra laterale. Il clic
  su una settimana la usa come input; accanto, scarica ed elimina. Compare solo
  con tutti e tre i Secrets: `ARCHIVE_REPO` (`francescodrnz/turni_barsa_archivio`),
  `ARCHIVE_PASSWORD` e `ARCHIVE_TOKEN`, un token GitHub fine-grained limitato a
  quel repo con permesso Contents: Read and write (GitHub → Settings →
  Developer settings).
- **Chiavi dei modelli** (facoltative; senza, le etichette sono "Nota N"):
  Groq (console.groq.com → API Keys) e/o Gemini (Google AI Studio), tutte e
  due gratuite. Su Streamlit Cloud: Manage app → Settings → Secrets, una riga
  per chiave, `GROQ_API_KEY = "..."` e `GEMINI_API_KEY = "..."`. In locale per
  l'app: `.streamlit/secrets.toml` con le stesse righe (escluso da git); per la
  CLI le stesse variabili d'ambiente. `LLM_PROVIDERS` dà l'ordine: prima Groq
  (qwen/qwen3.8-27b, openai/gpt-oss-120b, openai/gpt-oss-20b), poi Gemini (gemini-3.6-flash,
  gemini-3.8-flash, gemini-3.5-flash-lite), saltando i fornitori senza chiave,
  con al massimo `LLM_TIMEOUT` (40 s) per modello; al primo errore (503, 429,
  timeout) si passa al successivo. `GROQ_MODEL` / `GEMINI_MODEL` nei Secrets,
  con uno o più nomi separati da virgole, sostituiscono la lista di quel
  fornitore. La risposta resta in cache fino al riavvio dell'app.

## Misure
Le prove fatte per ogni scelta stanno nelle "Conseguenze verificate" della sua
decisione. Qui ci sono quelle che non stanno in nessuna.

- 2026-12-18, `pdf_turni/`: 28 fogli, 23 letti senza errori e 5 scansioni
  rifiutate. Con le colonne INIZIO/FINE i 22 fogli vecchi danno righe, turni e
  indicazioni identici a prima.
- 2026-11-20, bordo mancante fra orario e lunedì: cambiano solo tre turni, tutti
  di lunedì e prima persi come "Riposo" (sett. 48 Crudele a Villa Bonelli, sett.
  44 Iodice e dal 02 al 08 Ricchitelli al Paladisfida Borgia).
- 2026-11-27, PDF con le indicazioni: 0,3-0,6 s l'uno.
- 2026-11-27, Groq sulla 49 (piano gratuito): qwen/qwen3.8-27b circa 2 s,
  etichette specifiche e stabili, ma 429 alla terza chiamata di fila;
  openai/gpt-oss-120b 5-8 s, etichette buone, una volta su tre 400 "Failed to
  validate JSON"; openai/gpt-oss-20b sempre 400.
- 2026-11-27, Gemini sulla 49: gemini-3.6-flash 17-54 s, etichette specifiche;
  gemini-3.8-flash 503 (troppo traffico); gemini-3.5-flash-lite 1,5-2 s,
  etichette a volte generiche. Le risposte cambiano un po' da una chiamata
  all'altra anche a temperatura 0.

## Limiti e comportamenti noti
- **Archivio**: una scansione caricata dall'app non si archivia (non se ne
  ricava la settimana); quelle già in archivio si vedono ma non danno turni. Un
  foglio eliminato si recupera dalla cronologia del repo privato. Un foglio
  aggiunto direttamente su GitHub compare entro 5 minuti. Con "token scaduto"
  se ne crea uno nuovo e si cambia `ARCHIVE_TOKEN`; i turni escono lo stesso.
- **Indicazioni**: una nota va solo sul primo luogo che nomina con una parola
  del suo nome ("borgia", "puttilli", "simeone"); se lo chiama in un altro modo
  non ha etichette, nemmeno con un modello, ma il testo c'è sempre in fondo al PDF.
  Una nota il cui soggetto viene dopo un altro luogo ("i giardini di via X
  saranno aperti dall'addetto al Y") va sul luogo sbagliato: si toglie
  l'etichetta nella tab Indicazioni (Attiva). Le note ad asterisco e i pezzi
  staccati della legenda invernale ("2°PASSAGGIO ORE 19:00") restano solo
  testo. Al modello vanno le indicazioni (che contengono la targa del Doblò) e
  luoghi e orari della tabella, mai i nomi; con la chiave gratuita di Gemini
  Google può usarli per migliorare i suoi prodotti. Il piano gratuito ha pochi accessi al
  giorno: con un errore (429) restano le etichette "Nota N" e il messaggio
  nella tab, e alla generazione dopo si riprova.
- **PDF generato, testi lunghi**: un luogo che non sta nello spazio si
  rimpicciolisce fino al 75% e poi si accorcia con "…"; nel riquadro della
  striscia "Riposo - <luogo> (chiuso)" diventa "Riposo". Un orario che non è
  `HH:MM-HH:MM` (scritto a mano) compare così com'è e non dà Mattina/Pomeriggio.
  Una riga aggiunta a mano senza giorno non finisce nel PDF.
- **Dipende dai bordi di Excel**: se l'azienda cambia lo stile dei bordi in
  colonna 0, i blocchi non si riconoscono più. Con meno di 5 luoghi l'estrazione
  si ferma con un errore. Con un cambio parziale potrebbe passare: in caso di
  dubbio, guardare la tab Lettura PDF.
- **Scansioni** (PDF fatti con la fotocopiatrice, solo immagini): non si
  leggono, errore "Il PDF è una scansione senza testo".
- **Qualificatori nuovi**: un'etichetta di colonna 0 che dice quando vale il
  blocco sopra, ma con parole diverse dai giorni, da dal/al/e, da
  festivi/feriali/solo, verrebbe presa per un luogo. Rimedio: aggiungere la
  parola a `QUALIFIER_WORDS` in `main.py`.
- **Stati nuovi** (es. "Congedo"): finiscono come luogo con l'avviso "orario
  non trovato". Rimedio: aggiungerli a `STATUS_LOCATIONS`.
- **Pulizia bagni**: la legenda dice solo quali colori contano, il valore
  viene dall'orario. Una regola scritta con parole nuove (senza "19:00",
  "ripasso", "mattino", "12:00") non viene riconosciuta e le celle di quel
  colore danno l'avviso "colore che non è in legenda". Rimedio: aggiungere la
  parola a `LEGEND_KEYS`. Una barretta con sfumatura molto diversa dalle celle
  (29 dic, viola) dà lo stesso avviso. Altre evidenziazioni nelle righe di
  Giardini del Castello (il verde delle sett. 47 e 02-08) danno lo stesso
  avviso. Un colore di legenda su un turno che comincia dopo mezzogiorno e
  finisce prima delle 19 dà l'avviso "né di mattina né delle 19:00". Tutti
  questi casi si correggono a mano nella tab Modifica turni.
- **Nome del file senza mese**: succede con un PDF senza data di creazione
  elaborato a più di 14 giorni dalla sua settimana, o con giorni che non seguono
  il calendario. I turni non cambiano, si rinomina il file a mano.
- Titolo della pagina, titolo nei metadati e nome del file sono scritti a mano e
  possono sbagliare (sett. 45: "DAL 02/10/2026" invece di novembre; sett. 46:
  metadati "sett 45"). Per il periodo non si usano.
- **Streamlit Cloud dopo un push**: se `app.py` importa qualcosa di nuovo da
  `main.py`, l'app può dare `ImportError` perché il processo tiene il vecchio
  modulo in memoria. Rimedio: Manage app → ⋮ → Reboot app. Il riavvio reinstalla
  le dipendenze e richiede qualche minuto.
- **Firefox su Android non scarica** da `<app>.streamlit.app`: l'app sta in
  una cornice da cui i download non partono, né il PDF generato né i fogli
  dell'archivio. Rimedio: l'indirizzo `<app>.streamlit.app/~/+/`, senza
  cornice, dove il PDF si apre nel visore di Firefox. Solo a Firefox Android la
  barra laterale mostra un tasto che lo apre in una scheda nuova, dove PDF e
  cognome vanno rimessi (decisione 0010).
- I nomi dei luoghi sono quelli scritti nel PDF, maiuscole comprese ("Permessi
  vari").
- Il cognome si cerca come sottostringa: "Rossi" trova anche "Rossini".
  Conviene scrivere cognome e nome. La CLI chiede almeno 3 caratteri.
- CLI: non permette di correggere i turni, solo di estrarli e generare il PDF.
  Le correzioni si fanno dall'app.
- Tab Modifica turni: le celle lasciate vuote in una riga aggiunta finiscono
  nel PDF come testo vuoto (un turno senza orario ha "—"), le righe del tutto
  vuote si scartano al salvataggio.

## Comandi utili
```bash
# CLI interattiva (scrive il PDF nella cartella corrente)
.venv/bin/python main.py

# Turni di Crudele senza domande (debug no, conferma del file, cognome, Invio finale).
# Da una cartella con un solo PDF da leggere: con più PDF la CLI chiede quale scegliere.
printf 'n\ns\nCrudele\n\n' | /percorso/repo/.venv/bin/python /percorso/repo/main.py

# Nome del file generato per ogni PDF di pdf_turni/
.venv/bin/python -c "
import main, glob
for p in sorted(glob.glob('pdf_turni/*.pdf')):
    try: print(p, '->', main.output_filename(main.read_shift_table(p), 'Crudele'))
    except ValueError as e: print('ERRORE', p, e)"

# Righe del PDF con luogo e orario assegnati
.venv/bin/python -c "import main, sys; [print(r) for r in main.table_debug_rows(main.read_shift_table(sys.argv[1]))]" "file.pdf"

# Controllo su tutti i PDF di pdf_turni/: atteso "ok" ovunque, ERRORE solo sulle scansioni
.venv/bin/python -c "
import main, glob
for p in sorted(glob.glob('pdf_turni/*.pdf')):
    try: t = main.read_shift_table(p)
    except ValueError as e: print('ERRORE', p, e); continue
    bad = [r['riga'] for r in t['rows'] if not r['header'] and any(r['celle'][c] for c in t['days'])
           and (not r['luogo'] or not (r['orario'] or main.is_status_location(r['luogo'])))]
    print('ok' if not bad else 'DA GUARDARE', p, bad)"

# Colori in legenda e celle colorate di Giardini del Castello (orario, giorno: nome e colore)
.venv/bin/python -c "
import main, sys
t = main.read_shift_table(sys.argv[1]); print(t['legenda'])
for r in t['rows']:
    if r['luogo'] and 'castello' in r['luogo'].lower():
        print(r['orario'], {t['days'][c][0]: (r['celle'][c], r['colori'][c]) for c in t['days'] if r['colori'][c]})" "file.pdf"

# Indicazioni di ogni PDF (P = pulizia, * = ad asterisco) e luogo a cui vanno
.venv/bin/python -c "
import main, glob
for p in sorted(glob.glob('pdf_turni/*.pdf')):
    try: t = main.read_shift_table(p)
    except ValueError as e: print('ERRORE', p, e); continue
    print(p)
    for n in main.link_notes(t):
        print('  ', n['n'], 'P' if n['pulizia'] else '*' if n['asterisco'] else ' ',
              [r['luogo'] for r in n['regole']], n['testo'][:70])"

# Etichette del modello per un PDF (GROQ_API_KEY e/o GEMINI_API_KEY nell'ambiente)
GROQ_API_KEY=... .venv/bin/python -c "
import main, os, sys
notes, msg = main.notes_with_labels(main.read_shift_table(sys.argv[1]), os.environ)
print(msg); [print(n['n'], n['etichetta'], n['regole']) for n in notes]" "file.pdf"

# App in locale
uv pip install -p .venv/bin/python -r requirements.txt && .venv/bin/streamlit run app.py
```

## Decisioni collegate
Indice con titoli e stati in [decisioni/README.md](decisioni/README.md). In
vigore: [0003](decisioni/0003-luoghi-dai-bordi-del-pdf.md) lettura dai bordi,
[0005](decisioni/0005-nome-file-dal-contenuto-del-pdf.md) nome del file,
[0006](decisioni/0006-pulizia-bagni-dall-orario.md) pulizia bagni,
[0007](decisioni/0007-layout-pdf-generato.md) layout del PDF,
[0008](decisioni/0008-indicazioni-della-settimana.md) indicazioni,
[0009](decisioni/0009-archivio-su-repo-github-privato.md) archivio,
[0010](decisioni/0010-download-da-firefox-android.md) download da Firefox
Android. Superate:
[0001](decisioni/0001-struttura-hardcoded-per-indice.md),
[0002](decisioni/0002-niente-struttura-di-riserva.md),
[0004](decisioni/0004-pulizia-bagni-dalla-legenda.md).
