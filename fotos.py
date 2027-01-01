"""Imagen por nombre del producto y carga de fotos reales en lote."""
import os,re,unicodedata
from markupsafe import Markup
from vistas import T

# palabras del nombre -> dibujo (se usa la primera que coincida)
ICONOS=[
("TORNILL|PERNO|PUNTILLA|CHAZO|REMACHE|ESPARRAGO","M16 10h16v6H16zM21 16v24l3 5 3-5V16M21 22l6 3M21 29l6 3M21 36l6 3"),
("TUERCA|ARANDELA|WASA","M24 6l16 9v18l-16 9-16-9V15zM24 17a7 7 0 1 0 .1 0"),
("MARTILLO|MACETA|MAZO","M10 14l12-8 12 12-6 5-5-4-13 22-5-4 13-21z"),
("LLAVE|ALICATE|PINZA|HOMBRE SOLO","M31 6a10 10 0 0 0-9 14L8 35l6 6 15-14a10 10 0 0 0 13-13l-7 6-7-7z"),
("DESTORNILL","M30 6l12 12-8 8-12-12zM26 22L8 40l-2 3 3-1 20-17"),
("BROCA|TALADRO","M6 12h26v12H22l-3 16h-9l3-16H6zM32 18h12"),
("DISCO|PULIDORA|SIERRA|SEGUETA","M24 6a18 18 0 1 0 .1 0M24 19a5 5 0 1 0 .1 0"),
("TUBO|PVC|CODO|UNION|NIPLE|TEE ","M8 10h16a14 14 0 0 1 14 14v16H26V24a2 2 0 0 0-2-2H8z"),
("LLAVE DE PASO|VALVULA|GRIFO|DUCHA|REGADERA","M8 18h22a8 8 0 0 1 8 8v6h-8v-6H8zM18 18v-8M12 10h12M34 38v4"),
("CABLE|ALAMBRE|MANGUERA|CUERDA|PIOLA","M24 8a16 16 0 1 0 .1 0M24 15a9 9 0 1 0 .1 0M40 24v18"),
("BOMBILL|LED|LAMPARA|REFLECTOR","M24 6a12 12 0 0 0-6 22v6h12v-6a12 12 0 0 0-6-22M19 39h10M21 44h6"),
("TOMA|INTERRUPTOR|BREAKER|CLAVIJA|ENCHUFE","M10 8h28v32H10zM19 18v8M29 18v8M22 32h4"),
("PINTURA|ESMALTE|VINILO|LACA|ANTICORR","M10 16h28v26H10zM10 16a14 10 0 0 1 28 0M10 25h28"),
("BROCHA|RODILLO|LIJA|ESPATULA","M12 6h24v14H12zM36 13h5v12H24v6M21 31h6v12h-6z"),
("CANDADO|CERRADURA|CHAPA|CERROJO","M11 22h26v20H11zM16 22v-7a8 8 0 0 1 16 0v7M24 29v6"),
("BISAGRA|PASADOR","M10 10h11v28H10zM27 10h11v28H27zM21 14h6M21 24h6M21 34h6"),
("PEGA|SILICON|SELLA|BOXER|ADHESIVO","M18 16h12v28H18zM21 16V9l3-5 3 5v7M18 25h12"),
("CINTA|TEFLON|METRO|FLEXOMETRO","M22 8a15 15 0 1 0 .1 0M22 18a5 5 0 1 0 .1 0M22 38h22v-8"),
("ACEITE|GRASA|LUBRIC|THINNER|SOLVENTE","M14 16h20v28H14zM19 16V8h10v8M24 24c-8 9-2 12 0 12s8-3 0-12"),
("GUANTE|CASCO|GAFA|BOTA|TAPABOCA","M8 32a16 16 0 0 1 32 0M4 32h40v5H4zM21 16v10M27 16v10"),
("MACHETE|PALA|PICA|AZADON","M22 4h4v24h-4zM14 28h20v8l-10 9-10-9z"),
]
CAJA="M6 15l18-9 18 9v18l-18 9-18-9zM6 15l18 9 18-9M24 24v18"

def icono(nombre):
    n=nombre.upper()
    # "LLAVE DE PASO" es plomería, no herramienta
    d="" if "LLAVE DE PASO" not in n else ICONOS[8][1]
    d=d or next((p for k,p in ICONOS if re.search(r"\b(?:%s)"%k,n)),CAJA)
    return Markup(f'<span class="mini" role="img" aria-label="Dibujo ilustrativo"><svg viewBox="0 0 48 48" width="34" height="34" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"><path d="{d}"/></svg></span>')

def clave(t):
    t=unicodedata.normalize("NFKD",t).encode("ascii","ignore").decode()
    return re.sub(r"[^a-z0-9]","",t.lower())

def montar_fotos(g):
    app,db,P=g["app"],g["db"],g["Producto"]; req=g["request"]
    class Foto(db.Model):
        producto_id=db.Column(db.Integer,primary_key=True); tipo=db.Column(db.String(20)); datos=db.Column(db.LargeBinary)
    app.jinja_env.globals["icono"]=icono

    @app.post("/fotos")
    def fotos():
        Ficha=next(m.class_ for m in db.Model.registry.mappers if m.class_.__name__=="Ficha")
        cod={}; nom={}
        for p in P.query: cod[clave(p.codigo)]=p.id; nom[clave(p.nombre)]=p.id
        ok=0; mal=[]
        for a in req.files.getlist("fotos"):
            k=clave(os.path.splitext(a.filename)[0]); i=cod.get(k) or nom.get(k); raw=a.read()
            tipo="image/jpeg" if raw[:3]==b"\xff\xd8\xff" else "image/png" if raw[:4]==b"\x89PNG" else "image/webp" if raw[8:12]==b"WEBP" else None
            if not i or not tipo or len(raw)>500_000: mal.append(a.filename); continue
            db.session.merge(Foto(producto_id=i,tipo=tipo,datos=raw))
            f=db.session.get(Ficha,i)
            if not f: f=Ficha(producto_id=i); db.session.add(f)
            f.foto=f"/foto/{i}?v={len(raw)}"; db.session.flush(); ok+=1
        db.session.commit()
        g["flash"](f"{ok} fotos cargadas"+(f". No se cargaron {len(mal)} (sin producto, formato o más de 500 KB): {', '.join(mal[:5])}" if mal else ""))
        return g["redirect"]("/productos")

    @app.route("/foto/<int:i>")
    def foto(i):
        f=db.get_or_404(Foto,i)
        return app.response_class(f.datos,mimetype=f.tipo,headers={"X-Content-Type-Options":"nosniff"})

a='<span class="mini">{{p.nombre[:1]}}</span>'; assert a in T["prods.html"]
T["prods.html"]=T["prods.html"].replace(a,'{{icono(p.nombre)}}').replace('<div class="hoja t">','''<details class="hoja"><summary>Cargar fotos</summary><p>Nombra cada imagen con el código o el nombre del producto. JPG, PNG o WEBP de hasta 500 KB.</p><form method="post" action="/fotos" enctype="multipart/form-data" class="campos">@<input type="file" name="fotos" accept="image/jpeg,image/png,image/webp" multiple required><button>Cargar fotos</button></form></details>
<div class="hoja t">'''.replace("@",'<input type="hidden" name="csrf" value="{{session.csrf}}">'),1)
