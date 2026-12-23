const pick = selector => document.querySelector(selector)
const query = pick('#query'), source = pick('#source'), tag = pick('#tag')
const format = new Intl.DateTimeFormat('ja-JP', {
  timeZone:'Asia/Tokyo', month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit'
})
const date = value => value ? format.format(new Date(value)) : '日時不明'
function element(type, text) {
  const node = document.createElement(type)
  node.textContent = text
  return node
}

function article(row) {
  const link = element('a','')
  link.href = row.url
  if (!['https:', 'http:'].includes(link.protocol)) throw Error('URL')
  link.target = '_blank'
  link.rel = 'noopener noreferrer'
  const info = element('div','')
  const badge = element('b',row.category)
  badge.dataset.category = row.category
  info.append(badge, row.source_name, element('time',date(row.published_at)))
  link.append(info, element('h2',row.title),
    element('span',[link.hostname,...row.tags.map(t=>'#'+t)].join('　')))
  return link
}

function start([rows,status]) {
  const summary = pick('#status')
  summary.textContent = '最終更新 ' + date(status.generated_at) + ' JST'
  summary.append(element('div', (status.partial?'一部更新':'取得完了') +
    '　成功 '+status.success+' / 失敗 '+status.failed+' '+status.unavailable.join('、')))
  summary.className = status.partial?'warn':'ok'
  for (const name of new Set(rows.map(a=>a.source_name))) source.add(new Option(name))
  for (const name of new Set(rows.flatMap(a=>a.tags))) tag.add(new Option('#'+name,name))
  let category = ''
  function render() {
    const words = query.value.trim().toLowerCase().split(/\s+/)
    const results = rows.filter(a =>
      (!category || category===a.category) && (!source.value || source.value===a.source_name) &&
      (!tag.value || a.tags.includes(tag.value)) &&
      words.every(w=>[a.title,a.source_name,a.excerpt,...a.tags].join(' ').toLowerCase().includes(w)))
    pick('#count').textContent = results.length+' 件'
    pick('#list').replaceChildren(...results.map(article))
    if (!results.length) pick('#list').append(element('p','該当する記事がありません。検索条件を変更してください。'))
    for (const button of pick('nav').children) button.setAttribute('aria-pressed',button.value===category)
  }
  for (const name of new Set(['',...rows.map(a=>a.category)])) {
    const button = element('button',name || 'すべて')
    button.value = name
    button.onclick = () => { category=name; render() }
    pick('nav').append(button)
  }
  pick('form').oninput = render
  pick('form').onsubmit = e => e.preventDefault()
  pick('form').onreset = () => { category=''; setTimeout(render) }
  render()
}
async function load(name) {
  const response = await fetch('data/'+name+'.json')
  if (!response.ok) throw Error(name)
  return response.json()
}
Promise.all(['articles','status'].map(load)).then(start).catch(()=>{
  pick('#status').textContent='読み込みに失敗しました。再読み込みしてください。'
})
