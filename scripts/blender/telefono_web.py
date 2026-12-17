# iPhone de la web de OneProtocol: titanio oscuro y un canto azul de la marca (mismo rig que los videos).
# blender -b -P telefono_web.py -- marco <salida> [muestras]
#   De frente, cámara ortográfica y pantalla transparente: marco-iphone.png y .json con el hueco.
# blender -b -P telefono_web.py -- hero <salida> [muestras] <pantalla-delantera.png> <pantalla-trasera.png>
#   Dos iPhone en tres cuartos, con sus pantallas puestas: hero-iphones.png
import bpy, bmesh, math, sys, os, json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
TOMA, SALIDA = argv[0], argv[1].rstrip("/\\")
MUESTRAS = int(argv[2]) if len(argv) > 2 else 128
PANTALLA = argv[3] if len(argv) > 3 else None
PANT = os.path.dirname(PANTALLA) if PANTALLA else "."
FPS = 30
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
WD, HT, TH, RC, RE, BZ = 7.15, 14.76, 0.825, 1.05, 0.26, 0.30
RS = RC - BZ - 0.02; SW, SH = WD - 2*BZ, HT - 2*BZ
F = (0.0, -3.42, -0.95)                     # pose F: de frente, centro en y≈1283 px, ~1097 px de alto

def rect(w, h, r, seg=24):
    p = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90*i/seg); p.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    return p
def losa(n, w, h, r, z0, z1, bisel=0.0, seg=24):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in rect(w, h, r, seg)])
    e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[g for g in e["geom"] if isinstance(g, bmesh.types.BMVert)], vec=(0, 0, z1-z0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bisel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z) < 1e-6], offset=bisel, segments=8, profile=0.5, affect='EDGES')
    me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    return o
def mat(n, c, metal=0.0, rough=0.3, coat=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    return m
acero = mat("acero", (0.27, 0.285, 0.32), 1.0, 0.23)   # titanio oscuro
frente = mat("frente", (0.003, 0.003, 0.004), rough=0.25)
atras = mat("atras", (0.045, 0.048, 0.056), rough=0.36)
aro = mat("aro", (0.46, 0.47, 0.50), 1.0, 0.16); lente = mat("lente", (0.003, 0.004, 0.007), rough=0.03, coat=1.0); led = mat("led", (0.9, 0.86, 0.75), rough=0.5)

def telefono(nombre, textura):
    """textura: lista de (cuadro desde, imagen) — la pantalla cambia en esos cuadros; None = hueco (marco)."""
    r = bpy.data.objects.new(nombre, None); sc.collection.objects.link(r); r.rotation_mode = "XYZ"
    c = losa("cuerpo", WD, HT, RC, -TH/2, TH/2, RE); c.parent = r
    for m in (acero, frente, atras): c.data.materials.append(m)
    for p in c.data.polygons: p.material_index = 1 if (p.normal.z > .97 and p.center.z > TH/2-.01) else 2 if (p.normal.z < -.97 and p.center.z < -TH/2+.01) else 0
    c.modifiers.new("n", "WEIGHTED_NORMAL").keep_sharp = True
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); f = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in rect(SW, SH, RS)])
    for lp in f.loops: lp[uv].uv = ((lp.vert.co.x+SW/2)/SW, (lp.vert.co.y+SH/2)/SH)
    bmesh.ops.triangulate(bm, faces=[f]); me = bpy.data.meshes.new("pant"); bm.to_mesh(me); bm.free()
    s = bpy.data.objects.new("pant", me); sc.collection.objects.link(s); s.location = (0, 0, TH/2+.0015); s.parent = r
    m = bpy.data.materials.new("pant_"+nombre); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial")
    glos = None
    if textura is None: L.new(N.new("ShaderNodeHoldout").outputs[0], out.inputs[0])
    else:
        color = None
        for i, (f0, img) in enumerate(textura):
            t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(PANT, img)); t.interpolation = "Cubic"; t.extension = "EXTEND"
            if color is None: color = t.outputs["Color"]; continue
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; fac = mx.inputs[0]
            fac.default_value = 0; fac.keyframe_insert("default_value", frame=f0-1); fac.default_value = 1; fac.keyframe_insert("default_value", frame=f0)
            L.new(color, mx.inputs[6]); L.new(t.outputs["Color"], mx.inputs[7]); color = mx.outputs[2]
        em = N.new("ShaderNodeEmission"); L.new(color, em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
        gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.34; gl.inputs["Color"].default_value = (0, 0, 0, 1); glos = gl.inputs["Color"]
        ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(gl.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0])
    s.data.materials.append(m)
    for x, y, h in ((WD/2+.02, 3.4, 1.55), (-WD/2-.02, 4.4, .7), (-WD/2-.02, 3.0, 1.05), (-WD/2-.02, 1.6, 1.05)):
        o = losa("boton", .12, h, .055, -.14, .14, seg=8); o.rotation_euler = (0, math.radians(90), 0); o.location = (x, y, 0); o.parent = r; o.data.materials.append(acero)
    mod = losa("modulo", 3.65, 3.75, .95, -TH/2-.14, -TH/2+.01, .06); mod.location = (-WD/2+.32+3.65/2, HT/2-.32-3.75/2, 0); mod.parent = r; mod.data.materials.append(atras)
    zb = -TH/2-.14
    def cil(R, z0, z1, x, y, mm):
        bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=R, depth=z1-z0); o = bpy.context.active_object; o.data.materials.append(mm); bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object, "shade_auto_smooth") else None
        o.parent = mod; o.location = (x, y, (z0+z1)/2)
    for x, y in ((-.82, .9), (-.82, -.9), (.85, 0)): cil(.72, zb-.16, zb+.02, x, y, aro); cil(.58, zb-.18, zb-.1, x, y, lente)
    cil(.2, zb-.03, zb+.01, .95, 1.25, led)
    return r, s, glos
def claves(o, ks):
    for t, loc, rot in ks:
        fr = 1 + t*FPS; o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_euler", frame=fr)
def brillo(g, ks):
    for t, x in ks: g.default_value = (x, x, x, 1); g.keyframe_insert("default_value", frame=1 + t*FPS)
def curvas(o, tipo, ease):
    a = o.animation_data.action
    try: fcs = [fc for la in a.layers for st in la.strips for cb in st.channelbags for fc in cb.fcurves]
    except Exception: fcs = a.fcurves
    for fc in fcs:
        for k in fc.keyframe_points: k.interpolation = tipo; k.easing = ease

w = bpy.data.worlds.new("m"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.004, .0042, .005, 1)
def luz(n, loc, rot, tx, ty, e, c):
    l = bpy.data.lights.new(n, "AREA"); l.energy = e; l.color = c; l.shape = "RECTANGLE"; l.size = tx; l.size_y = ty
    o = bpy.data.objects.new(n, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; return o
luz("principal", (-14, 12, 22), (-28, -33, 0), 12, 12, 1500, (.96, .98, 1.0))
luz("borde_izq", (-17, 0, -3), (90, 0, -90), 2.2, 44, 1500, (.86, .92, 1.0))       # plata fría
luz("borde_der", (17, 4, -2), (90, 0, 90), 1.8, 44, 2600, (.07, .30, 1.0))           # el azul de OneProtocol, solo en un canto
luz("alto", (0, 24, 8), (-72, 0, 0), 26, 3, 700, (1, 1, 1))
luz("bajo", (0, -26, 10), (72, 0, 0), 22, 3, 520, (.9, .94, 1.0))
luz("atras", (6, 8, -30), (180, 0, 0), 16, 16, 900, (.9, .94, 1.0))
cd = bpy.data.cameras.new("cam"); cd.lens = 85; cd.sensor_width = 36; cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (0, 0.9, 60)

r = sc.render; r.engine = "CYCLES"; r.film_transparent = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
cy = sc.cycles; cy.samples = MUESTRAS; cy.use_denoising = True; cy.device = "GPU"
pref = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA", "METAL"):
    try:
        pref.compute_device_type = t; pref.get_devices()
        for d in pref.devices: d.use = d.type != "CPU"
        break
    except Exception: continue

def hueco(s, nombre):
    """Rectángulo de la pantalla en píxeles de la imagen, para alinear la pantalla HTML debajo del marco."""
    bpy.context.view_layer.update()
    pts = [world_to_camera_view(sc, cam, s.matrix_world @ Vector((x, y, 0))) for x, y in ((-SW/2, SH/2), (SW/2, -SH/2))]
    X, Y = r.resolution_x, r.resolution_y
    d = {"img": [X, Y], "x": round(pts[0].x*X, 2), "y": round((1-pts[0].y)*Y, 2), "w": round((pts[1].x-pts[0].x)*X, 2), "h": round((pts[0].y-pts[1].y)*Y, 2),
         "radio_px": round(RS/SW*(pts[1].x-pts[0].x)*X, 2)}
    json.dump(d, open(f"{SALIDA}/{nombre}.json", "w")); print("HUECO", d)

if TOMA == "marco":
    o, s, _ = telefono("t", None); o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0)
    cd.type = "ORTHO"; M = 0.42                     # margen para los botones del canto
    cd.ortho_scale = max(WD + 2*M, HT + 2*M); cam.location = (0, 0, 60); cam.rotation_euler = (0, 0, 0)
    PX = 130                                       # píxeles por cm
    r.resolution_x = round((WD + 2*M) * PX); r.resolution_y = round((HT + 2*M) * PX); r.resolution_percentage = 100
    cd.sensor_fit = "AUTO"
    nombre = "marco-iphone"
    hueco(s, nombre); r.filepath = f"{SALIDA}/{nombre}.png"; bpy.ops.render.render(write_still=True)
elif TOMA == "hero":
    del_, _, g1 = telefono("delante", [(1, os.path.basename(PANTALLA))])
    det, _, g2 = telefono("detras", [(1, os.path.basename(argv[4]))])
    for g in (g1, g2): g.default_value = (.012, .012, .012, 1)   # con más reflejo el negro se ve gris y la isla se pierde
    del_.location = (2.5, -.5, 2.6); del_.rotation_euler = [math.radians(a) for a in (4, -20, -4)]
    det.location = (-4.1, .7, -4.6); det.rotation_euler = [math.radians(a) for a in (5, 24, 7)]
    cd.type = "PERSP"; cd.lens = 85; cam.location = (-.55, 0, 52); cam.rotation_euler = (0, 0, 0)
    r.resolution_x, r.resolution_y, r.resolution_percentage = 2000, 2050, 100
    r.filepath = f"{SALIDA}/hero-iphones.png"; bpy.ops.render.render(write_still=True)
