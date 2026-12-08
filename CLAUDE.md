# Turnizio Bar.S.A.

Dal PDF settimanale "servizio custodia e pulizia" di Bar.S.A. estrae i turni di
una persona e genera un PDF con solo quelli. Parser, PDF e CLI in `main.py`, app
Streamlit in `app.py`, archivio dei fogli in `archivio.py`.

Metodo di lavoro in `CONVENZIONI.md`, stato attuale in `STATO.md`, cosa manca in
`TODO.md`, com'è fatto in `README.md`.

## Vincoli

- **Un push su `main` è un rilascio**: Streamlit Cloud ridistribuisce da solo.
- **Su Streamlit Cloud i file scritti dall'app non sopravvivono a un riavvio.**
  Quello che deve restare va nel repo privato dell'archivio (decisione 0009).
- **Il foglio viene da Excel e cambia layout senza preavviso**: righe, orari,
  colori e testi non si scrivono a mano nel codice, si leggono dal PDF
  (decisioni 0003, 0006 e 0008).
- Il `.venv` è fatto con `uv` e non ha `pip`: `uv pip install -p
  .venv/bin/python -r requirements.txt`.

## Regole vincolanti

- **Nessun PDF dei turni nel repo**, né originale né generato: il repo è
  pubblico e i fogli contengono nomi, malattie e permessi dei colleghi.
  `.gitignore` esclude `*.pdf`; per le prove si tengono in `pdf_turni/`.
- **Ai modelli esterni (Groq, Gemini) mai i nomi delle persone**: solo
  indicazioni, luoghi, orari e giorni.
- **Le chiavi stanno nei Secrets** di Streamlit Cloud o in
  `.streamlit/secrets.toml` (ignorato da git), mai in un file tracciato.
- **`main.py` gira senza Streamlit**, sia come import sia come CLI.
- **Meglio un errore o un avviso di un turno sbagliato in silenzio**: una riga
  col cognome non finisce mai in "Riposo" o in un altro luogo senza avviso.

## Verifica

Test automatici non ce ne sono. Dopo una modifica al parser si rigenerano i turni
di Crudele Francesco sull'ultimo PDF, si confrontano a occhio con la tabella
originale e si lancia il controllo su tutto `pdf_turni/` (README › Comandi
utili): nessun "DA GUARDARE", errori solo sulle scansioni.
