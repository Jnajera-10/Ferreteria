"""Auditoría: guarda quién hizo cada cambio, ingreso y salida."""
from flask import g as ctx
from vistas import T,pag

ACCIONES={"guardar":"Venta o cotización","facturar":"Cotización convertida en venta","borrar":"Borrado","nota":"Nota crédito o débito",
 "movimiento":"Ingreso, gasto o compra","producto":"Producto","inventario":"Producto (inventario)","categorias":"Categorías",
 "importar":"Importación de productos","fotos":"Fotos","usuarios":"Usuarios","contabilidad":"Retención","cuentas":"Abono de cliente","login":"Inicio de sesión","salir":"Cierre de sesión","importaciones":"Importación deshecha","caja":"Cierre de caja","precios":"Cambio de precios","proveedores":"Proveedor","editar":"Cotización editada"}
OCULTOS=("csrf","clave","datos","fuera")

def montar_auditoria(g):
    app,db,A,U,Doc,P,req,ses,rt=[g[k] for k in ("app","db","Auditoria","Usuario","Doc","Producto","request","session","render_template")]

    @app.before_request
    def preparar():
        if req.method!="POST": return
        partes=req.path.strip("/").split("/"); f=req.form; d=[]
        accion=ACCIONES.get(partes[-1],req.path)
        if partes[0]=="doc":
            doc=db.session.get(Doc,int(partes[1]))
            if doc: d.append(f"{doc.tipo} {doc.id}, cliente {doc.cliente}, total {g['cop'](doc.total)}")
        if partes[0]=="producto":
            p=P.query.filter_by(id=req.args.get("id",type=int)).first()
            if p: d.append(f"antes: {p.codigo} {p.nombre}, costo {p.costo}, precio {p.precio}")
        if partes[0]=="usuarios" and f.get("id"):
            u=db.session.get(U,f.get("id",type=int))
            if u: d.append(f"usuario {u.usuario} (era {u.rol})")
        d+=[f"{k}={', '.join(x for x in v if x)}" for k,v in f.lists() if k not in OCULTOS and any(v)]
        d+=[f"archivo={x.filename}" for _,x in req.files.items(multi=True) if x.filename]
        # el usuario se toma antes, porque al salir se borra la sesión
        ctx.audit=(ses.get("usuario"),accion,d)

    @app.after_request
    def registrar(r):
        if "audit" not in ctx: return r
        quien,accion,d=ctx.audit
        if req.path=="/login":
            quien=req.form.get("usuario","").strip()
            if not ses.get("ok"): accion="Intento de ingreso fallido"
        error=ctx.get("error") or (f"error {r.status_code}" if r.status_code>=400 else "")
        if error: accion="No realizado: "+accion; d=[error]+d
        elif r.location: d.append(f"→ {r.location}")
        db.session.rollback()
        db.session.add(A(usuario=(quien or "?")[:40],accion=accion[:60],detalle="; ".join(d)[:1000]))
        db.session.commit()
        return r

    @app.route("/auditoria")
    def auditoria():
        return rt("auditoria.html",lista=A.query.order_by(A.id.desc()).limit(2000).all())

T["auditoria.html"]=pag('''<h1>Auditoría</h1><div class="hoja t"><table class="dt zebra"><thead><tr><th>N.º<th>Fecha y hora<th data-f>Usuario<th data-f>Acción<th>Detalle</tr></thead><tbody>{% for a in lista %}<tr><td>{{a.id}}<td>{{a.fecha.strftime("%d/%m/%Y %H:%M:%S")}}<td>{{a.usuario}}<td>{{a.accion}}<td style="word-break:break-word">{{a.detalle}}{% endfor %}</tbody></table>{% if not lista %}<p>Todavía no hay registros.</p>{% endif %}</div>''')
