"""Reporte de ganancias y pérdidas."""
import csv,io,json
from datetime import datetime,date,timedelta
from vistas import T,pag

def montar_reportes(g):
    app,db,Doc,L,P,As,Mov=[g[k] for k in ("app","db","Doc","Linea","Producto","Asiento","Mov")]
    req,rt,func=g["request"],g["render_template"],g["func"]
    def rango(a,b): return datetime.combine(a,datetime.min.time()),datetime.combine(b+timedelta(1),datetime.min.time())
    def resultado(a,b):
        i,f=rango(a,b)
        s={c:(d or 0)-(h or 0) for c,d,h in db.session.query(Mov.cuenta,func.sum(Mov.debito),func.sum(Mov.credito))
           .join(As,As.id==Mov.asiento_id).filter(As.fecha>=i,As.fecha<f).group_by(Mov.cuenta)}
        r=dict(ventas=-s.get("4135",0),costo=s.get("6135",0),otros=-s.get("4295",0),gastos=s.get("5195",0))
        r["bruta"]=r["ventas"]-r["costo"]; r["neta"]=r["bruta"]+r["otros"]-r["gastos"]
        return r
    def incluye(d): return d.iva and sum(round(l.precio*l.cantidad) for l in d.lineas)==d.subtotal+d.iva
    def por_producto(a,b):
        i,f=rango(a,b); r={}
        def sumar(l,q,venta):
            x=r.setdefault(l.producto_id,[l.producto.codigo,l.producto.nombre,0,0,0]); x[2]+=q; x[3]+=venta; x[4]+=round(l.costo*q)
        for d in Doc.query.filter(Doc.tipo=="venta",Doc.fecha>=i,Doc.fecha<f):
            inc=incluye(d)
            for l in d.lineas:
                v=round(l.precio*l.cantidad); sumar(l,l.cantidad,round(v/(1+l.iva/100)) if inc else v)
        # devoluciones del período (notas crédito)
        N=next(m.class_ for m in db.Model.registry.mappers if m.class_.__name__=="Nota")
        for n in N.query.filter(N.fecha>=i,N.fecha<f,N.tipo=="credito"):
            for x in json.loads(n.detalle or "[]"):
                l=db.session.get(L,x["linea"]); sumar(l,-x["cant"],-x["valor"])
        return sorted((dict(codigo=c,nombre=n,cant=q,venta=v,costo=k,util=v-k,margen=(v-k)/v*100 if v else 0) for c,n,q,v,k in r.values()),key=lambda x:-x["util"])

    @app.route("/reportes")
    def reportes():
        hoy=g["ahora"]().date()
        try:
            a=date.fromisoformat(req.args.get("desde") or hoy.replace(day=1).isoformat())
            b=date.fromisoformat(req.args.get("hasta") or hoy.isoformat())
        except ValueError: raise ValueError("Fecha no válida")
        if b<a: raise ValueError("La fecha final es anterior a la inicial")
        filas=por_producto(a,b)
        if req.args.get("csv"):
            s=io.StringIO(); w=csv.writer(s,delimiter=";"); w.writerow("Código Producto Cantidad Venta Costo Utilidad Margen%".split())
            seg=lambda t:"'"+t if t[:1] in "=+-@" else t
            for x in filas: w.writerow([seg(x["codigo"]),seg(x["nombre"]),x["cant"],x["venta"],x["costo"],x["util"],round(x["margen"],1)])
            return app.response_class("\ufeff"+s.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=ganancias.csv"})
        r=resultado(a,b); dias=(b-a).days+1; ant=resultado(a-timedelta(dias),a-timedelta(1)); cop=g["cop"]; av=[]
        if not r["ventas"] and not r["gastos"]: av.append("No hay ventas ni gastos en este período.")
        else:
            av.append(f"{'Ganancia' if r['neta']>=0 else 'PÉRDIDA'} neta de {cop(abs(r['neta']))}.")
            if r["ventas"]: av.append(f"De cada $100 vendidos quedan ${r['neta']/r['ventas']*100:.1f} de utilidad neta.")
            if ant["ventas"]: av.append(f"Las ventas {'subieron' if r['ventas']>=ant['ventas'] else 'bajaron'} {abs(r['ventas']/ant['ventas']-1)*100:.0f} % frente a los {dias} días anteriores.")
            if r["gastos"]>r["bruta"]: av.append("Los gastos superan la utilidad bruta.")
        mal=[x["nombre"] for x in filas if x["util"]<0]
        if mal: av.append(f"Vendidos con pérdida ({len(mal)}): {', '.join(mal[:5])}. Revisa su precio.")
        sin=[x["nombre"] for x in filas if x["cant"]>0 and not x["costo"]]
        if sin: av.append(f"Sin costo registrado ({len(sin)}): {', '.join(sin[:5])}. La utilidad está inflada.")
        bajo=sum(0<=x["margen"]<10 for x in filas if x["venta"]>0)
        if bajo: av.append(f"{bajo} producto(s) dejan menos del 10 % de margen.")
        meses=[]; m=b.replace(day=1)
        for _ in range(6):
            sig=(m+timedelta(32)).replace(day=1); meses.insert(0,(m.strftime("%m/%Y"),resultado(m,min(sig-timedelta(1),b))["neta"])); m=(m-timedelta(1)).replace(day=1)
        fin=hoy.replace(day=1)-timedelta(1)
        atajos=[("Este mes",hoy.replace(day=1),hoy),("Mes anterior",fin.replace(day=1),fin),("Este año",hoy.replace(month=1,day=1),hoy)]
        return rt("reportes.html",a=a,b=b,r=r,ant=ant,av=av,filas=filas,meses=meses,tope=max([1]+[abs(v) for _,v in meses]),
            ajustes=r["ventas"]-sum(x["venta"] for x in filas),atajos=atajos)

T["reportes.html"]=pag('''<h1>Ganancias y pérdidas</h1><form class="hoja campos no"><label>Desde<input type="date" name="desde" value="{{a}}"></label><label>Hasta<input type="date" name="hasta" value="{{b}}"></label><button class="pri">Ver reporte</button>{% for n,x,y in atajos %}<a class="btn" href="?desde={{x}}&hasta={{y}}">{{n}}</a>{% endfor %}<a class="btn" href="?desde={{a}}&hasta={{b}}&csv=1">Descargar para Excel</a></form>
<section class="hoja"><h2>Análisis</h2><ul>{% for x in av %}<li>{{x}}{% endfor %}</ul></section>
<section class="hoja t"><table><tr><th>Estado de resultados<th class="d">Período<th class="d">Anterior{% for n,k in [("Ventas netas","ventas"),("(-) Costo de ventas","costo"),("Utilidad bruta","bruta"),("(+) Otros ingresos","otros"),("(-) Gastos","gastos"),("Utilidad neta","neta")] %}<tr><td>{{n}}<td class="d">{{r[k]|cop}}<td class="d">{{ant[k]|cop}}{% endfor %}</table></section>
<section class="hoja t"><h2>Utilidad neta, últimos 6 meses</h2><table>{% for m,v in meses %}<tr><td>{{m}}<td style="width:60%"><div style="height:14px;width:{{v|abs/tope*100}}%;background:{{'#b3261e' if v<0 else '#2e7d32'}}"></div><td class="d">{{v|cop}}{% endfor %}</table></section>
<section class="hoja t"><h2>Ganancia por producto</h2><table class="dt"><thead><tr><th>Código<th>Producto<th>Cant.<th>Venta<th>Costo<th>Utilidad<th>Margen %</tr></thead><tbody>{% for x in filas %}<tr><td>{{x.codigo}}<td>{{x.nombre}}<td class="d">{{x.cant|cant}}<td class="d">{{x.venta|cop}}<td class="d">{{x.costo|cop}}<td class="d">{{x.util|cop}}<td class="d">{{x.margen|round|int}}{% endfor %}</tbody></table>{% if ajustes %}<p>Ajustes de notas sin producto (descuentos o cobros): {{ajustes|cop}}</p>{% endif %}</section>''')
T["base.html"]=T["base.html"].replace('>Contabilidad</a>','>Contabilidad</a><a href="/reportes">Reportes</a>',1)
