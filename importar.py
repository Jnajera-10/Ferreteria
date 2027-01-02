"""Importar archivos CSV o Excel con vista previa y selección de filas y columnas."""
import json,re
from datetime import datetime
from vistas import T,pag
from revisar import revisar

# sección: título, página a la que vuelve, campos (clave, nombre, obligatorio, otros nombres de columna)
SEC={
 "productos":("Productos","/productos",[("codigo","Código",1,"código artículo"),("nombre","Nombre",1,"descripción"),("costo","Costo",0,"valor unitario"),("precio","Precio de venta",0,""),("stock","Cantidad",0,"cant. existencia"),("iva","IVA %",0,""),("minimo","Stock mínimo",0,"mínimo"),("seccion","Sección",0,"sección categoría"),("unidad","Unidad",0,"")]),
 "clientes":("Clientes","/clientes",[("nombre","Nombre",1,"cliente"),("nit","NIT o cédula",0,"cedula cédula documento"),("telefono","Celular",0,"teléfono"),("direccion","Dirección",0,"direccion")]),
 "proveedores":("Proveedores","/proveedores",[("nombre","Nombre",1,"proveedor"),("nit","NIT",0,""),("telefono","Celular",0,"teléfono")]),
 "categorias":("Categorías","/categorias",[("nombre","Nombre",1,"categoría categoria"),("padre","Categoría principal",0,"")]),
 "movimientos":("Gastos e ingresos","/movimientos",[("fecha","Fecha (dd/mm/aaaa)",1,""),("tipo","Tipo (gasto o ingreso)",1,""),("valor","Valor",1,""),("pago","Forma de pago",0,"medio"),("concepto","Concepto",1,"descripción")]),
}

def sin(s): return s.lower().translate(str.maketrans("áéíóú","aeiou"))

def montar_importar(g):
    app,db,P,req,ses,red,rt,flash,Mov,As=[g[k] for k in ("app","db","Producto","request","session","redirect","render_template","flash","Mov","Asiento")]
    app.config["MAX_FORM_MEMORY_SIZE"]=16*1024*1024
    def modelo(n): return next(m.class_ for m in db.Model.registry.mappers if m.class_.__name__==n)
    txt=lambda v,n: str("" if v is None else v).strip()[:n]

    def aplicar(sec,filas,cm,actualizar,margen):
        num=g["numero"]; nuevos=cambiados=0; errores=[]
        if sec not in ("productos","clientes","proveedores","categorias","movimientos"): return g["cargar_historial"](sec,filas,cm)
        if sec=="productos":
            crear=[]
            for r in filas:
                cod=txt(r.get("codigo"),40); p=P.query.filter_by(codigo=cod).first()
                if not cod or not txt(r.get("nombre"),150): errores.append("falta código o nombre"); continue
                if not p: crear.append(dict(r,_coma_miles=cm)); continue
                if actualizar:  # stock y costo no se tocan: descuadrarían la contabilidad
                    p.nombre=txt(r["nombre"],150)
                    for k,tope,plata in (("precio",2e9,True),("iva",100,False),("minimo",1e6,False)):
                        v=num(r.get(k),cm,plata) if txt(r.get(k),30) else None
                        if v is not None and 0<=v<=tope: setattr(p,k,round(v) if plata else v)
                    cambiados+=1
            db.session.commit()
            if crear: nuevos=g["importar_filas"](crear,margen)
        elif sec in ("clientes","proveedores","categorias"):
            M=modelo({"clientes":"Cliente","proveedores":"Proveedor","categorias":"Cat"}[sec])
            def hallar(n): return next((x for x in M.query if x.nombre.casefold()==n.casefold()),None)
            for r in filas:
                n=txt(r.get("nombre"),60 if sec=="categorias" else 100)
                if not n or n.casefold()=="consumidor final": errores.append("falta el nombre"); continue
                x=hallar(n)
                if x and not actualizar: continue
                if x: cambiados+=1
                else: x=M(nombre=n); db.session.add(x); nuevos+=1
                for k,l in (("nit",30),("telefono",30),("direccion",150)):
                    if txt(r.get(k),l) and hasattr(x,k): setattr(x,k,txt(r[k],l))
                padre=txt(r.get("padre"),60)
                if sec=="categorias" and padre and padre.casefold()!=n.casefold():
                    y=hallar(padre)
                    if not y: y=M(nombre=padre); db.session.add(y); db.session.flush(); nuevos+=1
                    if y.padre_id!=x.id or x.id is None: x.padre_id=y.id
                db.session.flush()
            db.session.commit()
        else:
            for i,r in enumerate(filas):
                tipo=txt(r.get("tipo"),10).lower(); v=num(r.get("valor"),cm,True); concepto=txt(r.get("concepto"),150)
                medio=txt(r.get("pago"),20).lower() or "efectivo"; f=None
                for formato in ("%d/%m/%Y","%Y-%m-%d","%Y-%m-%d %H:%M:%S","%d-%m-%Y"):
                    try: f=datetime.strptime(txt(r.get("fecha"),19),formato); break
                    except ValueError: pass
                if not f or tipo not in ("gasto","ingreso") or not v or not 0<v<2e9 or not concepto or medio not in ("efectivo","transferencia"):
                    errores.append("fecha, tipo, valor, forma de pago o concepto no válido"); continue
                v=round(v); caja=g["MEDIOS"][medio]
                movs=[("5195",v,0),(caja,0,v)] if tipo=="gasto" else [(caja,v,0),("4295",0,v)]
                db.session.add(As(fecha=f,concepto=f"{tipo.title()}: {concepto} (importado)"[:200],movs=[Mov(cuenta=a,debito=d,credito=c) for a,d,c in movs]))
                nuevos+=1
            db.session.commit()
        return nuevos,cambiados,errores

    @app.route("/importar-csv/<sec>",methods=["GET","POST"])
    def importar_csv(sec):
        if ses.get("rol")!="admin": raise ValueError("Solo el administrador puede importar")
        if sec not in SEC: raise ValueError("Esa sección no permite importar")
        titulo,volver,campos=SEC[sec]; datos=None; auto={}; obs=[]
        if req.method=="POST" and req.form.get("datos") and req.form.get("revisar"):
            datos=json.loads(req.form["datos"])
            auto={k:int(req.form["c_"+k]) if req.form.get("c_"+k) else None for k,*_ in campos}
        elif req.method=="POST" and req.form.get("datos"):
            f=req.form; d=json.loads(f["datos"]); fuera={int(x) for x in f.get("fuera","").split(",") if x}
            col={k:int(f["c_"+k]) for k,*_ in campos if f.get("c_"+k,"")!=""}
            falta=[n for k,n,ob,_ in campos if ob and k not in col]
            if falta: raise ValueError("Elige la columna para: "+", ".join(falta))
            filas=[{k:r[i] for k,i in col.items()} for n,r in enumerate(d["filas"]) if n not in fuera]
            if not filas: raise ValueError("No seleccionaste ninguna fila")
            nuevos,cambiados,errores=aplicar(sec,filas,d["cm"],bool(f.get("actualizar")),g["num"](f.get("margen") or 30))
            if sec not in ("productos","clientes","proveedores","categorias","movimientos"):
                flash(f"{nuevos} registros importados, {cambiados} ya existían"+(f". {len(errores)} con error: {errores[0]}" if errores else "")); return red(volver)
            flash(f"{nuevos} nuevos, {cambiados} actualizados, {len(filas)-nuevos-cambiados if len(filas)>nuevos+cambiados else 0} omitidos"+(f". {len(errores)} con error: {errores[0]}" if errores else ""))
            return red(volver)
        elif req.method=="POST":
            a=req.files["archivo"]
            try: rs=g["leer_archivo"](a.filename,a.read())
            except Exception: raise ValueError("No pude leer el archivo. Usa un CSV o un Excel .xlsx con títulos en la primera fila")
            rs=[r for r in rs if any(txt(v,5) for k,v in r.items() if k!="_coma_miles")]
            if not rs: raise ValueError("El archivo no tiene datos")
            if len(rs)>5000: raise ValueError("Divide el archivo: máximo 5.000 filas por vez")
            cab=[k for k in rs[0] if k!="_coma_miles"]
            datos=dict(cab=cab,cm=rs[0]["_coma_miles"],filas=[[v if isinstance(v,(int,float)) else txt(v,200) for v in (r.get(k,"") for k in cab)] for r in rs])
            for k,n,_,otros in campos:
                nombres={sin(x) for x in [k,n,*otros.split()]}
                auto[k]=next((i for i,c in enumerate(cab) if sin(c) in nombres),None)
        if datos:
            obs=revisar(g,sec,campos,[{k:r[i] for k,i in auto.items() if i is not None} for r in datos["filas"]],datos["cm"])
        niveles=[max((n for n,_ in o),default=0) for o in obs]
        resumen={}
        for o in obs:
            for n,texto in o: resumen[(n,texto)]=resumen.get((n,texto),0)+1
        return rt("importar.html",sec=sec,titulo=titulo,volver=volver,campos=campos,datos=datos,auto=auto,obs=obs,niveles=niveles,
            resumen=sorted(resumen.items(),key=lambda x:(-x[0][0],-x[1])),mal=niveles.count(2),avisos=niveles.count(1))

    T["importar.html"]=pag('''<h1>Importar {{titulo|lower}}</h1>
{% if not datos %}<form method="post" enctype="multipart/form-data" class="hoja campos">@<label>Archivo CSV o Excel<input type="file" name="archivo" accept=".csv,.xlsx" required></label><button class="pri">Ver vista previa</button></form>
<p class="hoja">La primera fila debe tener los títulos. Columnas: {% for c in campos %}{{c[1]}}{{" (obligatoria)" if c[2]}}{{", " if not loop.last}}{% endfor %}.{% if sec=="movimientos" %} Si importas el mismo archivo dos veces, los movimientos quedan repetidos.{% endif %}</p>
{% else %}<form method="post" enctype="multipart/form-data" id="imp" onsubmit="fuera.value=[...document.querySelectorAll('.fila')].map((c,i)=>c.checked?'':i).filter(x=>x!=='').join()">@
<input type="hidden" name="datos" value="{{datos|tojson|forceescape}}"><input type="hidden" name="fuera" id="fuera"><input type="hidden" name="revisar" id="revisar">
<section class="hoja"><h2>1. Qué datos van</h2><div class="campos">{% for k,n,ob,o in campos %}<label>{{n}}{{" *" if ob}}<select name="c_{{k}}" onchange="revisar.value=1;this.form.submit()"><option value="">No importar</option>{% for c in datos.cab %}<option value="{{loop.index0}}" {{"selected" if auto[k]==loop.index0}}>Columna: {{c}}</option>{% endfor %}</select></label>{% endfor %}
{% if sec=="productos" %}<label>Margen si no hay precio (%)<input name="margen" value="30"></label>{% endif %}</div>
{% if sec in ["productos","clientes","proveedores","categorias"] %}<label class="chk"><input type="checkbox" name="actualizar" value="1"> Actualizar los que ya existen{% if sec=="productos" %} (nombre, precio, IVA y mínimo; no cambia cantidad ni costo){% endif %}</label>{% endif %}</section>
<section class="hoja"><h2>2. Revisión</h2><p><b>{{datos.filas|length-mal-avisos}}</b> filas sin problemas, <b style="color:#b26a00">{{avisos}}</b> con avisos y <b style="color:#b3261e">{{mal}}</b> con errores o repetidas (salen desmarcadas).</p>
{% if resumen %}<ul>{% for k,n in resumen[:25] %}<li style="color:{{'#b3261e' if k[0]==2 else '#b26a00'}}">{{k[1]}}: {{n}} fila(s)</li>{% endfor %}</ul><label class="chk"><input type="checkbox" onchange="document.querySelectorAll('tr.ok').forEach(t=>t.hidden=this.checked)"> Ver solo las filas con problemas</label>{% endif %}</section>
<section class="hoja t"><h2>3. Qué filas van ({{datos.filas|length}})</h2><div style="max-height:420px;overflow:auto"><table><tr><th><input type="checkbox" aria-label="Marcar o desmarcar todas" onchange="document.querySelectorAll('.fila').forEach(c=>c.checked=this.checked)"><th>Fila<th>Observaciones{% for c in datos.cab %}<th>{{c}}{% endfor %}{% for r in datos.filas %}{% set i=loop.index0 %}<tr class="{{'ok' if not niveles[i]}}" style="{{'background:rgba(179,38,30,.12)' if niveles[i]==2 else 'background:rgba(247,181,0,.16)' if niveles[i]==1}}"><td><input type="checkbox" class="fila" {{"checked" if niveles[i]<2}} aria-label="Fila {{i+2}}"><td>{{i+2}}<td>{% for n,t in obs[i] %}<div>{{t}}</div>{% endfor %}{% for v in r %}<td>{{"••••" if sec=="usuarios" and auto.get("clave")==loop.index0 else v}}{% endfor %}{% endfor %}</table></div></section>
<p><button class="pri">Importar lo seleccionado</button> <a class="btn" href="/importar-csv/{{sec}}">Cambiar archivo</a></p></form>{% endif %}<p><a href="{{volver}}">Volver</a></p>''')
    pagina={"/productos":"prods.html","/clientes":"clientes.html","/proveedores":"prov.html","/categorias":"cats.html","/movimientos":"movimientos.html"}
    for sec,(titulo,volver,_) in SEC.items():
        nombre=pagina[volver]
        boton='{% if session.rol=="admin" %}<p><a class="btn" href="/importar-csv/'+sec+'">Importar desde archivo</a></p>{% endif %}'
        T[nombre]=T[nombre].replace("</h1>","</h1>"+boton,1)
