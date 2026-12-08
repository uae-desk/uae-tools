"""Headless logic test for the UAE Tools Desk calculators.

Runs the real browser scripts against a minimal DOM stub in QuickJS and checks
the arithmetic against hand-computed values.
"""
import json
import re
import sys
from pathlib import Path
import quickjs

ROOT = Path(__file__).resolve().parent

PRELUDE = r"""
// ---- minimal DOM stub ----
var __els = {};
var __radios = {};      // name -> value of the checked radio
var __selects = {};

function El(tag, id) {
  this.tagName = (tag || 'DIV').toUpperCase();
  this.id = id || '';
  this.value = '';
  this.textContent = '';
  this.className = '';
  this._html = '';
  this.hidden = false;
  this.checked = false;
  this.children = [];
  this._handlers = {};
}
El.prototype.appendChild = function (c) { this.children.push(c); return c; };
Object.defineProperty(El.prototype, 'innerHTML', {
  get: function () { return this._html; },
  set: function (v) { this._html = v; if (v === '') { this.children = []; } }
});
El.prototype.addEventListener = function (type, fn) {
  (this._handlers[type] = this._handlers[type] || []).push(fn);
};
El.prototype.fire = function (type, target) {
  var hs = this._handlers[type] || [];
  for (var i = 0; i < hs.length; i++) { hs[i].call(this, { target: target || this }); }
};
El.prototype.querySelector = function (sel) {
  var m = /input\[name="([^"]+)"\]/.exec(sel);
  if (m) {
    var name = m[1];
    var val = __radios[name];
    if (val === undefined) { return null; }
    return { value: val, checked: true, name: name };
  }
  return null;
};
El.prototype.setAttribute = function () {};

function getEl(id) {
  if (!__els[id]) { __els[id] = new El('div', id); }
  return __els[id];
}

var document = {
  getElementById: getEl,
  createElement: function (tag) { return new El(tag); },
  querySelector: function (sel) {
    if (sel === '.nav-toggle') { return null; }
    return null;
  },
  addEventListener: function () {}
};
var window = {};

// Intl polyfill (QuickJS builds without ICU)
if (typeof Intl === 'undefined' || !Intl.NumberFormat) {
  var Intl = {
    NumberFormat: function (loc, opt) {
      var min = (opt && opt.minimumFractionDigits) || 0;
      var max = (opt && typeof opt.maximumFractionDigits === 'number') ? opt.maximumFractionDigits : Math.max(min, 3);
      this.format = function (n) {
        var s = Number(n).toFixed(max);
        var parts = s.split('.');
        parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
        if (max === 0) { return parts[0]; }
        return parts[0] + '.' + parts[1];
      };
    }
  };
}
"""


def load(path):
    return (ROOT / path).read_text()


def make_ctx():
    ctx = quickjs.Context()
    ctx.eval(PRELUDE)
    ctx.eval(load('assets/site.js'))
    ctx.eval(
        "function setv(id, v){ document.getElementById(id).value = v; }"
        "function setradio(name, v){ __radios[name] = v; }"
        "function el(id){ return document.getElementById(id); }"
    )
    return ctx


def set_values(ctx, values):
    ctx.eval(
        "function setv(id, v){ document.getElementById(id).value = v; }"
        "function setradio(name, v){ __radios[name] = v; }"
        "function el(id){ return document.getElementById(id); }"
    )
    for k, v in values.items():
        if isinstance(v, bool):
            ctx.eval(f"document.getElementById({json.dumps(k)}).checked = {str(v).lower()};")
        elif isinstance(k, str) and k.startswith('radio:'):
            pass
        else:
            ctx.eval(f"setv({json.dumps(k)}, {json.dumps(str(v))});")


def text(ctx, expr):
    return ctx.eval(expr)


def run_gratuity(basic, start, end, unpaid='0', exit_reason='resign'):
    ctx = make_ctx()
    ctx.eval(load('assets/gratuity.js'))
    ctx.eval(
        "setv('basic', %s); setv('start', '%s'); setv('end', '%s'); setv('unpaid', '%s');"
        % (json.dumps(str(basic)), start, end, unpaid)
    )
    ctx.eval("document.getElementById('gratuity-form').fire('input');")
    out = {
        'amount': text(ctx, "document.getElementById('amount').textContent"),
        'sub': text(ctx, "document.getElementById('result-sub').textContent"),
        'rows': text(ctx, "(document.getElementById('details').children || []).map(function(r){return r.children[0].textContent + ' | ' + r.children[1].textContent;}).join('\\n')"),
        'note': text(ctx, "document.getElementById('result-note').textContent"),
        'flag': text(ctx, "document.getElementById('flag').hidden ? '' : document.getElementById('flag').innerHTML"),
    }
    return out


def run_visa(vals):
    ctx = make_ctx()
    ctx.eval(load('assets/golden-visa.js'))
    for k, v in vals.items():
        if k.startswith('radio:'):
            ctx.eval("setradio(%s, %s)" % (json.dumps(k[6:]), json.dumps(v)))
        else:
            ctx.eval("setv(%s, %s)" % (json.dumps(k), json.dumps(str(v))))
    ctx.eval("document.getElementById('gv-form').fire('change');")
    return {
        'skills': text(ctx, "document.getElementById('v-skill').className + ' :: ' + document.getElementById('v-skill').innerHTML"),
        'prop': text(ctx, "document.getElementById('v-prop').className + ' :: ' + document.getElementById('v-prop').innerHTML"),
        'fee_note': text(ctx, "document.getElementById('fee-note').innerHTML"),
        'fee_foot': text(ctx, "document.getElementById('fee-foot').innerHTML"),
        'skill_rows': text(ctx, "(document.getElementById('c-skill').children||[]).map(function(r){return r.children[1].textContent || r.children[1].innerHTML;}).join(' | ')"),
    }


def run_tolls(vals):
    ctx = make_ctx()
    ctx.eval(load('assets/tolls.js'))
    # choose the system first: that refills the band selects
    sysval = vals.get('radio:system', 'salik')
    ctx.eval("setradio('system', %s);" % json.dumps(sysval))
    ctx.eval("document.getElementById('toll-form').fire('change', {name:'system'});")
    for k, v in vals.items():
        if k.startswith('radio:'):
            ctx.eval("setradio(%s, %s)" % (json.dumps(k[6:]), json.dumps(v)))
        elif k == 'outer':
            ctx.eval("document.getElementById('outer').checked = %s;" % ('true' if v else 'false'))
        else:
            ctx.eval("setv(%s, %s)" % (json.dumps(k), json.dumps(str(v))))
    ctx.eval("document.getElementById('toll-form').fire('input');")
    return {
        'amount': text(ctx, "document.getElementById('amount').textContent"),
        'sub': text(ctx, "document.getElementById('result-sub').textContent"),
        'note': text(ctx, "document.getElementById('result-note').textContent"),
        'rows': text(ctx, "(document.getElementById('details').children||[]).map(function(r){return r.children[0].textContent + ' | ' + r.children[1].textContent;}).join('\\n')"),
    }


def main():
    failures = []

    def check(name, got, want):
        ok = want in got if isinstance(want, str) else got == want
        print(('  PASS ' if ok else '  FAIL ') + name + ' -> ' + got.replace('\n', ' / ')[:300])
        if not ok:
            failures.append(name)

    print('== Gratuity ==')
    r = run_gratuity(10000, '2019-01-01', '2026-07-01')
    print(r['rows'])
    check('7.5 years on 10,000 basic (2,738 days)', r['amount'], 'AED 60,013.70')

    r = run_gratuity(10000, '2025-06-01', '2026-01-01')
    check('under one year', r['amount'], 'AED 0.00')

    r = run_gratuity(10000, '2000-01-01', '2026-01-01')
    print(r['rows'])
    check('ceiling applies (26 years)', r['amount'], 'AED 240,000.00')
    check('ceiling flagged', r['flag'], 'ceiling')

    r = run_gratuity(0, '2019-01-01', '2026-01-01')
    check('zero salary guard', r['amount'], 'AED 0.00')

    r = run_gratuity(15000, '2022-01-01', '2023-01-01')
    print(r['rows'])
    check('1 year on 15,000 basic = 21 days', r['amount'], 'AED 10,500.00')

    r = run_gratuity(10000, '2020-01-01', '2022-01-01', unpaid='30')
    print(r['rows'])
    check('unpaid leave deducted', r['rows'], 'excl. 30 unpaid days')

    print('== Golden Visa ==')
    r = run_visa({'salary': 32000, 'allowances': 0, 'radio:contract': 'yes', 'degree': 'bachelor',
                  'level': '12', 'licence': 'none', 'tenure': '2', 'property': 0, 'dependants': 0})
    print(r['skills'])
    check('skills eligible verdict', r['skills'], 'verdict ok')
    check('skills fee 4,293', r['fee_note'], 'AED 4,293.00')

    r = run_visa({'salary': 28000, 'allowances': 8000, 'radio:contract': 'yes', 'degree': 'bachelor',
                  'level': '12', 'licence': 'none', 'tenure': '2', 'property': 2500000, 'dependants': 2})
    print(r['prop'])
    check('property qualifies', r['prop'], 'verdict ok')
    check('property family total 21,952.50', r['fee_note'], 'AED 21,952.50')
    check('salary gap reported', r['skill_rows'], 'AED 2,000.00 short')

    r = run_gratuity(10000, '2020-01-01', '2022-01-01', unpaid='30')
    print(r['rows'])
    check('unpaid leave deducted', r['rows'], 'excl. 30 unpaid days')

    r = run_visa({'salary': 32000, 'allowances': 0, 'radio:contract': 'yes', 'degree': 'bachelor',
                  'level': 'unsure', 'licence': 'none', 'tenure': '1', 'property': 0, 'dependants': 0})
    check('unsure level -> warn', r['skills'], 'verdict warn')

    r = run_visa({'salary': 15000, 'allowances': 0, 'radio:contract': 'no', 'degree': 'diploma',
                  'level': '3', 'licence': 'missing', 'tenure': '0', 'property': 500000, 'dependants': 0})
    check('both routes fail', r['skills'] + r['prop'], 'verdict no')

    print('== Tolls ==')
    r = run_tolls({'radio:system': 'salik', 'gates': 2, 'radio:trips': '2', 'morning': 'peak',
                   'evening': 'peak', 'days': 22, 'outer': False})
    print(r['rows'])
    check('salik peak peak 2 gates', r['amount'], 'AED 528.00')
    check('salik yearly', r['rows'], 'AED 6,336.00')

    r = run_tolls({'radio:system': 'salik', 'gates': 2, 'radio:trips': '2', 'morning': 'off',
                   'evening': 'off', 'days': 22, 'outer': False})
    check('salik off-peak', r['amount'], 'AED 352.00')

    r = run_tolls({'radio:system': 'salik', 'gates': 2, 'radio:trips': '1', 'morning': 'peak',
                   'evening': 'peak', 'days': 22, 'outer': False})
    check('salik one way', r['amount'], 'AED 264.00')

    r = run_tolls({'radio:system': 'darb', 'gates': 1, 'radio:trips': '2', 'morning': 'peak',
                   'evening': 'peak', 'days': 22, 'outer': False})
    print(r['rows'])
    check('darb peak', r['amount'], 'AED 176.00')

    r = run_tolls({'radio:system': 'darb', 'gates': 1, 'radio:trips': '2', 'morning': 'off',
                   'evening': 'off', 'days': 22, 'outer': False})
    check('darb outside window', r['amount'], 'AED 0.00')

    r = run_tolls({'radio:system': 'darb', 'gates': 1, 'radio:trips': '2', 'morning': 'off',
                   'evening': 'off', 'days': 22, 'outer': True})
    check('darb outer gates charge all day', r['amount'], 'AED 176.00')

    print()
    if failures:
        print('FAILURES:', failures)
        sys.exit(1)
    print('All logic checks passed.')


if __name__ == '__main__':
    main()
