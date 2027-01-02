"""Cierre de caja, proveedores y pedidos, WhatsApp y cambio de precios."""
from vistas import T,pag

def montar_mas(g):
    app,db,Doc,P,req,ses,red,rt,flash,pesos,num,cop,Mov,As=[g[k] for k in ("app","db","Doc","Producto","request","session","redirect","render_template","flash","pesos","num","cop","Mov","Asiento")]
    C,I,S=db.Column,db.Integer,db.String
    class Cierre(db.Model):
        id=C(I,primary_key=True); fecha=C(db.DateTime,default=g["ahora"]); usuario=C(S(40)); base=C(I); esperado=C(I); contado=C(I); nota=C(S(200))
    class Proveedor(db.Model):
        id=C(I,primary_key=True); nombre=C(S(100),nullable=False); nit=C(S(30)); telefono=C(S(30))
    class CtaProv(db.Model):  # positivo: le debemos; negativo: pago
        id=C(I,primary_key=True); fecha=C(db.DateTime,default=g["ahora"]); prov_id=C(I,index=True); valor=C(I); concepto=C(S(200))
    class Vigencia(db.Model):
        doc_id=C(I,primary_key=True); dias=C(I)
    def dias_vigencia(i):
        x=db.session.get(Vigencia,i); return x.dias if x else 15
    def guardar_vigencia(i,texto):
        n=num(texto or 15)
        if n!=int(n) or not 1<=n<=365: raise ValueError("La vigencia debe ser un número de días entre 1 y 365")
        db.session.merge(Vigencia(doc_id=i,dias=int(n)))
    g["guardar_vigencia"]=guardar_vigencia; g["dias_vigencia"]=dias_vigencia
    app.jinja_env.globals["dias_vigencia"]=dias_vigencia
    class Cliente(db.Model):
        id=C(I,primary_key=True); nombre=C(S(120),nullable=False); nit=C(S(30)); telefono=C(S(30)); direccion=C(S(150))
    def limpio(x,n): return (x or "").strip()[:n]
    def buscar(nombre,nit):
        if nit:
            c=Cliente.query.filter(Cliente.nit==nit).first()
            if c: return c
        return next((c for c in Cliente.query if c.nombre.casefold()==nombre.casefold() and (not nit or not c.nit)),None)
    def guardar_cliente(nombre,nit,telefono="",direccion=""):
        nombre,nit=limpio(nombre,120),limpio(nit,30)
        if not nombre or nombre.casefold()=="consumidor final": raise ValueError("Para guardar el cliente escribe su nombre")
        c=buscar(nombre,nit)
        if not c: c=Cliente(nombre=nombre); db.session.add(c)
        # solo completa o actualiza lo que venga escrito
        for k,v in (("nit",nit),("telefono",limpio(telefono,30)),("direccion",limpio(direccion,150))):
            if v: setattr(c,k,v)
        return c
    g["guardar_cliente"]=guardar_cliente
    app.jinja_env.globals["lista_clientes"]=lambda:Cliente.query.order_by(Cliente.nombre).all()
    app.jinja_env.globals["cliente_de"]=lambda d:buscar(d.cliente,d.nit or "")

    @app.route("/clientes",methods=["GET","POST"])
    def clientes_guardados():
        if req.method=="POST":
            f=req.form
            if f.get("borrar"):
                if ses.get("rol")!="admin": raise ValueError("Solo el administrador puede borrar clientes")
                c=db.session.get(Cliente,int(f["borrar"]))
                if c: db.session.delete(c)
                flash("Cliente borrado")
            elif f.get("id"):
                c=db.get_or_404(Cliente,int(f["id"]))
                if not limpio(f.get("nombre"),120): raise ValueError("El nombre no puede quedar vacío")
                for k,n in (("nombre",120),("nit",30),("telefono",30),("direccion",150)): setattr(c,k,limpio(f.get(k),n))
                flash("Cliente actualizado")
            else:
                guardar_cliente(f.get("nombre"),f.get("nit"),f.get("telefono"),f.get("direccion")); flash("Cliente guardado")
            db.session.commit()
            destino=f.get("volver","")
            return red(destino if destino.startswith("/doc/") else "/clientes")
        compras={}
        for d in Doc.query.filter_by(tipo="venta"):
            k=d.cliente.casefold(); n,t=compras.get(k,(0,0)); compras[k]=(n+1,t+d.total)
        return rt("clientes.html",clientes=Cliente.query.order_by(Cliente.nombre).all(),compras=compras)

    def modelo(n): return next(m.class_ for m in db.Model.registry.mappers if m.class_.__name__==n)
    def debe(i): return db.session.query(db.func.coalesce(db.func.sum(CtaProv.valor),0)).filter(CtaProv.prov_id==i).scalar()
    def ctaprov(f,tipo,medio,valor,total):
        i=f.get("proveedor_id",type=int)
        if not i or not (tipo=="pago" or medio=="credito" and tipo in ("compra","gasto")): return
        if not db.session.get(Proveedor,i,with_for_update=True): raise ValueError("Ese proveedor no existe")
        if tipo=="pago" and valor>debe(i): raise ValueError(f"A ese proveedor solo le debes {cop(debe(i))}")
        db.session.add(CtaProv(prov_id=i,valor=-valor if tipo=="pago" else total,concepto=f["concepto"][:200]))
    g["ctaprov"]=ctaprov
    app.jinja_env.globals["lista_prov"]=lambda:Proveedor.query.order_by(Proveedor.nombre).all()

    @app.route("/caja",methods=["GET","POST"])
    def caja():
        hoy=g["ahora"]().replace(hour=0,minute=0,second=0,microsecond=0); grupos={}
        # sale de la contabilidad: todo lo que movió la cuenta Caja hoy
        for concepto,d,c in db.session.query(As.concepto,Mov.debito,Mov.credito).join(Mov,Mov.asiento_id==As.id).filter(Mov.cuenta=="1105",As.fecha>=hoy):
            k={"Venta":"Ventas en efectivo","Abono":"Abonos de clientes","Gasto":"Gastos","Compra":"Compras","Pago":"Pagos a proveedores","Ingreso":"Otros ingresos","Nota":"Devoluciones y notas"}.get(concepto.split()[0].rstrip(":"),"Otros")
            grupos[k]=grupos.get(k,0)+d-c
        neto=sum(grupos.values())
        if req.method=="POST":
            f=req.form
            if not f.get("contado","").strip(): raise ValueError("Escribe cuánto dinero contaste")
            base=round(pesos(f.get("base") or 0)); contado=round(pesos(f["contado"]))
            db.session.add(Cierre(usuario=ses.get("usuario"),base=base,contado=contado,esperado=base+neto,nota=f.get("nota","")[:200]))
            db.session.commit(); dif=contado-base-neto
            flash("Caja cuadrada" if not dif else f"{'Sobran' if dif>0 else 'Faltan'} {cop(abs(dif))}"); return red("/caja")
        q=Cierre.query if ses.get("rol")=="admin" else Cierre.query.filter_by(usuario=ses.get("usuario"))
        return rt("caja.html",grupos=grupos,neto=neto,cierres=q.order_by(Cierre.id.desc()).limit(30).all())

    @app.route("/proveedores",methods=["GET","POST"])
    def proveedores():
        if req.method=="POST":
            f=req.form; n=f.get("nombre","").strip()
            if not n: raise ValueError("Escribe el nombre del proveedor")
            db.session.add(Proveedor(nombre=n,nit=f.get("nit"),telefono=f.get("telefono"))); db.session.commit(); return red("/proveedores")
        F=modelo("Ficha"); provs=Proveedor.query.order_by(Proveedor.nombre).all()
        tel={p.nombre.strip().casefold():p.telefono for p in provs}; pedidos={}
        for p,f in db.session.query(P,F).outerjoin(F,F.producto_id==P.id).filter(P.stock<=P.minimo).order_by(P.nombre):
            if f and f.activo=="inactivo": continue
            falta=max((f.maximo if f else 0) or 0,(p.minimo or 0)*2,1)-p.stock
            pedidos.setdefault((f.proveedor if f else "") or "Sin proveedor asignado",[]).append(f"- {falta:g} {p.unidad} {p.nombre} ({p.codigo})")
        saldos={p.id:debe(p.id) for p in provs}
        return rt("prov.html",provs=provs,saldos=saldos,otros=-g["saldo"]("2205")-sum(saldos.values()),
            pedidos=[(n,"Hola, quiero hacer este pedido:\n"+"\n".join(l),tel.get(n.strip().casefold()),len(l)) for n,l in sorted(pedidos.items())])

    @app.route("/precios",methods=["GET","POST"])
    def precios():
        F,Cat=modelo("Ficha"),modelo("Cat"); v=req.values; filas=[]
        cats=Cat.query.order_by(Cat.nombre).all()
        def hijos(i): return [i]+[x for c in cats if c.padre_id==i for x in hijos(c.id)]
        if v.get("pct"):
            try: pct=float(v["pct"].replace(",","."))
            except ValueError: raise ValueError("Porcentaje no válido")
            if not -90<=pct<=500 or not pct: raise ValueError("El porcentaje debe estar entre -90 y 500, sin ser 0")
            r=max(1,v.get("redondeo",1,type=int)); q=P.query.filter(P.precio>0)
            if v.get("cat"): q=q.join(F,F.producto_id==P.id).filter(F.cat_id.in_(hijos(int(v["cat"]))))
            filas=[(p,max(r,int(p.precio*(1+pct/100)/r+.5)*r)) for p in q.order_by(P.nombre)]
            if req.method=="POST":
                for p,n in filas: p.precio=n
                db.session.commit(); flash(f"{len(filas)} precios actualizados"); return red("/precios")
        return rt("precios.html",cats=cats,filas=filas,v=v)

    def mensaje(d):
        l="\n".join(f"- {g['cant'](x.cantidad)} {x.producto.unidad} {x.producto.nombre}: {cop(x.cantidad*x.precio)}" for x in d.lineas)
        extra=(f"\nIVA: {cop(d.iva)}" if d.iva else "")+(f"\nRetención: -{cop(d.retencion)}" if d.retencion else "")+(f"\nRetención ICA: -{cop(d.rete_ica)}" if d.rete_ica else "")
        return f"Hola {d.cliente}, esta es su cotización COT-{d.id:06d} de Torniveloce SAS:\n{l}\nSubtotal: {cop(d.subtotal)}{extra}\n*Total: {cop(d.total)}*\nVálida por {dias_vigencia(d.id)} día(s)."
    app.jinja_env.globals["mensaje"]=mensaje

def wa(texto,tel,boton):
    return ('<form action="https://web.whatsapp.com/send" target="whatsapp" class="campos no" onsubmit="let t=this.phone.value.replace(/\\D/g,\'\');this.phone.value=t.length==10?\'57\'+t:t">'
        f'<label>Celular<input name="phone" inputmode="tel" value="{tel}"></label>{texto}<button>{boton}</button></form>')

T["doc.html"]=T["doc.html"].replace('<dialog id="conv"','<div class="recibo no"><p><a class="btn" href="/doc/{{d.id}}/editar">Editar cotización</a></p>'
    +wa('<input type="hidden" name="text" value="{{mensaje(d)}}">','{{(cliente_de(d).telefono or "") if cliente_de(d) else ""}}',"Enviar por WhatsApp")+'</div><dialog id="conv"',1)
T["caja.html"]=pag('''<h1>Cierre de caja</h1><section class="hoja t"><h2>Efectivo de hoy</h2><table>{% for k,v in grupos.items() %}<tr><td>{{k}}<td class="d">{{v|cop}}{% else %}<tr><td>Hoy no se ha movido efectivo.{% endfor %}<tr><th>Total del día<th class="d">{{neto|cop}}</table></section>
<form method="post" class="hoja campos">@<label>Base inicial<input name="base" id="b" inputmode="numeric" value="0"></label><label>Dinero contado en el cajón<input name="contado" id="c" inputmode="numeric" required></label><label>Observación<input name="nota"></label><button class="pri">Cerrar caja</button><p id="r" aria-live="polite"></p></form>
<script>const n=e=>+e.value.replace(/[^0-9]/g,'');b.oninput=c.oninput=()=>{const x=n(b)+{{neto}};r.textContent='Debe haber $ '+x.toLocaleString('es-CO')+(c.value?'. Diferencia: $ '+(n(c)-x).toLocaleString('es-CO'):'')};b.oninput()</script>
<section class="hoja t"><h2>Cierres anteriores</h2><table><tr><th>Fecha<th>Quién<th class="d">Esperado<th class="d">Contado<th class="d">Diferencia<th>Observación{% for x in cierres %}<tr><td>{{x.fecha.strftime("%d/%m/%Y %H:%M")}}<td>{{x.usuario}}<td class="d">{{x.esperado|cop}}<td class="d">{{x.contado|cop}}<td class="d">{{(x.contado-x.esperado)|cop}}<td>{{x.nota}}{% endfor %}</table></section>''')
T["prov.html"]=pag('''<h1>Proveedores y pedidos</h1><form method="post" class="hoja campos">@<label>Nombre<input name="nombre" required></label><label>NIT<input name="nit"></label><label>Celular<input name="telefono"></label><button class="pri">Agregar proveedor</button></form>
<section class="hoja"><h2>Cuánto debes</h2>{% for p in provs %}<form method="post" action="/movimiento" class="campos">@<div><b>{{p.nombre}}</b><br>Debes {{saldos[p.id]|cop}}</div>{% if saldos[p.id]>0 %}<input type="hidden" name="tipo" value="pago"><input type="hidden" name="proveedor_id" value="{{p.id}}"><input type="hidden" name="concepto" value="{{p.nombre}}"><label>Valor a pagar<input name="valor" required></label><label>Forma<select name="pago"><option value="efectivo">Efectivo</option><option value="transferencia">Transferencia</option></select></label><button>Registrar pago</button>{% endif %}</form>{% else %}<p>Agrega tu primer proveedor.</p>{% endfor %}{% if otros>0 %}<p>Deuda sin proveedor asignado: {{otros|cop}}</p>{% endif %}</section>
<h2>Pedidos sugeridos</h2>{% for n,texto,tel,k in pedidos %}<details class="hoja"><summary>{{n}} ({{k}} productos)</summary>'''
    +wa('<label style="grid-column:1/-1">Pedido (puedes cambiarlo)<textarea name="text" rows="10" style="width:100%">{{texto}}</textarea></label>','{{tel or ""}}',"Enviar por WhatsApp")+'''</details>{% else %}<p class="hoja">No hay productos por reponer.</p>{% endfor %}''')
campos=lambda c: "".join(f'<label>{t}<input name="{k}" value="{{{{{c}.{k} or \'\' if {c} else \'\'}}}}"{" required" if k=="nombre" else ""}></label>' for k,t in [("nombre","Nombre"),("nit","NIT o cédula"),("telefono","Celular"),("direccion","Dirección")])
T["clientes.html"]=pag('''<h1>Clientes</h1><form method="post" class="hoja campos">@'''+campos("none")+'''<button class="pri">Guardar cliente</button></form>
<input type="search" aria-label="Buscar cliente" placeholder="Buscar por nombre, cédula o celular" oninput="document.querySelectorAll('.cli').forEach(e=>e.hidden=!e.dataset.b.includes(this.value.toLowerCase()))">
{% for c in clientes %}{% set h=compras.get(c.nombre.casefold(),(0,0)) %}<details class="hoja cli" data-b="{{(c.nombre~' '~(c.nit or '')~' '~(c.telefono or ''))|lower}}"><summary><b>{{c.nombre}}</b> {{c.nit or ""}} {{c.telefono or ""}}: {{h[0]}} compras, {{h[1]|cop}}</summary>
<form method="post" class="campos">@<input type="hidden" name="id" value="{{c.id}}">'''+campos("c")+'''<button>Guardar cambios</button></form>
{% if session.rol=="admin" %}<form method="post" onsubmit="return confirm('¿Borrar este cliente?')">@<input type="hidden" name="borrar" value="{{c.id}}"><button>Borrar</button></form>{% endif %}</details>{% else %}<p class="hoja">Todavía no hay clientes guardados.</p>{% endfor %}''')
T["base.html"]=T["base.html"].replace('<small>Finanzas</small>','<small>Clientes</small><a href="/clientes">Clientes</a><small>Finanzas</small>',1)
T["precios.html"]=pag('''<h1>Cambiar precios en grupo</h1><form class="hoja campos"><label>Categoría<select name="cat"><option value="">Todos los productos</option>{% for c in cats %}<option value="{{c.id}}" {{"selected" if v.get("cat")==c.id|string}}>{{c.nombre}}</option>{% endfor %}</select></label><label>Subir o bajar (%)<input name="pct" value="{{v.get('pct','')}}" placeholder="8 o -5" required></label><label>Redondear a<select name="redondeo">{% for x in [1,50,100] %}<option {{"selected" if v.get("redondeo")==x|string}}>{{x}}</option>{% endfor %}</select></label><button>Ver cómo quedan</button></form>
{% if filas %}<form method="post" class="hoja" onsubmit="return confirm('¿Cambiar {{filas|length}} precios?')">@{% for k in ["cat","pct","redondeo"] %}<input type="hidden" name="{{k}}" value="{{v.get(k,'')}}">{% endfor %}<button class="pri">Aplicar a {{filas|length}} productos</button></form><div class="hoja t"><table class="dt"><thead><tr><th>Producto<th>Precio actual<th>Precio nuevo</tr></thead><tbody>{% for p,n in filas %}<tr><td>{{p.nombre}}<td class="d">{{p.precio|cop}}<td class="d">{{n|cop}}{% endfor %}</tbody></table></div>{% elif v.get("pct") %}<p class="hoja">No hay productos con precio en esa categoría.</p>{% endif %}''')
m="".join(f'<a href="{u}" class="{{{{\'on\' if request.path==\'{u}\'}}}}">{n}</a>' for u,n in [("/proveedores","Proveedores y pedidos"),("/precios","Cambiar precios")])
T["base.html"]=T["base.html"].replace('<small>Finanzas</small>','{% if session.rol=="admin" %}'+m+'{% endif %}<small>Finanzas</small><a href="/caja">Cierre de caja</a>',1)
T["movimientos.html"]=T["movimientos.html"].replace('<label>Forma de pago','<label>Proveedor (a crédito o pago)<select name="proveedor_id"><option value="">Ninguno</option>{% for p in lista_prov() %}<option value="{{p.id}}">{{p.nombre}}</option>{% endfor %}</select></label><label>Forma de pago',1)
