"""Carga del historial anterior. Solo guarda registros: no mueve inventario ni crea asientos
(excepto saldos iniciales y contabilidad, que sí son cuentas)."""
from datetime import datetime
from werkzeug.security import generate_password_hash
from importar import SEC
from vistas import T

def c(k,n,ob=0,otros=""): return (k,n,ob,otros)
DOCS=[c("numero","Número del documento",1,"número factura venta cotización"),c("fecha","Fecha",1),c("cliente","Cliente",1),c("nit","NIT o cédula",0,"cedula"),c("pago","Forma de pago",0,"medio"),
      c("codigo","Código de producto"),c("cantidad","Cantidad"),c("precio","Precio unitario"),c("iva","IVA en pesos"),c("total","Total de la fila",0,"valor")]
SEC.update({
 "ventas":("Ventas anteriores","/historial",DOCS),
 "cotizaciones":("Cotizaciones anteriores","/cotizaciones",DOCS),
 "devoluciones":("Devoluciones anteriores","/devoluciones",[c("venta","Número de la venta (ya importada)",1,"número factura"),c("fecha","Fecha",1),c("motivo","Motivo",1),c("valor","Valor sin IVA",1),c("iva","IVA en pesos")]),
 "cuentas":("Deudas de clientes (saldos iniciales)","/cuentas",[c("cliente","Cliente",1,"nombre"),c("nit","NIT o cédula",0,"cedula"),c("fecha","Fecha",1),c("valor","Saldo pendiente",1,"saldo debe")]),
 "deudas":("Deudas con proveedores (saldos iniciales)","/proveedores",[c("proveedor","Proveedor",1,"nombre"),c("fecha","Fecha",1),c("valor","Saldo pendiente",1,"saldo")]),
 "caja":("Cierres de caja","/caja",[c("fecha","Fecha",1),c("usuario","Quién cerró",0,"quién"),c("base","Base inicial",0,"base"),c("esperado","Esperado",1),c("contado","Contado",1),c("nota","Observación")]),
 "contabilidad":("Asientos contables","/contabilidad",[c("numero","Número del asiento",1,"asiento número"),c("fecha","Fecha",1),c("concepto","Concepto",1),c("cuenta","Cuenta",1),c("debito","Débito",0,"debe"),c("credito","Crédito",0,"haber")]),
 "usuarios":("Usuarios","/usuarios",[c("usuario","Usuario",1,"nombre"),c("clave","Clave (mínimo 6)",1,"contraseña password"),c("rol","Rol (admin o trabajador)")]),
 "auditoria":("Registros de auditoría","/auditoria",[c("fecha","Fecha",1),c("usuario","Usuario",1),c("accion","Acción",1),c("detalle","Detalle")]),
})

def montar_historial(g):
    app,db,Doc,Linea,P,As,Mov,U,Aud,ses,req=[g[k] for k in ("app","db","Doc","Linea","Producto","Asiento","Mov","Usuario","Auditoria","session","request")]
    C,I,S=db.Column,db.Integer,db.String
    class Historico(db.Model):  # evita importar dos veces lo mismo y guarda el número anterior
        id=C(I,primary_key=True); tipo=C(S(20),index=True); numero=C(S(200),index=True); doc_id=C(I,index=True)
    def modelo(n): return next(m.class_ for m in db.Model.registry.mappers if m.class_.__name__==n)
    txt=lambda v,n=200: str("" if v is None else v).strip()[:n]
    def fecha(v):
        for f in ("%d/%m/%Y","%d/%m/%Y %H:%M","%Y-%m-%d","%Y-%m-%d %H:%M","%Y-%m-%d %H:%M:%S","%d-%m-%Y"):
            try: return datetime.strptime(txt(v),f)
            except ValueError: pass
        raise ValueError(f"fecha no válida: {txt(v,20) or 'vacía'}")

    def llave(sec,r): return "|".join(txt(r.get(x),60) for x,*_ in SEC[sec][2] if x!="clave")[:200]
    g["llave"]=llave
    g["ya_importado"]=lambda sec,n: Historico.query.filter_by(tipo=sec,numero=n).first() is not None
    def cargar(sec,filas,cm):
        def plata(v,obligatorio=False):
            if not txt(v):
                if obligatorio: raise ValueError("falta un valor")
                return 0
            n=g["numero"](v,cm,True)
            if n is None or not -2e9<n<2e9: raise ValueError(f"número no válido: {txt(v,20)}")
            return round(n)
        grupos={}
        for i,r in enumerate(filas):
            k=txt(r.get("numero"),40) if sec in ("ventas","cotizaciones","contabilidad") else str(i)
            grupos.setdefault(k,[]).append(r)
        nuevos=repetidos=0; errores=[]
        for k,rs in grupos.items():
            r=rs[0]
            try:
                with db.session.begin_nested():  # un registro con error no daña los demás
                    if not k: raise ValueError("falta el número")
                    numero=k if sec in ("ventas","cotizaciones","contabilidad") else g["llave"](sec,r)
                    if sec=="usuarios": numero=txt(r.get("usuario"),40)
                    if sec!="usuarios" and Historico.query.filter_by(tipo=sec,numero=numero).first(): repetidos+=1; continue
                    doc_id=None; f=fecha(r.get("fecha")) if sec!="usuarios" else None
                    if sec in ("ventas","cotizaciones"):
                        total=iva=0; lineas=[]
                        for x in rs:
                            cant=g["numero"](x.get("cantidad"),cm) or 0; precio=plata(x.get("precio")); li=plata(x.get("iva"))
                            t=plata(x.get("total")) or round(cant*precio)+li
                            total+=t; iva+=li
                            p=P.query.filter_by(codigo=txt(x.get("codigo"),40)).first() if txt(x.get("codigo")) else None
                            if p and cant>0: lineas.append(Linea(producto=p,cantidad=cant,precio=precio or round((t-li)/cant),costo=p.costo,iva=round(li*100/(t-li)) if t>li else 0))
                        if total<=0 or not txt(r.get("cliente")): raise ValueError("falta el cliente o el total")
                        pago=txt(r.get("pago"),15).lower().replace("é","e") or "efectivo"
                        if pago not in g["MEDIOS"]: raise ValueError("forma de pago: efectivo, transferencia o credito")
                        d=Doc(tipo="venta" if sec=="ventas" else "cotizacion",fecha=f,cliente=txt(r["cliente"],120),nit=txt(r.get("nit"),30),pago=pago,
                              subtotal=total-iva,iva=iva,retencion=0,rete_ica=0,total=total,estado="historico",lineas=lineas)
                        db.session.add(d); db.session.flush(); doc_id=d.id
                    elif sec=="devoluciones":
                        h=Historico.query.filter_by(tipo="ventas",numero=txt(r.get("venta"),40)).first()
                        if not h: raise ValueError(f"primero importa la venta {txt(r.get('venta'),20)}")
                        sub=plata(r.get("valor"),True); iva=plata(r.get("iva"))
                        if sub<=0: raise ValueError("el valor debe ser mayor que 0")
                        db.session.add(modelo("Nota")(fecha=f,doc_id=h.doc_id,tipo="credito",motivo=txt(r.get("motivo")),medio="efectivo",subtotal=sub,iva=iva,retencion=0,rete_ica=0,total=sub+iva,detalle="[]"))
                    elif sec in ("cuentas","deudas"):
                        v=plata(r.get("valor"),True); nombre=txt(r.get("cliente" if sec=="cuentas" else "proveedor"),100)
                        if v<=0 or not nombre: raise ValueError("falta el nombre o el saldo")
                        if sec=="cuentas":
                            d=Doc(tipo="saldo",fecha=f,cliente=nombre,nit=txt(r.get("nit"),30),pago="credito",subtotal=v,iva=0,retencion=0,rete_ica=0,total=v,estado="saldo")
                            db.session.add(d); db.session.flush(); doc_id=d.id; movs=[("1305",v,0),("3105",0,v)]
                        else:
                            Pr=modelo("Proveedor")
                            p=next((x for x in Pr.query if x.nombre.casefold()==nombre.casefold()),None)
                            if not p: p=Pr(nombre=nombre); db.session.add(p); db.session.flush()
                            db.session.add(modelo("CtaProv")(fecha=f,prov_id=p.id,valor=v,concepto="Saldo inicial")); movs=[("3105",v,0),("2205",0,v)]
                        db.session.add(As(fecha=f,concepto=f"Saldo inicial: {nombre}"[:200],movs=[Mov(cuenta=a,debito=x,credito=y) for a,x,y in movs]))
                    elif sec=="caja":
                        db.session.add(modelo("Cierre")(fecha=f,usuario=txt(r.get("usuario"),40),base=plata(r.get("base")),esperado=plata(r.get("esperado"),True),contado=plata(r.get("contado"),True),nota=txt(r.get("nota"))))
                    elif sec=="contabilidad":
                        movs=[]
                        for x in rs:
                            cta=txt(x.get("cuenta"),8).removesuffix(".0")
                            if cta not in g["CUENTAS"]: raise ValueError(f"asiento {k}: la cuenta {cta} no existe en el sistema")
                            movs.append((cta,plata(x.get("debito")),plata(x.get("credito"))))
                        if sum(m[1] for m in movs)!=sum(m[2] for m in movs): raise ValueError(f"asiento {k}: no cuadra")
                        db.session.add(As(fecha=f,concepto=(txt(r.get("concepto"))+" (importado)")[-200:],movs=[Mov(cuenta=a,debito=x,credito=y) for a,x,y in movs]))
                    elif sec=="usuarios":
                        clave=txt(r.get("clave"),100); rol=txt(r.get("rol"),12).lower() or "trabajador"
                        if not numero or len(clave)<6 or rol not in ("admin","trabajador"): raise ValueError("revisa usuario, clave (mínimo 6) y rol")
                        if U.query.filter_by(usuario=numero).first() or numero=="admin": repetidos+=1; continue
                        db.session.add(U(usuario=numero,clave=generate_password_hash(clave),rol=rol))
                    else:
                        db.session.add(Aud(fecha=f,usuario=txt(r.get("usuario"),40),accion=("Importado: "+txt(r.get("accion")))[:60],detalle=txt(r.get("detalle"),1000)))
                    if sec!="usuarios": db.session.add(Historico(tipo=sec,numero=numero,doc_id=doc_id))
                    nuevos+=1
            except ValueError as e: errores.append(str(e))
        db.session.commit()
        return nuevos,repetidos,errores
    g["cargar_historial"]=cargar

    app.jinja_env.globals["importado"]=lambda i:Historico.query.filter(Historico.doc_id==i,Historico.tipo.in_(["ventas","cotizaciones","cuentas"])).first()
    T["doc.html"]=T["doc.html"].replace('</article>','</article>{% set h=importado(d.id) %}{% if h %}<p class="recibo no">Registro importado del sistema anterior{% if h.tipo!="cuentas" %}, N.º {{h.numero}}{% endif %}.</p>{% endif %}',1)

    BOTONES={"/historial":"ventas","/cotizaciones":"cotizaciones","/devoluciones":"devoluciones","/cuentas":"cuentas","/proveedores":"deudas","/caja":"caja","/contabilidad":"contabilidad","/usuarios":"usuarios","/auditoria":"auditoria"}
    @app.after_request
    def boton(r):
        sec=BOTONES.get(req.path)
        if sec and req.method=="GET" and r.status_code==200 and ses.get("rol")=="admin":
            r.set_data(r.get_data(as_text=True).replace("</h1>",f'</h1><p class="no"><a class="btn" href="/importar-csv/{sec}">Importar {SEC[sec][0].lower()}</a></p>',1))
        return r
