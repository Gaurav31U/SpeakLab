// Run with node --test test_sections.cjs. No browser or models required.
const {test} = require('node:test')
const assert = require('node:assert/strict')
const html = require('node:fs').readFileSync(__dirname+'/index.html','utf8')
const splitText = require('node:vm').runInNewContext(
  html.slice(html.indexOf('function splitText('),html.indexOf('function saveBook('))+';splitText'
)

test('long scripts preserve exact text and section offsets',()=>{
 for(const n of [1,230,231,460,461,20000,25000]){
  const text=Array.from({length:n},(_,i)=>i%17===0?'It’s.\n':'word ').join('')
  const parts=splitText(text)
  assert.equal(parts.map(p=>p.text).join(''),text)
  let count=0
  for(const p of parts){
   assert.equal(p.first,count)
   assert.ok(p.last>count && p.last-count<=230)
   count=p.last
  }
  assert.equal(count,n)
 }
})
test('sentence boundaries and numeric text',()=>{
 const text='Today is a good day. '.repeat(100)
 assert.ok(splitText(text).every(p=>p.text.trim().endsWith('.')))
 assert.ok(splitText('2026 '.repeat(300)).every(p=>p.last-p.first<=29))
})
