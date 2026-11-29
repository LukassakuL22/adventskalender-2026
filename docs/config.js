/* ============================================================
   EINSTELLUNGEN – hier stehen die Dinge, die sich selten ändern.
   Fragen und Auflösungen kommen NICHT hierher (siehe CLAUDE.md).
   ============================================================ */
var YEAR = 2026;
var HOST_NAME = "Lukas";

/* Antworten sammeln (Google Apps Script, siehe ANLEITUNG.md Teil 2).
   Leer lassen = die Seite zeigt nur "per WhatsApp schicken / Text kopieren". */
var SUBMIT_URL = "https://script.google.com/macros/s/AKfycbxLEVyIFqiWmBESVmKQdyj8lJEYGL9L4HMUo79j6BNAnN6Fu-DHNVOpcZndYGr_xqVO/exec";

/* WhatsApp-Nummer von Lukas im internationalen Format, ohne + und ohne Leerzeichen,
   zum Beispiel "491701234567". Leer lassen = kein WhatsApp-Knopf. */
var HOST_WHATSAPP = "";

/* Die Teams. "name" erscheint in der Auswahl "Welches Team seid ihr?" und muss genau so in den Fragen
   (Feld "autor") und in scores.js stehen. "people" sind alle Gesichter für die Fotos. */
var TEAMS = [
  { name: "Team Comeback", players: "Arthur & Christina", members: ["Arthur", "Christina"], color: "#ff7a8a", people: ["Arthur", "Christina"] },
  { name: "Team Doppelt gemoppelt", players: "Marissa, Michael, Mia & Lulu", members: ["Marissa", "Michael"], color: "#8fd6a0", people: ["Marissa", "Michael", "Mia", "Lulu"] },
  { name: "Team Windschatten", players: "Annika & Martin", members: ["Annika", "Martin"], color: "#9cc9ff", people: ["Annika", "Martin"] },
  { name: "Team Filibuster", players: "Claire & Marc", members: ["Claire", "Marc"], color: "#ffc65c", people: ["Claire", "Marc"] }
];

/* Wird angezeigt, wenn für einen Tag noch keine Frage veröffentlicht ist */
var FALLBACK = { de: "Hier kommt noch eine Frage.", en: "A question will appear here." };

/* Wunsch, der bei Türchen 24 unter der Frage erscheint */
var FINALE = { de: "Frohe Weihnachten, ihr Lieben!", en: "Merry Christmas, everyone!" };
