import csv,io,re,os
from datetime import timedelta
UM="und caja paquete docena m cm kg g L galón rollo bulto lámina".split()
CATS="Tornillería y fijaciones|TORNILL|TUERCA|ARANDELA|WASA|CHAZO|PUNTILLA|REMACHE|PERNO|ESPARRAGO;Herramientas manuales|MARTILLO|LLAVE |ALICATE|DESTORNILL|FLEXOMETRO|SEGUETA|PALUSTRE|HOMBRE SOLO;Herramientas eléctricas|TALADRO|PULIDORA|BROCA|DISCO|ESMERIL;Plomería y tuberías|PVC|TUBO|CODO|GRIFO|VALVULA|UNION|NIPLE;Materiales eléctricos|CABLE|BREAKER|TOMA|INTERRUPTOR|BOMBILLO|LED|CLAVIJA;Pinturas y acabados|PINTURA|ESMALTE|VINILO|BROCHA|RODILLO|LIJA|THINNER|AEROSOL;Materiales de construcción|CEMENTO|ARENA|LADRILLO|VARILLA|MALLA|ALAMBRE;Soldadura y metalmecánica|SOLDADURA|ELECTRODO|ANGULO|PLATINA;Seguridad industrial|GUANTE|CASCO|GAFA|TAPABOCA|BOTA;Jardinería y agricultura|MANGUERA|MACHETE|PALA |FUMIG;Cerrajería y accesorios|CANDADO|CERRADURA|BISAGRA|PASADOR|CHAPA;Adhesivos y selladores|PEGA|SILICON|SELLA|CINTA|BOXER;Equipos y maquinaria|MOTOR|BOMBA|COMPRESOR|PLANTA;Baños y accesorios|DUCHA|SANITARIO|LAVAMANOS|REGADERA;Lubricantes y mantenimiento|ACEITE|GRASA|LUBRIC|WD-40|AFLOJA"
def factores(t): return {a.strip():float(b) for a,b in re.findall(r"([^,=]+)=\s*([\d.]+)",t or "")}

def montar(g):
    app,db,P=g["app"],g["db"],g["Producto"]; C,I,S=db.Column,db.Integer,db.String
    req,red,rt,ahora,num=g["request"],g["redirect"],g["render_template"],g["ahora"],g["num"]
    class Cat(db.Model): id=C(I,primary_key=True); nombre=C(S(80),nullable=False); padre_id=C(I)
    class Ficha(db.Model):
        producto_id=C(I,primary_key=True); cat_id=C(I); barras=C(S(60)); descripcion=C(db.Text); marca=C(S(60)); referencia=C(S(60))
        proveedor=C(S(100)); maximo=C(db.Float,default=0); ubicacion=C(S(60)); foto=C(S(400)); activo=C(S(10),default="activo")
        conversiones=C(S(200)); creado=C(db.DateTime,default=ahora); actualizado=C(db.DateTime,default=ahora,onupdate=ahora)
    class Kardex(db.Model): id=C(I,primary_key=True); fecha=C(db.DateTime,default=ahora); producto_id=C(I); cantidad=C(db.Float); valor=C(I)
    g["Kardex"]=Kardex
    def ficha(pid):
        f=db.session.get(Ficha,pid)
        if not f: f=Ficha(producto_id=pid); db.session.add(f)
        return f
    def factor(pid,um):
        p=db.session.get(P,pid)
        if not um or um==p.unidad: return 1
        f=db.session.get(Ficha,pid); x=factores(f.conversiones if f else "").get(um)
        if not x: raise ValueError(f"{p.nombre} no tiene conversión para {um}")
        return x
    g["factor"]=factor
    g["conversiones"]=lambda:{f.producto_id:factores(f.conversiones) for f in Ficha.query}
    def arbol():
        todas=Cat.query.order_by(Cat.nombre).all(); r=[]
        def rec(pad,n):
            for c in todas:
                if c.padre_id==pad: r.append((c,n)); rec(c.id,n+1)
        rec(None,0); return r
    def hijos(i): return [i]+[x for c in Cat.query.filter_by(padre_id=i) for x in hijos(c.id)]
    app.jinja_env.globals.update(UM=UM,factores=factores)

    @app.route("/panel")
    def panel():
        ps=P.query.all(); hoy=ahora(); mes=hoy.replace(day=1,hour=0,minute=0,second=0,microsecond=0)
        D,L=g["Doc"],g["Linea"]
        ventas=db.session.query(D.fecha,P.nombre,L.cantidad).join(L,L.doc_id==D.id).join(P,P.id==L.producto_id).filter(D.tipo=="venta")
        ent=db.session.query(Kardex.fecha,P.nombre,Kardex.cantidad).join(P,P.id==Kardex.producto_id)
        top=db.session.query(P.nombre,g["func"].sum(L.cantidad),P.stock).join(L,L.producto_id==P.id).join(D,D.id==L.doc_id).filter(D.tipo=="venta").group_by(P.id).order_by(g["func"].sum(L.cantidad).desc()).limit(8).all()
        ini=(hoy-timedelta(days=13)).date(); dias={ini+timedelta(n):[0,0] for n in range(14)}
        for i,q in enumerate((ent,ventas)):
            col=Kardex.fecha if i==0 else D.fecha
            for f,_,c in q.filter(col>=ini):
                if f.date() in dias: dias[f.date()][i]+=c
        # ventas en dinero (con notas crédito y débito) de los últimos 14 días y del mes
        N=next(m.class_ for m in db.Model.registry.mappers if m.class_.__name__=="Nota")
        desde=min(mes,hoy.replace(hour=0,minute=0,second=0,microsecond=0)-timedelta(days=13))
        plata={}
        for f,v in db.session.query(D.fecha,D.total).filter(D.tipo=="venta",D.fecha>=desde): plata[f.date()]=plata.get(f.date(),0)+v
        for f,v,tp in db.session.query(N.fecha,N.total,N.tipo).filter(N.fecha>=desde):
            plata[f.date()]=plata.get(f.date(),0)+(v if tp=="debito" else -v)
        serie=[(d,plata.get(d,0)) for d in dias]
        bajos=sum(0<p.stock<=p.minimo for p in ps); agot=sum(p.stock<=0 for p in ps)
        vend=dict(db.session.query(L.producto_id,g["func"].sum(L.cantidad)).join(D,D.id==L.doc_id).filter(D.tipo=="venta").group_by(L.producto_id).all())
        reponer=sorted((p for p in ps if p.stock<=p.minimo),key=lambda p:(-vend.get(p.id,0),p.stock,p.nombre))[:8]
        return rt("panel.html",fecha=hoy,serie=serie,maxv=max([1]+[v for _,v in serie]),hoyv=plata.get(hoy.date(),0),
            mesv=sum(v for d,v in plata.items() if d>=mes.date()),cobrar=g["saldo"]("1305"),
            valor=sum(p.stock*p.costo for p in ps),compras=sum(x.valor for x in Kardex.query.filter(Kardex.fecha>=mes,Kardex.valor>0)),
            total=len(ps),bajos=bajos,agot=agot,bien=len(ps)-bajos-agot,reponer=reponer,top=top,
            ultimas=D.query.filter_by(tipo="venta").order_by(D.fecha.desc()).limit(6).all())

    @app.route("/categorias",methods=["GET","POST"])
    def categorias():
        if req.method=="POST":
            f=req.form; c=db.session.get(Cat,int(f["id"])) if f.get("id") else None
            if f.get("borrar"):
                Cat.query.filter_by(padre_id=c.id).update({"padre_id":c.padre_id}); Ficha.query.filter_by(cat_id=c.id).update({"cat_id":c.padre_id}); db.session.delete(c)
            else:
                nom=f["nombre"].strip(); pad=int(f["padre"]) if f.get("padre") else None
                if not nom or (c and pad in hijos(c.id)): raise ValueError("Revisa el nombre y la categoría superior")
                if not c: c=Cat(); db.session.add(c)
                c.nombre,c.padre_id=nom,pad
            db.session.commit(); return red("/categorias")
        n={c.id:Ficha.query.filter(Ficha.cat_id.in_(hijos(c.id))).count() for c,_ in arbol()}
        return rt("cats.html",arbol=arbol(),n=n)

    @app.route("/productos")
    def productos():
        q=db.session.query(P,Ficha,Cat.nombre).outerjoin(Ficha,Ficha.producto_id==P.id).outerjoin(Cat,Cat.id==Ficha.cat_id)
        if req.args.get("cat"): q=q.filter(Ficha.cat_id.in_(hijos(int(req.args["cat"]))))
        return rt("prods.html",filas=q.order_by(P.nombre).all())

    CAMPOS="barras descripcion marca referencia proveedor ubicacion foto activo conversiones".split()
    @app.route("/producto",methods=["GET","POST"])
    def producto():
        i=req.args.get("id",type=int); p=db.get_or_404(P,i) if i else None
        if req.method=="POST":
            f=req.form; cod=f["codigo"].strip()
            otro=P.query.filter_by(codigo=cod).first()
            if otro and otro.id!=i: raise ValueError("Ya existe un producto con ese código")
            d=dict(f); d["stock"]=f.get("stock") or 0
            if p: p.codigo=cod; db.session.flush()
            g["guardar_producto"](d); db.session.flush()
            x=ficha(P.query.filter_by(codigo=cod).one().id)
            for c in CAMPOS: setattr(x,c,f.get(c,"").strip())
            x.cat_id=int(f["cat"]) if f.get("cat") else None; x.maximo=num(f.get("maximo") or 0)
            db.session.commit(); return red("/productos")
        return rt("prod.html",p=p,f=db.session.get(Ficha,i) if i else None,arbol=arbol())

    def leer(nombre,raw):
        if nombre.lower().endswith(".xlsx"):
            from openpyxl import load_workbook
            filas=[["" if v is None else int(v) if isinstance(v,float) and v.is_integer() else v for v in r] for r in load_workbook(io.BytesIO(raw),read_only=True,data_only=True).active.values]
        else:
            try: t=raw.decode("utf-8-sig")
            except UnicodeDecodeError: t=raw.decode("latin-1")
            filas=list(csv.reader(io.StringIO(t),delimiter=";" if t.split("\n")[0].count(";") else ","))
        cab=[str(c).strip().lower() for c in filas[0]]
        # en CSV separado por coma, "1,200" son miles; con punto y coma, la coma es decimal
        coma_miles=not nombre.lower().endswith(".xlsx") and ";" not in t.split("\n")[0]
        return [dict(zip(cab,r),_coma_miles=coma_miles) for r in filas[1:]]
    def numero(v,coma_miles,dinero=False):
        if isinstance(v,(int,float)): return float(v)  # celda numérica de Excel
        s=str(v or "").replace("$","").replace("%","").replace(" ","").strip()
        if "," in s and "." in s:  # el último separador es el decimal
            miles="." if s.rfind(",")>s.rfind(".") else ","
            s=s.replace(miles,"")
        elif "," in s:
            if (coma_miles or s.count(",")>1) and re.fullmatch(r"-?[1-9]\d{0,2}(,\d{3})+",s): s=s.replace(",","")
        elif "." in s:
            if (dinero or s.count(".")>1) and re.fullmatch(r"-?[1-9]\d{0,2}(\.\d{3})+",s): s=s.replace(".","")
        try: return float(s.replace(",","."))
        except ValueError: return None
    def importar(filas,margen):
        cats={}
        for bloque in CATS.split(";"):
            nom,pat=bloque.split("|",1)
            c=Cat.query.filter_by(nombre=nom,padre_id=None).first()
            if not c: c=Cat(nombre=nom); db.session.add(c); db.session.flush()
            cats[c.id]=pat
        hay={p.codigo for p in P.query}; n=valor=0
        for r in filas:
            cod=str(r.get("artículo") or r.get("codigo") or r.get("código") or "").strip()[:40]
            nom=str(r.get("descripción") or r.get("nombre") or "").strip()[:150]
            if not cod or not nom or cod in hay: continue
            cm=r["_coma_miles"]; crudo=r.get("cant.",r.get("stock"))
            q=numero(crudo,cm); costo=numero(r.get("valor unitario",r.get("costo")),cm,True) or 0
            venta=numero(r.get("precio"),cm,True) or costo*(1+margen/100)
            avisos=[]
            if q is None or not 0<=q<1e6: avisos.append(f"cantidad en el informe = {str(crudo)[:20]}"); q=0
            def opcional(x,defecto,tope,campo):
                if x is None or str(x).strip()=="": return defecto
                n=numero(x,cm)
                if n is None or not 0<=n<=tope: avisos.append(f"{campo} = {str(x)[:20]}"); return defecto
                return n
            crudo_iva=r.get("iva"); iva=opcional(crudo_iva,19,100,"iva")
            if isinstance(crudo_iva,float) and 0<crudo_iva<1: iva=round(crudo_iva*100,2)  # celda con formato %
            minimo=opcional(r.get("minimo",r.get("mínimo")),0,1e6,"mínimo")
            seccion=str(r.get("seccion") or r.get("sección") or "").strip()[:60]
            cat_id=None
            if seccion:  # la sección del archivo también queda como categoría
                c=next((c for c in Cat.query if c.nombre.casefold()==seccion.casefold()),None)
                if not c: c=Cat(nombre=seccion); db.session.add(c); db.session.flush()
                cat_id=c.id
            if not cat_id: cat_id=next((i for i,x in cats.items() if re.search(x,nom.upper())),None)
            p=P(codigo=cod,nombre=nom,costo=round(costo),precio=round(venta),stock=round(q,6),iva=iva,minimo=minimo,
                seccion=seccion or "General",unidad=str(r.get("unidad") or "und"))
            db.session.add(p); db.session.flush(); hay.add(cod); n+=1; valor+=round(p.stock*p.costo)
            db.session.add(Ficha(producto_id=p.id,cat_id=cat_id,
                descripcion="REVISAR: "+"; ".join(avisos) if avisos else ""))
        if valor: g["asentar"](f"Inventario inicial importado ({n})",[("1435",valor,0),("3105",0,valor)])
        db.session.commit(); return n

    @app.post("/importar")
    def imp():
        a=req.files["archivo"]; n=importar(leer(a.filename,a.read()),num(req.form.get("margen") or 0))
        g["flash"](f"{n} productos nuevos importados (los códigos repetidos se omiten)"); return red("/productos")

    def sembrar():
        if not P.query.first() and os.path.exists("datos.csv"):
            with open("datos.csv","rb") as a: importar(leer("datos.csv",a.read()),float(os.getenv("MARGEN","30")))
    g.update(leer_archivo=leer,numero=numero,importar_filas=lambda f,m:importar(f,m))
    return sembrar
