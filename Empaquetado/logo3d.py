"""Modela el logo en Blender y crea las animaciones de Acerca de.

La app no usa Blender: solo reproduce los archivos ya creados. Se repite únicamente si cambia el logo.

    blender --background --python Empaquetado/logo3d.py            crea ui/figures/logo_dark.webp y logo_light.webp
    blender --python Empaquetado/logo3d.py -- --ver                abre el modelo para verlo o cambiarlo

Requiere Blender 5 y, para unir los cuadros, Pillow en el Python que lo ejecuta.
"""
import math
import sys
import tempfile
from pathlib import Path

import bpy

DESTINO = Path(__file__).resolve().parents[1]/"src"/"promodel_next"/"ui"/"figures"
CUADROS, LADO, SEGUNDOS = 300, 288, 5  # Sesenta cuadros por segundo.
# Los mismos trazos y colores de ui/brand.py, en su cuadro de 100 por 100.
TRAZOS = (("Marco", True, ((12, 65), (12, 24), (45, 8), (45, 49))),
          ("Marco siguiente", True, ((45, 49), (79, 32), (79, 73), (45, 88))),
          ("Flecha", False, ((57, 40), (88, 9))),
          ("Punta", False, ((58, 9), (88, 9), (88, 39))))
COLORES = {"dark": ("#60A5FA", "#818CF8", "#E2E8F0", "#E2E8F0"), "light": ("#2563EB", "#6366F1", "#334155", "#334155")}
GROSOR, FONDO = 6.0, 15.0


def lineal(color):
    canales = (int(color[i:i+2], 16)/255 for i in (1, 3, 5))
    return (*(c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in canales), 1)


def barra(nombre, a, b, padre):
    """Una barra entre dos puntos, con fondo."""
    largo = math.dist(a, b)
    bpy.ops.mesh.primitive_cube_add(size=1)
    pieza = bpy.context.object
    pieza.name = nombre
    pieza.scale = (largo/10, FONDO/10, GROSOR/10)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    pieza.location = ((a[0]+b[0])/20-5, 0, 5-(a[1]+b[1])/20)
    pieza.rotation_euler = 0, math.atan2(b[1]-a[1], b[0]-a[0]), 0
    pieza.parent = padre
    return pieza


def union(punto, padre):
    """Extremo redondo, como las uniones del logo plano."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=GROSOR/20, depth=FONDO/10, rotation=(math.pi/2, 0, 0),
                                        location=(punto[0]/10-5, 0, 5-punto[1]/10))
    pieza = bpy.context.object
    pieza.parent = padre
    return pieza


def unir(piezas, nombre, material):
    """Suma las barras y suaviza todos los bordes a la vez."""
    base = piezas[0]
    for otra in piezas[1:]:
        suma = base.modifiers.new("Unir", "BOOLEAN")
        suma.operation, suma.object, suma.solver = "UNION", otra, "EXACT"
        bpy.context.view_layer.objects.active = base
        bpy.ops.object.modifier_apply(modifier=suma.name)
        bpy.data.objects.remove(otra)
    base.name = nombre
    malla = base.modifiers.new("Redondear", "REMESH")
    malla.mode, malla.voxel_size, malla.use_smooth_shade = "VOXEL", .035, True
    suave = base.modifiers.new("Suavizar", "SMOOTH")
    suave.factor, suave.iterations = .5, 14
    base.data.materials.clear()
    base.data.materials.append(material)


def crear(tema):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    escena = bpy.context.scene
    giro = bpy.data.objects.new("Giro", None)
    escena.collection.objects.link(giro)
    grupos = {"Marco": [], "Marco siguiente": [], "Flecha": []}
    for nombre, cerrado, puntos in TRAZOS:
        pares = list(zip(puntos, puntos[1:]+puntos[:1] if cerrado else puntos[1:]))
        grupos["Flecha" if nombre == "Punta" else nombre] += [barra(nombre, a, b, giro) for a, b in pares]+[union(p, giro) for p in puntos]
    for (nombre, piezas), color in zip(grupos.items(), COLORES[tema]):
        material = bpy.data.materials.new(nombre)
        material.use_nodes = True
        superficie = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs
        superficie["Base Color"].default_value = lineal(color)
        superficie["Roughness"].default_value = .28
        superficie["Metallic"].default_value = .15
        superficie["Coat Weight"].default_value = .6
        superficie["Emission Color"].default_value = lineal(color)
        superficie["Emission Strength"].default_value = .22
        unir(piezas, nombre, material)
    for cuadro, vuelta in ((1, 0), (CUADROS+1, 2*math.pi)):
        giro.rotation_euler[2] = vuelta
        giro.keyframe_insert("rotation_euler", index=2, frame=cuadro)
    # Velocidad constante, para que el final coincida con el principio.
    accion = giro.animation_data.action
    curvas = [c for capa in accion.layers for tira in capa.strips for bolsa in tira.channelbags for c in bolsa.fcurves]
    for curva in curvas:
        for punto in curva.keyframe_points:
            punto.interpolation = "LINEAR"
    for nombre, lugar, fuerza, tamano in (("Principal", (-6, -10, 9), 900, 6), ("Relleno", (9, -8, 1), 350, 8), ("Contorno", (2, 10, 7), 700, 5)):
        luz = bpy.data.lights.new(nombre, "AREA")
        luz.energy, luz.size = fuerza, tamano
        objeto = bpy.data.objects.new(nombre, luz)
        objeto.location = lugar
        escena.collection.objects.link(objeto)
        mira = objeto.constraints.new("TRACK_TO")
        mira.target, mira.track_axis, mira.up_axis = giro, "TRACK_NEGATIVE_Z", "UP_Y"
    camara = bpy.data.objects.new("Cámara", bpy.data.cameras.new("Cámara"))
    camara.data.lens = 85
    camara.location = 0, -24.5, 4.5
    mira = camara.constraints.new("TRACK_TO")
    mira.target, mira.track_axis, mira.up_axis = giro, "TRACK_NEGATIVE_Z", "UP_Y"
    escena.collection.objects.link(camara)
    escena.camera = camara
    mundo = bpy.data.worlds.new("Fondo")
    mundo.color = .35, .4, .5
    escena.world = mundo
    escena.frame_start, escena.frame_end = 1, CUADROS
    imagen = escena.render
    imagen.engine, imagen.film_transparent = "CYCLES", True
    imagen.resolution_x = imagen.resolution_y = LADO
    imagen.image_settings.file_format, imagen.image_settings.color_mode = "PNG", "RGBA"
    escena.cycles.samples, escena.cycles.use_denoising = 40, True
    imagen.use_persistent_data = True  # Entre cuadros solo cambia el giro.
    escena.view_settings.view_transform = "Standard"
    return escena


def animar(tema, cuadros=range(1, CUADROS+1)):
    from PIL import Image
    escena = crear(tema)
    with tempfile.TemporaryDirectory() as carpeta:
        partes = []
        for cuadro in cuadros:
            escena.frame_set(cuadro)
            escena.render.filepath = str(Path(carpeta)/f"{cuadro:04}.png")
            bpy.ops.render.render(write_still=True)
            partes.append(Image.open(escena.render.filepath).convert("RGBA"))
        # El formato solo admite milisegundos enteros: 17, 16 y 17 suman tres cuadros exactos.
        marcas = [round(i*1000*SEGUNDOS/CUADROS) for i in range(len(partes)+1)]
        tiempos = [b-a for a, b in zip(marcas, marcas[1:])]
        partes[0].save(DESTINO/f"logo_{tema}.webp", save_all=True, append_images=partes[1:], duration=tiempos, loop=0, quality=82, method=6)


if __name__ == "__main__":
    if "--ver" in sys.argv:
        crear("dark")
    else:
        for tema in COLORES:
            animar(tema)
