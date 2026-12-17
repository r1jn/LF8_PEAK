# Testumgebung mit GitHub Codespaces

## Worum es geht

Die Tests aus `TESTPLAN.md` brauchen Linux, für T14 bis T16 außerdem den Mailserver OpenSMTPD. Den gibt es nicht für Windows.

GitHub Codespaces stellt einen Linux-Rechner bei GitHub bereit, den man komplett im Browser bedient. Auf dem Windows-PC wird nichts installiert. Man braucht nur:

- einen Browser (Edge oder Chrome)
- ein kostenloses GitHub-Konto

Kosten: Ein kostenloses GitHub-Konto enthält ein monatliches Kontingent (auf der kleinsten Maschine rund 60 Stunden). Den aktuellen Stand zeigt GitHub unter Settings -> Billing and licensing. Den Codespace nach der Arbeit immer stoppen (siehe Teil 5).

## Teil 1: Codespace starten

1. https://github.com/r1jn/LF8_PEAK öffnen und anmelden.
2. Links oben den Branch auswählen, auf dem die aktuelle Fassung von `programm.py` liegt (zurzeit `claude/happy-franklin-w0u4lh`, nach dem Zusammenführen `main`).
3. Auf den grünen Button `Code` klicken, Reiter `Codespaces`, dann `Create codespace on ...`.
4. Es öffnet sich ein Editor (Visual Studio Code) im Browser. Das dauert beim ersten Mal 1 bis 2 Minuten.
5. Terminal öffnen: Menü (drei Striche links oben) -> `Terminal` -> `New Terminal`. Das Terminal startet im Projektordner `/workspaces/LF8_PEAK`.

## Teil 2: Python vorbereiten (für T01 bis T13)

Python ist im Codespace schon installiert. Es fehlt nur das Paket bcrypt:

```bash
pip install bcrypt
```

Prüfen:

```bash
python3 -c "import bcrypt; print('bcrypt ok')"
```

Erwartet: `bcrypt ok`

Danach können T01 bis T13 aus `TESTPLAN.md` genau wie dort angegeben im Terminal ausgeführt werden.

## Teil 3: Mailserver einrichten (für T14 bis T16)

Vorher einmal `python3 programm.py` ausführen (T03), damit `credentials.txt` und `aliases.txt` existieren. Alle Befehle im Projektordner ausführen.

### 3.1 Pakete installieren

```bash
sudo apt-get update
```

```bash
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y opensmtpd swaks
```

`opensmtpd` ist der Mailserver, `swaks` ein Programm zum Verschicken von Test-Mails.

### 3.2 Tabellen kopieren

```bash
sudo mkdir -p /etc/mail
```

```bash
sudo cp credentials.txt /etc/mail/credentials
```

```bash
sudo chmod 640 /etc/mail/credentials
```

```bash
sudo cp aliases.txt /etc/mail/aliases-projekte
```

### 3.3 Sammelpostfach für den Test

Im Test gibt es keine echten Postfächer für die 100 Mitarbeiter. Darum werden alle Mails an `@abs.example.com` in einem Postfach des Benutzers `vmail` gesammelt. Wer eine Mail eigentlich bekommen hat, steht im Log des Servers (siehe T16).

```bash
sudo useradd -m vmail
```

```bash
{ cat aliases.txt; echo "@abs.example.com vmail"; } | sudo tee /etc/mail/virtual-test > /dev/null
```

Die Datei `virtual-test` enthält also die Projekt-Aliase aus `programm.py` und zusätzlich eine Sammel-Regel für alle anderen Adressen.

### 3.4 Testzertifikat erstellen

OpenSMTPD erlaubt die Anmeldung (AUTH) nur über eine verschlüsselte Verbindung (TLS). Dafür reicht ein selbst erstelltes Zertifikat:

```bash
sudo openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj "/CN=localhost" -keyout /etc/mail/test.key -out /etc/mail/test.crt
```

```bash
sudo chmod 600 /etc/mail/test.key
```

### 3.5 Konfiguration schreiben

```bash
sudo tee /etc/mail/smtpd-test.conf > /dev/null <<'EOF'
pki localhost cert "/etc/mail/test.crt"
pki localhost key "/etc/mail/test.key"

table credentials file:/etc/mail/credentials
table vtab file:/etc/mail/virtual-test

listen on localhost port 25
listen on localhost port 587 tls-require pki localhost auth <credentials>

action "projekte" mbox virtual <vtab>

match from any for domain "abs.example.com" action "projekte"
EOF
```

Bedeutung:

- `table credentials`: die Konten mit Passwort-Hash aus `programm.py`
- `table vtab`: die Projekt-Aliase plus Sammel-Regel
- Port 25: Mails annehmen (für T16)
- Port 587: Anmeldung nur mit TLS und nur mit Konten aus `credentials` (für T15)
- `action` und `match`: Mails an `abs.example.com` über die Alias-Tabelle zustellen

Hinweis: Die Tabelle darf nicht `virtual` heißen, das ist ein Schlüsselwort.

### 3.6 Server starten

Konfiguration prüfen (das ist T14):

```bash
sudo smtpd -n -f /etc/mail/smtpd-test.conf
```

Erwartet: `configuration OK`

Zweites Terminal öffnen: im Terminal-Bereich rechts oben auf `+` klicken. Dort den Server im Vordergrund starten, damit man das Log sieht:

```bash
sudo smtpd -d -f /etc/mail/smtpd-test.conf
```

Das Terminal bleibt belegt und zeigt laufend das Log. Die Tests laufen im ersten Terminal. Beenden mit Strg+C.

## Teil 4: Server-Tests durchführen

Im ersten Terminal, im Projektordner.

### T15 Anmeldung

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

- richtiges Passwort: in der Ausgabe `235 2.0.0 Authentication succeeded`, im Server-Log `result=ok`
- falsches Passwort: in der Ausgabe `535 Authentication failed` und `*** No authentication type succeeded`, im Server-Log `result=permfail`

### T16 Zustellung an einen Projekt-Alias

```bash
swaks --server localhost --to pulse@abs.example.com --from test@abs.example.com
```

Erwartet im Server-Log genau zwei Zeilen mit `mda delivery`:

```
... to=<mehmet.korkmaz@abs.example.com> rcpt=<pulse@abs.example.com> ... stat=Delivered
... to=<fatma.oezdemir.1004@abs.example.com> rcpt=<pulse@abs.example.com> ... stat=Delivered
```

`rcpt` ist die Adresse, an die die Mail geschickt wurde, `to` die Person, bei der sie ankommt. Keine andere Fatma Özdemir darf auftauchen.

Zusätzlich lassen sich die Mails im Sammelpostfach zählen:

```bash
sudo grep -c '^From ' /var/mail/vmail
```

Erwartet: `2` (bei mehreren Testläufen entsprechend mehr).

## Teil 5: Aufräumen

- Server beenden: im zweiten Terminal Strg+C.
- `credentials.txt` und `aliases.txt` nicht committen. Visual Studio Code zeigt sie unter "Source Control" als neue Dateien an, dort einfach ignorieren.
- Codespace stoppen: https://github.com/codespaces öffnen, beim Codespace auf `...` klicken, `Stop codespace`. Ohne Stoppen läuft er bis zur automatischen Abschaltung (Standard: 30 Minuten ohne Eingabe) weiter und verbraucht Kontingent.
- Ein gestoppter Codespace behält alle Dateien und Installationen. Beim nächsten Start unter https://github.com/codespaces einfach wieder öffnen. Nur der Server muss neu gestartet werden (Teil 3.6, zweiter Befehl).
