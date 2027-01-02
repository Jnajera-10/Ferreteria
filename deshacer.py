"""Deshacer importaciones: anota lo que cada una crea o cambia y permite revertirlo completo."""
import json
from flask import g as ctx
from sqlalchemy import event,inspect,select
from vistas import T,pag

def montar_deshacer(g):
    app,db,req,ses,red,rt,flash=[g[k] for k in ("app","db","request","session","redirect","render_template","flash")]
    C,I,S=db.Column,db.Integer,db.String
    class Lote(db.Model):
        id=C(I,primary_key=True); fecha=C(db.DateTime,default=g["ahora"]); usuario=C(S(40)); seccion=C(S(30)); cambios=C(db.Text); nuevos=C(I); modificados=C(I)

    def anotar(sesion,_):
        lote=ctx.get("lote") if ctx else None
        if lote is None: return
        for o in sesion.new:
            m=inspect(o).mapper
            lote.append(("n",m.local_table.name,m.primary_key_from_instance(o)[0],None))
        for o in sesion.dirty:
            m=inspect(o).mapper; cambios={}
            for a in m.column_attrs:
                h=inspect(o).attrs[a.key].history
                if h.added and h.deleted and isinstance(h.deleted[0],(str,int,float,type(None))): cambios[a.key]=(h.deleted[0],h.added[0])
            if cambios: lote.append(("m",m.local_table.name,m.primary_key_from_instance(o)[0],cambios))
    event.listen(db.session,"after_flush",anotar)

    def tabla(n): return db.metadata.tables[n]
    def pk(t): return list(t.primary_key.columns)[0]

    @app.before_request
    def empezar():
        if req.method=="POST" and (req.path=="/importar" or req.path.startswith("/importar-csv/")): ctx.lote=[]

    @app.after_request
    def guardar(r):
        lote=ctx.pop("lote",None)
        if not lote: return r
        db.session.rollback()
        hay=lambda t,i: db.session.execute(select(pk(tabla(t))).where(pk(tabla(t))==i)).first() is not None
        # solo lo que de verdad quedó guardado (las filas con error se revirtieron)
        final=[x for x in {(a,t,i):(a,t,i,c) for a,t,i,c in lote}.values() if hay(x[1],x[2])]
        if final:
            db.session.add(Lote(usuario=ses.get("usuario"),seccion=req.path.rsplit("/",1)[-1].replace("importar","productos"),cambios=json.dumps(final),
                nuevos=sum(x[0]=="n" for x in final),modificados=sum(x[0]=="m" for x in final)))
            db.session.commit()
        return r

    def revertir(lote):
        cambios=json.loads(lote.cambios); creados={}
        for a,t,i,c in cambios:
            if a=="n": creados.setdefault(t,set()).add(i)
        # 1. devolver valores anteriores, salvo lo que se haya editado a mano después
        for a,t,i,c in reversed(cambios):
            if a!="m" or i in creados.get(t,()): continue
            tb=tabla(t); fila=db.session.execute(select(tb).where(pk(tb)==i)).mappings().first()
            if not fila: continue
            antes={k:v[0] for k,v in c.items() if fila[k]==v[1]}
            if antes: db.session.execute(tb.update().where(pk(tb)==i).values(**antes))
        # 2. no borrar nada que ya se esté usando
        def usado(hija,columna,padre,mensaje):
            if not creados.get(padre) or hija not in db.metadata.tables: return
            tb=tabla(hija); propios=creados.get(hija,set())
            for (i,ref) in db.session.execute(select(pk(tb),tb.c[columna])):
                if ref in creados[padre] and i not in propios: raise ValueError("No se puede deshacer: "+mensaje)
        usado("linea","producto_id","producto","hay productos que ya están en ventas o cotizaciones")
        usado("mov_inventario","producto_id","producto","hay productos con movimientos")
        usado("kardex","producto_id","producto","hay productos con compras o movimientos")
        usado("abono","doc_id","doc","ya se registraron abonos a esas deudas")
        usado("nota","doc_id","doc","hay devoluciones sobre esas ventas; deshazlas primero")
        usado("cta_prov","prov_id","proveedor","esos proveedores ya tienen movimientos")
        usado("ficha","cat_id","cat","hay productos en esas categorías")
        usado("cat","padre_id","cat","hay categorías dentro de esas")
        if creados.get("cta_prov"):
            tb=tabla("cta_prov"); saldo={}; tocados=set()
            for i,p,v in db.session.execute(select(tb.c.id,tb.c.prov_id,tb.c.valor)):
                if i in creados["cta_prov"]: tocados.add(p)
                else: saldo[p]=saldo.get(p,0)+v
            if any(saldo.get(p,0)<0 for p in tocados): raise ValueError("No se puede deshacer: ya se le hicieron pagos a esos proveedores")
        if ses.get("uid") in creados.get("usuario",()): raise ValueError("No puedes deshacer el usuario con el que estás conectado")
        # 3. borrar, primero lo que depende de otra cosa
        for tb in reversed(db.metadata.sorted_tables):
            ids=list(creados.get(tb.name,()))
            for n in range(0,len(ids),500): db.session.execute(tb.delete().where(pk(tb).in_(ids[n:n+500])))

    @app.route("/importaciones",methods=["GET","POST"])
    def importaciones():
        if ses.get("rol")!="admin": raise ValueError("Solo el administrador puede ver las importaciones")
        if req.method=="POST":
            lote=db.get_or_404(Lote,int(req.form["id"]),with_for_update=True)
            try: revertir(lote); db.session.delete(lote); db.session.commit()
            except Exception: db.session.rollback(); raise
            flash("Importación deshecha"); return red("/importaciones")
        return rt("importaciones.html",lotes=Lote.query.order_by(Lote.id.desc()).all())

    T["importaciones.html"]=pag('''<h1>Importaciones hechas</h1><p>Deshacer quita todo lo que trajo esa importación y devuelve los valores que cambió. Si esos datos ya se usaron, el sistema no lo permite.</p>
<section class="hoja t"><table><tr><th>Fecha<th>Sección<th>Quién<th class="d">Creados<th class="d">Cambiados<th>{% for l in lotes %}<tr><td>{{l.fecha.strftime("%d/%m/%Y %H:%M")}}<td>{{l.seccion|capitalize}}<td>{{l.usuario}}<td class="d">{{l.nuevos}}<td class="d">{{l.modificados}}<td><form method="post" onsubmit="return confirm('¿Deshacer esta importación? No se puede recuperar.')">@<input type="hidden" name="id" value="{{l.id}}"><button>Deshacer</button></form>{% else %}<tr><td colspan="6">Todavía no hay importaciones.{% endfor %}</table></section>''')
    T["base.html"]=T["base.html"].replace('<small>Finanzas</small>','{% if session.rol=="admin" %}<a href="/importaciones">Deshacer importaciones</a>{% endif %}<small>Finanzas</small>',1)
