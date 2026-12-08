# 0009 — Archivio dei fogli turni in un repo GitHub privato

Stato: decisa il 2026-12-08
Unità: trasversale

## Contesto
I fogli vecchi servono (es. cosa si è fatto a Natale l'anno prima) e non erano
salvati da nessuna parte. Su Streamlit Cloud i file scritti dall'app non
sopravvivono a un riavvio. Il repo dell'app è pubblico e nei fogli ci sono nomi,
malattie e permessi dei colleghi.

## Alternative
- A) Repo GitHub privato separato, via API: account già esistente, circa 35 MB
  l'anno, fogli visibili anche da github.com. Serve un token nei Secrets.
- B) Supabase Storage: 1 GB gratis, ma un account in più e il progetto va in
  pausa dopo una settimana di inattività, con un uso che è settimanale.
- C) Google Drive: comodo da sfogliare, accesso da un'app macchinoso.

## Scelta
A. Le date stanno nel nome del file, quindi non serve un indice. Il doppione si
riconosce dallo SHA git dei byte: una variazione della stessa settimana è un
foglio in più, non una sostituzione.
La password protegge elenco, download ed eliminazione. Il salvataggio è
automatico e senza password: l'app la usano due persone e si vuole archiviare
tutto. Chi avesse il link potrebbe quindi aggiungere fogli, non vederli.

## Conseguenze verificate
- Sul repo vero: salvataggio, doppione saltato, byte riletti identici,
  eliminazione. 27 fogli caricati, 5 scansioni comprese.
- Da tenere d'occhio: la scadenza del token; un foglio eliminato resta nella
  cronologia git del repo privato.
