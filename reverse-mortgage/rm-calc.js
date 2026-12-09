/* Reverse mortgage estimate and projection. Illustrative only. */
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var fmt = new Intl.NumberFormat('en-CA', { style: 'currency', currency: 'CAD', maximumFractionDigits: 0 });
  function num(id) { var v = parseFloat(String($(id).value).replace(/[^0-9.\-]/g, '')); return isNaN(v) ? 0 : v; }

  // Simplified age curve: centre estimate of the share of home value a lender might approve.
  function pct(age) {
    if (age < 55) return 0;
    return Math.min(0.55, 0.20 + (age - 55) * 0.0115);
  }

  function chart(rows) {
    var W = 640, H = 260, L = 64, R = 24, T = 12, B = 30;
    var max = Math.max.apply(null, rows.map(function (r) { return Math.max(r.home, r.bal); })) || 1;
    var nice = Math.pow(10, Math.floor(Math.log10(max)));
    var top = Math.ceil(max / nice) * nice;
    var x = function (y) { return L + (W - L - R) * y / 20; };
    var y = function (v) { return T + (H - T - B) * (1 - v / top); };
    var s = '';
    for (var g = 0; g <= 4; g++) {
      var v = top * g / 4;
      s += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="#e3e8ee"/>';
      s += '<text x="' + (L - 8) + '" y="' + (y(v) + 4) + '" font-size="12" text-anchor="end" fill="#5b6776">' + (v >= 1e6 ? '$' + (v / 1e6).toFixed(v % 1e6 ? 1 : 0) + 'M' : '$' + Math.round(v / 1000) + 'K') + '</text>';
    }
    [0, 5, 10, 15, 20].forEach(function (yr) {
      s += '<text x="' + x(yr) + '" y="' + (H - 8) + '" font-size="12" text-anchor="middle" fill="#5b6776">Yr ' + yr + '</text>';
    });
    var area = 'M' + x(0) + ',' + y(rows[0].home);
    rows.forEach(function (r) { area += ' L' + x(r.yr) + ',' + y(r.home); });
    for (var i = rows.length - 1; i >= 0; i--) area += ' L' + x(rows[i].yr) + ',' + y(Math.min(rows[i].bal, rows[i].home));
    s += '<path d="' + area + 'Z" fill="#1f8a70" fill-opacity=".18"/>';
    var line = function (key, col, w) {
      return '<polyline fill="none" stroke="' + col + '" stroke-width="' + w + '" stroke-linejoin="round" points="' +
        rows.map(function (r) { return x(r.yr) + ',' + y(r[key]); }).join(' ') + '"/>';
    };
    s += line('home', '#9fb3c8', 3) + line('bal', '#d9534f', 3);
    $('o-chart').innerHTML = s;
  }

  function calc() {
    var age = num('c-age'), value = num('c-value'), owing = num('c-owing');
    var rate = num('c-rate') / 100, growth = num('c-growth') / 100;
    var p = pct(age);
    var lo = Math.max(0, p - 0.05), hi = Math.min(0.55, p + 0.05);
    var max = value * p;
    var warn = '';
    if (age < 55) warn = 'Reverse mortgages in Canada require everyone on title to be at least 55.';
    else if (value < 200000) warn = 'Many lenders require a minimum home value of roughly $200,000 to $300,000.';
    $('o-max').textContent = age < 55 ? 'Not eligible' : fmt.format(value * lo) + ' to ' + fmt.format(value * hi);
    var avail = max - owing;
    $('o-avail').textContent = age < 55 ? '–' : (avail > 0 ? 'about ' + fmt.format(avail) : 'Not enough');
    if (age >= 55 && avail <= 0) warn = 'Your existing balance may be larger than what you could borrow. A reverse mortgage has to pay it off in full, so talk to Leo about options.';

    var takeRaw = $('c-take').value.trim();
    var take = takeRaw === '' ? Math.max(max, owing) : Math.max(num('c-take'), owing);
    if (takeRaw !== '' && num('c-take') < owing) warn = (warn ? warn + ' ' : '') + 'The day-one amount must at least cover your existing balance, so the projection uses ' + fmt.format(owing) + '.';
    if (takeRaw !== '' && take > value * hi && age >= 55) warn = (warn ? warn + ' ' : '') + 'That amount is above the estimated maximum for your age.';
    $('o-warn').innerHTML = warn ? '<p class="rm-note">' + warn + '</p>' : '';

    var rows = [];
    for (var yr = 0; yr <= 20; yr++) {
      var home = value * Math.pow(1 + growth, yr), bal = take * Math.pow(1 + rate, yr);
      rows.push({ yr: yr, home: home, bal: bal, eq: Math.max(0, home - bal) });
    }
    $('o-eq10').textContent = age < 55 ? '–' : fmt.format(rows[10].eq);
    $('o-table').innerHTML = [0, 5, 10, 15, 20].map(function (y) {
      var r = rows[y];
      return '<tr><td>' + y + '</td><td>' + fmt.format(r.home) + '</td><td>' + fmt.format(r.bal) + '</td><td>' + fmt.format(r.eq) +
        (r.bal > r.home ? '*' : '') + '</td></tr>';
    }).join('') + (rows[20].bal > rows[20].home ? '<tr><td colspan="4" style="text-align:left;font-size:13px;color:#5b6776">* Balance exceeds the home value. With major lenders, you\'d never owe more than the home\'s fair market value at sale, if you meet your obligations.</td></tr>' : '');
    chart(rows);
  }

  ['c-value', 'c-owing', 'c-take'].forEach(function (id) {
    $(id).addEventListener('blur', function () { var v = num(id); if ($(id).value.trim() !== '') $(id).value = v.toLocaleString('en-CA'); });
  });
  $('rm-calc').addEventListener('input', calc);
  calc();
})();
