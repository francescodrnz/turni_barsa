"""
Archivio dei fogli turni in un repo GitHub privato, via API REST.
Le date stanno nel nome del file: fogli/<primo giorno>_<ultimo>_<creazione>_<sha8>.pdf
"""
import base64
import hashlib
import re
from collections import Counter
from datetime import date

import requests

API = "https://api.github.com"
FOLDER = "fogli"
TIMEOUT = 15
MONTHS = ['gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic']
FILE_NAME = re.compile(r"(\d{4}-\d\d-\d\d)_(\d{4}-\d\d-\d\d)_(\d{4}-\d\d-\d\d)_[0-9a-f]{8}\.pdf")


class ArchiveError(Exception):
    """GitHub non raggiungibile, o richiesta rifiutata."""


def blob_sha(data):
    """SHA che git dà a un file con questi byte: è quello che GitHub riporta nell'elenco."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def week_label(start, end):
    """'23 – 29 nov', '30 nov – 6 dic', '29 dic 2025 – 4 gen 2026'."""
    first = f"{start.day}"
    last = f"{end.day} {MONTHS[end.month - 1]}"
    if start.year != end.year:
        return f"{first} {MONTHS[start.month - 1]} {start.year} – {last} {end.year}"
    if start.month != end.month:
        first += f" {MONTHS[start.month - 1]}"
    return f"{first} – {last}"


def parse_listing(files):
    """Fogli dall'elenco di GitHub, dal più recente. I file con un altro nome si saltano."""
    sheets = []
    for f in files:
        match = FILE_NAME.fullmatch(f["name"])
        if not match:
            continue
        start, end, created = (date.fromisoformat(g) for g in match.groups())
        sheets.append({"path": f["path"], "sha": f["sha"], "start": start, "end": end,
                       "created": created, "label": week_label(start, end)})
    sheets.sort(key=lambda s: (s["start"], s["created"], s["path"]), reverse=True)
    versions = Counter(s["start"] for s in sheets)
    seen = Counter()
    for s in sheets:
        if versions[s["start"]] > 1:
            s["label"] += f" · agg. {s['created']:%d/%m}"
            # Due versioni create lo stesso giorno: un numero le distingue
            seen[s["label"]] += 1
            if seen[s["label"]] > 1:
                s["label"] += f" ({seen[s['label']]})"
    return sheets


class Archive:
    def __init__(self, token, repo):
        self.token = token
        self.repo = repo

    def _call(self, method, path, missing_ok=False, accept="application/vnd.github+json", **kwargs):
        """Risposta di GitHub; None su 404 se missing_ok. Riprova una volta sul 409 (scritture insieme)."""
        for attempt in range(2):
            try:
                response = requests.request(
                    method, f"{API}/repos/{self.repo}/{path}".rstrip("/"), timeout=TIMEOUT,
                    headers={"Authorization": f"Bearer {self.token}", "Accept": accept}, **kwargs)
            except requests.RequestException as e:
                raise ArchiveError("GitHub non risponde.") from e
            if response.status_code != 409 or attempt:
                break
        if response.status_code == 404 and missing_ok:
            return None
        if response.status_code == 401:
            raise ArchiveError("token GitHub scaduto o non valido (ARCHIVE_TOKEN nei Secrets).")
        if not response.ok:
            raise ArchiveError(f"GitHub ha risposto {response.status_code}.")
        return response

    def list(self):
        response = self._call("GET", f"contents/{FOLDER}", missing_ok=True)
        if response is None:
            # 404 è sia "cartella non ancora creata" sia "repo non visibile al token"
            self._call("GET", "contents/")
            return []
        return parse_listing(response.json())

    def read(self, sha):
        return self._call("GET", f"git/blobs/{sha}", accept="application/vnd.github.raw+json").content

    def save(self, data, start, end, created):
        """Salva il foglio; False se lo stesso file c'è già."""
        sha = blob_sha(data)
        if any(s["sha"] == sha for s in self.list()):
            return False
        if not self._call("GET", "").json().get("private"):
            raise ArchiveError("il repo dell'archivio è pubblico, e nei fogli ci sono dati dei colleghi.")
        name = f"{start}_{end}_{created}_{sha[:8]}.pdf"
        self._call("PUT", f"contents/{FOLDER}/{name}",
                   json={"message": f"Foglio {start}", "content": base64.b64encode(data).decode()})
        return True

    def delete(self, sheet):
        self._call("DELETE", f"contents/{sheet['path']}",
                   json={"message": f"Elimina {sheet['start']}", "sha": sheet["sha"]})
