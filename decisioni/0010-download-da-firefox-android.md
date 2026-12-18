# 0010 — Download da Firefox Android: tasto verso l'indirizzo senza cornice

Stato: decisa il 2026-12-18
Unità: trasversale

## Contesto
Da Firefox su Android i tasti di download (PDF generato e fogli dell'archivio)
mostrano il caricamento e non scaricano niente. Su `<app>.streamlit.app` l'app
sta in un iframe, e da lì Firefox Android non fa partire i download. Aperta da
`<app>.streamlit.app/~/+/`, senza cornice, il PDF si apre nel visore di Firefox.

## Alternative
- A) Nessun codice: usare l'indirizzo `/~/+/` nei preferiti. Zero costo, ma chi
  arriva dal link normale resta bloccato.
- B) Un tasto nella barra laterale che apre `/~/+/` in una scheda nuova. Poche
  righe; la scheda nuova è una sessione nuova, PDF e cognome vanno rimessi.
- C) Cambiare il modo di scaricare (JavaScript che apre il file in una scheda
  nuova). Funzionerebbe anche dal link normale, ma non si sa se Firefox lo
  lascia passare e ogni tentativo va provato da telefono dopo un rilascio.
- `on_click="ignore"` non basta: il tasto dell'archivio ce l'ha già e non scarica.

## Scelta
B, mostrato solo quando l'host è `*.streamlit.app` e lo user-agent è Firefox
su Android: una via d'uscita per chi la serve, niente per gli altri.

## Conseguenze verificate
Le prove da telefono hanno confermato la causa: dall'archivio non scarica,
da `/~/+/` sì. `app.py` gira con il tasto (AppTest, nessuna eccezione).
Da controllare da telefono dopo il rilascio: il tasto compare solo da Firefox
Android e porta a `/~/+/`.
