"""Revisa un archivo antes de importarlo. Nivel 2: error o repetido (sale desmarcada). Nivel 1: aviso."""
from collections import Counter
from datetime import datetime
from statistics import median

PLATA=("costo","precio","total","valor","base","esperado","contado","debito","credito")
NUMEROS=PLATA+("stock","iva","minimo","cantidad")
GRUPOS=("ventas","cotizaciones","contabilidad")
MAESTROS={"productos":("Producto","codigo"),"clientes":("Cliente","nombre"),"proveedores":("Proveedor","nombre"),"categorias":("Cat","nombre"),"usuarios":("Usuario","usuario")}

def revisar(g,sec,campos,filas,cm):
    db=g["db"]; obs=[[] for _ in filas]
    def nota(i,texto,nivel=1):
        if (nivel,texto) not in obs[i]: obs[i].append((nivel,texto))
    def txt(r,k): v=r.get(k); return "" if v is None else str(v).strip()
    def modelo(n): return next(m.class_ for m in db.Model.registry.mappers if m.class_.__name__==n)
    def fecha(s):
        for f in ("%d/%m/%Y","%d/%m/%Y %H:%M","%Y-%m-%d","%Y-%m-%d %H:%M","%Y-%m-%d %H:%M:%S","%d-%m-%Y"):
            try: return datetime.strptime(s,f)
            except ValueError: pass
    existentes=set(); nombres={}
    if sec in MAESTROS:
        M,clave=MAESTROS[sec]
        for x in modelo(M).query:
            existentes.add(str(getattr(x,clave)).casefold())
            if sec=="productos": nombres[x.nombre.casefold()]=x.codigo
    clave=MAESTROS.get(sec,(None,None))[1]
    veces=Counter(txt(r,clave).casefold() for r in filas) if clave else Counter()
    nom=Counter(txt(r,"nombre").casefold() for r in filas) if sec=="productos" else Counter()
    iguales=Counter(tuple(txt(r,k) for k,*_ in campos) for r in filas)
    columnas={k:[g["numero"](r.get(k),cm,True) for r in filas if txt(r,k)] for k in PLATA}
    medianas={k:median([abs(x) for x in v if x]) for k,v in columnas.items() if len([x for x in v if x])>=8}
    vistos=set()
    for i,r in enumerate(filas):
        for k,titulo,obligatorio,_ in campos:
            if obligatorio and not txt(r,k): nota(i,f"Falta: {titulo}",2)
        n={}
        for k in NUMEROS:
            if not txt(r,k): continue
            n[k]=g["numero"](r.get(k),cm,k in PLATA)
            if n[k] is None: nota(i,f"{k}: «{txt(r,k)[:20]}» no es un número",2); continue
            if n[k]<0: nota(i,f"{k} negativo")
            if k in medianas and abs(n[k])>50*medianas[k]: nota(i,f"{k} muy alto comparado con el resto")
        if txt(r,"fecha"):
            f=fecha(txt(r,"fecha"))
            if not f: nota(i,f"Fecha no válida: {txt(r,'fecha')[:20]}",2)
            elif f>datetime.now(): nota(i,"La fecha está en el futuro")
            elif f.year<2000: nota(i,"Fecha muy antigua")
        pago=txt(r,"pago").lower().replace("é","e")
        if pago and pago not in ("efectivo","transferencia","credito"): nota(i,f"Forma de pago desconocida: {pago[:20]}",2)
        if clave and txt(r,clave):
            c=txt(r,clave).casefold()
            if veces[c]>1:
                nota(i,"Copia repetida: sale desmarcada" if c in vistos else f"Repetido en el archivo ({veces[c]} veces)",2 if c in vistos else 1)
            vistos.add(c)
            if c in existentes: nota(i,"Ya existe en el sistema")
        if sec=="productos":
            m=txt(r,"nombre").casefold()
            if m and nom[m]>1: nota(i,"Otro producto del archivo tiene el mismo nombre")
            if m in nombres and nombres[m]!=txt(r,"codigo"): nota(i,f"Ese nombre ya existe con el código {nombres[m]}")
            if n.get("precio") is not None and n.get("costo") is not None:
                if 0<n["precio"]<n["costo"]: nota(i,"Precio menor que el costo")
            if n.get("precio")==0: nota(i,"Precio en cero")
            if (n.get("stock") or 0)>100000: nota(i,"Cantidad inusualmente alta")
            if n.get("iva") is not None and n["iva"] not in (0,0.05,0.19,5,19): nota(i,"IVA distinto de 0, 5 o 19 %")
        elif iguales[tuple(txt(r,k) for k,*_ in campos)]>1:
            nota(i,"Fila idéntica a otra del archivo")
        if sec=="movimientos" and txt(r,"tipo").lower() not in ("gasto","ingreso"): nota(i,"El tipo debe ser gasto o ingreso",2)
        if sec in ("ventas","cotizaciones"):
            cod=txt(r,"codigo")
            if cod and not g["Producto"].query.filter_by(codigo=cod).first(): nota(i,f"Producto {cod[:20]} no existe: entra sin detalle")
            if all(n.get(k) is not None for k in ("total","cantidad","precio")):
                if abs(n["cantidad"]*n["precio"]+(n.get("iva") or 0)-n["total"])>2: nota(i,"El total no coincide con cantidad × precio + IVA")
        if sec=="devoluciones" and txt(r,"venta") and not g["ya_importado"]("ventas",txt(r,"venta")[:40]): nota(i,"Esa venta no se ha importado",2)
        if sec=="usuarios":
            if len(txt(r,"clave"))<6: nota(i,"Clave de menos de 6 caracteres",2)
            if txt(r,"rol").lower() not in ("","admin","trabajador"): nota(i,"Rol no válido",2)
        if sec=="caja" and n.get("contado") is not None and n.get("esperado") is not None and n["contado"]!=n["esperado"]: nota(i,"Cierre con diferencia")
        if sec in ("devoluciones","cuentas","deudas","caja","auditoria") and g["ya_importado"](sec,g["llave"](sec,r)): nota(i,"Ya se había importado",2)
    if sec in GRUPOS:
        grupos={}
        for i,r in enumerate(filas): grupos.setdefault(txt(r,"numero")[:40],[]).append(i)
        for k,ids in grupos.items():
            if k and g["ya_importado"](sec,k):
                for i in ids: nota(i,f"El número {k} ya se había importado",2)
            if len({(txt(filas[i],"cliente"),txt(filas[i],"fecha")) for i in ids})>1:
                for i in ids: nota(i,f"El número {k} tiene clientes o fechas distintas",2)
            if sec=="contabilidad":
                suma=lambda c: sum(g["numero"](filas[i].get(c),cm,True) or 0 for i in ids)
                if round(suma("debito"))!=round(suma("credito")):
                    for i in ids: nota(i,f"El asiento {k} no cuadra",2)
                for i in ids:
                    if txt(filas[i],"cuenta").removesuffix(".0") not in g["CUENTAS"]: nota(i,"La cuenta no existe",2)
            if k and any(nv==2 for i in ids for nv,_ in obs[i]):  # un documento entra completo o no entra
                for i in ids: nota(i,f"Se omite todo el número {k} por un error",2)
    return obs
