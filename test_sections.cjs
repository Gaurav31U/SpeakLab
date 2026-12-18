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

const {collectFlags,spokenTime,sectionSnapshot}=require('node:vm').runInNewContext(
 html.slice(html.indexOf('function sectionSnapshot('),html.indexOf('function launchList('))+
 ';({collectFlags,spokenTime,sectionSnapshot})'
)
test('combine sound flags and reading errors while retaining their original context',()=>{
 const first=sectionSnapshot({words:['say','red','red'],missing:[1,2],weak:[1,0],
  substitutions:{1:'read'},speechSeconds:3600.2,insertions:['um']})
 const last=sectionSnapshot({words:['red','sky'],missing:[],weak:[0],speechSeconds:61.6})
 const report=collectFlags([first,last])
 assert.equal(spokenTime(report.seconds),'01:01:02')
 assert.equal(report.all.length,2)
 assert.equal(report.missed[0].count,2)
 assert.deepEqual([...report.missed[0].heard],['read',null])
 assert.equal(report.extras.get('um'),1)
 assert.equal(report.pronunciation.length,2)
 assert.equal(report.all.find(w=>w.word==='red').words[1],'sky')
})
test('over 100 sections, legacy timing gaps and replacing a retry',()=>{
 const reports=Array.from({length:120},()=>({words:['key'],missing:[],weak:[0],speechSeconds:60}))
 assert.equal(collectFlags(reports).all[0].count,120)
 reports[0]={words:['key'],missing:[],weak:[],speechSeconds:30}
 reports[1]=undefined
 delete reports[2].speechSeconds
 const summary=collectFlags(reports)
 assert.equal(summary.seconds,117*60+30)
 assert.equal(summary.all[0].count,118)
 assert.deepEqual([...summary.untimed],[2,3])
 assert.deepEqual([...summary.unknown],[2])
})

const {splitBook,appendedText}=require('node:vm').runInNewContext(
 html.slice(html.indexOf('function splitText('),html.indexOf('function saveBook('))+';({splitBook,appendedText})'
)
test('append preserves all 32 earlier sections, including a short final section',()=>{
 const old='read '.repeat(31*230+91)
 const extended=old+'practice '.repeat(18*230)
 const parts=splitBook(extended,[old.length])
 assert.equal(parts.length,50)
 assert.deepEqual(parts.slice(0,32),splitBook(old))
 assert.equal(parts[32].first,parts[31].last)
 assert.equal(parts.map(p=>p.text).join(''),extended)
 assert.equal(splitBook(extended+'done',[old.length,extended.length]).length,51)
})
test('detect appended text while protecting edited words',()=>{
 assert.equal(appendedText('read','reading'),null)
 assert.equal(appendedText('one two','one three'),null)
 assert.equal(appendedText('one\r\ntwo ','one\ntwo three'),'three')
 assert.equal(appendedText('one two','one two\nthree'),'\nthree')
})
