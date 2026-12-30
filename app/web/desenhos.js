// Desenhos proprios para item sem foto: forma e cor saem do nome do item.
const COR={ouro:['#ffe9a6','#d9952b','#5b3208'],jade:['#d3f7df','#4fa886','#143f33'],mato:['#cfe6a0','#6f9a45','#24391a'],fogo:['#ffd38a','#e4521f','#5c1408'],gelo:['#eefaff','#7fb7d8','#22455f'],roxo:['#e8cdf7','#8a56b8','#331a4d'],
sangue:['#ffb0a0','#b92c24','#430c0c'],ferro:['#d9dde2','#6d757f','#23272d'],osso:['#fff6df','#cdb68c','#5b4a30'],pau:['#e2b683','#8a5430','#38200f'],azul:['#bfdcff','#3f74c4','#152a55'],rosa:['#ffe0e6','#dd7f97','#5d2234'],noite:['#8d8aa6','#3b3850','#12111d'],nuvem:['#ffffff','#b9c4cf','#4d5966']}
document.write('<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>'+Object.entries(COR).map(([k,[a,b,c]])=>`<linearGradient id="g-${k}" x1=".15" y1="0" x2=".85" y2="1"><stop offset="0" stop-color="${a}"/><stop offset=".45" stop-color="${b}"/><stop offset="1" stop-color="${c}"/></linearGradient><radialGradient id="r-${k}" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="${a}"/><stop offset=".5" stop-color="${b}"/><stop offset="1" stop-color="${c}"/></radialGradient>`).join('')+'</defs></svg>')
const P=(d,f,x='')=>`<path d="${d}" fill="${f}" ${x}/>`,O=(x,y,r,f,m='')=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${f}" ${m}/>`,El=(x,y,a,b,f,m='')=>`<ellipse cx="${x}" cy="${y}" rx="${a}" ry="${b}" fill="${f}" ${m}/>`
const G=k=>`url(#g-${k})`,R=k=>`url(#r-${k})`,T=(d,c,w=2.4)=>`<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}"/>`,gira=(a,s,x=50,y=50)=>`<g transform="rotate(${a} ${x} ${y})">${s}</g>`,brilho=(x,y,a=5,b=3)=>El(x,y,a,b,'#fff','stroke="none" opacity=".65"')
const roda=(n,f)=>Array.from({length:n},(_,i)=>gira(360/n*i,f(i))).join('')
const haste=(k,a,b)=>P(`M46 ${a}h8v${b-a}h-8z`,G(k))
const DES={
 bastao:k=>gira(45,haste(k,2,98)+P('M43 2h14v16h-14zM43 82h14v16h-14z',G('ouro'))+P('M41 16h18v5h-18zM41 79h18v5h-18zM41 1h18v5h-18zM41 94h18v5h-18z',G('ouro'))),
 aneis:k=>gira(45,haste(k,2,98)+[4,14,24,72,82,92].map(y=>P(`M41 ${y}h18v6h-18z`,G('ouro'))).join('')+T('M46 40q8 5 8 10t-8 10',COR.ouro[0],1.6)),
 presas:k=>gira(45,haste('pau',26,98)+P('M50 0q9 12 7 30h-14q-2-18 7-30z',G(k))+P('M43 30q-14-6-13-22 6 12 15 13zM57 30q14-6 13-22-6 12-15 13z',G('osso'))+P('M42 28h16v7h-16z',G('ouro'))),
 marreta:k=>gira(45,haste('pau',20,98)+P('M28 6h44l5 7v14l-5 7h-44l-5-7v-14z',G(k))+P('M36 6h6v28h-6zM58 6h6v28h-6z',G('ouro'))),
 centopeia:k=>gira(45,haste('noite',4,98)+[8,17,26,35,44].map(y=>T(`M46 ${y+4}l-11-5M54 ${y+4}l11-5`,COR.sangue[1],2.6)+El(50,y+4,7,5.5,G(k))).join('')+T('M47 5q-3-6-9-6M53 5q3-6 9-6',COR.sangue[1])),
 lanca:k=>gira(45,haste('pau',30,98)+P('M50-4q12 18 5 34h-10q-7-16 5-34z',G(k))+T('M50 2v26',COR[k][2],1.5)+P('M43 30h14v6h-14z',G('ouro'))+P('M44 36q-8 8-3 16 3-6 9-7 6 1 9 7 5-8-3-16z',G('sangue'))),
 coroa:k=>P('M18 74l-5-38 19 15 18-29 18 29 19-15-5 38q-32 11-64 0z',G(k))+T('M19 66q31 10 62 0',COR[k][2])+O(50,58,6,R('sangue'))+O(30,60,3.5,R('jade'))+O(70,60,3.5,R('jade'))+O(50,20,4,R(k))+O(13,34,3.5,R(k))+O(87,34,3.5,R(k)),
 touca:k=>P('M22 62q-4-42 28-42t28 42q-28-9-56 0z',G(k))+P('M20 60q30-11 60 0v12q-30-10-60 0z',G('ouro'))+T('M50 20v32M36 25q-5 12-4 28M64 25q5 12 4 28',COR[k][2],1.6),
 leao:k=>roda(12,()=>P('M50 6q9 12 0 24-9-12 0-24z',G('sangue')))+O(50,52,30,R(k))+O(39,45,6,'#fff')+O(61,45,6,'#fff')+O(39,46,2.8,'#1a0d06')+O(61,46,2.8,'#1a0d06')+P('M42 56q8-5 16 0l-8 7z',G('sangue'))+P('M32 66q18 12 36 0-3 14-18 14t-18-14z',G('sangue'))+P('M38 69l3 6 4-5zM55 70l4 5 3-6z','#fff'),
 robe:k=>P('M36 14l14 9 14-9 24 17-9 20-9-5 5 42q-25 7-50 0l5-42-9 5-9-20z',G(k))+T('M36 14q8 18 22 25l-2 50M64 14q-6 14-14 21',COR[k][2])+P('M29 52q21 6 42 0l1 8q-22 6-44 0z',G('ouro')),
 braco:k=>gira(28,P('M34 12q16-7 32 0l-4 62q-12 6-24 0z',G(k))+P('M33 14q17 7 34 0l-1 9q-16 6-32 0zM37 66q13 5 26 0l-1 9q-12 5-24 0z',G('ouro'))+T('M50 28l8 12-8 14-8-14z',COR[k][0])),
 bota:k=>P('M34 12h27l-1 42q3 9 22 14 6 4 4 14h-51q-4-34-1-70z',G(k))+P('M32 11h31v10h-31zM35 82h52v7h-53z',G('ouro'))+T('M36 40h23M36 52h23',COR[k][2]),
 faixas:k=>gira(14,P('M34 10h32l-5 80h-22z',G(k))+[20,32,44,56,68,80].map(y=>T(`M34 ${y}l30-9`,COR[k][2],2)).join('')+T('M61 88q12 4 14-6',COR[k][1],5)),
 tigre:k=>P('M12 60q0-24 20-24 6-14 14-10 26-2 34 14 10 2 10 14l-7 2v18h-11l-3-10h-22l-3 10h-12v-10q-14 4-20-4z',G(k))+T('M40 30l3 12M52 29v12M64 32l-3 11M22 46h1',COR[k][2],3)+T('M88 54q10-6 4-20',COR[k][2],4),
 lanterna:k=>T('M50 4v12',COR.ouro[2],3)+P('M34 16h32l5 9h-42z',G('ouro'))+P('M29 25h42q9 22 0 44h-42q-9-22 0-44z',R(k))+T('M40 25q-6 22 0 44M50 25v44M60 25q6 22 0 44',COR[k][2],1.8)+P('M29 69h42l-5 8h-32z',G('ouro'))+T('M42 77v14M50 77v18M58 77v14',COR.sangue[1],3),
 pilar:k=>gira(12,P('M32 20h36v64l-9-6-8 12-9-10-10 6z',G(k))+P('M28 10h44v14h-44z',G('ouro'))+T('M42 34q10 6 0 14t0 14M58 34q-8 8 0 16t0 14',COR.ouro[1])),
 pilula:k=>El(50,82,26,6,'#0006','stroke="none"')+O(50,50,30,R(k))+T('M30 52q9-15 20-4t21-5',COR[k][0],3)+brilho(39,34,8,5),
 pilulas:k=>O(35,60,19,R(k))+O(66,62,17,R(k))+O(52,34,18,R(k))+brilho(28,52)+brilho(46,27)+brilho(60,55),
 frasco:k=>P('M41 12h18v18q21 9 21 34 0 24-30 24t-30-24q0-25 21-34z',G('nuvem'),'opacity=".9"')+P('M24 56q26-9 52 0 3 28-26 28t-26-28z',R(k),'stroke="none"')+P('M39 8h22v9h-22z',G('pau'))+brilho(32,46,3,8),
 jarro:k=>P('M38 14h24l-2 12q23 9 22 33-1 28-32 28t-32-28q-1-24 22-33z',G(k))+P('M36 9h28v9q-14 5-28 0z',G('sangue'))+P('M39 44h22v24h-22z',G('osso'))+T('M44 51h12M50 48v16M44 60h12',COR.sangue[1],2.6)+T('M37 24q13 5 26 0',COR.ouro[0],3),
 verme:k=>T('M18 70q12-26 26-10t24-8q6-20 16-22',COR[k][2],21)+T('M18 70q12-26 26-10t24-8q6-20 16-22',COR[k][1],16)+T('M24 62l5 10M36 53l-2 11M48 60l3-10M61 58l-6-9M71 46l-9-5',COR[k][2],2)+O(81,31,11,R(k))+O(85,28,2.4,'#140a06')+T('M83 21q1-10 9-10M75 22q-4-8 1-13',COR[k][2]),
 vinha:k=>T('M20 90q12-30 32-32t26-46',COR.pau[1],6)+[[26,68,-30],[44,46,20],[60,62,120],[66,36,-10],[82,34,110]].map(([x,y,a])=>gira(a,P(`M${x} ${y}q-13-11 0-26 13 15 0 26z`,G(k)),x,y)).join(''),
 lotus:k=>P('M14 66q36 24 72 0-10 22-36 22t-36-22z',G('mato'))+[-52,52,-28,28].map(a=>gira(a,P('M50 78q-17-24 0-52 17 28 0 52z',G(k)),50,78)).join('')+P('M50 80q-18-26 0-58 18 32 0 58z',G(k))+O(50,70,4,R('ouro')),
 flor:k=>T('M50 56q-2 20 2 40',COR.mato[1],5)+gira(-50,P('M50 84q-7-10 0-22 7 12 0 22z',G('mato')),50,84)+`<g transform="translate(0 -12)">${roda(6,()=>P('M50 50q-14-15 0-34 14 19 0 34z',G(k)))}${O(50,50,8,R('ouro'))}</g>`,
 crisantemo:k=>T('M50 60v36',COR.mato[1],5)+`<g transform="translate(0 -8)">${roda(16,()=>P('M50 50q-7-20 0-38 7 18 0 38z',G(k)))}${roda(10,()=>P('M50 50q-5-12 0-22 5 10 0 22z',G('nuvem')))}${O(50,50,6,R('ouro'))}</g>`,
 sino:k=>T('M28 92q0-50 24-66 20-10 26 6',COR.mato[1],4)+[[34,46,.9],[58,36,1],[80,46,.85]].map(([x,y,s])=>`<g transform="translate(${x} ${y}) scale(${s})">${P('M-9 0q9-11 18 0 1 17 8 26-8 1-9-3-3 7-8 7t-8-7q-1 4-9 3 7-9 8-26z',R(k))}${O(0,30,2.6,G('ouro'))}</g>`).join(''),
 raiz:k=>T('M50 26q-8-14-20-16M50 26q0-14 4-20M50 26q8-12 20-14',COR.mato[1],4)+P('M40 26q10-7 20 0 9 10 4 26 6 8 18 10-12 6-20 0-1 18-8 32 0-14-4-26-6 14-20 22 8-14 9-26-10 4-20-2 14-2 18-12-4-14 3-24z',G(k))+T('M42 34h14M41 42h18M42 50h15',COR[k][2],1.4),
 ervas:k=>[-26,-9,9,26].map((a,i)=>gira(a,T('M50 92v-70',COR.mato[2],3)+[28,40,52,64].map(y=>P(`M50 ${y}q-12-2-14-12 12 0 14 12zM50 ${y}q12-2 14-12-12 0-14 12z`,G(k))).join(''),50,92)).join('')+P('M40 76h20v8h-20z',G('sangue')),
 cogumelo:k=>P('M42 48q8 5 16 0 2 26 7 38-15 8-30 0 6-14 7-38z',G('osso'))+P('M10 54q4-42 40-42t40 42q-40 14-80 0z',R(k))+O(34,34,5,COR[k][0],'stroke="none"')+O(56,26,6,COR[k][0],'stroke="none"')+O(70,42,4,COR[k][0],'stroke="none"'),
 lingzhi:k=>P('M46 40q8 24 2 52h12q2-30-4-52z',G('pau'))+[[28,52,20],[74,46,18],[50,28,28]].map(([x,y,r])=>El(x,y,r,r*.5,R(k))+T(`M${x-r*.7} ${y+2}q${r*.7} ${r*.5} ${r*1.4} 0M${x-r*.45} ${y-1}q${r*.45} ${r*.3} ${r*.9} 0`,COR[k][0],1.6)).join(''),
 juba:k=>P('M22 44q2-28 28-28t28 28q6 26-28 40-34-14-28-40z',R(k))+[26,34,42,50,58,66,74].map((x,i)=>T(`M${x} ${48+i%2*5}q-3 16 1 32`,COR[k][2],2)).join('')+brilho(40,28,7,4),
 perola:k=>T('M50 96q2-30-2-50M48 62q-16-4-22-16M49 54q14-6 18-18',COR.pau[1],5)+[[24,40],[68,30],[46,38],[34,22],[56,16],[78,48]].map(([x,y])=>O(x,y,10,R(k))+brilho(x-3,y-4,3,2)).join(''),
 pera:k=>T('M52 20q2-10 10-14',COR.pau[2],4)+P('M58 14q14-8 22 2-12 8-22-2z',G('mato'))+P('M50 18q13 0 14 18 18 14 14 32-4 20-28 20t-28-20q-4-18 14-32 1-18 14-18z',R(k))+brilho(38,54,5,9),
 tamara:k=>T('M34 40q10-22 34-26M62 46q4-18 6-32',COR.mato[1],3.5)+gira(18,El(34,60,17,25,R(k)),34,60)+gira(-14,El(66,64,16,24,R(k)),66,64)+brilho(28,48,3,6)+brilho(60,52,3,6)+P('M68 14q14-6 20 4-12 6-20-4z',G('mato')),
 minerio:k=>P('M16 72l8-32 20-20 26 6 16 26-6 26-30 10z',G(k))+T('M24 40l22 12 24-26M46 52l4 36M46 52l-30 20M46 52l40 0',COR[k][0],1.8),
 cristal:k=>P('M50 6l14 22-6 60h-18l-6-58z',G(k))+P('M26 34l10 16 2 38h-14l-10-32zM76 38l10 18-10 32h-14l2-34z',G(k))+T('M50 6l-3 82M26 34l2 54M76 38l-4 50',COR[k][0],1.6),
 ouro:k=>P('M10 72l10-16h22l10 16-4 12h-34zM50 72l9-16h22l10 16-4 12h-34zM29 48l10-16h22l10 16-4 10h-34z',G(k))+T('M20 56l3 9h16l3-9M59 56l3 9h16l3-9M39 32l3 9h16l3-9',COR[k][0],2),
 mao:k=>P('M30 92q-4-20-14-34 0-8 8-5l10 11-3-38q2-8 8-1l4 26 1-35q4-8 9 0v35l6-32q6-6 9 1l-4 36 9-22q7-3 7 5-3 20-10 32l-3 21q-18 6-37 0z',G(k))+T('M40 70q12 8 24-2',COR[k][2])+P('M29 86h38v9h-38z',G('ouro')),
 pata:k=>T('M12 84q10-52 34-58 16 0 20 28 3 22 22 38',COR[k][2],13)+T('M12 84q10-52 34-58 16 0 20 28 3 22 22 38',COR[k][1],8)+T('M22 52l-9-5M34 32l-6-9M54 27l5-10M65 46l10-5M70 66l10-3',COR[k][2],2.6),
 chifre:k=>P('M20 86q-6-20 10-38t50-40q6 34-14 56t-32 28z',G(k))+T('M26 62l24 20M34 48l30 20M46 36l28 18M58 26l22 12',COR[k][2],2.2)+P('M17 84q6-9 21 6l-4 6q-12 0-17-12z',G('ouro')),
 olho:k=>P('M6 50q44-44 88 0-44 44-88 0z',G('osso'))+O(50,50,20,R(k))+El(50,50,6,16,'#140808')+brilho(42,41)+T('M12 46l-6-8M28 34l-5-10M72 34l5-10M88 46l6-8',COR[k][2],2.6),
 coracao:k=>P('M50 90q-42-28-38-54 4-20 22-18 12 2 16 14 4-12 16-14 18-2 22 18 4 26-38 54z',R(k))+brilho(30,36,7,5),
 fio:k=>[0,1,2].map(i=>T(`M${16+i*6} 78q-10-44 24-50t38 20q-4 26-30 22t-14-28q16-14 40-${22+i*8}`,COR[k][i],3.4)).join(''),
 orbe:k=>roda(8,()=>T('M50 2v10',COR[k][0],2.4))+O(50,50,30,R(k))+T('M28 56q22 14 44-6M34 38q16-10 34 2',COR[k][0],2.6)+brilho(40,34,8,5),
 semente:k=>[[34,58,-20],[62,64,24],[52,34,8]].map(([x,y,a])=>gira(a,P(`M${x} ${y-20}q18 14 12 28-12 14-24 0-6-14 12-28z`,R(k))+T(`M${x} ${y-12}v20`,COR[k][0],1.8),x,y)).join(''),
 pergaminho:k=>P('M22 22h56v56h-56z',G('osso'))+P('M14 16h72v11h-72zM14 73h72v11h-72z',G(k))+T('M34 38h32M34 48h32M34 58h20',COR.pau[1],3)+O(68,60,5,R('sangue')),
 talisma:k=>P('M30 8h40v84h-40z',G('ouro'))+T('M50 18v14M38 32h24M40 42h20l-10 12 10 10h-20M50 64v18M42 74q8 8 16 0',COR.sangue[1],3.4),
 po:k=>P('M36 26q-22 26-20 46 2 18 34 18t34-18q2-20-20-46z',G('osso'))+P('M34 14q16 10 32 0l-4 14h-24z',G('osso'))+T('M36 27h28',COR.sangue[1],5)+O(50,60,13,R(k)),
 osso:k=>P('M22 34q-14-4-8-14 8-6 12 4 12-2 8 10l34 34q12-4 10 8 10 4 4 12-10 6-14-8-12 2-8-12l-34-34z',G(k)),
 sapo:k=>P('M16 66q0-30 34-30t34 30q8 4 6 14l-12 6q-28 8-56 0l-12-6q-2-10 6-14z',R(k))+O(31,34,12,R(k))+O(69,34,12,R(k))+O(31,33,6,'#ffe38a')+O(69,33,6,'#ffe38a')+T('M31 29v8M69 29v8','#160b05',3)+T('M26 58q24 16 48 0',COR[k][2],3)+O(28,72,3,COR[k][0],'stroke="none"')+O(72,70,4,COR[k][0],'stroke="none"'),
 alma:k=>P('M50 6q8 16 22 28 16 18 6 38-10 20-30 20t-30-18q-8-20 6-36 2 10 8 12-4-28 18-44z',R(k))+O(41,60,5,'#fff')+O(61,60,5,'#fff')+O(41,61,2.2,'#160b0b')+O(61,61,2.2,'#160b0b')+T('M42 74q9 7 18 0',COR[k][2],2.6),
 porongo:k=>T('M50 8q8-6 14 0',COR.mato[1],4)+P('M46 8h9l1 9q15 5 13 20-1 9-8 14 21 7 20 23-2 20-31 20t-31-20q-1-16 20-23-7-5-8-14-2-15 13-20z',R(k))+T('M38 50q12 6 24 0',COR.sangue[1],5)+T('M62 52q12 10 8 24',COR.sangue[1],3)+brilho(36,66,4,8),
 mascara:k=>P('M18 22q32-16 64 0 6 40-32 68-38-28-32-68z',G(k))+P('M28 44q10-9 18 2-10 8-18-2zM72 44q-10-9-18 2 10 8 18-2z','#150a08')+T('M26 34q12-9 22 2M74 34q-12-9-22 2M50 46v16M40 72q10 6 20 0',COR[k][2],3)+O(50,24,5,R('sangue')),
 amuleto:k=>T('M26 8q24 34 48 0',COR.sangue[1],4)+O(50,54,27,G(k))+O(50,54,10,'#1b1d20')+T('M30 54q6-18 20-18M70 54q-6 18-20 18',COR[k][0],2.4)+T('M46 82v14M54 82v14',COR.sangue[1],3.4),
 fita:k=>P('M14 30q24-22 44 0t28-4v20q-12 14-32-6t-40 10z',G(k))+P('M20 58q20-16 38 2t26-2l-4 22q-14 8-28-6t-28 4z',G(k)),
 caco:k=>P('M22 80l10-60 26 8 20 26-14 32z',G(k))+T('M32 20l12 34 34 0M44 54l-22 26M44 54l20 32',COR[k][0],1.8)}
const F_COR=[[/\bouro\b|dourad|opul[eê]|nonária|taiyi|cosmo|rel[uâ]mpago/,'ouro'],[/jade|ciano|aquát|guanyin|pinheiro|tigre de pedra/,'jade'],[/flamej|ardent|fogo|sam[aá]di|chama|yang|touro|carma|escarlate/,'fogo'],[/gelo|neve|gélid|pérola|resfri/,'gelo'],[/púrpura|violet|skandha|veneno|gentiana|miragem|envenen/,'roxo'],[/sangu|vermelh|coração|tâmara/,'sangue'],[/trovão|choque|qing|marít|mar\b|oceân/,'azul'],[/ferro|férre|ferre|wujin|aço|sombri|negr|quilóp/,'ferro'],[/pedra|osso|crânio|chifre|lança|presa|mão|algodão|antig|velho|carneiro/,'osso'],[/pera|alcaçuz|floreio|vinha|folha|mente/,'mato'],[/crepus|escurec|noite|aranha/,'noite'],[/lótus|flor|orquíd/,'rosa'],[/bronze|madeira|salgueiro|ginseng|fungo|cogumelo/,'pau']]
const F_FORMA=[[/^sapo|lang/,'sapo','mato'],[/^semente/,'semente','pau'],[/^pergaminho/,'pergaminho','sangue'],[/^talism/,'talisma','ouro'],[/^verme|bicho-da-seda/,'verme','osso'],[/^vinha/,'vinha','mato'],[/lótus de jade$|^lótus/,'lotus','rosa'],[/^pílulas|^grânulos?/,'pilulas','ferro'],[/^pílula|^medicamento/,'pilula','ouro'],[/^decoc|^remédio/,'frasco','mato'],[/^pó /,'po','fogo'],[/^infus|^vinho|^licor|^bebida|^romance|embriag|^orvalho|^essência|^bálsamo|^poente/,'jarro','pau'],[/crisânt/,'crisantemo','gelo'],[/campânula/,'sino','fogo'],[/^flor|orquíd|desabroch/,'flor','rosa'],[/ginseng/,'raiz','osso'],[/^gentiana|alcaçuz|brotos|plântulas|^folha/,'ervas','mato'],[/cabeça-de-macaco/,'juba','osso'],[/lingzhi/,'lingzhi','sangue'],[/cogumelo/,'cogumelo','fogo'],[/pérola/,'perola','gelo'],[/^pera|^fruta|caroço/,'pera','mato'],[/tâmara/,'tamara','sangue'],[/^minério/,'minerio','fogo'],[/cristal|ágata|gema/,'cristal','fogo'],[/de ouro$/,'ouro','ouro'],[/^mão/,'mao','ouro'],[/perna de aranha/,'pata','noite'],[/^chifre|garra|presa de/,'chifre','osso'],[/^olho/,'olho','fogo'],[/^coração/,'coracao','sangue'],[/^fio|^filament|^seda/,'fio','roxo'],[/^fita/,'fita','ouro'],[/ponta de lança/,'lanca','ferro'],[/osso|ossada/,'osso','osso'],[/cosmo|skandha|núcleo|radiân|orbe/,'orbe','ouro'],[/porongo/,'porongo','pau']]
const F_BASTAO=[[/marreta|urso/,'marreta','azul'],[/quilóp|quitina/,'centopeia','ferro'],[/presas|espinh|serpente|loong|bishui|rato/,'presas','jade'],[/lança/,'lanca','ferro'],[/argolas|jingu/,'aneis','ferro']]
function desenho(c){
 const n=c.nome.toLowerCase(); let f,k
 const acha=l=>{for(const r of l)if(r[0].test(n))return[f,k]=[r[1],r[2]]}
 if(c.tipo==6&&c.pos==5)acha(F_BASTAO)||([f,k]=['bastao','ferro'])
 else if(c.tipo==6&&c.pos==0)[f,k]=/coroa|chapéu/.test(n)?['coroa','ouro']:/leão/.test(n)?['leao','ouro']:/acessório|faixa|elmo/.test(n)?['touca','pau']:['mascara','ferro']
 else if(c.tipo==6&&c.pos==1)[f,k]=['robe','ferro']
 else if(c.tipo==6&&c.pos==2)[f,k]=/contas/.test(n)?["orbe","jade"]:/faixas/.test(n)?["faixas","osso"]:['braco','ferro']
 else if(c.tipo==6&&c.pos==3)[f,k]=/faixas/.test(n)?['faixas','osso']:['bota','ferro']
 else if(c.tipo==6&&c.pos==4)[f,k]=['porongo','pau']
 else if(c.tipo==6)[f,k]=/tigre/.test(n)?['tigre','jade']:/lanterna/.test(n)?['lanterna','fogo']:/pilar|tabuleta/.test(n)?['pilar','ferro']:/orbe|conta/.test(n)?['orbe','jade']:['amuleto','jade']
 else if(!acha(F_FORMA))[f,k]=c.tipo==18?['alma','azul']:['caco','ferro']
 const q=F_COR.find(r=>r[0].test(n)); if(q&&!/^(mao|aneis|juba|raiz)$/.test(f))k=q[1]
 return `<svg class="des" viewBox="0 0 100 100" stroke="#120b08" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">${DES[f](k)}</svg>`
}
