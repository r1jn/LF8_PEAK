import sqlite3
import hashlib
import os

DOMAIN = "abs.example.com"

def adresse(vorname, nachname):
    return f"{vorname}.{nachname}@{DOMAIN}".lower()

db = sqlite3.connect("db/unternehmen.sqlite")

# Ein Konto pro Mitarbeiter, Passwort mit zufälligem Salt hashen
with open("credentials.txt", "w", encoding="utf-8") as datei:
    for vorname, nachname, passwort in db.execute(
            "SELECT Vorname, Nachname, Klartext_Passwort FROM Mitarbeiter"):
        salt = os.urandom(16).hex()
        hashwert = hashlib.pbkdf2_hmac("sha256", passwort.encode(), salt.encode(), 100000).hex()
        datei.write(f"{adresse(vorname, nachname)} {salt}${hashwert}\n")

# Kurzname über die gleiche Bezeichnung holen (ID 1-30 -> ID 31-60)
aliases = {}
for kurzname, vorname, nachname in db.execute("""
        SELECT k.Kurzname, m.Vorname, m.Nachname
        FROM beteiligt b
        JOIN Projekt p ON b.ID_Projekt = p.ID_Projekt
        JOIN Projekt k ON k.Bezeichnung = p.Bezeichnung AND k.Kurzname IS NOT NULL
        JOIN Mitarbeiter m ON b.ID_Mitarbeiter = m.ID_Mitarbeiter
        ORDER BY k.Kurzname"""):
    aliases.setdefault(kurzname, []).append(adresse(vorname, nachname))

# Ein Alias pro Projekt
with open("aliases.txt", "w", encoding="utf-8") as datei:
    for kurzname, empfaenger in aliases.items():
        datei.write(f"{kurzname.lower()}@{DOMAIN}: {', '.join(empfaenger)}\n")

db.close()
print("credentials.txt und aliases.txt wurden erstellt.")