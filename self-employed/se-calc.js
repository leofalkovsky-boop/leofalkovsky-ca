/* Self-employed qualifying income and affordability estimate. Illustrative only. */
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var fmt = new Intl.NumberFormat('en-CA', { style: 'currency', currency: 'CAD', maximumFractionDigits: 0 });
  function num(id) { var v = parseFloat(String($(id).value).replace(/[^0-9.\-]/g, '')); return isNaN(v) ? 0 : v; }
  var GDS = 0.39, TDS = 0.44, HEAT = 100;

  function pvFactor(ratePct, years) {
    var i = Math.pow(1 + ratePct / 200, 1 / 6) - 1, n = years * 12;
    return (1 - Math.pow(1 + i, -n)) / i;
  }

  function calc() {
    var y1 = num('s-y1'), y2 = num('s-y2'), adj = $('s-adj').value;
    $('s-add-wrap').hidden = adj !== 'add';
    var avg = (y1 + y2) / 2;
    var base = y2 > 0 ? Math.min(avg, y1) : y1;
    var basis = y2 > 0 ? (y1 < avg ? 'Most recent year (lower than the average)' : 'Two-year average') : 'Most recent year only';
    var adjAmt = adj === 'gross' ? base * 0.15 : adj === 'add' ? num('s-add') : 0;
    var other = num('s-other');
    var income = base + adjAmt + other;
    var monthly = income / 12;

    var rate = num('s-rate'), qr = Math.max(5.25, rate + 2), amort = Math.min(30, Math.max(5, num('s-amort') || 25));
    var housingOther = num('s-tax') / 12 + HEAT + num('s-condo') / 2;
    var debts = num('s-debts');
    var maxByGds = monthly * GDS - housingOther;
    var maxByTds = monthly * TDS - housingOther - debts;
    var pay = Math.max(0, Math.min(maxByGds, maxByTds));
    var limiter = maxByTds < maxByGds ? 'TDS (all debts)' : 'GDS (housing costs)';
    var mort = pay * pvFactor(qr, amort);
    var down = num('s-down');

    $('r-inc').textContent = fmt.format(income);
    $('r-mort').textContent = mort > 0 ? fmt.format(Math.round(mort / 1000) * 1000) : 'Not enough';
    $('r-price').textContent = mort > 0 ? fmt.format(Math.round((mort + down) / 1000) * 1000) : '–';

    var warn = [];
    if (y1 <= 0) warn.push('Enter your income from line 15000 of your most recent Notice of Assessment.');
    if (y2 > 0 && y1 < y2 * 0.8) warn.push('Your income dropped noticeably last year, so most lenders will use the lower year. A letter from your accountant explaining why can help.');
    if (mort > 0 && down < (mort + down) * 0.2) warn.push('With under 20% down, the mortgage must be insured, and the insurer\'s own rules and premium apply.');
    if (pay <= 0 && y1 > 0) warn.push('Your debts and property costs use up the qualifying room at this income. Paying down debt, adding a co-borrower or a stated income program may help.');
    $('r-warn').innerHTML = warn.map(function (w) { return '<p class="rm-note">' + w + '</p>'; }).join('');

    var rows = [
      ['Income basis', basis + ': ' + fmt.format(base)],
      ['Adjustment', adj === 'gross' ? '15% gross-up: +' + fmt.format(adjAmt) : adj === 'add' ? 'Add-backs: +' + fmt.format(adjAmt) : 'None'],
      ['Other household income', fmt.format(other)],
      ['Qualifying rate (stress test)', qr.toFixed(2) + '% over ' + amort + ' years'],
      ['Room for mortgage payment', fmt.format(pay) + ' a month, limited by ' + limiter],
      ['Property tax, heat and condo share', fmt.format(housingOther) + ' a month']
    ];
    $('r-steps').innerHTML = rows.map(function (r) {
      return '<tr><td style="text-align:left;color:var(--rm-muted)">' + r[0] + '</td><td style="text-align:right">' + r[1] + '</td></tr>';
    }).join('');
  }

  ['s-y1', 's-y2', 's-add', 's-other', 's-debts', 's-tax', 's-condo', 's-down'].forEach(function (id) {
    $(id).addEventListener('blur', function () { if ($(id).value.trim() !== '') $(id).value = num(id).toLocaleString('en-CA'); });
  });
  $('se-calc').addEventListener('input', calc);
  $('se-calc').addEventListener('change', calc);
  calc();
})();
