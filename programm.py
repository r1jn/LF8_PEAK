import os
import sqlite3
import sys
import unicodedata
from collections import Counter

try:
    import bcrypt
except ImportError:
    sys.exit("Das Paket 'bcrypt' fehlt. Installation: pip install bcrypt")

DOMAIN = "abs.example.com"
ORDNER = os.path.dirname(os.path.abspath(__file__))

# Umlaute nach deutscher Konvention umschreiben, Rest über Unicode-Zerlegung
UMSCHRIFT = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "ı": "i"}
ERLAUBT = set("abcdefghijklmnopqrstuvwxyz0123456789.-")


def ascii_name(text):
    text = "".join(UMSCHRIFT.get(z, z) for z in text.lower())
    # z. B. ç -> c + Cedille; die Cedille (Kombinationszeichen) entfällt
    text = "".join(z for z in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(z))
    text = text.replace(" ", "-")
    if not set(text) <= ERLAUBT:
        raise ValueError(f"Nicht umschreibbare Zeichen in {text!r}")
    return text


db = sqlite3.connect(os.path.join(ORDNER, "unternehmen.sqlite"))
mitarbeiter = db.execute(
    "SELECT ID_Mitarbeiter, Vorname, Nachname, Personalnummer, Klartext_Passwort "
    "FROM Mitarbeiter ORDER BY ID_Mitarbeiter").fetchall()

# Lokalteil der Adresse; bei gleichen Namen bekommen ALLE Träger dieses
# Namens die Nummer aus der (eindeutigen) Personalnummer angehängt
lokalteil = {m[0]: f"{ascii_name(m[1])}.{ascii_name(m[2])}" for m in mitarbeiter}
anzahl = Counter(lokalteil.values())
adresse = {}
for id_ma, _, _, personalnummer, _ in mitarbeiter:
    name = lokalteil[id_ma]
    if anzahl[name] > 1:
        name += "." + personalnummer.split("-")[-1]
    adresse[id_ma] = f"{name}@{DOMAIN}"

if len(set(adresse.values())) != len(adresse):
    sys.exit("Fehler: Adressen sind trotz Personalnummer nicht eindeutig.")

# Ein Konto pro Mitarbeiter; bcrypt-Hash ($2b$...) wie von 'smtpctl encrypt'
with open(os.path.join(ORDNER, "credentials.txt"), "w", encoding="utf-8") as datei:
    for id_ma, _, _, _, passwort in mitarbeiter:
        hashwert = bcrypt.hashpw(passwort.encode(), bcrypt.gensalt()).decode()
        datei.write(f"{adresse[id_ma]} {hashwert}\n")

# Kurzname über die gleiche Bezeichnung holen (ID 1-30 -> ID 31-60)
aliases = {}
for kurzname, id_ma in db.execute("""
        SELECT k.Kurzname, b.ID_Mitarbeiter
        FROM beteiligt b
        JOIN Projekt p ON b.ID_Projekt = p.ID_Projekt
        JOIN Projekt k ON k.Bezeichnung = p.Bezeichnung AND k.Kurzname IS NOT NULL
        ORDER BY k.Kurzname, b.ID_Mitarbeiter"""):
    aliases.setdefault(kurzname, []).append(adresse[id_ma])

# Ein Alias pro Projekt
with open(os.path.join(ORDNER, "aliases.txt"), "w", encoding="utf-8") as datei:
    for kurzname, empfaenger in aliases.items():
        datei.write(f"{ascii_name(kurzname)}@{DOMAIN}: {', '.join(empfaenger)}\n")

db.close()
print("credentials.txt und aliases.txt wurden erstellt.")
