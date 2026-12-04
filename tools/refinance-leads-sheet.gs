/**
 * Refinance Leads → Google Sheet
 *
 * Receives refinance funnel form submissions from leofalkovsky.ca and adds
 * each one as a new row on the "Leads" tab of the Refinance Leads sheet.
 *
 * Setup (one time):
 *   1. Open the Refinance Leads sheet → Extensions → Apps Script.
 *   2. Delete any code there, paste this whole file, click Save.
 *   3. Deploy → New deployment → type "Web app".
 *        Execute as: Me    Who has access: Anyone
 *   4. Click Deploy, approve access, and copy the Web app URL (ends in /exec).
 *   5. Put that URL in SHEET_ENDPOINT in refinance-analysis.html.
 */

var SHEET_NAME = 'Leads';

var COLUMNS = [
  'submitted', 'name', 'phone', 'email', 'goal', 'balance', 'home_value',
  'renewal', 'debt', 'call_time', 'notes', 'page', 'utm_source', 'utm_campaign'
];

function doPost(e) {
  var p = (e && e.parameter) || {};

  // Spam trap: real visitors never fill the hidden "website" field.
  if (p.website) return ok_();
  if (!p.name || (!p.email && !p.phone)) return ok_();

  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var sheet = SpreadsheetApp.getActive().getSheetByName(SHEET_NAME);
    var row = COLUMNS.map(function (key) {
      if (key === 'submitted') {
        return Utilities.formatDate(new Date(), 'America/Toronto', 'yyyy-MM-dd HH:mm');
      }
      return clean_(p[key]);
    });
    row.push('New'); // Status
    sheet.appendRow(row);
  } finally {
    lock.releaseLock();
  }
  return ok_();
}

// Opening the Web app URL in a browser just confirms it is running.
function doGet() {
  return ContentService.createTextOutput('Refinance lead endpoint is running.');
}

function clean_(value) {
  var s = String(value == null ? '' : value).slice(0, 1000).trim();
  // Stop anything that looks like a formula from running in the sheet.
  if (/^[=+\-@]/.test(s)) s = "'" + s;
  return s;
}

function ok_() {
  return ContentService.createTextOutput(JSON.stringify({ ok: true }))
    .setMimeType(ContentService.MimeType.JSON);
}
