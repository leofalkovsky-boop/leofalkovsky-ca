/**
 * Website Leads → Google Sheet + email (replaces Formspree)
 *
 * Every form on leofalkovsky.ca posts here. Refinance funnel submissions go to
 * the "Leads" tab with the 75% LTV check below. All other forms (contact,
 * webinars, Playbook downloads, podcast, etc.) go to the "Website Leads" tab and
 * every one emails leo@leofalkovsky.com.
 *
 * Refinance Leads (debt consolidation, 75% LTV check)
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
var GENERAL_SHEET = 'Website Leads';
var GENERAL_HEADERS = ['Submitted', 'Form', 'Name', 'Email', 'Phone', 'Details', 'Page', 'Ad Source', 'Ad Campaign', 'Status'];
var SKIP_KEYS = ['website', 'page', 'title', 'name', 'first', 'last', 'email', 'phone', 'utm_source', 'utm_campaign', '_type', '_subject', '_gotcha', 'cf-turnstile-response'];

function doPost(e) {
  var p = (e && e.parameter) || {};

  // Spam trap: real visitors never fill the hidden "website" field.
  if (p.website) return ok_();
  // Cloudflare Turnstile bot check (on once TURNSTILE_SECRET is set in Script Properties).
  if (!humanCheck_(p)) return ok_();
  if (p.home_value === undefined && p.owns_home === undefined) return general_(e);
  if (!p.name || (!p.email && !p.phone)) return ok_();

  var c = assess_(p);
  var row = [
    Utilities.formatDate(new Date(), 'America/Toronto', 'yyyy-MM-dd HH:mm'),
    clean_(p.name), clean_(p.phone), clean_(p.email),
    c.status,
    c.value, c.balance, c.heloc, c.debt, c.room, c.ltv,
    clean_(p.owns_home), clean_(p.renewal), clean_(p.call_time),
    clean_([p.notes, p.traffic_source ? 'Found us via: ' + p.traffic_source : ''].filter(String).join('\n')),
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
    'Found us via: ' + clean_(p.traffic_source),
    'Came from: ' + clean_(p.came_from),
    '',
    'Lead sheet: ' + SpreadsheetApp.openById(SHEET_ID).getUrl()
  ];
  var opts = {};
  if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(p.email || '')) opts.replyTo = p.email;
  var tag = c.status === 'Qualified' ? 'QUALIFIED' : 'PARTIAL';
  MailApp.sendEmail(NOTIFY_EMAIL, tag + ': New refinance lead: ' + clean_(p.name), lines.join('\n'), opts);
}

// ── All other website forms ─────────────────────────────────────────
function general_(e) {
  var p = e.parameter || {};
  if (!p.email && !p.phone) return ok_();
  var name = p.name || [p.first, p.last].filter(String).join(' ');
  var form = formLabel_(p);
  var details = [];
  Object.keys(e.parameters || {}).forEach(function (k) {
    if (SKIP_KEYS.indexOf(k) !== -1) return;
    var v = e.parameters[k].join(', ');
    if (v) details.push(k + ': ' + v);
  });
  var when = Utilities.formatDate(new Date(), 'America/Toronto', 'yyyy-MM-dd HH:mm');
  var row = [when, form, clean_(name), clean_(p.email), clean_(p.phone), clean_(details.join('\n')),
             clean_(p.page), clean_(p.utm_source), clean_(p.utm_campaign), 'New'];

  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var ss = SpreadsheetApp.openById(SHEET_ID);
    var sh = ss.getSheetByName(GENERAL_SHEET);
    if (!sh) {
      sh = ss.insertSheet(GENERAL_SHEET, 0);
      sh.appendRow(GENERAL_HEADERS);
      sh.getRange(1, 1, 1, GENERAL_HEADERS.length).setFontWeight('bold').setBackground('#0a1f44').setFontColor('#ffffff');
      sh.setFrozenRows(1);
    }
    sh.appendRow(row);
  } finally {
    lock.releaseLock();
  }

  var lines = [
    'Form: ' + form,
    '',
    'Name: ' + clean_(name),
    'Email: ' + clean_(p.email),
    'Phone: ' + clean_(p.phone)
  ];
  if (details.length) lines.push('', details.join('\n'));
  lines.push('', 'Page: https://leofalkovsky.ca' + clean_(p.page));
  if (p.utm_source) lines.push('Ad: ' + clean_(p.utm_source) + ' / ' + clean_(p.utm_campaign));
  lines.push('', 'Lead sheet: ' + SpreadsheetApp.openById(SHEET_ID).getUrl());
  var opts = {};
  if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(p.email || '')) opts.replyTo = p.email;
  MailApp.sendEmail(NOTIFY_EMAIL, 'New website lead (' + form + '): ' + (clean_(name) || clean_(p.email)), lines.join('\n'), opts);
  return ok_();
}

function formLabel_(p) {
  var page = String(p.page || '');
  if (p.webinar) return 'Webinar registration: ' + p.webinar;
  if (/mortgage-secrets/.test(page)) return 'Webinar registration: mortgage-secrets';
  if (/webinars\/(index(\.html)?)?$/.test(page)) return 'Webinar replay request';
  if (/contact/.test(page)) return 'Contact form';
  if (/save-on-your-mortgage/.test(page)) return 'Save on your mortgage';
  if (/apply/.test(page)) return 'Mortgage application';
  if (/podcast/.test(page)) return 'Podcast sign-up';
  if (p._type === 'optin') return 'Newsletter opt-in';
  if (/blog\//.test(page)) return 'Smart Buy Playbook download';
  return String(p.title || page || 'Website form').slice(0, 80);
}

// Cloudflare Turnstile: Project Settings → Script Properties → add
// TURNSTILE_SECRET = your Secret Key. Until then, every submission passes.
function humanCheck_(p) {
  var secret = PropertiesService.getScriptProperties().getProperty('TURNSTILE_SECRET');
  if (!secret) return true;
  var token = p['cf-turnstile-response'];
  if (!token) return false;
  try {
    var res = UrlFetchApp.fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'post', payload: { secret: secret, response: token }, muteHttpExceptions: true
    });
    return JSON.parse(res.getContentText()).success === true;
  } catch (err) {
    return true; // Cloudflare unreachable: don't turn real people away.
  }
}

// Opening the Web app URL in a browser just confirms it is running.
function doGet() {
  return ContentService.createTextOutput('Website lead endpoint is running.');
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
