/**
 * Sammelt die Antworten aus dem Adventskalender in einem Google Sheet.
 * Einrichtung: siehe ANLEITUNG.md, Teil 2.
 *
 * Jede Antwort wird als neue Zeile im Tabellenblatt "Antworten" gespeichert.
 * Mehrere Antworten desselben Teams für denselben Tag sind erlaubt, die letzte zählt.
 */
var BLATT = 'Antworten';

function doPost(e) {
  try {
    var d = JSON.parse(e.postData.contents);
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sh = ss.getSheetByName(BLATT) || ss.insertSheet(BLATT);
    if (sh.getLastRow() === 0) {
      sh.appendRow(['Serverzeit (UTC)', 'Tag', 'Team', 'Antwort', 'Lokales Datum', 'Lokale Zeit', 'Zeitzone', 'TEST']);
      sh.setFrozenRows(1);
    }
    var tag = Number(d.day);
    if (!(tag >= 1 && tag <= 24)) throw new Error('Tag ungültig');
    sh.appendRow([
      new Date(),
      tag,
      sicher(d.team),
      sicher(d.answer, 1000),
      sicher(d.localDate),
      sicher(d.localTime),
      sicher(d.tz),
      d.test ? 'TEST' : ''
    ]);
    return antwort({ ok: true });
  } catch (err) {
    return antwort({ ok: false, error: String(err) });
  }
}

function doGet() {
  return ContentService.createTextOutput('Der Adventskalender-Empfänger läuft.');
}

/* Schützt vor Zellen, die mit = + - @ beginnen (würden sonst als Formel gelesen) */
function sicher(v, max) {
  var t = String(v == null ? '' : v).slice(0, max || 200);
  return /^[=+\-@]/.test(t) ? "'" + t : t;
}

function antwort(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

/* Zum Testen im Apps-Script-Editor: Funktion auswählen und auf "Ausführen" klicken */
function testEintrag() {
  doPost({ postData: { contents: JSON.stringify({ day: 1, team: 'Team Test', answer: 'Probe', localDate: '2026-12-01', localTime: '12:00:00', tz: 'Europe/Berlin', test: true }) } });
}
