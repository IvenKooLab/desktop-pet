// A stationary winter set, redrawn only when the stage changes size.
function paintSky() {
  const canvas = document.querySelector('#sky')
  const w = canvas.clientWidth, h = canvas.clientHeight
  const scale = Math.min(devicePixelRatio, 2)
  canvas.width = w * scale
  canvas.height = h * scale
  const c = canvas.getContext('2d')
  c.scale(scale, scale)
  let seed = 429
  const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647
  function dot(x, y, r, color) {
    c.fillStyle = color
    c.beginPath()
    c.arc(x, y, r, 0, Math.PI * 2)
    c.fill()
  }
  function poly(color, ...points) {
    c.fillStyle = color
    c.beginPath()
    for (let i=0; i<points.length; i+=2) c.lineTo(points[i], points[i+1])
    c.fill()
  }
  function glow(x,y,r,color) {
    const g = c.createRadialGradient(x,y,0,x,y,r)
    g.addColorStop(0,color)
    g.addColorStop(1,'transparent')
    dot(x,y,r,g)
  }
  for (let i=0;i<w/5;i++) {
    const x=rand()*w,y=rand()*(h-108),r=rand()*1.6
    dot(x,y,r,'#fff8f3aa')
    if (i%13===0) {
      glow(x,y,15,'#ffe6ce55')
      poly('#ffefc6',x-4,y,x-1,y-1,x,y-7,x+1,y-1,x+4,y,x+1,y+1,x,y+7,x-1,y+1)
    }
  }
  const moon=w*.81, my=h*.36
  glow(moon,my,105,'#ffdda755')
  c.save()
  c.translate(moon,my)
  c.rotate(-.42)
  c.fillStyle='#fff0cd'
  c.beginPath()
  c.arc(0,0,28,-1.5,1.5,true)
  c.bezierCurveTo(-23,11,-22,-14,2,-28)
  c.fill()
  c.restore()
  const base=h-105
  for (const [height,color] of [[104,'#9089c2'],[68,'#716ca5'],[36,'#595585']]) {
    c.fillStyle=color
    c.beginPath()
    c.moveTo(0,h)
    for(let x=0;x<w+4;x+=3) {
      const y=base-height+24*Math.sin(x/130+height)+15*Math.cos(x/75)
      c.lineTo(x,y)
      if(rand()<.23) c.lineTo(x+2,y-5-rand()*16)
    }
    c.lineTo(w,h)
    c.fill()
  }
  function pine(x,y,size,color) {
    c.save()
    c.translate(x,y)
    c.scale(size,size)
    c.fillStyle=color
    c.fillRect(-3,-50,6,51)
    for(let i=0;i<4;i++){
      const a=34-i*6,b=-9-i*19
      poly(color,-a,b,0,b-46,a,b,0,b-6)
      poly('#c5c7ec',-a,b,0,b-46,a*.67,b-14,0,b-25,-a*.28,b-14,-a*.37,b-19)
    }
    c.restore()
  }
  for(let i=0;i<w/13;i++){
    const x=rand()*w
    pine(x,base+6,rand()*.7+.16,'#464275')
  }
  c.save()
  c.translate(w*.23,base-5)
  const ratio=Math.min(1,w/830)
  c.scale(ratio,ratio)
  c.fillStyle='#403664'
  c.fillRect(-50,-54,114,62)
  c.fillRect(25,-94,11,34)
  poly('#514275',-50,-54,-18,-92,15,-54,15,5,-50,5)
  poly('#a3a8d9',-18,-92,37,-92,74,-51,13,-51)
  poly('#f5eeff',-61,-50,-18,-99,40,-99,76,-57,70,-55,35,-89,-18,-89,-55,-48)
  for(const x of [-29,27,46]){
    c.fillStyle='#ffcf89'
    c.fillRect(x,-39,11,19)
    glow(x+5,-30,30,'#ffb66170')
    c.fillStyle='#875976'
    c.fillRect(x,-31,11,2)
  }
  c.restore()
  for(const [x,size] of [[.03,1.55],[.11,1.1],[.14,.7],[.86,.9],[.92,1.5],[.99,1.93]])
    pine(w*x,base+8,size*Math.min(1,w/630),'#322d5d')
  const snow=c.createLinearGradient(0,base-35,0,h)
  snow.addColorStop(0,'#fffaff')
  snow.addColorStop(1,'#d8d8f9')
  c.beginPath()
  c.moveTo(0,base-32)
  c.bezierCurveTo(w*.28,base-3,w*.43,base+13,w*.68,base-7)
  c.quadraticCurveTo(w*.91,base-35,w,base-23)
  c.lineTo(w,h)
  c.lineTo(0,h)
  c.fillStyle=snow
  c.fill()
  for(let i=0;i<w/4;i++) dot(rand()*w,h-rand()*86,rand()*2,'#ffffffa0')
}
new ResizeObserver(paintSky).observe(document.querySelector('#scene'))
