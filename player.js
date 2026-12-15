const $ = id => document.getElementById(id)
const pet = $('pet'), sprite = pet.querySelector('img')
const entries = [
  ['节日','Holidays',[
    ['GIFT_BOX','拆礼物','Gift box',10], ['SANTA_HAT','戴圣诞帽','Santa hat',12],
    ['MINI_TREE','点亮小树','Tree lights',13], ['SNOWMAN','堆雪人','Snowman',14],
    ['BLACK_CAT','逗黑猫','Black cat',9], ['TRICK_OR_TREAT','收糖果','Candy',8]
  ]],
  ['日常','Play',[
    ['GREET','打招呼','Wave',1], ['BOUNCE','跳一下','Hop',2], ['RUBIK','玩魔方','Puzzle',3],
    ['STRETCH','伸懒腰','Stretch',3], ['YAWN','打哈欠','Yawn',5], ['SEARCH','找一找','Look around',7]
  ]],
  ['工作','Work',[
    ['WORK','开工','Start',2,'Terminal · 工作中','Terminal · Working'],
    ['THINKING','思考','Think',5,'让我想一想…','Let me think…'],
    ['WAITING','等你确认','Approval',3,'DSH · 等你确认','DSH · Needs approval'],
    ['FAILED','出错了','Error',3,'Terminal · 任务失败','Terminal · Task failed'],
    ['RELIEVED','松口气','Relief',5,'Terminal · 任务完成','Terminal · Task completed'],
    ['CELEBRATE','庆祝','Celebrate',9,'收工啦！','All done!']
  ]]
]
const url = new URL(location.href)
let lang = url.searchParams.get('lang') === 'en' ? 1 :
  url.searchParams.get('lang') === 'zh' || navigator.language.startsWith('zh') ? 0 : 1
let group = entries.findIndex(g => g[2].some(a => a[0] === url.hash.slice(1)))
if (group < 0) group = 0
let selected = entries[group][2].find(a => a[0] === url.hash.slice(1)) || entries[group][2][0]
let clips, start, action, loading = 0, dragging, flight, feedback, still = false
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
const path = name => 'frames3d/' + name + '.png'
const cache = new Map()
function preload(name) {
  if (!cache.has(name)) {
    const img = new Image()
    img.src = path(name)
    cache.set(name, img.decode().catch(e => { cache.delete(name); throw e }))
  }
  return cache.get(name)
}
function shareText() {
  $('share').querySelector('span').textContent = lang ? 'Share' : '分享动作'
}
function render() {
  document.documentElement.lang = lang ? 'en' : 'zh-CN'
  document.querySelectorAll('[data-zh]').forEach(el => el.textContent = lang ? el.dataset.en : el.dataset.zh)
  $('lang').textContent = lang ? '中文' : 'English'
  pet.setAttribute('aria-label',lang ? 'Wave to Comi' : '和可米打招呼')
  shareText()
  $('groups').replaceChildren(...entries.map((g,i) => {
    const b = document.createElement('button')
    b.textContent = g[lang]
    b.setAttribute('aria-pressed', group === i)
    b.onclick = () => { group = i; choose(g[2][0]); $('groups').children[i].focus({preventScroll:true}) }
    return b
  }))
  $('choices').replaceChildren(...entries[group][2].map(entry => {
    const b = document.createElement('button'), img = new Image()
    img.alt = ''
    img.src = path(clips[entry[0]].frames[entry[3]])
    b.append(img,entry[1+lang])
    b.setAttribute('aria-pressed',selected === entry)
    b.onclick = () => { choose(entry); $('choices').children[entries[group][2].indexOf(entry)].focus({preventScroll:true}) }
    return b
  }))
  url.hash = selected[0]
  url.searchParams.set('lang',lang ? 'en' : 'zh')
  history.replaceState(null,'',url)
}
function showBubble(message) {
  $('intro').style.opacity = message ? 0 : 1
  $('bubble').hidden = !message
  $('bubble').textContent = message || ''
}
function resetPosition() {
  flight = dragging = null
  pet.classList.remove('air')
  pet.style.transform = ''
}
function choose(entry, initial=false) {
  resetPosition()
  group = entries.findIndex(g=>g[2].includes(entry))
  selected = entry
  render()
  showBubble(entry[4+lang])
  play(entry[0], initial && reduced.matches)
}
async function play(name, freeze=false) {
  const ticket = ++loading
  action = null
  try {
    await Promise.all(clips[name].frames.map(preload))
    if (ticket !== loading) return
    action = name
    start = performance.now()
    still = freeze
    draw(start)
  } catch {
    if (ticket === loading) showBubble(lang ? 'Could not load. Tap to retry.' : '加载失败，请点动作重试')
  }
}
function draw(now) {
  const clip = clips[action]
  const span = clip.durations.reduce((a,b)=>a+b,0)
  let t = (now-start)*.75
  if (t >= span && action !== 'IDLE' && action !== 'GRAB') {
    action = 'IDLE'
    start = now
    still = reduced.matches
    showBubble()
    return draw(now)
  }
  t %= span
  let i = 0
  while (i+1 < clip.frames.length && t >= clip.durations[i]) t -= clip.durations[i++]
  const src = path(clip.frames[i])
  if (sprite.getAttribute('src') !== src) sprite.src = src
}
function move(x,y) {
  const edge = ($('scene').clientWidth - pet.offsetWidth*.57)/2
  const top = -pet.offsetTop-35
  const pos = {x: Math.max(-edge,Math.min(edge,x)), y: Math.max(top,Math.min(0,y))}
  pet.style.transform = 'translate('+pos.x+'px,'+pos.y+'px)'
  return pos
}
function tick(now) {
  if (flight) {
    const f = flight, dt = Math.max(0,Math.min(.04,(now-f.time)/1000))
    f.time = now
    f.vy += 1200*dt
    const x = f.x+f.vx*dt, y = f.y+f.vy*dt
    Object.assign(f,move(x,y))
    if (x !== f.x) f.vx *= -.55
    if (y < f.y) f.vy *= -.55
    if (y >= 0 && f.vy >= 0) {
      if (Math.max(Math.abs(f.vx),f.vy)>260 && f.bounces++ < 4) {
        f.vy *= -.55
        f.vx *= .72
      } else {
        flight = null
        pet.classList.remove('air')
        play('IDLE',reduced.matches)
      }
    }
  } else if (action && !still) draw(now)
  requestAnimationFrame(tick)
}
pet.onpointerdown = e => {
  if (!clips || e.button || dragging) return
  const rect = pet.getBoundingClientRect(), parent = $('scene').getBoundingClientRect()
  dragging = {id:e.pointerId,x:e.clientX,y:e.clientY,dx:rect.left-parent.left-pet.offsetLeft,
              dy:rect.top-parent.top-pet.offsetTop, samples:[]}
  flight = null
  pet.setPointerCapture(e.pointerId)
}
pet.onpointermove = e => {
  const d = dragging
  if (!d || d.id !== e.pointerId) return
  const x=e.clientX-d.x, y=e.clientY-d.y
  if (!d.pos && Math.hypot(x,y)<4) return
  if (!d.pos) { showBubble(); play('GRAB'); pet.classList.add('air') }
  d.pos = move(d.dx+x,d.dy+y)
  d.samples.push([e.timeStamp,x,y])
  d.samples = d.samples.filter(s=>e.timeStamp-s[0]<=120)
}
pet.onpointerup = e => {
  const d = dragging
  if (!d || d.id !== e.pointerId) return
  dragging = null
  if (!d.pos) return choose(entries[1][2][0])
  const [time,x,y] = d.samples.find(s=>e.timeStamp-s[0]<=120) || []
  const dt=(e.timeStamp-time)/1000
  let vx=dt>=.02?(e.clientX-d.x-x)/dt:0, vy=dt>=.02?(e.clientY-d.y-y)/dt:0
  const speed = Math.hypot(vx,vy)
  const factor = reduced.matches || speed<280 ? 0 : Math.min(1,2600/speed)
  flight = {...d.pos,vx:vx*factor,vy:vy*factor,time:performance.now(),bounces:0}
  ++loading
  sprite.src = path('fall_0')
}
pet.onpointercancel = () => { if (dragging) choose(selected) }
window.addEventListener('resize', () => { if (!dragging && !flight) resetPosition() })
pet.onclick = e => { if (clips && !e.detail) choose(entries[1][2][0]) }
$('share').onclick = async () => {
  try {
    await navigator.clipboard.writeText(url.href)
    $('share').querySelector('span').textContent = lang ? 'Copied!' : '已复制'
    clearTimeout(feedback)
    feedback = setTimeout(shareText,1800)
  } catch { window.prompt(lang ? 'Copy link' : '复制链接',url.href) }
}
$('lang').onclick = () => { lang=1-lang; if(clips) choose(selected) }
const release = 'https://github.com/IvenKooLab/desktop-pet/releases/download/v2.3.0/ComiPet-v2.3.0-'
$('mac').href = release+'macos-universal.zip'
$('windows').href = release+'windows-x64.zip'
async function boot() {
  const data = await (await fetch('frames3d/animation.json')).json()
  clips = data.clips
  await Promise.all([...clips.IDLE.frames,'fall_0'].map(preload))
  choose(selected,true)
  requestAnimationFrame(tick)
}
boot().catch(()=>showBubble(lang?'Please reload the page':'请刷新页面重试'))
