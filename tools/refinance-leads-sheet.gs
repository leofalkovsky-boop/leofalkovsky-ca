/**
 * Refinance Leads → Google Sheet (debt consolidation, 75% LTV check)
 *
 * Receives refinance funnel submissions from leofalkovsky.ca, works out whether
 * the new mortgage (current mortgage + HELOC + debt payoff) fits within 75% of
 * the home's value, adds a row to the "Leads" tab, and emails an alert to
 * leo@leofalkovsky.com for Qualified and Partial leads.
 *
 * Deploy: Deploy → Manage deployments → Edit → Version: New version → Deploy.
 */

var SHEET_ID = '1H2zxJX2n9cspcY17ycPjxA5xppTfkiP1bQYcdb0VtUc';
var SHEET_NAME = 'Leads';
var NOTIFY_EMAIL = 'leo@leofalkovsky.com';
var MAX_LTV = 0.75;
var MIN_ROOM = 5000;

function doPost(e) {
  var p = (e && e.parameter) || {};

  // Spam trap: real visitors never fill the hidden "website" field.
  if (p.website) return ok_();
  if (!p.name || (!p.email && !p.phone)) return ok_();

  var c = assess_(p);
  var row = [
    Utilities.formatDate(new Date(), 'America/Toronto', 'yyyy-MM-dd HH:mm'),
    clean_(p.name), clean_(p.phone), clean_(p.email),
    c.status,
    c.value, c.balance, c.heloc, c.debt, c.room, c.ltv,
    clean_(p.owns_home), clean_(p.renewal), clean_(p.call_time), clean_(p.notes),
    clean_(p.page), clean_(p.utm_source), clean_(p.utm_campaign),
    c.status === 'Not qualified' ? 'Not a fit' : 'New'
  ];

  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    SpreadsheetApp.openById(SHEET_ID).getSheetByName(SHEET_NAME).appendRow(row);
  } finally {
    lock.releaseLock();
  }
  if (c.status !== 'Not qualified') notify_(p, c);
  return ok_();
}

function assess_(p) {
  var value = toNum_(p.home_value), balance = toNum_(p.balance);
  var heloc = toNum_(p.heloc), debt = toNum_(p.debt);
  var existing = balance + heloc;
  var room = Math.round(value * MAX_LTV - existing);
  var ltv = value > 0 ? (existing + debt) / value : 0;
  var status = 'Not qualified';
  if (value > 0 && room >= debt && debt > 0) status = 'Qualified';
  else if (value > 0 && room >= MIN_ROOM) status = 'Partial';
  return { value: value, balance: balance, heloc: heloc, debt: debt,
           room: Math.max(room, 0), ltv: Math.round(ltv * 1000) / 1000, status: status };
}

function notify_(p, c) {
  var fmt = function (n) { return '$' + Math.round(n).toLocaleString(); };
  var lines = [
    'Result: ' + c.status + (c.status === 'Partial' ? ' (room for ' + fmt(c.room) + ' of ' + fmt(c.debt) + ')' : ''),
    '',
    'Name: ' + clean_(p.name),
    'Phone: ' + clean_(p.phone),
    'Email: ' + clean_(p.email),
    '',
    'Home value: ' + fmt(c.value),
    'Mortgage balance: ' + fmt(c.balance),
    'HELOC balance: ' + fmt(c.heloc),
    'Debt to pay off: ' + fmt(c.debt),
    'Room under 75%: ' + fmt(c.room),
    'New LTV with debt: ' + Math.round(c.ltv * 100) + '%',
    'Term ends: ' + clean_(p.renewal),
    'Best time to call: ' + clean_(p.call_time),
    'Notes: ' + clean_(p.notes),
    'Ad: ' + clean_(p.utm_source) + ' / ' + clean_(p.utm_campaign),
    '',
    'Lead sheet: ' + SpreadsheetApp.openById(SHEET_ID).getUrl()
  ];
  var opts = {};
  if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(p.email || '')) opts.replyTo = p.email;
  var tag = c.status === 'Qualified' ? 'QUALIFIED' : 'PARTIAL';
  MailApp.sendEmail(NOTIFY_EMAIL, tag + ': New refinance lead: ' + clean_(p.name), lines.join('\n'), opts);
}

// Opening the Web app URL in a browser just confirms it is running.
function doGet() {
  return ContentService.createTextOutput('Refinance lead endpoint is running.');
}

function toNum_(v) {
  var n = parseFloat(String(v == null ? '' : v).replace(/[^0-9.]/g, ''));
  return isNaN(n) ? 0 : n;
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
