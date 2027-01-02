"""Usuarios y roles. El admin de ADMIN_USER / ADMIN_PASSWORD siempre existe."""
import os,re
from flask import g as ctx
from werkzeug.security import generate_password_hash
from vistas import T,pag

SOLO_ADMIN=("/reportes","/contabilidad","/auditoria","/usuarios","/inventario","/importar","/proveedores","/precios")
ADM='{% if session.rol=="admin" %}'

def montar_usuarios(g):
    app,db,U,req,ses,red,rt,flash,abort=[g[k] for k in ("app","db","Usuario","request","session","redirect","render_template","flash","abort")]
    principal=os.getenv("ADMIN_USER","admin")

    @app.before_request
    def permisos():
        if req.path=="/login" or not ses.get("ok"): return
        uid=ses.get("uid"); u=db.session.get(U,uid) if uid else None
        # sesión vieja o usuario borrado: volver a entrar
        if "rol" not in ses or (uid and (not u or u.usuario!=ses.get("usuario"))):
            ses.clear(); return red("/login")
        if u: ses["rol"]=u.rol
        if ses["rol"]!="admin" and any(req.path==r or req.path.startswith(r+"/") for r in SOLO_ADMIN):
            ctx.error="Sin permiso"; flash("Esa sección es solo para el administrador"); return red("/")

    @app.route("/usuarios",methods=["GET","POST"])
    def usuarios():
        if req.method=="POST":
            f=req.form; u=db.session.get(U,int(f["id"])) if f.get("id") else None
            if f.get("id") and not u: abort(404)
            if f.get("borrar"):
                db.session.delete(u); db.session.commit(); flash("Usuario borrado"); return red("/usuarios")
            rol=f.get("rol"); clave=f.get("clave","")
            if rol not in ("admin","trabajador"): abort(400)
            if clave and len(clave)<6 or not u and not clave: raise ValueError("La contraseña debe tener al menos 6 caracteres")
            if not u:
                nombre=f.get("usuario","").strip()
                if not nombre or len(nombre)>40: raise ValueError("Escribe un nombre de usuario de máximo 40 letras")
                if nombre==principal or U.query.filter_by(usuario=nombre).first(): raise ValueError("Ese usuario ya existe")
                u=U(usuario=nombre); db.session.add(u)
            u.rol=rol
            if clave: u.clave=generate_password_hash(clave)
            db.session.commit(); flash("Usuario guardado"); return red("/usuarios")
        return rt("usuarios.html",lista=U.query.order_by(U.usuario).all(),principal=principal)

    # menú: ocultar lo restringido
    b=re.sub(r'<a href="/(?:contabilidad|reportes)"[^>]*>[^<]*</a>',lambda m:ADM+m[0]+'{% endif %}',T["base.html"])
    b=b.replace('<form method="post" action="/salir">',ADM+'<small>Administración</small><a href="/usuarios">Usuarios</a><a href="/auditoria">Auditoría</a>{% endif %}<form method="post" action="/salir">',1)
    viejo="u.innerHTML='Administrador <i>A</i>';"
    assert viejo in b
    T["base.html"]=b.replace(viejo,"const quien={{(session.usuario or '')|tojson}};u.textContent=quien+({{(session.rol=='admin')|tojson}}?' (admin) ':' (trabajador) ');u.append(Object.assign(document.createElement('i'),{textContent:quien.slice(0,1).toUpperCase()}));")

    # ocultar costos y márgenes al trabajador
    def ocultar(nombre,trozo):
        assert trozo in T[nombre],(nombre,trozo)
        T[nombre]=T[nombre].replace(trozo,ADM+trozo+'{% endif %}')
    for x in ('<th>Costo','<th>Margen %','<td class="d">{{p.costo|cop}}','<td class="d">{{((p.precio-p.costo)/p.precio*100)|round|int if p.precio else 0}}'):
        ocultar("prods.html",x)
    x='{{c("costo","Precio de compra",p.costo if p)}}'
    assert x in T["prod.html"]
    T["prod.html"]=T["prod.html"].replace(x,'{% if session.rol=="admin" or not p %}'+x+'{% endif %}')
    # el trabajador registra gastos y compras, sin ver totales ni el listado
    for ini,fin in (('<form method="get" class="campos">','<section class="hoja"><h2>Registrar movimiento'),('<section class="hoja"><h2>Movimientos del mes','<script>const tipo')):
        t=T["movimientos.html"]; a,z=t.index(ini),t.index(fin)
        T["movimientos.html"]=t[:a]+ADM+t[a:z]+'{% endif %}'+t[z:]
    ocultar("movimientos.html",'<option value="ingreso">Ingreso</option>')
    extra='<option value="pago">Pago a un proveedor</option>'
    marca='<option value="ingreso">Ingreso</option>'
    T["movimientos.html"]=T["movimientos.html"].replace(marca,marca+extra).replace('<section class="hoja"><h2>Registrar movimiento',
        ADM+'<p class="hoja">Te deben por ventas a crédito: <b>{{cobrar|cop}}</b> (<a href="/cuentas">registrar abonos</a>). Debes a proveedores: <b>{{pagar|cop}}</b>.</p>{% endif %}<section class="hoja"><h2>Registrar movimiento')
    T["movimientos.html"]=T["movimientos.html"].replace('href="/inventario"','href="/producto"')
    T["prods.html"]=re.sub(r'<details class="hoja"><summary>Importar.*?</details>',lambda m:ADM+m[0]+'{% endif %}',T["prods.html"],flags=re.S)

T["usuarios.html"]=pag('''<h1>Usuarios</h1><p>El trabajador registra gastos y compras, pero no ve reportes, contabilidad, totales ni la auditoría.</p>
<form method="post" class="hoja campos">@<label>Usuario<input name="usuario" required maxlength="40"></label><label>Contraseña<input type="password" name="clave" required minlength="6" autocomplete="new-password"></label><label>Tipo<select name="rol"><option value="trabajador">Trabajador</option><option value="admin">Administrador</option></select></label><button class="pri">Crear usuario</button></form>
<section class="hoja"><p><b>{{principal}}</b>: administrador principal</p>{% for u in lista %}<form method="post" class="campos">@<input type="hidden" name="id" value="{{u.id}}"><b>{{u.usuario}}</b><label>Tipo<select name="rol"><option value="trabajador">Trabajador</option><option value="admin" {{"selected" if u.rol=="admin"}}>Administrador</option></select></label><label>Nueva contraseña<input type="password" name="clave" minlength="6" placeholder="Sin cambios" autocomplete="new-password"></label><button>Guardar</button><button name="borrar" value="1" formnovalidate onclick="return confirm('¿Borrar este usuario?')">Borrar</button></form>{% endfor %}</section>''')
