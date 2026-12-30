// Run with "node check.cjs". Built-in modules only. No browser or disk writes.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const read = (name, enc = 'utf8') => fs.readFileSync(path.join(__dirname, name), enc)

// Exercise the prototype’s real render functions in memory. The document stub
// exposes only the few values required for initial rendering and the editor.
const nodes = new Map()
const field = selector => {
  if (selector === '.plot') return null
  if (!nodes.has(selector)) nodes.set(selector, {
    value: '', textContent: '', innerHTML: '', focus() {}, addEventListener() {},
    setAttribute(k, v) { this[k] = v },
    showModal() { this.open = true }, close() { this.open = false }
  })
  return nodes.get(selector)
}
const context = vm.createContext({
  location: {hash: '#home'}, window: {addEventListener() {}},
  document: {documentElement: {}, querySelector: field, addEventListener() {}}
})
for (const file of ['ledger.js', 'language.js', 'app.js']) {
  vm.runInContext(read(file), context, {filename: file})
}
const {L, state, shell, pages, home, chart, languages, phrases, edit, actions, readInputs, workCount} =
  vm.runInContext('({L,state,shell,pages,home,chart,languages,phrases,edit,actions,readInputs,workCount})', context)

const baseline = JSON.stringify(L.history)
const plan = L.initial()
assert.equal(L.sum(plan).after, -500)
assert.equal(L.sum(plan).before, 3800)
assert.equal(L.sum({...plan, other:1237}).after, -537)
assert.equal(L.sum({...plan, other:700}).after, 0)
for (let bits = 0; bits < 32; bits++) {
  const variant = L.clone(plan)
  variant.days = plan.days.map((_, i) => Boolean(bits & (1 << i)))
  const count = bits.toString(2).split('1').length - 1
  const s = L.sum(variant)
  assert.equal(s.before, 800 + 750 * count)
  assert.equal(s.after, s.before - 4300)
  assert.equal(s.days, count)
  assert.equal(L.same(variant, plan), bits === 27)
}
assert.equal(L.recorded.available, 2000)
assert.ok(Object.isFrozen(L.recorded))
for (const [i, k] of L.fields.entries()) {
  for (const bad of [-1, 1.25, NaN, L.max[i] + 1]) {
    assert.throws(() => L.sum({...plan, [k]:bad}), /Invalid plan/)
  }
  assert.ok(L.valid({...plan, [k]:L.max[i]}))
}
assert.equal(languages.length, 4)
for (const [k, value] of Object.entries(phrases)) {
  const variants = value.split('|')
  assert.equal(variants.length, 4, k)
  for (const v of variants) {
    assert.ok(v.trim(), k)
    assert.deepEqual(v.match(/\{\d+\}/g)?.sort(), variants[0].match(/\{\d+\}/g)?.sort(), k)
  }
}
for (let lang = 0; lang < 4; lang++) {
  state.lang = lang
  state.hidden = false
  shell()
  for (const page of [home, ...Object.values(pages)]) {
    const html = page()
    assert.doesNotMatch(html, /undefined|NaN|\{\d+\}/)
    assert.match(html, /<h1>/)
    if (page !== home) {
      assert.match(html, /class="page-title"/)
      assert.match(html, /<time class="page-date" datetime="2026-12-24">/)
    }
  }
  assert.ok(pages.claims().includes('<h2>' + phrases.documents.split('|')[lang] + '</h2>'))
  const quote = '<blockquote>' + phrases.sampleMessage.split('|')[lang] + '</blockquote>'
  assert.ok(pages.safety().includes(quote))
  actions.signs()
  assert.ok(field('#sheet').innerHTML.includes(quote))
  for (const ticket of ['', 'filed', 'proposed', 'closed']) {
    state.ticket = ticket
    actions.support()
    assert.ok(field('#sheet').innerHTML.includes(quote))
  }
  state.ticket = ''
  field('#sheet').close()
  assert.match(home(), new RegExp('aria-label="[^"]+, ' + phrases.off.split('|')[lang] + '"'))
  for (const n of [7, 14, 30]) {
    state.period = n
    const totals = L.totals(n)
    assert.equal(totals.rows.length, n)
    assert.equal(totals.rows[n - 1].day, 24)
    assert.equal(totals.net, totals.rows.reduce((a, b) => a + b.net, 0))
    assert.equal(chart().split('class="bar"').length - 1, n)
  }
  state.hidden = true
  for (const page of [home, pages.loans, pages.cases]) {
    assert.doesNotMatch(page(), /₹|class="bar"/)
  }
}
state.hidden = false
state.lang = 0
assert.equal(workCount(1), '1 workday')
assert.equal(workCount(0), '0 workdays')
edit(plan)
field('#pay').value = '१०००'
field('#cost').value = '250'
field('#other').value = '1237'
assert.equal(readInputs(), true)
assert.match(field('#preview').innerHTML, /₹537 short/)
actions.editDay('2')
assert.equal(field('#other').value, '1237')
assert.match(field('#preview').innerHTML, /₹213 left/)
assert.equal(L.sum(state.saved).after, -500)
assert.equal(L.sum(state.plan).after, -500)
field('#other').value = '-7'
assert.equal(readInputs(), false)
assert.equal(field('#other')['aria-invalid'], 'true')
assert.equal(field('#preview').textContent, '')
field('#other').value = '१२००'
assert.equal(readInputs(), true)
actions.save()
assert.equal(L.sum(state.saved).after, 250)
assert.ok(L.same(state.saved, state.plan))
assert.notEqual(state.saved.days, state.plan.days)
assert.equal(JSON.stringify(L.history), baseline)

const source = ['index.html','app.js','paper.css'].map(f => read(f)).join('\n')
// Include rules inside every media query. A desktop-only fix previously left
// decorative lines above stacked sections on compact screens.
const css = read('paper.css').replace(/\/\*[\s\S]*?\*\//g, '')
assert.doesNotMatch(css, /border-(?:top|left|right|inline|block-start)\s*:/i)
assert.doesNotMatch(css, /\binset\s+[-.\d]+px\s/i)
assert.match(css, /:focus-visible\s*\{outline:/)
// The sticky dialog heading needs the same opaque surface as its parent.
const unframed = /(?:\.page-title\b|\.subpage\b|blockquote\b|\.page-date\b)/
const rules = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)]
assert.ok(rules.some(([, selector]) => selector.trim() === '.page-title'))
assert.ok(rules.some(([, selector]) => selector.trim() === 'blockquote'))
for (const [, selector, declarations] of rules) {
  if (selector.trim() === '.sheet-head') {
    assert.match(declarations, /background:inherit/)
    assert.doesNotMatch(declarations, /border|box-shadow/)
  }
  if (unframed.test(selector)) {
    assert.doesNotMatch(declarations, /(?:border(?:-[\w-]+)?|box-shadow|background(?:-[\w-]+)?)\s*:/i, selector)
  }
}
assert.doesNotMatch(source, /sun\.svg|fetch\(|XMLHttpRequest|localStorage/)
const assets = new Set(source.match(/art\/[a-z\d.-]+/gi))
for (const filename of assets) assert.ok(fs.statSync(path.join(__dirname,filename)).size > 0)
for (const png of ['road','spots']) {
  const image = read('art/' + png + '.png', null)
  assert.equal(image.subarray(0, 8).toString('hex'), '89504e470d0a1a0a')
  assert.equal(image.subarray(-8, -4).toString(), 'IEND')
}
const lockup = read('art/saathi.svg')
assert.doesNotMatch(lockup, /<text|<image|<use|href=/)
const originals = read('art/ride.svg') + read('index.html').match(/<symbol id="brand"[\s\S]*?<\/symbol>/)[0]
for (const pathData of originals.matchAll(/ d="([^"]+)"/g)) {
  assert.ok(lockup.includes(pathData[0]), 'Keep the SVG export in sync with the header')
}
console.log('Passed: 32 workweeks, 4 languages, 5 page templates, unframed headers and quotes, 4 ticket states, 3 periods, hidden figures, editor, saved plan, local art and logo paths.')
