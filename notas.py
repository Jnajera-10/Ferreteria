"""Notas crédito y débito sobre ventas."""
import json
from vistas import T,pag
from vistas_extra import EMP

def montar_notas(g):
    app,db,Doc,P,num=g["app"],g["db"],g["Doc"],g["Producto"],g["num"]; C,I,S=db.Column,db.Integer,db.String
    req,red,rt,MEDIOS=g["request"],g["redirect"],g["render_template"],g["MEDIOS"]
    class Nota(db.Model):
        id=C(I,primary_key=True); fecha=C(db.DateTime,default=g["ahora"]); doc_id=C(I,index=True); tipo=C(S(10)); motivo=C(S(200)); medio=C(S(20))
        subtotal=C(I); iva=C(I); retencion=C(I); total=C(I); detalle=C(db.Text); rete_ica=C(I,default=0)
    def notas_de(i): return Nota.query.filter_by(doc_id=i).order_by(Nota.id).all()
    def codigo(n): return ("NC-" if n.tipo=="credito" else "ND-")+"%06d"%Nota.query.filter(Nota.tipo==n.tipo,Nota.id<=n.id).count()
    app.jinja_env.globals.update(notas_de=notas_de,codigo_nota=codigo)
    def devueltas(i):
        r={}
        for n in notas_de(i):
            for x in json.loads(n.detalle or "[]"): r[x["linea"]]=r.get(x["linea"],0)+x["cant"]
        return r

    @app.route("/doc/<int:i>/nota",methods=["GET","POST"])
    def nota(i):
        d=db.session.get(Doc,i,with_for_update=True)
        if not d or d.tipo!="venta" or d.estado=="historico": raise ValueError("Las notas solo se hacen sobre ventas")
        ya=devueltas(i)
        if req.method=="GET": return rt("nota.html",d=d,ya=ya)
        f=req.form; tipo=f["tipo"]; motivo=f["motivo"].strip()[:200]; medio=f["medio"]
        if tipo not in ("credito","debito") or medio not in MEDIOS or not motivo: raise ValueError("Completa tipo, motivo y forma de pago")
        incluido=d.iva and sum(round(l.precio*l.cantidad) for l in d.lineas)==d.subtotal+d.iva
        sub=iva=costo=0; det=[]
        if tipo=="credito":
            for l in d.lineas:
                q=num(f.get(f"dev{l.id}") or 0)
                if not q: continue
                if q>l.cantidad-ya.get(l.id,0)+1e-9: raise ValueError(f"No puedes devolver más de lo vendido: {l.producto.nombre}")
                bruto=round(l.precio*q); base=round(bruto/(1+l.iva/100)) if incluido else bruto
                sub+=base; iva+=bruto-base if incluido else round(base*l.iva/100); costo+=round(l.costo*q)
                det.append(dict(linea=l.id,nombre=l.producto.nombre,cant=q,valor=base))
                db.session.execute(g["update"](P).where(P.id==l.producto_id).values(stock=g["redondo"](P.stock+q)))
                db.session.add(g["Kardex"](producto_id=l.producto_id,cantidad=q,valor=0))
        valor=round(g["pesos"](f.get("valor") or 0))
        if valor:
            tasa=num(f.get("tasa") or 0)
            if tasa>100: raise ValueError("Revisa el porcentaje de IVA")
            sub+=valor; iva+=round(valor*tasa/100)
        if sub<=0: raise ValueError("Indica cantidades a devolver o un valor")
        if tipo=="credito":
            saldo=d.subtotal+sum(n.subtotal if n.tipo=="debito" else -n.subtotal for n in notas_de(i))
            if sub>saldo+len(d.lineas): raise ValueError("La nota crédito supera el saldo de la venta")
        ret=round(d.retencion*sub/d.subtotal) if d.subtotal else 0; ica=round((d.rete_ica or 0)*sub/d.subtotal) if d.subtotal else 0; total=sub+iva-ret-ica
        if tipo=="credito" and medio!="credito":
            # solo se puede devolver en dinero lo que el cliente realmente ha pagado por esta venta
            pagado=(0 if d.pago=="credito" else d.total)+sum(a.valor for a in g["Abono"].query.filter_by(doc_id=i))
            pagado+=sum(x.total if x.tipo=="debito" else -x.total for x in notas_de(i) if x.medio!="credito")
            if total>(pagado+len(d.lineas) if pagado>0 else 0):
                raise ValueError(f"El cliente solo ha pagado {g['cop'](max(pagado,0))} de esta venta. Para descontar de su deuda elige Crédito")
        n=Nota(doc_id=i,tipo=tipo,motivo=motivo,medio=medio,subtotal=sub,iva=iva,retencion=ret,rete_ica=ica,total=total,detalle=json.dumps(det))
        db.session.add(n); db.session.flush()
        movs=[(MEDIOS[medio],total,0),("1355",ret,0),("135518",ica,0),("4135",0,sub),("2408",0,iva)]
        if tipo=="credito": movs=[(c,h,de) for c,de,h in movs]+[("1435",costo,0),("6135",0,costo)]
        g["asentar"](f"Nota {tipo} {codigo(n)} venta {i}",movs)
        db.session.commit(); return red(f"/nota/{n.id}")

    @app.route("/devoluciones")
    def devoluciones():
        ventas=[]
        for d in Doc.query.filter_by(tipo="venta").order_by(Doc.id.desc()).limit(200):
            ya=devueltas(d.id)
            if any(l.cantidad-ya.get(l.id,0)>1e-9 for l in d.lineas): ventas.append(d)
        hechas=[(n,json.loads(n.detalle or "[]")) for n in Nota.query.filter_by(tipo="credito").order_by(Nota.id.desc()).limit(200)]
        return rt("devoluciones.html",ventas=ventas,hechas=hechas)

    @app.route("/nota/<int:i>")
    def ver_nota(i):
        n=db.get_or_404(Nota,i); return rt("ver_nota.html",n=n,d=db.session.get(Doc,n.doc_id),det=json.loads(n.detalle or "[]"))

T["devoluciones.html"]=pag('''<h1>Devoluciones</h1>
<section class="hoja t"><h2>Hacer una devolución</h2><p>Busca la venta y pulsa Devolver.</p><table class="dt"><thead><tr><th>Venta<th>Fecha<th>Cliente<th>Productos<th>Total<th></tr></thead><tbody>{% for d in ventas %}<tr><td>{{d.id}}<td>{{d.fecha.strftime("%d/%m/%Y")}}<td>{{d.cliente}}<td>{% for l in d.lineas %}{{l.producto.nombre}}{{", " if not loop.last}}{% endfor %}<td class="d">{{d.total|cop}}<td><a class="btn" href="/doc/{{d.id}}/nota">Devolver</a>{% endfor %}</tbody></table>{% if not ventas %}<p>No hay ventas con productos por devolver.</p>{% endif %}</section>
<section class="hoja t"><h2>Devoluciones y descuentos hechos</h2><table class="dt"><thead><tr><th>Nota<th>Fecha<th>Venta<th>Productos devueltos<th>Motivo<th>Total</tr></thead><tbody>{% for n,det in hechas %}<tr><td><a href="/nota/{{n.id}}">{{codigo_nota(n)}}</a><td>{{n.fecha.strftime("%d/%m/%Y")}}<td><a href="/doc/{{n.doc_id}}">{{n.doc_id}}</a><td>{% for x in det %}{{x.cant|cant}} × {{x.nombre}}{{", " if not loop.last}}{% else %}Solo dinero{% endfor %}<td>{{n.motivo}}<td class="d">{{n.total|cop}}{% endfor %}</tbody></table>{% if not hechas %}<p>Todavía no hay devoluciones.</p>{% endif %}</section>''')
T["nota.html"]=pag('''<h1>Nota sobre la venta {{d.id}}</h1><form method="post" class="hoja">@<div class="campos">
<label>Tipo<select name="tipo" id="tn" onchange="dv.hidden=dv.disabled=this.value!='credito'"><option value="credito">Crédito (devolución o descuento)</option><option value="debito">Débito (cobro adicional)</option></select></label>
<label>Motivo<input name="motivo" required></label><label>Devolución o cobro por<select name="medio">{% for k in ["efectivo","transferencia","credito"] %}<option value="{{k}}" {{"selected" if d.pago==k}}>{{k|capitalize}}</option>{% endfor %}</select></label></div>
<fieldset id="dv"><legend>Productos devueltos (vuelven al inventario)</legend>{% for l in d.lineas %}<label>{{l.producto.nombre}} (disponible: {{(l.cantidad-ya.get(l.id,0))|cant}})<input name="dev{{l.id}}" inputmode="decimal" placeholder="0"></label>{% endfor %}</fieldset>
<fieldset><legend>Descuento o cobro en dinero (sin mover inventario)</legend><div class="campos"><label>Valor sin IVA<input name="valor" inputmode="decimal"></label><label>IVA %<input name="tasa" inputmode="decimal" value="{{19 if d.iva else 0}}"></label></div></fieldset>
<button class="pri">Crear nota</button> <a class="btn" href="/doc/{{d.id}}">Cancelar</a></form>''')
T["ver_nota.html"]=pag(EMP+'''<article class="hoja fac"><header><div><img class="logo" src="/static/logo.jpg" alt="Torniveloce SAS"><h1>{{emp}}</h1>{% if enit %}NIT {{enit}}<br>{% endif %}{% for x in [edir,etel,mail] if x %}{{x}}<br>{% endfor %}</div><div class="num-doc"><h2>Nota {{"crédito" if n.tipo=="credito" else "débito"}}</h2><b>{{codigo_nota(n)}}</b><br>{{n.fecha.strftime("%d/%m/%Y %H:%M")}}</div></header>
<p><b>Cliente:</b> {{d.cliente}} {{d.nit or ""}}<br><b>Afecta la venta:</b> VTA-{{"%06d"|format(d.id)}}<br><b>Motivo:</b> {{n.motivo}}<br><b>Forma:</b> {{n.medio|capitalize}}</p>
{% if det %}<table><thead><tr><th>Producto devuelto<th class="d">Cant.<th class="d">Valor sin IVA</tr></thead>{% for x in det %}<tr><td>{{x.nombre}}<td class="d">{{x.cant|cant}}<td class="d">{{x.valor|cop}}{% endfor %}</table>{% endif %}
<table class="sumas"><tr><td>Subtotal<td class="d">{{n.subtotal|cop}}{% if n.iva %}<tr><td>IVA<td class="d">{{n.iva|cop}}{% endif %}{% if n.retencion %}<tr><td>Retención<td class="d">-{{n.retencion|cop}}{% endif %}{% if n.rete_ica %}<tr><td>Retención ICA<td class="d">-{{n.rete_ica|cop}}{% endif %}<tr class="gran"><td>Total<td class="d">{{n.total|cop}}</table>
<p class="nota">Documento interno. No reemplaza la nota electrónica ante la DIAN.</p></article>
<p class="recibo no"><button class="pri" onclick="print()">Imprimir o guardar PDF</button> <a class="btn" href="/doc/{{d.id}}">Volver a la venta</a></p>''')
T["doc.html"]=T["doc.html"].replace('</article>','</article>{% if d.tipo=="venta" %}<div class="recibo no"><a class="btn" href="/doc/{{d.id}}/nota">Nota crédito o débito</a>{% for n in notas_de(d.id) %} <a href="/nota/{{n.id}}">{{codigo_nota(n)}}</a>{% endfor %}</div>{% endif %}')
