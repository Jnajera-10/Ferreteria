ESTILO='''
:root{--tinta:#172430;--acero:#5d6b78;--fondo:#e9ecef;--hoja:#fff;--linea:#d5dbe1;--amarillo:#f7b500;--rojo:#b3261e}
*{box-sizing:border-box}body{font:16px/1.4 Barlow,system-ui,sans-serif;margin:0;background:var(--fondo);color:var(--tinta)}
a{color:inherit}h1,h2,.num{font-family:'Barlow Condensed',Barlow,sans-serif;font-variant-numeric:tabular-nums}
h1{font-size:2rem;margin:0 0 16px}h2{font-size:1.35rem;margin:0 0 12px}
nav{background:var(--tinta);color:#fff;display:flex;gap:4px;padding:10px 14px;flex-wrap:wrap;align-items:center}
nav b{font:800 1.5rem 'Barlow Condensed',sans-serif;margin-right:18px}
nav a{text-decoration:none;font-weight:600;padding:10px 14px;border-radius:6px}
nav a:hover{background:#26394b}nav a.on{background:var(--amarillo);color:var(--tinta)}
body>nav{border-bottom:6px solid transparent;border-image:repeating-linear-gradient(135deg,var(--amarillo) 0 12px,var(--tinta) 12px 24px) 6}
main{padding:20px;max-width:1240px;margin:auto}
.hoja{background:var(--hoja);border:1px solid var(--linea);border-radius:8px;padding:18px;margin-bottom:16px}
input,select,button,.btn{font:inherit;padding:10px 12px;border:1px solid #9ca8b3;border-radius:6px;background:#fff;color:var(--tinta)}
input,select{width:100%}input[type=checkbox]{width:auto}
:focus-visible{outline:3px solid #1769c2;outline-offset:1px}
button,.btn{cursor:pointer;font-weight:600;text-decoration:none;display:inline-block}
.pri{background:var(--amarillo);border-color:var(--amarillo);font-weight:800}
label{display:block;font-size:.9rem;color:var(--acero)}
.campos{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));align-items:end;margin-bottom:12px}
.pos{display:grid;gap:16px;grid-template-columns:minmax(0,1fr) 360px;align-items:start}
.grid{display:grid;gap:10px;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));margin-top:12px}
.prod{text-align:left;display:flex;flex-direction:column;gap:2px;border-left:5px solid var(--amarillo)}
.prod .num{font-size:1.4rem}.prod small{color:var(--acero)}.prod:disabled{opacity:.5;cursor:not-allowed}
.total{display:flex;justify-content:space-between;align-items:baseline;background:var(--tinta);color:#fff;padding:12px 16px;border-radius:6px;margin:12px 0}
.total .num{font-size:2.3rem;color:var(--amarillo)}
.item{display:grid;grid-template-columns:1fr 80px auto;gap:8px;align-items:center;border-bottom:1px dashed var(--linea);padding:8px 0}
.kpis{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:16px}.kpis div{flex:1;min-width:180px;background:var(--hoja);border-top:4px solid var(--tinta);padding:12px 16px}
.kpis .num{display:block;font-size:2rem}
.t{overflow-x:auto}table{width:100%;border-collapse:collapse}td,th{padding:10px 8px;border-bottom:1px solid var(--linea);text-align:left}
th{font-size:.9rem;color:var(--acero)}.d{text-align:right;font-variant-numeric:tabular-nums}
.sello{font-size:.85rem;font-weight:600;padding:2px 8px;border-radius:4px;background:#dcefdc}.alerta{background:#ffe1dc;color:var(--rojo)}.coti{background:#fff0bd}
.aviso{background:#fff0bd;border-left:6px solid var(--amarillo);padding:12px 16px;font-weight:600}
.corta{max-width:380px;margin:8vh auto}.recibo{max-width:720px;margin:auto}
summary{cursor:pointer;font-weight:600;font-size:1.1rem}details[open] summary{margin-bottom:12px}
.acceso{display:grid;grid-template-columns:1fr 1fr;max-width:820px;margin:10vh auto;background:var(--hoja);border-radius:12px;overflow:hidden;box-shadow:0 20px 50px #17243033}
.marca{background:var(--tinta);color:#fff;padding:48px 32px;display:flex;flex-direction:column;justify-content:flex-end;min-height:380px;border-bottom:14px solid var(--amarillo)}
.marca h1{font-size:3.4rem;line-height:1;margin:0;color:var(--amarillo)}
.acceso form{padding:48px 32px;display:flex;flex-direction:column;justify-content:center;gap:10px}
.acceso button{padding:14px}.ver{display:flex;gap:8px;align-items:center}
@media(max-width:650px){.acceso{grid-template-columns:1fr;margin:0 auto}.marca{min-height:180px;padding:24px}}
@media(max-width:850px){.pos{grid-template-columns:1fr}main{padding:12px}}
@media print{nav,form,button,.no{display:none!important}body{background:#fff}.hoja{border:0}}
'''
BASE='''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Torniveloce SAS</title><link rel="icon" href="/static/icono.png"><link href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;600;800&family=Barlow+Condensed:wght@600;800&display=swap" rel="stylesheet">
<style>'''+ESTILO+'''</style>
{% if session.ok %}<nav><b>Ferretería</b>{% for u,n in [("/","Vender"),("/cotizaciones","Cotizaciones"),("/inventario","Inventario"),("/historial","Ventas"),("/movimientos","Ingresos y egresos"),("/contabilidad","Contabilidad")] %}<a href="{{u}}" class="{{'on' if request.full_path.rstrip('?')==u or (u=='/movimientos' and request.path==u) or (u=='/cotizaciones' and request.args.get('cotizar'))}}">{{n}}</a>{% endfor %}</nav>{% endif %}
<main>{% for m in get_flashed_messages() %}<p class="aviso" role="status">{{m}}</p>{% endfor %}{% block c %}{% endblock %}</main>
<script>function buscar(i,sel){let q=i.value.toLowerCase();document.querySelectorAll(sel).forEach(e=>e.hidden=!e.textContent.toLowerCase().includes(q))}</script>'''
CSRF='<input type="hidden" name="csrf" value="{{session.csrf}}">'
def pag(c): return '{% extends "base.html" %}{% block c %}'+c.replace("@",CSRF)+'{% endblock %}'
PAGO='<select name="pago"><option value="efectivo">Efectivo</option><option value="transferencia">Transferencia</option><option value="credito">Crédito</option></select>'

VENTA='''<form method="post" action="/guardar" class="pos v2" id="f">@
<section class="hoja"><h1>{{"Editar cotización "~ed.id if ed else "Nueva cotización" if request.args.get("cotizar") else "Nueva venta"}}</h1>{% if ed %}<input type="hidden" name="editar" value="{{ed.id}}">{% endif %}
<input id="q" placeholder="Buscar por nombre o código (Enter agrega el primero)" autofocus aria-label="Buscar producto">
<div class="grid" id="g"></div><p id="mas"></p>
{% if not productos %}<p>Aún no hay productos. <a href="/producto">Crea el primero</a>.</p>{% endif %}</section>
<aside class="hoja" id="cuenta"><div class="cab"><h2>Cuenta</h2><button type="button" id="vaciar">Vaciar</button></div><div id="carro"></div>
<div class="campos"><label>Cliente<input name="cliente" placeholder="Consumidor final"></label><label>NIT o cédula<input name="nit"></label>
<label>Vigencia de cotización (días)<input name="vigencia" type="number" min="1" max="365" value="{{ed.dias if ed else 15}}"></label>
<label>Celular del cliente<input name="telefono" inputmode="tel"></label><label class="chk"><input type="checkbox" name="guardar_cliente" value="1"> Guardar este cliente</label>
<datalist id="clientes">{% for c in lista_clientes() %}<option value="{{c.nombre}}" data-nit="{{c.nit or ''}}" data-tel="{{c.telefono or ''}}">{% endfor %}</datalist>
<label>Forma de pago<select name="pago" id="pago"><option value="efectivo">Efectivo</option><option value="transferencia">Transferencia</option><option value="credito">Crédito</option></select></label>
<label>IVA<select name="modo_iva" id="modo"><option value="sumar">Sumar al precio</option><option value="incluido">Ya incluido en el precio</option><option value="no">Sin IVA</option></select></label></div>
<div class="reten"><label class="chk"><input type="checkbox" name="retiene" id="ret"> El cliente me hace retención en la fuente</label>
<div id="retcaja" hidden><label>Porcentaje que retiene (%)<input name="ret_pct" id="pct" inputmode="decimal" value="{{(ret_pct or 2.5)|cant}}"></label><p id="retinfo" aria-live="polite"></p></div></div>
<div class="reten"><label class="chk"><input type="checkbox" name="retiene_ica" id="reti"> El cliente me hace retención de ICA</label>
<div id="icacaja" hidden><label>Tarifa de ICA (por mil)<input name="ica_mil" id="mil" inputmode="decimal" value="{{ica_mil|cant if ica_mil else ''}}" placeholder="Ej.: 7 o 9,66"></label><p id="icainfo" aria-live="polite"></p></div></div>
<table class="resumen"><tr><td>Subtotal<td class="d" id="sub"><tr><td>IVA<td class="d" id="iva"><tr id="fret" hidden><td>Retención<td class="d" id="vret"><tr id="fica" hidden><td>Retención ICA<td class="d" id="vica"></table>
<div class="total"><span>Total a pagar</span><span class="num" id="tot">$ 0</span></div>
<div id="efectivo"><label>Efectivo recibido<input id="rec" inputmode="numeric" placeholder="Opcional, para calcular el cambio"></label><p id="cambio" aria-live="polite"></p></div>
<div class="acciones">{% if ed or request.args.get("cotizar") %}<button class="pri" name="tipo" value="cotizacion">Guardar cotización</button>{% else %}<button class="pri" name="tipo" value="venta">Registrar venta</button><button name="tipo" value="cotizacion">Guardar cotización</button>{% endif %}</div></aside>
<button type="button" id="ir" hidden></button></form>
<script>
const P=[{% for p in productos %}{c:{{p.codigo|tojson}},n:{{p.nombre|tojson}},p:{{p.precio}},i:{{p.iva}},s:{{p.stock}},u:{{p.unidad|tojson}},f:{{conv.get(p.id,{})|tojson}}},{% endfor %}];
const $=id=>document.getElementById(id),carro=$('carro'),q=$('q'),g=$('g'),COTIZA={{(true if ed or request.args.get("cotizar") else false)|tojson}},BASE={{ret_base}};
let C={},M={},total=0;
const prod=c=>P.find(x=>x.c===c),fx=c=>prod(c).f[M[c]]||1;
const num=v=>parseFloat(String(v).replace(',','.'))||0;
const cop=v=>'$ '+Math.round(v).toLocaleString('es-CO');
function el(tag,txt,cls){const e=document.createElement(tag);e.textContent=txt;if(cls)e.className=cls;return e}
function boton(txt,nombre,fn){const b=el('button',txt);b.type='button';b.setAttribute('aria-label',nombre);b.onclick=fn;return b}
function lista(){g.replaceChildren();const t=q.value.toLowerCase().trim();
 const L=P.filter(p=>(p.c+' '+p.n).toLowerCase().includes(t)).sort((a,b)=>(b.s>0)-(a.s>0));
 L.slice(0,60).forEach(p=>{const b=el('button','','prod'+(p.s>0?'':' sin'));b.type='button';
  b.append(el('strong',p.n),el('span',cop(p.p),'num'),el('small',p.c+' · '+(p.s>0?'quedan '+p.s+' '+p.u:'Agotado')));
  b.onclick=()=>{C[p.c]=num(C[p.c]||0)+1;pintar()};g.append(b)});
 $('mas').textContent=!L.length?'No se encontró ningún producto.':L.length>60?'Mostrando 60 de '+L.length+'. Escribe para buscar.':''}
function pintar(){carro.replaceChildren();
 for(const c in C){const p=prod(c),d=el('div','','linea'),h=el('input',''),k=el('input',''),um=el('select',''),ctl=el('div','','ctl');
  h.type='hidden';h.name='codigo';h.value=c;
  k.name='cantidad';k.value=C[c];k.inputMode='decimal';k.setAttribute('aria-label','Cantidad de '+p.n);k.oninput=()=>{C[c]=k.value;sumar()};
  um.name='um';[p.u,...Object.keys(p.f)].forEach(u=>um.append(el('option',u)));um.value=M[c]||p.u;um.onchange=()=>{M[c]=um.value;sumar()};
  const paso=n=>()=>{const v=Math.round((num(C[c])+n)*1000)/1000;if(v>0){C[c]=v;pintar()}};
  ctl.append(boton('−','Restar uno',paso(-1)),k,boton('+','Sumar uno',paso(1)),um,el('b','','valor'));
  d.append(el('strong',p.n),boton('✕','Quitar '+p.n,()=>{delete C[c];pintar()}),ctl,el('small','','aviso-stock'),h);d.dataset.c=c;carro.append(d)}
 if(!Object.keys(C).length)carro.append(el('p','Toca un producto para agregarlo.'));sumar()}
function sumar(){let s=0,i=0,n=0;const m=$('modo').value;
 carro.querySelectorAll('.linea').forEach(d=>{const c=d.dataset.c,p=prod(c),cant=num(C[c])*fx(c),b=Math.round(p.p*cant),t=m==='no'?0:p.i,base=m==='incluido'?Math.round(b/(1+t/100)):b,imp=m==='incluido'?b-base:Math.round(base*t/100);
  s+=base;i+=imp;n++;d.querySelector('.valor').textContent=cop(b);d.querySelector('.aviso-stock').textContent=cant>p.s+1e-9?'Solo hay '+p.s+' '+p.u+(COTIZA?'':'. No se podrá vender.'):''});
 const on=$('ret').checked,pct=num($('pct').value),aplica=on&&s>=BASE&&s>0,r=aplica?Math.round(s*pct/100):0;const oi=$('reti').checked,mil=num($('mil').value),ri=oi&&s>={{ica_base}}&&mil>0?Math.round(s*mil/1000):0;total=s+i-r-ri;
 $('icacaja').hidden=!oi;$('fica').hidden=!ri;$('vica').textContent='- '+cop(ri);
 $('icainfo').textContent=!oi?'':mil<=0?'Escribe la tarifa por mil.':s<{{ica_base}}?'No aplica: el subtotal no llega a la base de '+cop({{ica_base}})+'.':'Se descuentan '+cop(ri)+' (sobre el subtotal, sin IVA).';
 $('retcaja').hidden=!on;$('fret').hidden=!r;
 $('retinfo').textContent=!on?'':pct<=0?'Escribe el porcentaje para que se descuente.':pct>100?'No puede pasar de 100 %.':s<=0?'Agrega productos para calcularla.':s<BASE?'No aplica: el subtotal no llega a la base de '+cop(BASE)+'.':'El cliente descuenta '+cop(r)+' ('+pct.toLocaleString('es-CO')+' % del subtotal, sin IVA) y te paga '+cop(total)+'.';
 $('sub').textContent=cop(s);$('iva').textContent=cop(i);$('vret').textContent='- '+cop(r);$('tot').textContent=cop(total);
 $('ir').hidden=!n;$('ir').textContent='Ver cuenta ('+n+') · '+cop(total);
 cambio();sessionStorage.setItem('carro',JSON.stringify(C))}
function cambio(){const ef=$('pago').value==='efectivo',v=num($('rec').value.replace(/[.$ ]/g,''));$('efectivo').hidden=!ef||COTIZA;
 $('cambio').textContent=!v?'':v>=total?'Cambio: '+cop(v-total):'Faltan '+cop(total-v)}
q.oninput=lista;
$('f').addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target.tagName==='INPUT'){e.preventDefault();if(e.target===q){const b=g.firstElementChild;if(b){b.click();q.value='';lista()}}}});
let enviado=false;$('f').onsubmit=e=>{if(enviado)e.preventDefault();enviado=true};onpageshow=()=>{enviado=false};
$('reti').onchange=sumar;$('mil').oninput=sumar;$('ret').onchange=sumar;$('pct').oninput=sumar;$('rec').oninput=cambio;$('pago').onchange=cambio;
$('vaciar').onclick=()=>{C={};M={};pintar()};
$('ir').onclick=()=>$('cuenta').scrollIntoView({behavior:'smooth'});
if(document.querySelector('.aviso'))C=JSON.parse(sessionStorage.getItem('carro')||'{}');
for(const c in C)if(!prod(c))delete C[c];
const md=$('modo');try{md.value=localStorage.getItem('iva')||'sumar'}catch(e){}
md.onchange=()=>{try{localStorage.setItem('iva',md.value)}catch(e){}sumar()};
const ED={{ed|tojson}};
if(ED&&!document.querySelector('.aviso')){C=ED.carro;const e=$('f').elements;e.cliente.value=ED.cliente;e.nit.value=ED.nit;e.pago.value=ED.pago;md.value=ED.modo;if(ED.pct){$('ret').checked=true;$('pct').value=ED.pct}if(ED.mil){$('reti').checked=true;$('mil').value=ED.mil}}
lista();pintar();
const fc=$('f').elements;fc.cliente.setAttribute('list','clientes');
fc.cliente.addEventListener('input',()=>{const o=[...$('clientes').options].find(o=>o.value===fc.cliente.value);if(o){fc.nit.value=o.dataset.nit;fc.telefono.value=o.dataset.tel}});
</script>'''

DOC='''<div class="hoja recibo"><h1>{{"Cotización" if d.tipo=="cotizacion" else "Venta"}} N.º {{d.id}}</h1>
<p><strong>{{d.cliente}}</strong> {{d.nit}}<br>{{d.fecha.strftime("%d/%m/%Y %H:%M")}}{% if d.tipo=="venta" %}, pago: {{d.pago}}{% endif %}</p>
<div class="t"><table><tr><th>Producto<th class="d">Cantidad<th class="d">Precio<th class="d">Valor</tr>{% for l in d.lineas %}<tr><td>{{l.producto.nombre}}<td class="d">{{l.cantidad|cant}}<td class="d">{{l.precio|cop}}<td class="d">{{(l.cantidad*l.precio)|cop}}{% endfor %}</table></div>
<p class="d">Subtotal {{d.subtotal|cop}}<br>IVA {{d.iva|cop}}<br>Retención {{d.retencion|cop}}</p>
<div class="total"><span>Total</span><span class="num">{{d.total|cop}}</span></div>
<button onclick="print()">Imprimir o guardar PDF</button> <a class="btn no" href="/">Nueva venta</a>
{% if d.tipo=="cotizacion" %}<form method="post" action="/doc/{{d.id}}/facturar">@<p><button class="pri">Convertir en venta</button></p></form>{% endif %}</div>'''

HIST='''<h1>Caja de hoy</h1><div class="kpis"><div>Vendido hoy<span class="num">{{hoy.values()|sum|cop}}</span></div>{% for k,v in hoy.items() %}<div>{{k|capitalize}}<span class="num">{{v|cop}}</span></div>{% endfor %}</div>
<section class="hoja"><h2>Ventas</h2><input oninput="buscar(this,'tbody tr')" placeholder="Buscar por cliente, número o tipo" aria-label="Buscar documento">
<div class="t"><table><thead><tr><th>Documento<th>Fecha<th>Cliente<th class="d">Total<th></tr></thead><tbody>{% for d in docs %}<tr><td><a href="/doc/{{d.id}}"><span class="sello {{'coti' if d.tipo=='cotizacion'}}">{{'cotización' if d.tipo=='cotizacion' else 'venta'}}</span> {{d.id}}</a><td>{{d.fecha.strftime("%d/%m/%Y")}}<td>{{d.cliente}}<td class="d">{{d.total|cop}}<td><form method="post" action="/doc/{{d.id}}/borrar" onsubmit="return confirm('¿Borrar la venta {{d.id}}? Los productos vuelven al inventario. No se puede deshacer.')">@<button>Borrar</button></form>{% else %}<tr><td colspan="5">Todavía no hay ventas.{% endfor %}</tbody></table></div></section>'''

INV='''<h1>Inventario</h1><div class="kpis"><div>Productos<span class="num">{{grupos|sum(attribute='productos',start=[])|length}}</span></div>
<div>Secciones<span class="num">{{grupos|length}}</span></div><div>Por reponer<span class="num">{{grupos|sum(attribute='bajos')}}</span></div>
<div>Valor al costo<span class="num">{{grupos|sum(attribute='valor')|cop}}</span></div></div>
<section class="hoja"><div class="campos"><label>Buscar<input id="bq" placeholder="Nombre o código"></label>
<label>Sección<select id="bs"><option value="">Todas las secciones</option>{% for g in grupos %}<option value="{{loop.index}}">{{g.nombre}} ({{g.productos|length}})</option>{% endfor %}</select></label>
<label class="ver"><input type="checkbox" id="bb"> Solo por reponer</label></div></section>
{% for g in grupos %}<details class="hoja sec" data-s="{{loop.index}}" open><summary>{{g.nombre}} <span class="sello">{{g.productos|length}} productos</span>{% if g.bajos %} <span class="sello alerta">{{g.bajos}} por reponer</span>{% endif %} <span class="sello">{{g.valor|cop}} al costo</span></summary>
<div class="t"><table><thead><tr><th>Código<th>Nombre<th class="d">Stock<th class="d">Mínimo<th class="d">Costo<th class="d">Precio<th></tr></thead><tbody>{% for p in g.productos %}<tr data-b="{{1 if p.stock<=p.minimo else 0}}"><td>{{p.codigo}}<td>{{p.nombre}}<td class="d"><span class="sello {{'alerta' if p.stock<=p.minimo}}">{{p.stock|cant}} {{p.unidad}}</span><td class="d">{{p.minimo|cant}}<td class="d">{{p.costo|cop}}<td class="d">{{p.precio|cop}}
<td><button type="button" data-p="{{ {'codigo':p.codigo,'nombre':p.nombre,'seccion':p.seccion,'unidad':p.unidad,'costo':p.costo,'precio':p.precio,'iva':p.iva,'minimo':p.minimo}|tojson|forceescape }}" onclick="editar(this)">Editar</button>{% endfor %}</tbody></table></div></details>
{% else %}<p class="hoja">Aún no hay productos. Crea el primero o importa un CSV.</p>{% endfor %}<p class="hoja" id="nada" hidden>Ningún producto coincide con el filtro.</p>
<details class="hoja" id="ed"><summary>Crear o actualizar producto</summary><form method="post" id="fp">@<div class="campos">{% for n,t in [("codigo","Código"),("nombre","Nombre"),("seccion","Sección"),("unidad","Unidad"),("costo","Costo"),("precio","Precio sin IVA"),("iva","IVA %"),("stock","Stock inicial (solo nuevos)"),("minimo","Stock mínimo")] %}<label>{{t}}<input name="{{n}}" {{'required' if n in ["codigo","nombre"]}}></label>{% endfor %}</div><button class="pri">Guardar producto</button></form></details>
<details class="hoja"><summary>Importar desde CSV</summary><form method="post" enctype="multipart/form-data">@<div class="campos"><input type="file" name="csv" accept=".csv" required><button>Importar</button></div></form></details>
<datalist id="secs">{% for g in grupos %}<option value="{{g.nombre}}">{% endfor %}</datalist>
<script>document.getElementById('fp').elements.seccion.setAttribute('list','secs');
function filtrar(){let n=0,t=bq.value.toLowerCase();document.querySelectorAll('.sec').forEach(g=>{let v=0;g.querySelectorAll('tbody tr').forEach(r=>{
let ok=(r.cells[0].textContent+' '+r.cells[1].textContent).toLowerCase().includes(t)&&(!bb.checked||r.dataset.b==='1');r.hidden=!ok;if(ok)v++});
g.hidden=!v||(bs.value&&bs.value!==g.dataset.s);if(!g.hidden){n++;if(t||bb.checked||bs.value)g.open=true}});
document.getElementById('nada').hidden=n>0||!document.querySelector('.sec')}
bq.oninput=bs.onchange=bb.onchange=filtrar;
function editar(b){let f=document.getElementById('fp'),d=JSON.parse(b.dataset.p);f.reset();for(let k in d)f.elements[k].value=d[k];let e=document.getElementById('ed');e.open=true;e.scrollIntoView()}</script>'''

CONTA='''<h1>Contabilidad</h1><div class="kpis"><div>Utilidad acumulada<span class="num">{{utilidad|cop}}</span></div></div>
<section class="hoja"><h2>Balance de comprobación</h2><div class="t"><table><tr><th>Cuenta<th class="d">Débitos<th class="d">Créditos</tr>{% for c,d,h in saldos %}<tr><td>{{c}} {{cuentas[c]}}<td class="d">{{d|cop}}<td class="d">{{h|cop}}{% else %}<tr><td colspan="3">Sin movimientos todavía.{% endfor %}</table></div></section>
<details class="hoja"><summary>Libro diario</summary><div class="t"><table>{% for a in asientos %}<tr><th colspan="3">{{a.fecha.strftime("%d/%m/%Y")}} {{a.concepto}}{% for m in a.movs %}<tr><td>{{m.cuenta}} {{cuentas[m.cuenta]}}<td class="d">{{m.debito|cop}}<td class="d">{{m.credito|cop}}{% endfor %}{% endfor %}</table></div></details>
<details class="hoja"><summary>Retención en ventas</summary><form method="post">@<div class="campos"><label>Porcentaje<input name="ret_pct" value="{{ajuste('ret_pct')}}"></label><label>Base mínima<input name="ret_base" value="{{ajuste('ret_base')}}"></label><label>Retención ICA (por mil)<input name="ica_mil" value="{{ajuste('ica_mil')}}"></label><label>Base mínima ICA<input name="ica_base" value="{{ajuste('ica_base')}}"></label><button>Guardar retención</button></div></form></details>'''

COTI='''<h1>Cotizaciones</h1><p><a class="btn pri" href="/?cotizar=1">Nueva cotización</a></p>
<section class="hoja"><input oninput="buscar(this,'tbody tr')" placeholder="Buscar por cliente o número" aria-label="Buscar cotización">
<div class="t"><table><thead><tr><th>N.º<th>Fecha<th>Cliente<th class="d">Total<th></tr></thead><tbody>{% for d in docs %}<tr><td>{{d.id}}<td>{{d.fecha.strftime("%d/%m/%Y")}}<td>{{d.cliente}}<td class="d">{{d.total|cop}}<td><a class="btn" href="/doc/{{d.id}}">Abrir</a> <form method="post" action="/doc/{{d.id}}/borrar" style="display:inline" onsubmit="return confirm('¿Borrar la cotización {{d.id}}? No se puede deshacer.')">@<button>Borrar</button></form>{% else %}<tr><td colspan="5">No hay cotizaciones pendientes. Crea una con el botón Nueva cotización.{% endfor %}</tbody></table></div></section>'''

MOVS='''<h1>Ingresos y egresos</h1>
<form method="get" class="campos"><label>Mes<input type="month" name="mes" value="{{mes}}" onchange="this.form.submit()"></label></form>
<div class="kpis"><div>Ingresos<span class="num">{{ingresos|cop}}</span></div><div>Egresos<span class="num">{{egresos|cop}}</span></div><div>Diferencia<span class="num">{{(ingresos-egresos)|cop}}</span></div></div>
<section class="hoja"><h2>Registrar movimiento</h2><form method="post" action="/movimiento">@<div class="campos">
<label>Tipo<select name="tipo" id="tipo"><option value="gasto">Egreso: gasto</option><option value="compra">Egreso: compra de materiales</option><option value="ingreso">Ingreso</option></select></label>
<label>Concepto<input name="concepto" required placeholder="Ej.: arriendo, proveedor, flete"></label><label>Valor sin IVA<input name="valor" inputmode="numeric" required></label>
<label class="cp">Unidad de compra<select name="um"><option value="">Unidad base</option>{% for u in UM %}<option>{{u}}</option>{% endfor %}</select></label><label class="cp">Producto<select name="codigo"><option value="">Elige un producto</option>{% for p in productos %}<option value="{{p.codigo}}">{{p.nombre}} ({{p.codigo}})</option>{% endfor %}</select></label>
<label class="cp">Cantidad<input name="cantidad" inputmode="decimal"></label>
<label>Forma de pago'''+PAGO+'''</label><label>IVA en pesos<input name="iva" placeholder="Opcional"></label><label>Retención en pesos<input name="ret" placeholder="Opcional"></label><label>Retención ICA en pesos<input name="ica" placeholder="Opcional"></label></div>
<p>La compra de materiales suma al inventario. Si el producto no existe, <a href="/inventario">créalo primero</a> con stock en 0.</p><button class="pri">Registrar movimiento</button></form></section>
<section class="hoja"><h2>Movimientos del mes</h2><input oninput="buscar(this,'tbody tr')" placeholder="Buscar movimiento" aria-label="Buscar movimiento">
<div class="t"><table><thead><tr><th>Fecha<th>Tipo<th>Concepto<th>Pago<th class="d">Valor</tr></thead><tbody>{% for m in filas %}<tr><td>{{m.fecha.strftime("%d/%m/%Y")}}<td><span class="sello {{'alerta' if not m.entra}}">{{'Ingreso' if m.entra else 'Egreso'}}</span><td>{{m.concepto}}<td>{{m.medio}}<td class="d">{{m.valor|cop}}{% else %}<tr><td colspan="5">No hay movimientos en este mes.{% endfor %}</tbody></table></div></section>
<script>const tipo=document.getElementById('tipo');function ver(){document.querySelectorAll('.cp').forEach(e=>e.hidden=tipo.value!=='compra')}tipo.onchange=ver;ver()</script>'''

LOGIN='''<div class="acceso"><div class="marca"><img class="logo" src="/static/logo.jpg" alt="Torniveloce SAS"><p>Ventas, cotizaciones, inventario y contabilidad.</p></div>
<form method="post">@<h2>Ingresar al sistema</h2><label for="usuario">Usuario</label><input name="usuario" id="usuario" required autofocus autocomplete="username"><label for="clave">Contraseña</label><input type="password" name="clave" id="clave" required autocomplete="current-password">
<label class="ver"><input type="checkbox" onchange="clave.type=this.checked?'text':'password'"> Mostrar contraseña</label><button class="pri">Entrar</button></form></div>'''
T={"base.html":BASE,"login.html":pag(LOGIN),"venta.html":pag(VENTA),"doc.html":pag(DOC),
   "historial.html":pag(HIST),"cotizaciones.html":pag(COTI),"movimientos.html":pag(MOVS),"inventario.html":pag(INV),"conta.html":pag(CONTA)}
