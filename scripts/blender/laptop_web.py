# Laptop del coach con su teléfono al lado, para «Tu panel» en la web de OneProtocol.
# blender -b -P laptop_web.py -- <salida> [muestras] hero <panel.png>
#   Tres cuartos con el panel puesto en la pantalla: hero-laptop.png
import bpy, bmesh, math, sys, json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
SALIDA = argv[0].rstrip("/\\"); MUESTRAS = int(argv[1]) if len(argv) > 1 else 128
HERO = len(argv) > 3 and argv[2] == "hero"; PANTALLA = argv[3] if HERO else None
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

SW, SH = 29.6, 29.6 / 1.54                  # pantalla 1,54:1, la de una laptop de 14"
BL, BT, BB = .58, .62, .95                 # bisel lateral, superior e inferior
LW, LH, LT = SW + 2*BL, SH + BT + BB, .48   # tapa
BW, BD, BH = LW + 1.4, 22.0, 1.2            # base: ancho (algo más que la tapa), fondo, alto
INCL, PICADO = (8, 10) if HERO else (3, 2.5)                       # tapa inclinada hacia atrás; cámara mirando hacia abajo

def rect(w, h, r, seg=20):
    p = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90*i/seg); p.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    return p
def losa(n, w, h, r, z0, z1, bisel=0.0, seg=20):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in rect(w, h, r, seg)])
    e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[g for g in e["geom"] if isinstance(g, bmesh.types.BMVert)], vec=(0, 0, z1-z0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bisel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z) < 1e-6], offset=bisel, segments=6, profile=0.5, affect='EDGES')
    me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    return o
def plano(n, w, h, r, m):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in rect(w, h, r)]); bmesh.ops.triangulate(bm, faces=[f])
    me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); me.materials.append(m); return o
def mat(n, c, metal=0.0, rough=0.3, coat=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    return m
alu = mat("alu", (0.15, 0.158, 0.18), 0.92, 0.28)
frente = mat("frente", (0.003, 0.003, 0.004), rough=0.3, coat=0.15)
frente.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.08   # vidrio negro: sin el reflejo gris de la luz frontal
teclas = mat("teclas", (0.012, 0.012, 0.014), rough=0.55)
pozo = mat("pozo", (0.02, 0.02, 0.022), 0.6, 0.5)
pad = mat("pad", (0.40, 0.41, 0.44), 0.6, 0.30)
hueco_m = bpy.data.materials.new("hueco"); hueco_m.use_nodes = True; N = hueco_m.node_tree.nodes; N.clear()
hueco_m.node_tree.links.new(N.new("ShaderNodeHoldout").outputs[0], N.new("ShaderNodeOutputMaterial").inputs[0])

# Base: losa en XZ (la cara de arriba en y=0), de la bisagra (z<0) hacia la cámara (z>0)
base = losa("base", BW, BD, 1.3, 0, BH, .5); base.rotation_euler = (math.radians(90), 0, 0); base.location = (0, 0, BD/2 - .9)
base.data.materials.append(alu)
# Muesca para abrir la tapa, al centro del filo frontal
muesca = plano("muesca", 5.0, .62, .3, mat("muesca", (0.09, 0.092, 0.1), 0.9, 0.3)); muesca.location = (0, -.16, BD - .9 + .012)
# Encima de la base: pozo del teclado, teclas y trackpad (planos acostados)
def acostado(o, y, z): o.rotation_euler = (math.radians(-90), 0, 0); o.location = (0, y, z); return o
acostado(plano("pozo", 27.4, 10.2, .5, pozo), .004, 6.4)
filas = [(0.62, 14), (1.0, 14), (1.0, 14), (1.0, 13), (1.0, 12), (1.0, 0)]
z = 1.75
for alto, n in filas:
    h = 1.5 * alto; zc = z + h/2
    if n:
        paso = 26.6 / n
        for i in range(n):
            k = losa("tecla", paso - .26, h - .26, .14, 0, .06); acostado(k, .006, zc); k.location.x = -13.3 + paso*(i + .5); k.data.materials.append(teclas)
    else:                                      # última fila: espacio y flechas
        for x0, w in ((-13.3, 2.0), (-11.05, 2.0), (-8.8, 2.4), (-6.15, 10.6), (4.7, 2.4), (7.35, 1.9), (9.5, 1.9), (11.55, 1.75)):
            k = losa("tecla", w - .26, h - .26, .14, 0, .06); acostado(k, .006, zc); k.location.x = x0 + w/2; k.data.materials.append(teclas)
    z += h
acostado(plano("trackpad", 13.4, 8.0, .55, pad), .003, 16.4)

# Tapa: pivote en la bisagra, inclinada hacia atrás
bis = bpy.data.objects.new("bisagra", None); sc.collection.objects.link(bis); bis.location = (0, .22, -.55)
tapa = losa("tapa", LW, LH, .95, -LT, 0, .16); tapa.parent = bis; tapa.location = (0, LH/2, 0)
tapa.data.materials.append(alu); tapa.data.materials.append(frente)
for p in tapa.data.polygons: p.material_index = 1 if (p.normal.z > .97 and p.center.z > -.01) else 0
tapa.modifiers.new("n", "WEIGHTED_NORMAL").keep_sharp = True
cy_pant = -LH/2 + BB + SH/2
if HERO:
    pm = bpy.data.materials.new("panel"); pm.use_nodes = True; N2, L2 = pm.node_tree.nodes, pm.node_tree.links; N2.clear()
    tx = N2.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(PANTALLA); tx.interpolation = "Cubic"; tx.extension = "EXTEND"
    em = N2.new("ShaderNodeEmission"); L2.new(tx.outputs["Color"], em.inputs["Color"])
    gl = N2.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.3; gl.inputs["Color"].default_value = (.05, .05, .05, 1)
    ad = N2.new("ShaderNodeAddShader"); L2.new(em.outputs[0], ad.inputs[0]); L2.new(gl.outputs[0], ad.inputs[1]); L2.new(ad.outputs[0], N2.new("ShaderNodeOutputMaterial").inputs[0])
pant = plano("pantalla", SW, SH, .35, pm if HERO else hueco_m)
if HERO:
    me = pant.data; uv = me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        co = me.vertices[lp.vertex_index].co; uv.data[lp.index].uv = ((co.x + SW/2)/SW, (co.y + SH/2)/SH)
pant.parent = tapa; pant.location = (0, cy_pant, .003)
bis.rotation_euler = (math.radians(-INCL), 0, 0)
if not HERO:                                   # de frente el teclado casi no se ve: solo distrae en la ranura
    for o in sc.objects:
        if o.name.startswith(("tecla", "pozo", "trackpad")): o.hide_render = True

w = bpy.data.worlds.new("m"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.018, .019, .022, 1)
def luz(n, loc, rot, tx, ty, e, c):
    l = bpy.data.lights.new(n, "AREA"); l.energy = e; l.color = c; l.shape = "RECTANGLE"; l.size = tx; l.size_y = ty
    o = bpy.data.objects.new(n, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; return o
luz("principal", (-20, 30, 34), (-40, -30, 0), 18, 18, 4200, (.96, .98, 1.0))
luz("borde_izq", (-30, 8, 8), (90, 0, -90), 3, 50, 2600, (.86, .92, 1.0))
luz("borde_der", (30, 10, 8), (90, 0, 90), 2.4, 50, 2300, (.07, .30, 1.0))
luz("alto", (0, 40, 6), (-80, 0, 0), 40, 4, 1500, (1, 1, 1))
luz("frontal", (0, 4, 46), (0, 0, 0), 40, 6, 700, (.9, .94, 1.0))

cd = bpy.data.cameras.new("cam"); cd.type = "ORTHO"; cd.ortho_scale = 37.5
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
d = 90; a = math.radians(PICADO); objetivo = Vector((0, 9.6, 3))
cam.location = objetivo + Vector((0, d*math.sin(a), d*math.cos(a))); cam.rotation_euler = (-a, 0, 0)
r = sc.render; r.engine = "CYCLES"; r.film_transparent = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
r.resolution_x, r.resolution_y, r.resolution_percentage = 2400, 2400, 100
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
cyc = sc.cycles; cyc.samples = MUESTRAS; cyc.use_denoising = True; cyc.device = "GPU"
pref = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA", "METAL"):
    try:
        pref.compute_device_type = t; pref.get_devices()
        for dv in pref.devices: dv.use = dv.type != "CPU"
        break
    except Exception: continue

if HERO:
    cd.type = "PERSP"; cd.lens = 85; cd.sensor_width = 36
    yaw, pit, dist = math.radians(-26), math.radians(13), 150
    obj = Vector((0, 8.2, 3.5)); cam.location = obj + dist*Vector((math.sin(yaw)*math.cos(pit), math.sin(pit), math.cos(yaw)*math.cos(pit)))
    cam.rotation_mode = "XYZ"; cam.rotation_euler = (-pit, yaw, 0)
    r.resolution_x, r.resolution_y = 2600, 2210
    r.filepath = f"{SALIDA}/hero-laptop.png"; bpy.ops.render.render(write_still=True); sys.exit(0)
bpy.context.view_layer.update()
X, Y = r.resolution_x, r.resolution_y
pts = [world_to_camera_view(sc, cam, pant.matrix_world @ Vector((x, y, 0))) for x, y in ((-SW/2, SH/2), (SW/2, -SH/2))]
hueco = {"img": [X, Y], "x": round(pts[0].x*X, 2), "y": round((1-pts[0].y)*Y, 2), "w": round((pts[1].x-pts[0].x)*X, 2), "h": round((pts[0].y-pts[1].y)*Y, 2)}
json.dump(hueco, open(f"{SALIDA}/marco-laptop.json", "w")); print("HUECO", hueco)
r.filepath = f"{SALIDA}/marco-laptop.png"; bpy.ops.render.render(write_still=True)
