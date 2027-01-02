from vistas import T,pag
T["panel.html"]=pag('''<div class="pn">
<header class="pn-top"><div><h1>Hola, {{session.usuario}}</h1><p>Así va la ferretería hoy, {{fecha.strftime("%d/%m/%Y")}}.</p></div>
<nav class="pn-acc" aria-label="Accesos rápidos"><a class="btn pri" href="/">Nueva venta</a><a class="btn" href="/?cotizar=1">Cotizar</a><a class="btn" href="/producto">Nuevo producto</a><a class="btn" href="/movimientos">Registrar gasto o compra</a></nav></header>
<section class="pn-caja"><div class="pn-hoy"><span>Vendido hoy</span><b>{{hoyv|cop}}</b></div>
{% if session.rol=="admin" %}<div><span>Vendido este mes</span><b>{{mesv|cop}}</b></div><a href="/cuentas"><span>Te deben</span><b>{{cobrar|cop}}</b></a>{% endif %}
<div><span>Inventario al costo</span><b>{{valor|cop}}</b></div><div><span>Compras del mes</span><b>{{compras|cop}}</b></div></section>
<section class="hoja"><h2>Estado del inventario, {{total}} productos</h2>
<div class="pn-barra" aria-hidden="true">{% for n,c in [(bien,"ok"),(bajos,"bajo"),(agot,"cero")] %}<i class="{{c}}" style="flex:{{n}}"></i>{% endfor %}</div>
<p class="pn-ley"><span class="ok">{{bien}} disponibles</span><span class="bajo">{{bajos}} con stock bajo</span><span class="cero">{{agot}} agotados</span></p></section>
<div class="pn-dos">
{% if session.rol=="admin" %}<section class="hoja"><h2>Ventas de los últimos 14 días</h2><div class="pn-graf">{% for d,x in serie %}<div title="{{d.strftime("%d/%m")}}: {{x|cop}}"><i style="height:{{[x,0]|max/maxv*100}}%"></i><small>{{d.day}}</small></div>{% endfor %}</div>
{% if not serie|sum(attribute="1") %}<p>Todavía no hay ventas en estos días. <a href="/">Registra la primera</a>.</p>{% endif %}</section>{% endif %}
<section class="hoja t"><h2>Por reponer</h2><table>{% for p in reponer %}<tr><td><a href="/producto?id={{p.id}}">{{p.nombre}}</a><td class="d"><span class="sello {{'alerta' if p.stock<=0 else 'coti'}}">{{"Agotado" if p.stock<=0 else (p.stock|cant)~" "~p.unidad}}</span>{% else %}<tr><td>Todo tiene existencias suficientes.{% endfor %}</table></section>
<section class="hoja t"><h2>Últimas ventas</h2><table>{% for d in ultimas %}<tr><td><a href="/doc/{{d.id}}">{{d.cliente}}</a><br><small>{{d.fecha.strftime("%d/%m %H:%M")}}, {{d.pago}}</small><td class="d">{{d.total|cop}}{% else %}<tr><td>Aún no hay ventas.{% endfor %}</table></section>
<section class="hoja t"><h2>Más vendidos</h2><table>{% for n,q,s in top %}<tr><td>{{n}}<td class="d">{{q|cant}} vendidas<td class="d">quedan {{s|cant}}{% else %}<tr><td>Aquí verás qué se vende más.{% endfor %}</table></section></div></div>
<style>
.pn-top{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin-bottom:16px}.pn-top h1{margin:0}.pn-top p{margin:2px 0;color:var(--acero)}
.pn .pn-acc{all:unset;display:flex;gap:8px;flex-wrap:wrap}.pn .pn-acc a{margin:0}
.pn-caja{display:flex;flex-wrap:wrap;background:#000;color:#c9ccd2;border-radius:14px;border-bottom:8px solid transparent;border-image:repeating-linear-gradient(135deg,var(--amarillo) 0 14px,#000 14px 28px) 8;margin-bottom:16px}
.pn-caja>*{flex:1 1 170px;padding:20px;text-decoration:none}.pn-caja b{display:block;font:800 1.8rem 'Barlow Condensed',sans-serif;color:#fff;white-space:nowrap}
.pn-caja .pn-hoy{flex:2 1 260px}.pn-caja .pn-hoy b{font-size:3.4rem;color:var(--amarillo);line-height:1.1}
.pn-barra{display:flex;height:18px;border-radius:9px;overflow:hidden}.pn .ok{--c:#2e7d32}.pn .bajo{--c:#f7b500}.pn .cero{--c:#b3261e}.pn-barra i{background:var(--c)}
.pn-ley{display:flex;gap:18px;flex-wrap:wrap;margin:10px 0 0}.pn-ley span::before{content:"";display:inline-block;width:10px;height:10px;background:var(--c);margin-right:6px}
.pn-dos{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(420px,100%),1fr))}.pn-dos .hoja{margin:0}
.pn-graf{display:flex;gap:6px;height:180px;margin-bottom:22px}.pn-graf div{flex:1;display:flex;align-items:flex-end;position:relative;border-bottom:1px solid var(--linea)}.pn-graf i{width:100%;background:var(--amarillo);border-radius:4px 4px 0 0}.pn-graf small{position:absolute;bottom:-20px;width:100%;text-align:center}
</style>''')
T["cats.html"]=pag('''<h1>Categorías</h1><form method="post" class="hoja campos">@<label>Nombre<input name="nombre" required></label><label>Dentro de<select name="padre"><option value="">(principal)</option>{% for c,n in arbol %}<option value="{{c.id}}">{{"— "*n}}{{c.nombre}}</option>{% endfor %}</select></label><button class="pri">Crear categoría</button></form>
<div class="hoja">{% for c,n_ in arbol %}<details style="margin-left:{{n_*24}}px;padding:6px 0"><summary><a href="/productos?cat={{c.id}}">{{c.nombre}}</a> ({{n[c.id]}})</summary><form method="post" class="campos">@<input type="hidden" name="id" value="{{c.id}}"><input name="nombre" value="{{c.nombre}}" aria-label="Nombre"><select name="padre" aria-label="Dentro de"><option value="">(principal)</option>{% for x,m in arbol %}<option value="{{x.id}}" {{"selected" if x.id==c.padre_id}}>{{x.nombre}}</option>{% endfor %}</select><button>Guardar cambios</button><button name="borrar" value="1" onclick="return confirm('¿Eliminar? Sus productos suben de nivel.')">Eliminar</button></form></details>{% endfor %}</div>''')
T["prods.html"]=pag('''<h1>Productos</h1><p><a class="btn pri" href="/producto">Nuevo producto</a></p>
<details class="hoja"><summary>Importar Excel o CSV</summary><form method="post" action="/importar" enctype="multipart/form-data" class="campos">@<input type="file" name="archivo" accept=".csv,.xlsx" required><label>Margen si no hay precio (%)<input name="margen" value="30"></label><button>Importar</button></form></details>
<div class="hoja t"><table class="dt"><thead><tr><th>Código<th>Nombre<th data-f>Categoría<th>Stock<th>Costo<th>Precio<th>Margen %<th data-f>Estado</tr></thead><tbody>{% for p,f,c in filas %}<tr><td>{{p.codigo}}<td><a href="/producto?id={{p.id}}">{{p.nombre}}</a><td>{{c or "Sin categoría"}}<td class="d">{{p.stock|cant}}<td class="d">{{p.costo|cop}}<td class="d">{{p.precio|cop}}<td class="d">{{((p.precio-p.costo)/p.precio*100)|round|int if p.precio else 0}}<td>{% if f and f.activo=="inactivo" %}Inactivo{% elif p.stock<=0 %}<span class="sello alerta">Agotado</span>{% elif p.stock<=p.minimo %}<span class="sello coti">Stock bajo</span>{% else %}<span class="sello">Disponible</span>{% endif %}{% endfor %}</tbody></table></div>''')
T["prod.html"]=pag('''<h1>{{p.nombre if p else "Nuevo producto"}}</h1><form method="post" class="hoja">@
{% macro c(k,l,v,x="") %}<label>{{l}}<input name="{{k}}" value="{{v if v is not none else ''}}" {{x}}></label>{% endmacro %}
<fieldset><legend>Identificación</legend><div class="campos">{{c("codigo","Código interno",p.codigo if p,"required")}}{{c("barras","Código de barras",f.barras if f)}}{{c("nombre","Nombre",p.nombre if p,"required")}}{{c("descripcion","Descripción",f.descripcion if f)}}{{c("marca","Marca",f.marca if f)}}{{c("referencia","Referencia",f.referencia if f)}}</div></fieldset>
<fieldset><legend>Clasificación y proveedor</legend><div class="campos"><label>Categoría<select name="cat"><option value="">Sin categoría</option>{% for x,n in arbol %}<option value="{{x.id}}" {{"selected" if f and f.cat_id==x.id}}>{{"— "*n}}{{x.nombre}}</option>{% endfor %}</select></label>{{c("proveedor","Proveedor",f.proveedor if f)}}<label>Estado<select name="activo"><option>activo</option><option {{"selected" if f and f.activo=="inactivo"}}>inactivo</option></select></label></div></fieldset>
<fieldset><legend>Precios</legend><div class="campos">{{c("costo","Precio de compra",p.costo if p)}}{{c("precio","Precio de venta",p.precio if p)}}{{c("iva","IVA %",p.iva if p else 19)}}</div></fieldset>
<fieldset><legend>Existencias y bodega</legend><div class="campos">{% if p %}<label>Existencias<input disabled value="{{p.stock|cant}}"></label>{% else %}{{c("stock","Existencias",0)}}{% endif %}{{c("minimo","Stock mínimo",p.minimo if p else 0)}}{{c("maximo","Stock máximo",f.maximo if f else 0)}}<label>Unidad base<select name="unidad">{% for u in UM %}<option {{"selected" if p and p.unidad==u}}>{{u}}</option>{% endfor %}</select></label>{{c("conversiones","Conversiones (caja=100, docena=12)",f.conversiones if f)}}{{c("ubicacion","Ubicación en bodega",f.ubicacion if f)}}</div></fieldset>
<fieldset><legend>Foto</legend>{{c("foto","Enlace de la foto",f.foto if f)}}</fieldset><input type="hidden" name="seccion" value="{{p.seccion if p else 'General'}}">
{% if f and f.foto %}<img src="{{f.foto}}" alt="Foto del producto" style="max-width:200px">{% endif %}{% if f %}<p>Creado {{f.creado.strftime("%d/%m/%Y")}}, actualizado {{f.actualizado.strftime("%d/%m/%Y")}}</p>{% endif %}<button class="pri">Guardar producto</button></form>''')
import re
MENU="".join(f'<small>{g}</small>'+"".join(f'<a href="{u}" class="{{{{\'on\' if request.path==\'{u}\'}}}}">{n}</a>' for u,n in l) for g,l in [
 ("General",[("/panel","Panel")]),("Ventas",[("/","Vender"),("/cotizaciones","Cotizaciones"),("/historial","Historial de ventas"),("/devoluciones","Devoluciones"),("/cuentas","Cuentas por cobrar")]),
 ("Inventario",[("/productos","Productos"),("/categorias","Categorías")]),("Finanzas",[("/movimientos","Ingresos y egresos"),("/contabilidad","Contabilidad")])])
NAV='{% if session.ok %}<nav><b><img src="/static/logo.jpg" alt="Torniveloce SAS"></b>'+MENU+'<form method="post" action="/salir"><input type="hidden" name="csrf" value="{{session.csrf}}"><button>Cerrar sesión</button></form></nav>{% endif %}'
T["base.html"]=re.sub(r"\{% if session\.ok %\}<nav>.*?</nav>\{% endif %\}",lambda m:NAV,T["base.html"],count=1,flags=re.S)
T["base.html"]=T["base.html"]+'''<style>@media(min-width:851px){body>nav{position:fixed;inset:0 auto 0 0;width:210px;flex-direction:column;flex-wrap:nowrap;align-items:stretch;border:0}body>nav~main{margin-left:210px}}
.graf{display:flex;gap:4px;height:150px;margin-bottom:20px}.graf div{flex:1;display:flex;align-items:flex-end;position:relative}.graf i{flex:1;background:var(--amarillo)}.graf i+i{background:var(--tinta)}.graf small{position:absolute;bottom:-20px}.dos{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}th{cursor:pointer}nav small{opacity:.6;font-weight:600;padding:12px 14px 2px}nav form{margin-top:auto}fieldset{border:0;border-top:2px solid var(--linea);margin:0 0 12px;padding:8px 0}legend{font-weight:800;padding-right:10px}.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}@media(max-width:850px){nav small{display:none}}</style>
<script>document.querySelectorAll('table.dt').forEach(t=>{const B=t.tBodies[0],R=[...B.rows],E=(n,x)=>Object.assign(document.createElement(n),x),bar=E('div',{className:'campos'}),pie=E('div',{}),s=E('input',{placeholder:'Buscar'});let pg=0,F=[];bar.append(s);
[...t.tHead.rows[0].cells].forEach((h,i)=>{let asc;h.onclick=()=>{asc=!asc;const v=r=>r.cells[i].textContent.trim(),n=x=>+x.replace(/[$. ]/g,'').replace(',','.');R.sort((a,b)=>{let x=v(a),y=v(b),d=isNaN(n(x))||isNaN(n(y))?x.localeCompare(y):n(x)-n(y);return asc?d:-d});pg=0;ver()};
if('f' in h.dataset){const c=E('select',{});c.append(E('option',{value:'',textContent:h.textContent+': todos'}));[...new Set(R.map(r=>r.cells[i].textContent.trim()))].sort().forEach(x=>c.append(E('option',{textContent:x})));c.onchange=()=>{pg=0;ver()};F.push([i,c]);bar.append(c)}});
function ver(){const q=s.value.toLowerCase(),L=R.filter(r=>r.textContent.toLowerCase().includes(q)&&F.every(([i,c])=>!c.value||r.cells[i].textContent.trim()==c.value)),N=Math.ceil(L.length/25)||1;pg=Math.max(0,Math.min(pg,N-1));B.replaceChildren(...L.slice(pg*25,pg*25+25));
const b=(x,n,on)=>E('button',{type:'button',textContent:x,className:on?'pri':'',disabled:n<0||n>=N,onclick:()=>{pg=n;ver()}}),nums=[...Array(N).keys()].filter(n=>Math.abs(n-pg)<3),info=E('span',{textContent:`Mostrando ${L.length?pg*25+1:0} a ${Math.min(L.length,pg*25+25)} de ${L.length} registros`}),bs=E('div',{});bs.append(b('‹ Anterior',pg-1),...nums.map(n=>b(n+1,n,n==pg)),b('Siguiente ›',pg+1));pie.className='pager';pie.replaceChildren(info,bs)}
s.oninput=()=>{pg=0;ver()};t.before(bar);t.after(pie);ver()})</script>'''
T["base.html"]+='''<style>.plegar{position:absolute;top:10px;right:10px;z-index:5}
body.plegado>nav>:not(b){display:none}
@media(min-width:851px){.plegar{position:fixed;left:154px;right:auto}body.plegado>.plegar{left:10px}body.plegado>nav{display:none}body.plegado>nav~main{margin-left:0;padding-top:64px}body>nav{overflow-y:auto}}</style>
<script>(()=>{const n=document.querySelector('body>nav');if(!n)return;const b=document.createElement('button');b.type='button';b.className='plegar';b.textContent='☰';b.setAttribute('aria-label','Mostrar u ocultar el menú');
let p=innerWidth<851;try{const g=localStorage.getItem('menu');if(g&&innerWidth>=851)p=g==='1'}catch(e){}
const ver=()=>{document.body.classList.toggle('plegado',p);b.setAttribute('aria-expanded',!p)};
b.onclick=()=>{p=!p;try{localStorage.setItem('menu',p?'1':'0')}catch(e){}ver()};document.body.append(b);ver()})()</script>'''

T["base.html"]+='<style>body>nav b{background:#000;justify-content:center;padding:8px}body>nav b img{width:150px;max-width:100%}.marca .logo{width:min(320px,100%);border-radius:10px;background:#000}.fac .logo{display:block;width:200px;max-width:100%;margin-bottom:8px;border-radius:8px}@media print{.fac .logo{width:160px}}</style>'
# Factura y cotización
import os,json
EMP="".join("{%% set %s=%s %%}"%(k,json.dumps(os.getenv(v,d)).replace("@","\\u0040")) for k,v,d in [("emp","EMPRESA_NOMBRE","Torniveloce SAS"),("enit","EMPRESA_NIT","901594364-2"),("edir","EMPRESA_DIRECCION","Calle 36 # 44-32 Lc B-36, Centro Comercial Continental"),("etel","EMPRESA_TELEFONO","3218983616"),("mail","EMPRESA_CORREO","Torniveloce@gmail.com")])
T["doc.html"]=pag(EMP+'''{% set cot=d.tipo=="cotizacion" %}<article class="hoja fac">
<header><div><img class="logo" src="/static/logo.jpg" alt="Torniveloce SAS"><h1>{{emp}}</h1>{% if enit %}NIT {{enit}}<br>{% endif %}{% for x in [edir,etel,mail] if x %}{{x}}<br>{% endfor %}</div>
<div class="num-doc"><h2>{{"Cotización" if cot else "Comprobante de venta"}}</h2><b>{{"COT" if cot else "VTA"}}-{{"%06d"|format(d.id)}}</b><br>Fecha: {{d.fecha.strftime("%d/%m/%Y %H:%M")}}</div></header>
<section class="cli"><div><small>Cliente</small><b>{{d.cliente}}</b></div><div><small>NIT o cédula</small>{{d.nit or "No registrado"}}</div><div><small>{{"Validez" if cot else "Forma de pago"}}</small>{{dias_vigencia(d.id)~" día(s)" if cot else d.pago|capitalize}}</div></section>
<div class="t"><table><thead><tr><th>Código<th>Descripción<th class="d">Cant.<th>Unidad<th class="d">Valor unit.{% if d.iva %}<th class="d">IVA{% endif %}<th class="d">Valor</tr></thead><tbody>{% for l in d.lineas %}<tr><td>{{l.producto.codigo}}<td>{{l.producto.nombre}}<td class="d">{{l.cantidad|cant}}<td>{{l.producto.unidad}}<td class="d">{{l.precio|cop}}{% if d.iva %}<td class="d">{{l.iva|cant}} %{% endif %}<td class="d">{{(l.cantidad*l.precio)|cop}}{% endfor %}</tbody></table></div>
<table class="sumas"><tr><td>Subtotal<td class="d">{{d.subtotal|cop}}{% if d.iva %}<tr><td>IVA<td class="d">{{d.iva|cop}}{% endif %}{% if d.retencion %}<tr><td>Retención<td class="d">-{{d.retencion|cop}}{% endif %}{% if d.rete_ica %}<tr><td>Retención ICA<td class="d">-{{d.rete_ica|cop}}{% endif %}<tr class="gran"><td>Total<td class="d">{{d.total|cop}}</table>
{% set g=namespace(v=0) %}{% for l in d.lineas %}{% set g.v=g.v+(l.cantidad*l.precio)|round|int %}{% endfor %}{% if d.iva and g.v==d.subtotal+d.iva %}<p class="nota">Los valores por producto incluyen IVA.</p>{% endif %}<p class="nota">{{"Precios sujetos a disponibilidad de inventario al momento de la compra." if cot else "Gracias por su compra. Este comprobante no reemplaza la factura electrónica de venta."}}</p>
<div class="firmas"><span>{{"Elaborado por" if cot else "Entregado por"}}</span><span>{{"Aceptado por el cliente" if cot else "Recibido por"}}</span></div></article>
<p class="recibo no"><button class="pri" onclick="print()">Imprimir o guardar PDF</button> <a class="btn" href="/">Nueva venta</a></p>
{% if d.cliente!="Consumidor final" %}{% if cliente_de(d) %}<p class="recibo no">Cliente guardado. <a href="/clientes">Ver clientes</a></p>{% else %}<form method="post" action="/clientes" class="recibo campos no">@<input type="hidden" name="nombre" value="{{d.cliente}}"><input type="hidden" name="nit" value="{{d.nit or ''}}"><input type="hidden" name="volver" value="/doc/{{d.id}}"><label>Celular (opcional)<input name="telefono" inputmode="tel"></label><button>Guardar cliente</button></form>{% endif %}{% endif %}
{% if cot and d.estado=="abierta" %}<div class="recibo no"><button type="button" onclick="conv.showModal()">Convertir en venta</button></div>
<dialog id="conv" class="no" aria-labelledby="conv-t" style="border:0;border-radius:12px;padding:24px;width:min(380px,92vw)"><form method="post" action="/doc/{{d.id}}/facturar">@
<h2 id="conv-t">¿Convertir en venta?</h2><p>{{d.cliente}}, total <b>{{d.total|cop}}</b>. Se descontarán los productos del inventario.</p>
<label>Forma de pago<select name="pago">{% for k,n in [("efectivo","Efectivo"),("transferencia","Transferencia"),("credito","Crédito")] %}<option value="{{k}}" {{"selected" if d.pago==k}}>{{n}}</option>{% endfor %}</select></label>
<p style="display:flex;gap:8px;justify-content:flex-end"><button type="button" onclick="conv.close()">Cancelar</button><button class="pri">Confirmar venta</button></p></form></dialog>{% endif %}
<form class="recibo no" method="post" action="/doc/{{d.id}}/borrar" onsubmit="return confirm('¿Borrar este documento? No se puede deshacer.{% if not cot %} Los productos vuelven al inventario.{% endif %}')">@<p><button>Borrar {{"cotización" if cot else "venta"}}</button></p></form>''')
T["base.html"]+='''<style>.fac{max-width:820px;margin:0 auto 16px;padding:32px;border-top:8px solid var(--tinta)}.fac header{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;border-bottom:3px solid var(--amarillo);padding-bottom:14px}.fac h1{margin:0 0 4px}.num-doc{text-align:right}.num-doc h2{margin:0}
.cli{display:grid;grid-template-columns:2fr 1fr 1fr;gap:12px;margin:18px 0}.cli small{display:block;color:var(--acero)}.fac thead th{background:var(--tinta);color:#fff}.fac .sumas{width:min(300px,100%);margin:14px 0 0 auto}.gran td{font-size:1.4rem;font-weight:800;border-top:3px solid var(--tinta)}.nota{font-size:.9rem;color:var(--acero)}.firmas{display:flex;gap:40px;margin-top:60px}.firmas span{flex:1;border-top:1px solid var(--tinta);padding-top:6px;text-align:center}
@media print{@page{margin:12mm}.plegar{display:none}body>nav~main,body.plegado>nav~main{margin:0;padding:0}main{max-width:none}.fac{padding:0;border:0;font-size:12px}.fac thead th,.fac header{-webkit-print-color-adjust:exact;print-color-adjust:exact}.fac tr{break-inside:avoid}}</style>'''

# Diseño moderno: barra superior, menú con iconos y tabla de productos
T["prods.html"]=pag("""<div class="cab"><h1>Listado de productos</h1><a class="btn pri" href="/producto">＋ Nuevo</a></div>
<details class="hoja"><summary>Importar Excel o CSV</summary><form method="post" action="/importar" enctype="multipart/form-data" class="campos">@<input type="file" name="archivo" accept=".csv,.xlsx" required><label>Margen si no hay precio (%)<input name="margen" value="30"></label><button>Importar</button></form></details>
<div class="hoja t"><table class="dt zebra"><thead><tr><th>Código<th>Imagen<th>Producto<th data-f>Categoría<th>Stock<th>Costo<th>Precio<th>Margen %<th data-f>Estado<th>Acciones</tr></thead><tbody>{% for p,f,c in filas %}<tr><td>{{p.codigo}}<td>{% if f and f.foto %}<img class="mini" src="{{f.foto}}" alt="" loading="lazy">{% else %}<span class="mini">{{p.nombre[:1]}}</span>{% endif %}<td><b>{{p.nombre}}</b><td>{{c or "Sin categoría"}}<td class="d">{{p.stock|cant}}<td class="d">{{p.costo|cop}}<td class="d">{{p.precio|cop}}<td class="d">{{((p.precio-p.costo)/p.precio*100)|round|int if p.precio else 0}}<td>{% if f and f.activo=="inactivo" %}<span class="sello coti">Inactivo</span>{% elif p.stock<=0 %}<span class="sello alerta">Agotado</span>{% elif p.stock<=p.minimo %}<span class="sello coti">Stock bajo</span>{% else %}<span class="sello">Disponible</span>{% endif %}<td><a class="btn" href="/producto?id={{p.id}}">Editar</a>{% endfor %}</tbody></table></div>""")
T["base.html"]+="""<style>
body{background:#eef1f4}main,body>nav~main{max-width:none;margin:0 0 0 230px;padding:80px 20px 20px}
body>nav{position:fixed;inset:0 auto 0 0;width:230px;display:flex;flex-direction:column;flex-wrap:nowrap;align-items:stretch;gap:2px;padding:0 0 12px;border:0;overflow-y:auto;z-index:20}
body>nav b{margin:0;padding:0 18px;min-height:60px;display:flex;align-items:center;background:var(--amarillo);color:var(--tinta)}
nav small{cursor:pointer;display:flex;justify-content:space-between;padding:14px 18px 6px;text-transform:uppercase;font-size:.75rem}
nav a{display:flex;gap:12px;align-items:center;border-radius:0;padding:11px 18px;border-left:4px solid transparent}nav a svg{width:18px;height:18px;flex:none}
nav a.on{background:#26394b;color:#fff;border-left-color:var(--amarillo)}nav a[hidden]{display:none}nav form{padding:0 12px}nav form button{width:100%}
.barra{position:fixed;top:0;left:230px;right:0;height:60px;background:var(--amarillo);display:flex;align-items:center;justify-content:space-between;padding:0 16px;z-index:15;box-shadow:0 2px 8px #17243022}
.barra .plegar{position:static;background:transparent;border:0;font-size:1.4rem}.usuario{display:flex;gap:10px;align-items:center;font-weight:600}.usuario i{width:36px;height:36px;border-radius:50%;background:var(--tinta);color:#fff;display:grid;place-items:center;font-style:normal}
body.plegado>nav{display:none}body.plegado .barra{left:0}body.plegado>nav~main{margin-left:0;padding-top:80px}
.hoja,.kpis div{border:0;border-radius:6px;box-shadow:0 1px 4px #17243018}.hoja{border-top:3px solid var(--linea)}.kpis div{border-top:4px solid var(--amarillo)}
.kpis{grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}.cab{display:flex;justify-content:space-between;align-items:center;gap:12px}
.zebra tbody tr:nth-child(odd){background:#f8f9fb}.zebra tbody tr:hover{background:#fff6da}td .btn{padding:6px 12px;font-size:.9rem}
.mini{width:44px;height:44px;border-radius:6px;object-fit:cover;display:grid;place-items:center;background:var(--tinta);color:var(--amarillo);font-weight:800}
.sello{border-radius:20px;white-space:nowrap}.pager{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-top:12px}.pager button{padding:6px 12px;margin-left:-1px;border-radius:0}.pager button:disabled{opacity:.45}
@media(max-width:850px){main,body>nav~main{margin-left:0}.barra{left:0}}
@media print{.barra{display:none}main,body>nav~main,body.plegado>nav~main{margin:0;padding:0}}
</style>
<script>(()=>{const n=document.querySelector('body>nav'),p=document.querySelector('.plegar');if(!n||!p)return;
const I={'/panel':'M3 11l9-8 9 8v10H3z','/':'M3 4h3l3 12h10l2-8H7M10 20h0M18 20h0','/cotizaciones':'M6 3h9l4 4v14H6zM9 12h7M9 16h7','/historial':'M12 7v5l3 2M3 12a9 9 0 1 0 9-9 9 9 0 0 0-9 9','/devoluciones':'M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3','/cuentas':'M3 6h18v12H3zM12 9a3 3 0 1 0 .1 0','/productos':'M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10','/categorias':'M3 3h8l10 10-8 8L3 11zM8 8h0','/movimientos':'M7 4v16M3 8l4-4 4 4M17 20V4M13 16l4 4 4-4','/contabilidad':'M5 3h14v18H5zM8 7h8M8 12h0M12 12h0M16 12h0M8 16h0M12 16h0M16 16h0','/reportes':'M4 20V10M10 20V4M16 20v-7M22 20H2','/usuarios':'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8M22 21v-2a4 4 0 0 0-3-4M16 3a4 4 0 0 1 0 8','/auditoria':'M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6zM9 12l2 2 4-4'};
n.querySelectorAll('a').forEach(a=>{const d=I[a.getAttribute('href')];if(d)a.insertAdjacentHTML('afterbegin',`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`)});
n.querySelectorAll('small').forEach(s=>{const f=document.createElement('span');f.textContent='▾';s.append(f);s.onclick=()=>{let e=s.nextElementSibling,o;while(e&&e.tagName==='A'){o=e.hidden=!e.hidden;e=e.nextElementSibling}f.textContent=o?'▸':'▾'}});
const bar=document.createElement('div');bar.className='barra';const u=document.createElement('div');u.className='usuario';u.innerHTML='Administrador <i>A</i>';bar.append(p,u);document.body.append(bar)})()</script>"""

# Logo del menu: va de ultimo para que mande sobre los estilos anteriores
T["base.html"]+='<style>body>nav b{flex:none;height:auto;background:#000;justify-content:center;padding:10px}body>nav b img{display:block;width:140px;height:auto}</style>'

# Menu en celular: boton para cerrar y cierre al tocar afuera
T["base.html"]+='''<style>.cerrar,.fondo{display:none}
@media screen and (max-width:850px){body>nav{top:0;width:min(270px,82vw);padding-bottom:calc(24px + env(safe-area-inset-bottom,0px))}body>nav b{position:relative}
.cerrar{display:block;position:absolute;top:6px;right:6px;width:44px;height:44px;padding:0;background:#fff;color:#000;border:0;border-radius:50%;font-size:1.3rem}
body:not(.plegado)>.fondo{display:block;position:fixed;inset:0;background:#0008;z-index:19}}</style>
<script>(()=>{const n=document.querySelector('body>nav'),p=document.querySelector('.plegar');if(!n||!p)return;
const cerrar=()=>{if(!document.body.classList.contains('plegado'))p.click()};
const x=Object.assign(document.createElement('button'),{type:'button',className:'cerrar',textContent:'✕',onclick:cerrar});x.setAttribute('aria-label','Cerrar menú');n.querySelector('b').append(x);
const f=Object.assign(document.createElement('div'),{className:'fondo',onclick:cerrar});document.body.append(f);
addEventListener('keydown',e=>{if(e.key==='Escape'&&innerWidth<851)cerrar()})})()</script>'''

# Acabado visual: va de ultimo
T["base.html"]+='''<style>
@media screen{
:root{--amarillo:#f7b500;--tinta:#16181d;--linea:#e2e4e8;--acero:#5b626d}
body{background:#f3f4f6;color:var(--tinta);font-variant-numeric:tabular-nums}
h1{font-size:2rem;margin:0 0 18px}h2{font-size:1.25rem}
body>nav{background:#000;scrollbar-width:thin;scrollbar-color:#333 #000}
body>nav b{border-bottom:3px solid var(--amarillo)}
nav small{color:#8b919b;opacity:1;text-transform:none;font-size:.85rem;padding:16px 20px 6px}
body>nav a{margin:1px 10px;padding:10px 12px;border:0;border-radius:8px;color:#d7dae0;font-weight:500;min-height:0}
body>nav a:hover{background:#1c1e23;color:#fff}
body>nav a.on{background:var(--amarillo);color:#000;font-weight:700}
nav form button{background:transparent;color:#fff;border:1px solid #3a3d44;border-radius:8px;margin-top:14px}
.barra{background:#fff;border-bottom:1px solid var(--linea);box-shadow:none}
.usuario i{background:var(--amarillo);color:#000;font-weight:800}
.hoja,.kpis div{background:#fff;border:1px solid var(--linea);border-radius:12px;box-shadow:none}
.hoja{padding:20px}
.kpis{gap:14px}.kpis div{padding:16px 18px;color:var(--acero);font-size:.95rem}
.kpis .num{display:block;color:var(--tinta);font-size:2rem;line-height:1.2;margin-top:4px}
.kpis div:first-child{background:#000;border-color:#000;color:#c9ccd2}.kpis div:first-child .num{color:var(--amarillo)}
input:not([type=checkbox]),select,textarea{border:1px solid #cfd3d9;border-radius:8px;background:#fff}
button,.btn{border-radius:8px;border:1px solid #cfd3d9;background:#fff;color:var(--tinta);font-weight:600;cursor:pointer}
button:hover:not(:disabled),.btn:hover{border-color:var(--tinta)}
button.pri,.btn.pri{background:var(--amarillo);border-color:var(--amarillo);color:#000}
button.pri:hover,.btn.pri:hover{background:#ffc62b}
form[action$="/borrar"] button,button[name=borrar]{color:#b42318;border-color:#f0c4bf}
form[action$="/borrar"] button:hover,button[name=borrar]:hover{background:#fef3f2;border-color:#b42318}
:focus-visible{outline:3px solid var(--amarillo);outline-offset:2px}
main table:not(.fac table):not(.sumas) th{background:#f7f8f9;color:var(--acero);font-size:.9rem;border-bottom:1px solid var(--linea)}
main td{border-bottom:1px solid #eef0f2}
main tbody tr:hover{background:#fff8e1}
.aviso{border-radius:10px}
body:has(.acceso){background:#000}
.acceso .marca{background:#000;color:#c9ccd2;text-align:center}
.marca .logo{width:min(380px,100%);display:block;margin:0 auto}
}</style>'''
T["base.html"]+='<style>@media screen{td.d{white-space:nowrap}.kpis{grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}.kpis .num{white-space:nowrap;font-size:1.7rem}}</style>'
T["base.html"]+='<style>@media screen{main .dt td,main .dt th{padding-left:7px;padding-right:7px}}</style>'

# Pantalla de venta
T["base.html"]+='''<style>@media screen{.v2{align-items:start}.v2 .prod.sin{opacity:.55;border-left-color:#b42318}
.v2 .linea{display:grid;grid-template-columns:1fr auto;gap:6px 8px;padding:10px 0;border-bottom:1px solid var(--linea)}
.v2 .linea>button{padding:2px 10px;color:#b42318}.v2 .ctl{grid-column:1/-1;display:flex;align-items:center;gap:6px}
.v2 .ctl button{width:38px;height:38px;padding:0;font-size:1.2rem}.v2 .ctl input{width:64px;text-align:center;margin:0}.v2 .ctl select{width:auto;margin:0}.v2 .valor{margin-left:auto;white-space:nowrap}
.v2 .aviso-stock{grid-column:1/-1;color:#b42318}.v2 .cab h2{margin:0}
.v2 .reten{background:#f7f8f9;border:1px solid var(--linea);border-radius:10px;padding:12px;margin:12px 0}.v2 .chk{display:flex;gap:8px;align-items:center;margin:0}.v2 .chk input{width:18px;height:18px;margin:0;flex:none}
.v2 #retcaja{margin-top:10px}.v2 #retinfo{margin:8px 0 0;font-weight:600}.v2 .resumen{width:100%}.v2 .total{align-items:center}
.v2 #cambio{font-size:1.3rem;font-weight:800;margin:6px 0}.v2 .acciones{display:grid;gap:8px;margin-top:12px}.v2 .acciones button{min-height:48px}
#ir{display:none}}
@media screen and (max-width:850px){ #ir:not([hidden]){display:block;position:fixed;left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom,0px));z-index:12;min-height:52px;background:#000;color:#f7b500;border:0}.v2{padding-bottom:70px}}</style>'''

# Al imprimir solo sale el documento
T["base.html"]+='<style>@media print{.fondo,.cerrar,#ir{display:none!important}body{background:#fff}}</style>'

# Evita registrar dos veces al pulsar repetido
T["base.html"]+='''<script>(()=>{let ya=false;document.addEventListener('submit',e=>{if(e.defaultPrevented||e.target.method!=='post'||e.target.id==='f')return;if(ya)e.preventDefault();ya=true});addEventListener('pageshow',()=>{ya=false})})()</script>'''
