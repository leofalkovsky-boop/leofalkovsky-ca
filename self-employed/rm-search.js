/* Client-side search for the reverse mortgage guide. Uses window.RM_INDEX from rm-index.js. */
(function () {
  var idx = window.RM_INDEX || [];
  var input = document.getElementById('rm-q');
  var out = document.getElementById('rm-results');
  if (!input || !out) return;

  var SYN = {
    oas: ['old age security', 'oas'], gis: ['guaranteed income supplement', 'gis'],
    heloc: ['heloc', 'line of credit'], kids: ['child', 'children', 'family', 'down payment'],
    children: ['child', 'family', 'heirs'], heirs: ['estate', 'heirs', 'inheritance', 'executor'],
    inheritance: ['estate', 'heirs', 'inheritance'], death: ['dies', 'passes away', 'estate', 'executor'],
    die: ['passes away', 'estate', 'death'], tax: ['tax', 'taxable', 'income'], taxes: ['tax', 'taxable'],
    cost: ['cost', 'fee', 'rate'], fees: ['fee', 'cost', 'apr'], rate: ['rate', 'interest', 'apr'],
    rates: ['rate', 'interest'], chip: ['chip', 'homeequity'], qualify: ['eligib', 'qualif', 'age'],
    eligible: ['eligib', 'qualif'], penalty: ['prepayment'], sell: ['sell', 'downsiz', 'move'],
    downsize: ['downsiz', 'sell', 'smaller'], care: ['long-term care', 'in-home care', 'care'],
    renovate: ['renovat', 'accessib', 'age in place'], buy: ['buy', 'purchase'], cottage: ['cottage', 'vacation'],
    travel: ['travel', 'enjoy'], payments: ['payment'], lenders: ['lender', 'equitable', 'home trust', 'bloom', 'homeequity']
  };

  function norm(s) { return (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function escapeHtml(s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function escapeRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }

  var docs = idx.map(function (d) {
    return { d: d, t: norm(d.t), desc: norm(d.d), h: norm(d.h.join(' ')), b: norm(d.b), c: norm(d.c) };
  });
  var STOP = { a: 1, an: 1, the: 1, of: 1, to: 1, and: 1, or: 1, is: 1, my: 1, i: 1, can: 1, do: 1, does: 1, how: 1, what: 1, in: 1, for: 1, on: 1, if: 1, it: 1, me: 1, with: 1, are: 1, be: 1, will: 1, much: 0 };

  function terms(q) {
    return norm(q).split(/[^a-z0-9%-]+/).filter(function (w) { return w && w.length > 1 && !STOP[w]; })
      .map(function (w) { return w.length > 4 ? w.replace(/(ing|es|s)$/, '') : w; });
  }
  function count(hay, w) {
    var n = 0, i = hay.indexOf(w);
    while (i !== -1 && n < 20) { n++; i = hay.indexOf(w, i + w.length); }
    return n;
  }
  function score(doc, ts, phrase) {
    var s = 0, hits = 0;
    ts.forEach(function (w) {
      var alts = [w].concat(SYN[w] || []), best = 0;
      alts.forEach(function (a) {
        var v = count(doc.t, a) * 12 + count(doc.desc, a) * 5 + count(doc.h, a) * 4 + Math.min(count(doc.b, a), 10) + count(doc.c, a) * 3;
        if (a !== w) v *= 0.6;
        if (v > best) best = v;
      });
      if (best > 0) hits++;
      s += best;
    });
    if (!hits) return 0;
    s *= hits / ts.length;
    if (phrase.length > 4 && (doc.t + ' ' + doc.b).indexOf(phrase) !== -1) s += 15;
    return s;
  }
  function snippet(d, ts) {
    var body = d.b, low = norm(body), pos = -1;
    for (var i = 0; i < ts.length && pos === -1; i++) pos = low.indexOf(ts[i]);
    if (pos === -1) return d.d;
    var start = Math.max(0, low.lastIndexOf(' ', Math.max(0, pos - 70)));
    var s = body.slice(start, start + 200);
    return (start > 0 ? '… ' : '') + s.slice(0, s.lastIndexOf(' ')) + ' …';
  }
  function highlight(text, ts) {
    var safe = escapeHtml(text);
    if (!ts.length) return safe;
    var re = new RegExp('(' + ts.map(escapeRe).join('|') + ')', 'gi');
    return safe.replace(re, '<mark>$1</mark>');
  }

  function run(q) {
    var ts = terms(q);
    if (!ts.length) { out.innerHTML = ''; return; }
    var phrase = norm(q).trim();
    var res = docs.map(function (doc) { return { doc: doc, s: score(doc, ts, phrase) }; })
      .filter(function (r) { return r.s > 0; }).sort(function (a, b) { return b.s - a.s; }).slice(0, 8);
    if (!res.length) {
      out.innerHTML = '<p class="rm-res-head">No articles match "' + escapeHtml(q) + '". Try a simpler word like "cost", "heirs" or "OAS", or <a style="color:#fff" href="https://leofalkovsky.ca/contact.html">ask Leo directly</a>.</p>';
      return;
    }
    out.innerHTML = '<p class="rm-res-head">' + res.length + ' result' + (res.length > 1 ? 's' : '') + ' for "' + escapeHtml(q) + '"</p>' +
      res.map(function (r) {
        var d = r.doc.d;
        return '<a class="rm-res" href="' + d.u + '"><em>' + escapeHtml(d.c) + '</em><strong>' + highlight(d.t, ts) + '</strong><span>' + highlight(snippet(d, ts), ts) + '</span></a>';
      }).join('');
  }

  var timer;
  input.addEventListener('input', function () {
    clearTimeout(timer);
    timer = setTimeout(function () {
      run(input.value);
      try { history.replaceState(null, '', input.value ? '?q=' + encodeURIComponent(input.value) : location.pathname); } catch (e) {}
    }, 120);
  });
  input.form && input.form.addEventListener('submit', function (e) { e.preventDefault(); run(input.value); });
  var initial = new URLSearchParams(location.search).get('q');
  if (initial) { input.value = initial; run(initial); }
})();
