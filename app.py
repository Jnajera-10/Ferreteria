import os, csv, io, secrets, re
from datetime import datetime
from zoneinfo import ZoneInfo
from flask import Flask, request, redirect, session, abort, flash, render_template, g
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, update, delete, event
from sqlalchemy.exc import DataError
from jinja2 import DictLoader
from werkzeug.security import check_password_hash
from vistas import T

def ahora(): return datetime.now(ZoneInfo("America/Bogota")).replace(tzinfo=None)

app = Flask(__name__)
url = os.getenv("DATABASE_URL", "sqlite:///ferreteria.db").strip()
url = url.replace("postgres://", "postgresql://").replace("postgresql://", "postgresql+psycopg2://")
app.config.update(SQLALCHEMY_DATABASE_URI=url, SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
    SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping":True}, SESSION_COOKIE_SECURE=bool(os.getenv("RENDER")), SESSION_COOKIE_SAMESITE="Lax")
app.jinja_loader = DictLoader(T)
db = SQLAlchemy(app)
C, I, S = db.Column, db.Integer, db.String

class Producto(db.Model):
    id=C(I,primary_key=True); codigo=C(S(40),unique=True,nullable=False); nombre=C(S(150),nullable=False)
    seccion=C(S(60),default="General"); unidad=C(S(15),default="und"); costo=C(I,default=0)
    precio=C(I,default=0); iva=C(db.Float,default=19); stock=C(db.Float,default=0); minimo=C(db.Float,default=0)
class Doc(db.Model):  # venta o cotizacion
    id=C(I,primary_key=True); tipo=C(S(12)); fecha=C(db.DateTime,default=ahora)
    cliente=C(S(120)); nit=C(S(30)); pago=C(S(15)); subtotal=C(I); iva=C(I); retencion=C(I); total=C(I); rete_ica=C(I,default=0)
    estado=C(S(12),default="abierta")
    lineas=db.relationship("Linea",backref="doc")
class Linea(db.Model):
    id=C(I,primary_key=True); doc_id=C(db.ForeignKey("doc.id")); producto_id=C(db.ForeignKey("producto.id"))
    cantidad=C(db.Float); precio=C(I); costo=C(I); iva=C(db.Float)
    producto=db.relationship("Producto")
class Asiento(db.Model):
    id=C(I,primary_key=True); fecha=C(db.DateTime,default=ahora); concepto=C(S(200))
    movs=db.relationship("Mov",backref="asiento")
class Mov(db.Model):
    id=C(I,primary_key=True); asiento_id=C(db.ForeignKey("asiento.id")); cuenta=C(S(8))
    debito=C(I,default=0); credito=C(I,default=0)
class Usuario(db.Model):
    id=C(I,primary_key=True); usuario=C(S(40),unique=True,nullable=False); clave=C(S(255),nullable=False)
    rol=C(S(12),default="trabajador")
class Auditoria(db.Model):
    id=C(I,primary_key=True); fecha=C(db.DateTime,default=ahora); usuario=C(S(40)); accion=C(S(60)); detalle=C(S(1000))
class Ajuste(db.Model):
    clave=C(S(30),primary_key=True); valor=C(db.Float)

CUENTAS={"1105":"Caja","1110":"Bancos","1305":"Clientes","1355":"Retención a favor","1435":"Mercancías",
 "2205":"Proveedores","2365":"Retención por pagar","135518":"ICA retenido a favor","2368":"ICA retenido por pagar","2408":"IVA","3105":"Capital","4135":"Ventas","4295":"Otros ingresos",
 "5195":"Gastos diversos","6135":"Costo de ventas"}
MEDIOS={"efectivo":"1105","transferencia":"1110","credito":"1305"}

def ajuste(k):
    a=db.session.get(Ajuste,k); return a.valor if a else 0

def redondo(x):
    """Stock a 6 decimales: evita restos como 0.09999999999999998 (sirve en SQLite y PostgreSQL)."""
    return func.round(db.cast(x,db.Numeric),6)

def asentar(concepto, movs):
    deb=sum(d for _,d,_ in movs); cre=sum(c for _,_,c in movs)
    if deb!=cre: raise ValueError("El asiento no cuadra")
    db.session.add(Asiento(concepto=concepto,movs=[Mov(cuenta=a,debito=d,credito=c) for a,d,c in movs if d or c]))

def num(v, d=0):
    try:
        x=float(str(v).strip().replace(",",".") or d)
    except ValueError: raise ValueError(f"Número no válido: {v}")
    if not 0<=x<1e12: raise ValueError("Los valores no pueden ser negativos")
    return x

def pesos(v, d=0):
    """Dinero escrito en Colombia: 15.000 o 1.500.000,50"""
    t=str(v).replace("$","").replace(" ","")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?",t): t=t.replace(".","")
    return num(t,d)

@app.before_request
def seguridad():
    session.setdefault("csrf",secrets.token_hex(16))
    if request.method=="POST" and request.form.get("csrf")!=session["csrf"]: abort(400)
    if request.path!="/login" and not request.path.startswith("/static/") and not session.get("ok"): return redirect("/login")

@event.listens_for(db.session,"before_flush")
def recortar(s,*_):
    for o in list(s.new)+list(s.dirty):
        for c in o.__table__.columns:
            n=getattr(c.type,"length",None); v=getattr(o,c.key,None)
            if n and isinstance(v,str) and len(v)>n: setattr(o,c.key,v[:n])

@app.errorhandler(DataError)
def dato_grande(e): return error(ValueError("Un valor es demasiado grande o demasiado largo"))

@app.errorhandler(ValueError)
def error(e):
    db.session.rollback(); flash(str(e)); g.error=str(e); return redirect(request.referrer or "/")

@app.template_filter()
def cop(v): return f"$ {round(v or 0):,}".replace(",",".")

@app.template_filter()
def cant(v): return f"{v or 0:.3f}".rstrip("0").rstrip(".")

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        clave=os.getenv("ADMIN_PASSWORD")
        usuario=os.getenv("ADMIN_USER","admin")
        nombre=request.form.get("usuario","").strip(); dada=request.form["clave"]
        if clave and secrets.compare_digest(nombre.encode(),usuario.encode()) and secrets.compare_digest(dada.encode(),clave.encode()):
            session.update(ok=True,rol="admin",uid=None,usuario=nombre); return redirect("/panel")
        u=Usuario.query.filter_by(usuario=nombre).first()
        if u and check_password_hash(u.clave,dada):
            session.update(ok=True,rol=u.rol,uid=u.id,usuario=u.usuario); return redirect("/panel")
        flash("Usuario o contraseña incorrectos")
    return render_template("login.html")

@app.post("/salir")
def salir():
    session.clear(); return redirect("/login")

@app.route("/")
def venta():
    return render_template("venta.html",productos=Producto.query.order_by(Producto.nombre).all(),
        conv=conversiones(),ed=None,ret_pct=ajuste("ret_pct"),ret_base=ajuste("ret_base"),ica_mil=ajuste("ica_mil"),ica_base=ajuste("ica_base"))

@app.route("/doc/<int:i>/editar")
def editar(i):
    d=db.get_or_404(Doc,i)
    if d.tipo!="cotizacion" or d.estado=="historico": raise ValueError("Solo se pueden editar cotizaciones")
    carro={}
    for l in d.lineas: carro[l.producto.codigo]=round(carro.get(l.producto.codigo,0)+l.cantidad,6)
    incluido=sum(round(l.precio*l.cantidad) for l in d.lineas)==d.subtotal+d.iva
    ed=dict(id=d.id,dias=dias_vigencia(d.id),cliente=d.cliente,nit=d.nit or "",pago=d.pago,carro=carro,modo="no" if not any(l.iva for l in d.lineas) else "incluido" if incluido else "sumar",
        pct=round(d.retencion*100/d.subtotal,3) if d.retencion else 0,
        mil=round((d.rete_ica or 0)*1000/d.subtotal,3) if d.rete_ica else 0)
    return render_template("venta.html",productos=Producto.query.order_by(Producto.nombre).all(),conv=conversiones(),ed=ed,ret_pct=ajuste("ret_pct"),ret_base=ajuste("ret_base"),ica_mil=ajuste("ica_mil"),ica_base=ajuste("ica_base"))

def vender(doc):
    """Descuenta stock y genera el asiento. Falla completo si no hay existencias."""
    if doc.pago=="credito" and doc.cliente.strip().casefold()=="consumidor final":
        raise ValueError("Para vender a crédito escribe el nombre del cliente")
    costo=0
    for l in doc.lineas:
        r=db.session.execute(update(Producto).where(Producto.id==l.producto_id,Producto.stock>=l.cantidad-1e-9)
            .values(stock=redondo(Producto.stock-l.cantidad)))
        if not r.rowcount:
            raise ValueError(f"Stock insuficiente: {db.session.get(Producto,l.producto_id).nombre}")
        costo+=round(l.costo*l.cantidad)
    asentar(f"Venta {doc.id} {doc.cliente}",[(MEDIOS[doc.pago],doc.total,0),("1355",doc.retencion,0),("135518",doc.rete_ica or 0,0),
        ("4135",0,doc.subtotal),("2408",0,doc.iva),("6135",costo,0),("1435",0,costo)])

@app.post("/guardar")
def guardar():
    f=request.form; lineas=[]; sub=iva=0
    for cod,cant,um in zip(f.getlist("codigo"),f.getlist("cantidad"),f.getlist("um")):
        if not cod.strip(): continue
        p=Producto.query.filter_by(codigo=cod.strip()).first()
        q=num(cant)
        if not p or q<=0: raise ValueError(f"Revisa la línea del código {cod}")
        q=round(q*factor(p.id,um),6)
        modo=f.get("modo_iva","sumar"); tasa=0 if modo=="no" else p.iva; bruto=round(p.precio*q)
        base=round(bruto/(1+tasa/100)) if modo=="incluido" else bruto
        sub+=base; iva+=bruto-base if modo=="incluido" else round(base*tasa/100)
        lineas.append(Linea(producto=p,producto_id=p.id,cantidad=q,precio=p.precio,costo=p.costo,iva=tasa))
    if not lineas: raise ValueError("Agrega al menos un producto")
    if f["pago"] not in MEDIOS or f["tipo"] not in ("venta","cotizacion"): abort(400)
    pct=num(f.get("ret_pct") or ajuste("ret_pct"))
    if pct>100: raise ValueError("La retención no puede pasar de 100 %")
    ret=round(sub*pct/100) if f.get("retiene") and sub>=ajuste("ret_base") else 0
    ica=0
    if f.get("retiene_ica"):
        mil=num(f.get("ica_mil") or ajuste("ica_mil"))
        if not 0<mil<=100: raise ValueError("Escribe la tarifa de retención de ICA (por mil)")
        if sub>=ajuste("ica_base"): ica=round(sub*mil/1000)
    datos=dict(tipo=f["tipo"],cliente=f["cliente"] or "Consumidor final",nit=f["nit"],pago=f["pago"],
          subtotal=sub,iva=iva,retencion=ret,rete_ica=ica,total=sub+iva-ret-ica)
    if f.get("editar"):
        d=db.session.get(Doc,int(f["editar"]),with_for_update=True)
        if not d or d.tipo!="cotizacion" or f["tipo"]!="cotizacion": raise ValueError("Esa cotización ya no se puede editar")
        db.session.execute(delete(Linea).where(Linea.doc_id==d.id)); db.session.expire(d,["lineas"])
        for k,v in dict(datos,fecha=ahora()).items(): setattr(d,k,v)
        d.lineas=lineas
    else: d=Doc(lineas=lineas,**datos); db.session.add(d)
    db.session.flush()
    if f.get("guardar_cliente"): guardar_cliente(f.get("cliente"),f.get("nit"),f.get("telefono"))
    if d.tipo=="cotizacion": guardar_vigencia(d.id,f.get("vigencia"))
    if d.tipo=="venta": d.estado="pagada"; vender(d)
    db.session.commit(); return redirect(f"/doc/{d.id}")

@app.route("/doc/<int:i>")
def ver(i): return render_template("doc.html",d=db.get_or_404(Doc,i))

@app.post("/doc/<int:i>/facturar")
def facturar(i):
    pago=request.form.get("pago")
    if pago and pago not in MEDIOS: abort(400)
    # cambio condicional: evita vender dos veces la misma cotizacion
    r=db.session.execute(update(Doc).where(Doc.id==i,Doc.tipo=="cotizacion",Doc.estado=="abierta")
        .values(tipo="venta",estado="pagada",fecha=ahora()))
    if not r.rowcount: raise ValueError("Esta cotización ya fue vendida")
    d=db.session.get(Doc,i)
    if pago: d.pago=pago
    for l in d.lineas: l.costo=l.producto.costo
    vender(d); db.session.commit(); return redirect(f"/doc/{i}")

@app.post("/doc/<int:i>/borrar")
def borrar(i):
    d=db.session.get(Doc,i,with_for_update=True)
    if not d: abort(404)
    if d.estado in ("historico","saldo"): raise ValueError("Los registros importados no se pueden borrar")
    venta=d.tipo=="venta"
    if venta and app.jinja_env.globals["notas_de"](i):
        raise ValueError("Esta venta tiene notas crédito o débito y no se puede borrar")
    if venta and app.jinja_env.globals["tiene_abonos"](i):
        raise ValueError("Esta venta tiene abonos y no se puede borrar")
    lineas=[(l.producto_id,l.cantidad) for l in d.lineas]
    # si otra petición ya la borró, no se devuelve el stock dos veces
    if db.session.execute(delete(Linea).where(Linea.doc_id==i)).rowcount!=len(lineas):
        raise ValueError("Este documento ya fue borrado")
    if venta:
        for pid,q in lineas:
            db.session.execute(update(Producto).where(Producto.id==pid).values(stock=redondo(Producto.stock+q)))
        for a in Asiento.query.filter_by(concepto=f"Venta {i} {d.cliente}"):
            db.session.execute(delete(Mov).where(Mov.asiento_id==a.id))
            db.session.execute(delete(Asiento).where(Asiento.id==a.id))
    db.session.execute(delete(Doc).where(Doc.id==i))
    db.session.commit()
    flash(f"Venta {i} borrada: el inventario y la contabilidad quedaron revertidos" if venta else f"Cotización {i} borrada")
    return redirect("/historial" if venta else "/cotizaciones")

@app.route("/cotizaciones")
def cotizaciones():
    docs=Doc.query.filter_by(tipo="cotizacion").order_by(Doc.fecha.desc(),Doc.id.desc()).limit(200).all()
    return render_template("cotizaciones.html",docs=docs)

@app.route("/historial")
def historial():
    docs=Doc.query.filter_by(tipo="venta").order_by(Doc.fecha.desc(),Doc.id.desc()).limit(200).all()
    hoy=dict(db.session.query(Doc.pago,func.sum(Doc.total)).filter(Doc.tipo=="venta",
        Doc.fecha>=datetime.combine(ahora().date(),datetime.min.time())).group_by(Doc.pago).all())
    return render_template("historial.html",docs=docs,hoy=hoy)

def guardar_producto(f):
    cod=(f.get("codigo") or "").strip(); nom=(f.get("nombre") or "").strip()
    if not cod or not nom: raise ValueError("Cada producto necesita código y nombre")
    if len(cod)>40: raise ValueError("El código no puede pasar de 40 letras")
    p=Producto.query.filter_by(codigo=cod).first()
    nuevo=not p
    if nuevo: p=Producto(codigo=cod,stock=0); db.session.add(p)
    p.nombre=nom; p.seccion=f.get("seccion") or "General"; p.unidad=f.get("unidad") or "und"
    if nuevo or session.get("rol")=="admin": p.costo=round(pesos(f.get("costo") or 0))  # el trabajador solo pone costo al crear
    p.precio=round(pesos(f.get("precio") or 0))
    p.iva=num(f.get("iva") or 19); p.minimo=num(f.get("minimo") or 0)
    cant=num(f.get("stock") or 0)
    if nuevo and cant:  # inventario inicial
        p.stock=cant; v=round(cant*p.costo); asentar(f"Inventario inicial {cod}",[("1435",v,0),("3105",0,v)])

@app.route("/inventario",methods=["GET","POST"])
def inventario():
    if request.method=="POST":
        archivo=request.files.get("csv")
        if archivo and archivo.filename:
            raw=archivo.read()
            try: texto=raw.decode("utf-8-sig")
            except UnicodeDecodeError: texto=raw.decode("latin-1")
            sep=";" if texto.split("\n")[0].count(";") else ","
            filas=list(csv.DictReader(io.StringIO(texto),delimiter=sep))
            for fila in filas: guardar_producto({k.strip().lower():v for k,v in fila.items() if k})
            flash(f"{len(filas)} productos importados")
        else: guardar_producto(request.form)
        db.session.commit(); return redirect("/inventario")
    grupos={}
    for p in Producto.query.order_by(Producto.nombre).all():
        sec=(p.seccion or "").strip() or "General"
        g=grupos.setdefault(sec.casefold(),{"nombre":sec[0].upper()+sec[1:],"productos":[],"bajos":0,"valor":0})
        g["productos"].append(p); g["bajos"]+=p.stock<=p.minimo; g["valor"]+=p.stock*p.costo
    return render_template("inventario.html",grupos=[grupos[k] for k in sorted(grupos)])

def saldo(cuenta):
    return db.session.query(func.coalesce(func.sum(Mov.debito-Mov.credito),0)).filter(Mov.cuenta==cuenta).scalar()

@app.post("/movimiento")
def movimiento():
    f=request.form; medio=f["pago"]; tipo=f["tipo"]
    if tipo not in ("ingreso","gasto","compra","pago") or medio not in MEDIOS: abort(400)
    if tipo in ("ingreso","pago") and session.get("rol")!="admin": raise ValueError("Solo el administrador registra ingresos y pagos")
    valor=round(pesos(f["valor"])); iva=round(pesos(f.get("iva") or 0)); ret=round(pesos(f.get("ret") or 0)); ica=round(pesos(f.get("ica") or 0))
    if valor<=0 or ica<0 or ret<0 or ret+ica>valor+iva: raise ValueError("Revisa el valor y la retención")
    concepto=f["concepto"].strip()
    if tipo=="pago":
        if medio=="credito": raise ValueError("Un pago se hace en efectivo o transferencia")
        debe=-saldo("2205")
        if valor>debe: raise ValueError(f"El valor supera el saldo pendiente: {cop(debe)}")
        ctaprov(f,tipo,medio,valor,valor)
        asentar(f"Pago a proveedor: {concepto}"[:200],[("2205",valor,0),(MEDIOS[medio],0,valor)])
        db.session.commit(); flash("Registrado"); return redirect("/movimientos")
    if tipo=="compra":
        p=Producto.query.filter_by(codigo=(f.get("codigo") or "").strip()).first(); q=num(f.get("cantidad") or 0)
        if not p or q<=0: raise ValueError("La compra necesita un producto y una cantidad")
        q*=factor(p.id,f.get("um"))
        total=round(p.stock+q,6)
        db.session.add(Kardex(producto_id=p.id,cantidad=q,valor=valor))
        p.costo=round((p.stock*p.costo+valor)/total); p.stock=total
        concepto+=f" ({q:g} {p.unidad} de {p.nombre})"
    if tipo=="ingreso":
        movs=[(MEDIOS[medio],valor+iva-ret-ica,0),("1355",ret,0),("135518",ica,0),("4295",0,valor),("2408",0,iva)]
    else:
        salida="2205" if medio=="credito" else MEDIOS[medio]
        movs=[("1435" if tipo=="compra" else "5195",valor,0),("2408",iva,0),(salida,0,valor+iva-ret-ica),("2365",0,ret),("2368",0,ica)]
    ctaprov(f,tipo,medio,valor,valor+iva-ret-ica)
    asentar(f"{tipo.title()}: {concepto}"[:200],movs)
    db.session.commit(); flash(f"{tipo.title()} registrado" if tipo!="compra" else "Compra registrada")
    return redirect("/movimientos")

@app.route("/movimientos")
def movimientos():
    try: ini=datetime.strptime(request.args.get("mes") or ahora().strftime("%Y-%m"),"%Y-%m")
    except ValueError: ini=datetime.strptime(ahora().strftime("%Y-%m"),"%Y-%m")
    fin=ini.replace(year=ini.year+ini.month//12,month=ini.month%12+1)
    filas=[]; ingresos=egresos=0
    for x in Asiento.query.filter(Asiento.fecha>=ini,Asiento.fecha<fin).order_by(Asiento.id.desc()):
        if x.concepto.startswith("Inventario inicial"): continue
        neto=lambda *c:sum(m.debito-m.credito for m in x.movs if m.cuenta in c)
        caja=neto("1105","1110")
        if caja:
            entra=caja>0; valor=abs(caja); medio="Efectivo" if neto("1105") else "Transferencia"
            if entra: ingresos+=valor
            else: egresos+=valor
        else:  # a credito: se muestra, pero todavia no entra ni sale dinero
            cli=neto("1305"); entra=cli>0; valor=abs(cli or neto("2205")); medio="Crédito"
        filas.append({"fecha":x.fecha,"concepto":x.concepto,"entra":entra,"valor":valor,"medio":medio})
    return render_template("movimientos.html",cobrar=saldo("1305"),pagar=-saldo("2205"),filas=filas,ingresos=ingresos,egresos=egresos,mes=ini.strftime("%Y-%m"),
        productos=Producto.query.order_by(Producto.nombre).all())

@app.route("/contabilidad",methods=["GET","POST"])
def contabilidad():
    if request.method=="POST":
        for k in ("ica_mil","ica_base"):
            if k in request.form: db.session.merge(Ajuste(clave=k,valor=(pesos if k=="ica_base" else num)(request.form[k] or 0)))
        for k in ("ret_pct","ret_base"): db.session.merge(Ajuste(clave=k,valor=(pesos if k=="ret_base" else num)(request.form[k])))
        db.session.commit(); flash("Retención guardada"); return redirect("/contabilidad")
    saldos=db.session.query(Mov.cuenta,func.sum(Mov.debito),func.sum(Mov.credito)).group_by(Mov.cuenta).order_by(Mov.cuenta).all()
    s={c:d-h for c,d,h in saldos}
    utilidad=-s.get("4135",0)-s.get("4295",0)-s.get("6135",0)-s.get("5195",0)
    return render_template("conta.html",saldos=saldos,cuentas=CUENTAS,utilidad=utilidad,ajuste=ajuste,
        asientos=Asiento.query.order_by(Asiento.id.desc()).limit(50).all())

import vistas_extra
from extra import montar
sembrar=montar(globals())
from notas import montar_notas; montar_notas(globals())
from reportes import montar_reportes; montar_reportes(globals())
from fotos import montar_fotos; montar_fotos(globals())
from cuentas import montar_cuentas; montar_cuentas(globals())
from mas import montar_mas; montar_mas(globals())
from importar import montar_importar; montar_importar(globals())
from historial import montar_historial; montar_historial(globals())
from deshacer import montar_deshacer; montar_deshacer(globals())
from auditoria import montar_auditoria; montar_auditoria(globals())  # antes de los permisos, para anotar los bloqueos
from usuarios import montar_usuarios; montar_usuarios(globals())
def actualizar_base():
    """Agrega las columnas nuevas a una base que ya existía (SQLite y PostgreSQL)."""
    insp=db.inspect(db.engine)
    for tabla in ("doc","nota"):
        if "rete_ica" not in [c["name"] for c in insp.get_columns(tabla)]:
            db.session.execute(db.text(f"ALTER TABLE {tabla} ADD COLUMN rete_ica INTEGER DEFAULT 0"))
    db.session.commit()
with app.app_context(): db.create_all(); actualizar_base(); sembrar()
if __name__=="__main__": app.run(debug=False)
