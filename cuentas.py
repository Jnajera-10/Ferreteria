"""Cuentas por cobrar: saldo por cliente y abonos por venta."""
from vistas import T,pag

def montar_cuentas(g):
    app,db,Doc,req,ses,red,rt,flash,MEDIOS,pesos,cop,asentar=[g[k] for k in
        ("app","db","Doc","request","session","redirect","render_template","flash","MEDIOS","pesos","cop","asentar")]
    class Abono(db.Model):
        id=db.Column(db.Integer,primary_key=True); fecha=db.Column(db.DateTime,default=g["ahora"]); doc_id=db.Column(db.Integer,index=True)
        valor=db.Column(db.Integer); medio=db.Column(db.String(20)); usuario=db.Column(db.String(40))
    g["Abono"]=Abono
    app.jinja_env.globals["tiene_abonos"]=lambda i:Abono.query.filter_by(doc_id=i).count()>0

    def clave(d): return (d.nit or "").strip() or " ".join(d.cliente.split()).casefold()

    def clientes():
        N=next(m.class_ for m in db.Model.registry.mappers if m.class_.__name__=="Nota")
        ajustes={}; abonos={}
        for n in N.query.filter_by(medio="credito"):
            ajustes[n.doc_id]=ajustes.get(n.doc_id,0)+(n.total if n.tipo=="debito" else -n.total)
        for a in Abono.query.order_by(Abono.id): abonos.setdefault(a.doc_id,[]).append(a)
        r={}
        for d in Doc.query.filter(Doc.tipo.in_(["venta","saldo"]),db.func.coalesce(Doc.estado,"")!="historico",db.or_(Doc.pago=="credito",Doc.id.in_(list(ajustes)))).order_by(Doc.id):
            total=(d.total if d.pago=="credito" else 0)+ajustes.get(d.id,0); pagos=abonos.get(d.id,[])
            saldo=total-sum(a.valor for a in pagos)
            c=r.setdefault(clave(d),dict(clave=clave(d),nombre=d.cliente,nit=d.nit,saldo=0,ventas=[],abonos=[]))
            c["saldo"]+=saldo; c["abonos"]+=pagos
            if saldo: c["ventas"].append((d,total,saldo))
        return r

    @app.route("/cuentas",methods=["GET","POST"])
    def cuentas():
        if req.method=="POST":
            f=req.form; medio=f.get("medio"); valor=round(pesos(f.get("valor") or 0))
            if medio not in ("efectivo","transferencia") or valor<=0: raise ValueError("Escribe el valor del abono y la forma de pago")
            # bloquea las ventas a crédito para que dos abonos a la vez no cobren de más
            Doc.query.filter(Doc.tipo.in_(["venta","saldo"])).filter(Doc.pago=="credito").with_for_update().all()
            c=clientes().get(f.get("cliente"))
            if not c or valor>c["saldo"]: raise ValueError(f"El abono supera lo que debe: {cop(c['saldo'] if c else 0)}")
            resto=valor
            for d,_,saldo in c["ventas"]:  # primero la venta más antigua
                parte=min(resto,saldo)
                if parte<=0: continue
                db.session.add(Abono(doc_id=d.id,valor=parte,medio=medio,usuario=ses.get("usuario")))
                asentar(f"Abono venta {d.id} {d.cliente}"[:200],[(MEDIOS[medio],parte,0),("1305",0,parte)])
                resto-=parte
            db.session.commit(); flash(f"Abono de {cop(valor)} registrado. {c['nombre']} queda debiendo {cop(c['saldo']-valor)}")
            return red("/cuentas")
        lista=sorted((c for c in clientes().values() if c["saldo"] or c["abonos"]),key=lambda c:-c["saldo"])
        return rt("cuentas.html",lista=lista,total=sum(c["saldo"] for c in lista))

T["cuentas.html"]=pag('''<h1>Cuentas por cobrar</h1><div class="kpis"><div>Te deben en total<span class="num">{{total|cop}}</span></div><div>Clientes con saldo<span class="num">{{lista|selectattr("saldo","gt",0)|list|length}}</span></div></div>
<input placeholder="Buscar cliente o NIT" aria-label="Buscar cliente" oninput="document.querySelectorAll('.cli-cta').forEach(e=>e.hidden=!e.querySelector('summary').textContent.toLowerCase().includes(this.value.toLowerCase()))">
{% for c in lista %}<details class="hoja cli-cta"><summary><b>{{c.nombre}}</b> {{c.nit or ""}}: {% if c.saldo>0 %}debe <b>{{c.saldo|cop}}</b>{% elif c.saldo<0 %}saldo a favor {{(-c.saldo)|cop}}{% else %}al día{% endif %}</summary>
{% if c.ventas %}<div class="t"><table><tr><th>Venta<th>Fecha<th class="d">Valor<th class="d">Pendiente{% for d,t,s in c.ventas %}<tr><td><a href="/doc/{{d.id}}">{{d.id}}</a><td>{{d.fecha.strftime("%d/%m/%Y")}}<td class="d">{{t|cop}}<td class="d">{{s|cop}}{% endfor %}</table></div>{% endif %}
{% if c.saldo>0 %}<form method="post" class="campos">@<input type="hidden" name="cliente" value="{{c.clave}}"><label>Valor del abono<input name="valor" inputmode="numeric" required></label><label>Forma de pago<select name="medio"><option value="efectivo">Efectivo</option><option value="transferencia">Transferencia</option></select></label><button class="pri">Registrar abono</button></form>{% endif %}
{% if c.abonos %}<h2>Abonos</h2><div class="t"><table><tr><th>Fecha<th>Venta<th>Forma<th>Recibió<th class="d">Valor{% for a in c.abonos|reverse %}<tr><td>{{a.fecha.strftime("%d/%m/%Y %H:%M")}}<td>{{a.doc_id}}<td>{{a.medio|capitalize}}<td>{{a.usuario}}<td class="d">{{a.valor|cop}}{% endfor %}</table></div>{% endif %}</details>
{% else %}<p class="hoja">Nadie te debe. Aquí aparecen las ventas con forma de pago Crédito.</p>{% endfor %}''')
