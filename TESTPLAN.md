# Testplan programm.py

## Ziel

Geprüft wird, ob `programm.py` aus `unternehmen.sqlite` gültige OpenSMTPD-Tabellen erzeugt:

- `credentials.txt`: ein Konto pro Mitarbeiter mit Passwort-Hash
- `aliases.txt`: ein Alias pro Projekt mit den beteiligten Mitarbeitern

## Voraussetzungen

- Python 3 und das Paket `bcrypt` (`pip install bcrypt`)
- `programm.py` und `unternehmen.sqlite` liegen im selben Ordner
- Alle Befehle werden im Projektordner ausgeführt, außer bei T01 und T02
- Für T14 bis T16 zusätzlich ein Testserver mit OpenSMTPD und `swaks`

## Testfälle

### T01 Start aus einem anderen Ordner

Befehl:

```bash
(cd /tmp && python3 "$OLDPWD/programm.py")
```

Erwartet: Ausgabe `credentials.txt und aliases.txt wurden erstellt.`, beide Dateien liegen im Projektordner.

Ergebnis: [ ] bestanden

### T02 Fehlendes Paket bcrypt

Befehle:

```bash
python3 -m venv /tmp/ohne-bcrypt
```

```bash
/tmp/ohne-bcrypt/bin/python programm.py
```

Erwartet: Abbruch mit der Meldung `Das Paket 'bcrypt' fehlt. Installation: pip install bcrypt`, keine Python-Fehlermeldung (Traceback).

Ergebnis: [ ] bestanden

### T03 Normaler Lauf

Befehl:

```bash
python3 programm.py
```

Erwartet: Ausgabe `credentials.txt und aliases.txt wurden erstellt.` (Laufzeit etwa 30 Sekunden).

Ergebnis: [ ] bestanden

### T04 Anzahl der Konten

Befehl:

```bash
wc -l credentials.txt
```

Erwartet: `100 credentials.txt` (100 Mitarbeiter in der Datenbank).

Ergebnis: [ ] bestanden

### T05 Keine doppelten Konten

Befehl:

```bash
cut -d' ' -f1 credentials.txt | sort | uniq -d
```

Erwartet: keine Ausgabe.

Ergebnis: [ ] bestanden

### T06 Format der Konten

Befehl:

```bash
grep -vE '^[a-z0-9.-]+@abs\.example\.com \$2b\$12\$' credentials.txt
```

Erwartet: keine Ausgabe. Jede Zeile hat die Form `adresse hash`, die Adresse enthält nur Kleinbuchstaben, Ziffern, Punkt und Bindestrich, der Hash beginnt mit `$2b$12$`.

Ergebnis: [ ] bestanden

### T07 Keine Umlaute oder Sonderzeichen

Befehl:

```bash
grep -nP '[^\x00-\x7F]' credentials.txt aliases.txt
```

Erwartet: keine Ausgabe.

Ergebnis: [ ] bestanden

### T08 Umschrift der Namen

Befehl:

```bash
grep -oE '^(kevin\.mueller|leyla\.yilmaz|elif\.koc|can\.oezdemir)@abs\.example\.com' credentials.txt
```

Erwartet: genau diese 4 Zeilen:

```
kevin.mueller@abs.example.com
leyla.yilmaz@abs.example.com
elif.koc@abs.example.com
can.oezdemir@abs.example.com
```

(Müller -> mueller, Yılmaz -> yilmaz, Koç -> koc, Özdemir -> oezdemir)

Ergebnis: [ ] bestanden

### T09 Gleiche Namen bekommen die Personalnummer

Befehle:

```bash
grep -cE '^[a-z.-]+\.[0-9]{4}@' credentials.txt
```

```bash
grep -oE '^fatma\.oezdemir[^@]*@abs\.example\.com' credentials.txt
```

Erwartet:

- erster Befehl: `20` (9 Namen kommen mehrfach vor, zusammen 20 Personen)
- zweiter Befehl: genau diese 4 Zeilen:

```
fatma.oezdemir.1004@abs.example.com
fatma.oezdemir.1043@abs.example.com
fatma.oezdemir.1065@abs.example.com
fatma.oezdemir.1087@abs.example.com
```

Ergebnis: [ ] bestanden

### T10 Passwörter werden richtig geprüft

Befehl:

```bash
python3 -c "
import sqlite3, bcrypt
db = sqlite3.connect('unternehmen.sqlite')
pw = [p for (p,) in db.execute('SELECT Klartext_Passwort FROM Mitarbeiter ORDER BY ID_Mitarbeiter')]
hs = [z.split()[1] for z in open('credentials.txt', encoding='utf-8')]
print('richtige Passwoerter ok:', all(bcrypt.checkpw(p.encode(), h.encode()) for p, h in zip(pw, hs)))
print('falsches Passwort abgelehnt:', not bcrypt.checkpw(b'falsch', hs[0].encode()))
"
```

Erwartet (Laufzeit etwa 30 Sekunden):

```
richtige Passwoerter ok: True
falsches Passwort abgelehnt: True
```

Ergebnis: [ ] bestanden

### T11 Format der Aliase

Befehle:

```bash
wc -l aliases.txt
```

```bash
grep -vE '^[a-z]+@abs\.example\.com: [a-z0-9.-]+@abs\.example\.com(, [a-z0-9.-]+@abs\.example\.com)*$' aliases.txt
```

```bash
grep '^pulse@' aliases.txt
```

Erwartet:

- erster Befehl: `30 aliases.txt` (30 Projekte)
- zweiter Befehl: keine Ausgabe
- dritter Befehl: `pulse@abs.example.com: fatma.oezdemir.1004@abs.example.com, mehmet.korkmaz@abs.example.com`

Ergebnis: [ ] bestanden

### T12 Aliase stimmen mit der Datenbank überein

Befehl:

```bash
python3 -c "
import sqlite3
db = sqlite3.connect('unternehmen.sqlite')
ids = [i for (i,) in db.execute('SELECT ID_Mitarbeiter FROM Mitarbeiter ORDER BY ID_Mitarbeiter')]
konten = [z.split()[0] for z in open('credentials.txt', encoding='utf-8')]
adresse = dict(zip(ids, konten))
soll = {}
for k, i in db.execute('SELECT k.Kurzname, b.ID_Mitarbeiter FROM beteiligt b JOIN Projekt p ON b.ID_Projekt = p.ID_Projekt JOIN Projekt k ON k.Bezeichnung = p.Bezeichnung AND k.Kurzname IS NOT NULL'):
    soll.setdefault(k.lower() + '@abs.example.com', set()).add(adresse[i])
ist = {}
for z in open('aliases.txt', encoding='utf-8'):
    alias, ziele = z.strip().split(': ')
    ist[alias] = set(ziele.split(', '))
print('Aliase stimmen:', soll == ist)
print('Ziele ohne Konto:', set().union(*ist.values()) - set(konten))
"
```

Erwartet:

```
Aliase stimmen: True
Ziele ohne Konto: set()
```

Ergebnis: [ ] bestanden

### T13 Wiederholter Lauf

Befehle:

```bash
cut -d' ' -f1 credentials.txt > /tmp/konten-lauf1.txt
```

```bash
python3 programm.py
```

```bash
cut -d' ' -f1 credentials.txt | diff /tmp/konten-lauf1.txt -
```

Erwartet: beim letzten Befehl keine Ausgabe. Die Adressen bleiben gleich, die Hashes ändern sich (neues Salt bei jedem Lauf).

Ergebnis: [ ] bestanden

## Tests mit OpenSMTPD (nur auf einem Testserver)

Vorbereitung: Dateien kopieren und in `/etc/mail/smtpd.conf` einbinden:

```bash
cp credentials.txt /etc/mail/credentials
```

```bash
cp aliases.txt /etc/mail/aliases-projekte
```

```
table credentials file:/etc/mail/credentials
table projekte file:/etc/mail/aliases-projekte
```

Die `listen`- und `action`-Zeilen hängen vom Server ab und werden hier nicht vorgegeben. Wichtig: `auth <credentials>` im `listen`-Block, `alias <projekte>` in der `action`.

### T14 Konfiguration wird angenommen

Befehl:

```bash
smtpd -n -f /etc/mail/smtpd.conf
```

Erwartet: `configuration OK`.

Ergebnis: [ ] bestanden

### T15 Anmeldung am Server

Befehle (im Projektordner; der erste liest das Passwort von Kevin Müller, Personalnummer OF-1003, aus der Datenbank):

```bash
PW=$(python3 -c "import sqlite3; print(sqlite3.connect('unternehmen.sqlite').execute(\"SELECT Klartext_Passwort FROM Mitarbeiter WHERE Personalnummer = 'OF-1003'\").fetchone()[0])")
```

```bash
swaks --server localhost --port 587 --tls --auth LOGIN --auth-user kevin.mueller@abs.example.com --auth-password "$PW" --to kevin.mueller@abs.example.com --quit-after AUTH
```

```bash
swaks --server localhost --port 587 --tls --auth LOGIN --auth-user kevin.mueller@abs.example.com --auth-password 'falsch' --to kevin.mueller@abs.example.com --quit-after AUTH
```

Erwartet:

- erster Befehl: Antwort `235` (Anmeldung erfolgreich)
- zweiter Befehl: Antwort `535` (Anmeldung abgelehnt)

Ergebnis: [ ] bestanden

### T16 Zustellung an einen Projekt-Alias

Befehl:

```bash
swaks --server localhost --to pulse@abs.example.com --from test@abs.example.com
```

Erwartet: Die Mail landet in den Postfächern von `fatma.oezdemir.1004` und `mehmet.korkmaz`, bei keiner anderen Fatma Özdemir.

Ergebnis: [ ] bestanden

## Hinweise

- `credentials.txt` und `aliases.txt` enthalten Passwort-Hashes und Adressen. Sie gehören nicht ins Git-Repository.
- Getestet am: __________ von: __________
