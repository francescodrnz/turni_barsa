# Stato del progetto

Aggiornato il 2026-12-18.

App Streamlit (deploy da `main`) e script locale che estraggono i turni di una
persona dal PDF settimanale "servizio custodia e pulizia" e generano un PDF
riassuntivo.

Il parser legge luogo e orario direttamente dal PDF, riconoscendo i blocchi dai
bordi che Excel disegna in colonna 0 (decisione 0003), compreso il caso del
bordo mancante fra orario e lunedì e l'orario diviso nelle colonne INIZIO e
FINE. Le scansioni senza testo vengono rifiutate
con un messaggio chiaro. La pulizia bagni del Castello viene dal colore delle
celle e dall'orario del turno (decisione 0006). Il nome del file generato viene
dai giorni della tabella e dalla data di creazione del PDF (decisione 0005).

Il PDF generato (decisioni 0007 e 0008) ha in alto il nome con la striscia
compatta dei sette giorni accanto, poi un blocco per giorno con orari, luoghi
ed etichette, e in fondo le indicazioni della settimana lette a destra della
tabella: prima quelle che riguardano i turni della persona, poi le altre in
grigio. Ogni indicazione va sui turni del primo luogo che nomina, con
un'etichetta colorata "Nota N"; con una chiave Groq o Gemini nei Secrets l'etichetta
diventa un riassunto di poche parole, ristretto a orari e giorni. Sempre una
pagina sola. Nell'app la tab Indicazioni mostra da dove vengono le etichette e
permette di cambiarle o toglierle per la sessione.

I fogli originali si archiviano da soli in un repo GitHub privato (decisione
0009) e si riaprono, scaricano o eliminano dalla barra laterale, con password.
Dentro ci sono i 27 fogli di `pdf_turni/`, da gennaio 2024 a dicembre 2026, non
tutte le settimane.

Da Firefox su Android i download non partono dalla cornice di Streamlit Cloud:
solo per quel browser la barra laterale ha un tasto che apre l'app senza
cornice (decisione 0010), da provare da telefono dopo il rilascio.

Etichette dei modelli e archivio funzionano su Streamlit Cloud.
