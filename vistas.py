BASE='''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ferretería</title><link href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;600;800&display=swap" rel="stylesheet">
<style>body{font:16px Barlow,sans-serif;margin:0;background:#eef0f2;color:#1c2730}
nav{background:#1c2730;border-bottom:6px solid #f5b700;padding:12px;display:flex;gap:18px;flex-wrap:wrap}
nav a{color:#fff;text-decoration:none;font-weight:600}main{padding:16px;max-width:1000px;margin:auto}
input,select,button{font:inherit;padding:8px;margin:3px 0;border:1px solid #9aa5ad;border-radius:3px}
button{background:#f5b700;border-color:#f5b700;font-weight:800;cursor:pointer}
.t{overflow-x:auto}table{width:100%;border-collapse:collapse;background:#fff}td,th{padding:7px;border-bottom:1px solid #dde;text-align:left}
.bajo{background:#ffe1dc}.aviso{background:#fff3c4;padding:10px}@media print{nav,form,button{display:none}}</style>
{% if session.ok %}<nav><a href="/">Vender</a><a href="/inventario">Inventario</a><a href="/historial">Ventas y cotizaciones</a><a href="/contabilidad">Contabilidad</a></nav>{% endif %}
<main>{% for m in get_flashed_messages() %}<p class="aviso">{{m}}</p>{% endfor %}{% block c %}{% endblock %}</main>'''
CSRF='<input type="hidden" name="csrf" value="{{session.csrf}}">'
def pag(c): return '{% extends "base" %}{% block c %}'+c.replace("@",CSRF)+'{% endblock %}'
T={"base":BASE,
"login.html":pag('<h1>Ingresar</h1><form method="post">@<input type="password" name="clave" placeholder="Clave" required> <button>Entrar</button></form>'),
"venta.html":pag('''<h1>Nueva venta</h1><form method="post" action="/guardar">@
<datalist id="p">{% for p in productos %}<option value="{{p.codigo}}">{{p.nombre}}, {{p.precio|cop}}, quedan {{p.stock}} {{p.unidad}}</option>{% endfor %}</datalist>
<div id="l"><div><input name="codigo" list="p" placeholder="Código o nombre" autofocus> <input name="cantidad" value="1" size="6"></div></div>
<button type="button" onclick="let n=l.firstElementChild.cloneNode(true);n.children[0].value='';l.append(n)">Agregar línea</button>
<p><input name="cliente" placeholder="Cliente"> <input name="nit" placeholder="NIT o cédula">
<select name="pago"><option>efectivo</option><option>transferencia</option><option value="credito">crédito</option></select>
<label><input type="checkbox" name="retiene"> El cliente practica retención</label></p>
<button name="tipo" value="venta">Registrar venta</button> <button name="tipo" value="cotizacion">Guardar cotización</button></form>'''),
"doc.html":pag('''<h1>{{"Cotización" if d.tipo=="cotizacion" else "Venta"}} {{d.id}}</h1><p>{{d.cliente}} {{d.nit}}<br>{{d.fecha.strftime("%d/%m/%Y %H:%M")}}</p>
<div class="t"><table><tr><th>Producto<th>Cantidad<th>Precio<th>Valor</tr>{% for l in d.lineas %}<tr><td>{{l.producto.nombre}}<td>{{l.cantidad}}<td>{{l.precio|cop}}<td>{{(l.cantidad*l.precio)|cop}}{% endfor %}</table></div>
<p>Subtotal {{d.subtotal|cop}}<br>IVA {{d.iva|cop}}<br>Retención {{d.retencion|cop}}<br><b>Total {{d.total|cop}}</b></p>
<button onclick="print()">Imprimir o guardar PDF</button>
{% if d.tipo=="cotizacion" %}<form method="post" action="/doc/{{d.id}}/facturar">@<button>Convertir en venta</button></form>{% endif %}'''),
"historial.html":pag('''<h1>Caja de hoy</h1><p>{% for k,v in hoy.items() %}{{k|capitalize}}: <b>{{v|cop}}</b><br>{% else %}Sin ventas hoy.{% endfor %}</p>
<div class="t"><table>{% for d in docs %}<tr><td><a href="/doc/{{d.id}}">{{d.tipo}} {{d.id}}</a><td>{{d.fecha.strftime("%d/%m/%Y")}}<td>{{d.cliente}}<td>{{d.total|cop}}{% endfor %}</table></div>'''),
"inventario.html":pag('''<h1>Inventario</h1><p><a href="/inventario">Todo</a>{% for s in secciones %} | <a href="?s={{s|urlencode}}">{{s}}</a>{% endfor %}</p>
<div class="t"><table><tr><th>Código<th>Nombre<th>Sección<th>Stock<th>Precio</tr>{% for p in productos %}<tr class="{{'bajo' if p.stock<=p.minimo}}"><td>{{p.codigo}}<td>{{p.nombre}}<td>{{p.seccion}}<td>{{p.stock}} {{p.unidad}}<td>{{p.precio|cop}}{% endfor %}</table></div>
<h2>Crear o actualizar producto</h2><form method="post">@{% for n in ["codigo","nombre","seccion","unidad","costo","precio","iva","stock","minimo"] %}<input name="{{n}}" placeholder="{{n}}"> {% endfor %}<button>Guardar producto</button></form>
<h2>Importar CSV</h2><form method="post" enctype="multipart/form-data">@<input type="file" name="csv" accept=".csv" required> <button>Importar</button></form>'''),
"conta.html":pag('''<h1>Contabilidad</h1><p>Utilidad acumulada: <b>{{utilidad|cop}}</b></p>
<h2>Registrar compra o gasto</h2><form method="post" action="/movimiento">@<select name="tipo"><option>gasto</option><option>compra</option></select>
<input name="concepto" placeholder="Concepto y proveedor" required> <input name="valor" placeholder="Valor sin IVA" required> <input name="iva" placeholder="IVA en pesos"> <input name="ret" placeholder="Retención en pesos">
<input name="codigo" placeholder="Código (compra)"> <input name="cantidad" placeholder="Cantidad (compra)">
<select name="pago"><option>efectivo</option><option>transferencia</option><option value="credito">crédito</option></select> <button>Registrar</button></form>
<h2>Retención en ventas</h2><form method="post">@Porcentaje <input name="ret_pct" value="{{ajuste('ret_pct')}}" size="5"> Base mínima <input name="ret_base" value="{{ajuste('ret_base')}}"> <button>Guardar retención</button></form>
<h2>Balance de comprobación</h2><div class="t"><table><tr><th>Cuenta<th>Débitos<th>Créditos</tr>{% for c,d,h in saldos %}<tr><td>{{c}} {{cuentas[c]}}<td>{{d|cop}}<td>{{h|cop}}{% endfor %}</table></div>
<h2>Libro diario</h2><div class="t"><table>{% for a in asientos %}<tr><th colspan="3">{{a.fecha.strftime("%d/%m/%Y")}} {{a.concepto}}{% for m in a.movs %}<tr><td>{{m.cuenta}} {{cuentas[m.cuenta]}}<td>{{m.debito|cop}}<td>{{m.credito|cop}}{% endfor %}{% endfor %}</table></div>''')}
