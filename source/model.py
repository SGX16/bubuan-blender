"""BUBUAN P021 | python 3.11, bpy 4.3.0. Coordinates in mm. +X towards front."""

import bpy as b, math, os, sys, json
from mathutils import Vector
from math import pi, sin, cos
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
for directory in ("model", "images"):
    (root / directory).mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
sc = b.context.scene
sc.unit_settings.system = "METRIC"
sc.unit_settings.scale_length = 0.001
sc.unit_settings.length_unit = "MILLIMETERS"
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.getenv("P021_SAMPLES", 10))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.render.threads_mode = "FIXED"
sc.render.threads = min(6, os.cpu_count() or 1)
sc.render.film_transparent = True
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.world = b.data.worlds.new("Porcelain studio")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.78, 0.85, 0.93, 1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.72
b.context.preferences.filepaths.save_version = 0
groups = {}
mats = {}


def group(k):
    global g
    if k not in groups:
        groups[k] = b.data.collections.new(k)
        sc.collection.children.link(groups[k])
    g = groups[k]


def mat(k, h, metal=0, rough=0.42):
    m = b.data.materials.new(k)
    m.use_nodes = True
    c = tuple((v / 255) ** 2.2 for v in bytes.fromhex(h)) + (1.0,)
    m.diffuse_color = c
    bs = m.node_tree.nodes.get("Principled BSDF")
    for p, val in [("Base Color", c), ("Metallic", metal), ("Roughness", rough)]:
        bs.inputs[p].default_value = val
    mats[k] = m


mat("shell", "ede9df", 0.16, 0.28)
mat("enamel", "006663", 0.27, 0.27)
mat("dark", "153739", 0.18, 0.34)
mat("rubber", "20292c", 0, 0.65)
mat("alloy", "aab8b8", 0.74, 0.26)
mat("signal", "ff6b2c", 0.1, 0.32)
mat("fabric", "20585a", 0, 0.88)
mat("pad", "84cebc", 0, 0.86)
mat("belt", "25565d", 0, 0.85)
mat("bone", "deb687", 0, 0.62)
mat("ear", "9a5937")
mat("nose", "271b1a")
mat("milk", "fff2d7")


def tag(o, n, m):
    o.name = n
    g.objects.link(o)
    for co in list(o.users_collection):
        if co != g:
            co.objects.unlink(o)
    if m:
        o.data.materials.append(mats[m])
    return o


def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def bevel(o, r):
    if r:
        a = o.modifiers.new("Edge radius", "BEVEL")
        a.width = r
        a.segments = 4
        a.harden_normals = True
        o.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return o


def box(n, p, d, m, r=0):
    b.ops.mesh.primitive_cube_add(size=1, location=p)
    o = tag(b.context.object, n, m)
    for v in o.data.vertices:
        v.co = Vector([v.co[i] * d[i] for i in range(3)])
    return bevel(o, r)


def ball(n, p, d, m):
    b.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, location=p)
    o = tag(b.context.object, n, m)
    o.scale = d
    return smooth(o)


def rod(n, a, c, r, m, t=1, N=36):
    q = Vector(c) - Vector(a)
    b.ops.mesh.primitive_cylinder_add(
        vertices=N, radius=r, depth=q.length, location=(Vector(a) + Vector(c)) / 2
    )
    o = tag(b.context.object, n, m)
    o.rotation_euler = q.to_track_quat("Z", "Y").to_euler()
    for f in o.data.polygons:
        f.use_smooth = len(f.vertices) == 4
    return bevel(o, t)


def pipe(n, a, c, w, h, m, r=3):
    q = Vector(c) - Vector(a)
    o = box(n, (Vector(a) + Vector(c)) / 2, (w, h, q.length), m, r)
    o.rotation_euler = q.to_track_quat("Z", "Y").to_euler()
    return o


def lat(n, x, y, z, r, w, m, t=1, N=48):
    return rod(n, (x, y - w / 2, z), (x, y + w / 2, z), r, m, t, N)


def tor(n, p, R, r, m):
    b.ops.mesh.primitive_torus_add(
        major_segments=64,
        minor_segments=12,
        major_radius=R,
        minor_radius=r,
        location=p,
        rotation=(pi / 2, 0, 0),
    )
    return smooth(tag(b.context.object, n, m))


def line(n, pts, r, m):
    d = b.data.curves.new(n, "CURVE")
    d.dimensions = "3D"
    d.resolution_u = 9
    d.bevel_depth = r
    d.bevel_resolution = 3
    d.use_fill_caps = True
    sp = d.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for k, p in zip(sp.bezier_points, pts):
        k.co = p
        k.handle_left_type = "AUTO"
        k.handle_right_type = "AUTO"
    return tag(b.data.objects.new(n, d), n, m)


def mesh(n, v, f, m):
    d = b.data.meshes.new(n)
    d.from_pydata(v, [], f)
    d.update()
    return tag(b.data.objects.new(n, d), n, m)


def letter(n, txt, p, size, m):
    c = b.data.curves.new(n, "FONT")
    c.body = txt
    c.size = size
    c.align_x = "CENTER"
    c.align_y = "CENTER"
    c.extrude = 0.3
    o = tag(b.data.objects.new(n, c), n, m)
    o.location = p
    o.rotation_euler = (pi / 2, 0, 0)


def strap(x, width, bottom, top, shade):
    verts = []
    faces = []
    for i in range(41):
        u = (i - 20) / 20
        y = 154 * u
        z = bottom + (top - bottom) * (u**4)
        verts.extend([(x + v * width / 2, y, z) for v in [-1, 1]])
        if i:
            faces.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    o = smooth(mesh("Washable sling", verts, faces, shade))
    o.modifiers.new("Padded web", "SOLIDIFY").thickness = 6
    bevel(o, 2)
    for e in [-1, 1]:
        line("Welt", [v for v in verts[(e + 1) // 2 :: 2][::2]], 2, "dark")


sys.path.insert(0, str(Path(__file__).resolve().parent))
from path02 import pose, track

mat("sea", "4ba999", 0.14, 0.39)
mat("cloud", "c9e8dc", 0, 0.68)
for s in [-1, 1]:
    Y = lambda y: s * y
    group("01 Frame")
    box("Spine", (-19, Y(193), 435), (627, 31, 34), "shell", 11)
    box("Fin", (-40, Y(209), 435), (221, 3, 23), "dark", 1.4)
    if s < 0:
        letter("BUBUAN", "B U B U A N    /    P 2 . 1", (-40, -211, 435), 13, "shell")
    pipe("Rear leg", (-335, Y(193), 105), (-286, Y(193), 435), 34, 32, "shell", 8)
    pipe("Fork boom", (300, Y(268), 155), (256, Y(193), 435), 34, 32, "shell", 8)
    for x in [-286, 256]:
        lat("Corner socket", x, Y(193), 435, 24, 41, "enamel", 4)
        lat("Retainer", x, Y(216), 435, 15, 6, "dark")
        lat("Hex cap", x, Y(220), 435, 7, 4, "alloy", 0.5, 6)
    group("02 Wheels " + str(s))
    for x, y, z, R, r in [(-335, 230, 105, 105, 18), (278, 268, 60, 60, 13)]:
        tor("Solid tread", (x, Y(y), z), R - r, r, "rubber")
        lat("Wheel core", x, Y(y), z, R - r + 1, 19, "dark", 4, 64)
        lat("Wheel face", x, Y(y + 10), z, R - r - 8, 6, "shell", 2, 64)
        tor("Rim trim", (x, Y(y + 13), z), R - r - 16, 1.8, "alloy")
        lat("Hub", x, Y(y), z, 24 if R > 70 else 16, 33, "enamel", 3)
        lat("Hub button", x, Y(y + 17), z, 11, 4, "signal")
        lat("Hub screw", x, Y(y + 20), z, 5, 3, "dark", 0.4, 6)
        if R > 70:
            for i in range(12):
                a = pi * i / 6
                lat(
                    "Wheel recess",
                    x + 54 * cos(a),
                    Y(y + 13),
                    z + 54 * sin(a),
                    6,
                    1.2,
                    "dark",
                    0.4,
                    20,
                )
    lat("Stub axle", -335, Y(209), 105, 12, 60, "alloy")
    for v in [-1, 1]:
        pipe(
            "Caster fork",
            (278, Y(268 + v * 19), 60),
            (300, Y(268 + v * 19), 139),
            18,
            8,
            "enamel",
            3,
        )
        lat("Fork screw", 278, Y(268 + v * 24), 60, 7, 5, "alloy")
    rod("Swivel bearing", (300, Y(268), 134), (300, Y(268), 165), 24, "dark", 4)
    rod("Bearing band", (300, Y(268), 148), (300, Y(268), 154), 25, "signal", 1)
    box("Brake housing", (-316, Y(201), 230), (62, 58, 34), "dark", 8)
    group("08 Parking")
    box("Park pedal", (-359, Y(224), 230), (64, 36, 12), "signal", 5)
    for x in [-374, -364, -354, -344]:
        box("Rib", (x, Y(224), 237), (3, 27, 2), "dark", 0.7)

    group("03 Pushbar")
    rod("Upper", (-286, Y(193), 435), (-429, Y(193), 864), 14, "shell", 3)
    rod("Shoulder", (-287, Y(193), 438), (-326, Y(193), 555), 17, "enamel", 2)
    rod("Collar", (-322, Y(193), 543), (-328, Y(193), 561), 18, "signal", 2)
    line(
        "Bend",
        [
            (-420, Y(193), 837),
            (-434, Y(193), 875),
            (-448, Y(171), 890),
            (-448, Y(144), 890),
        ],
        15,
        "dark",
    )
    lat("Trim", -448, Y(144), 890, 16, 8, "signal")
    lat("Grip", -448, Y(86), 890, 17, 104, "rubber", 3)
    group("04 Columns")
    for x in [-190, 190]:
        box("Vertical guard", (x, Y(181), 250), (32, 27, 390), "enamel", 6)
        box("Scale", (x, Y(196), 247), (14, 4, 352), "dark", 1.6)
        for z in (188, 288, 383):
            box("Index", (x, Y(199), z), (12, 2, 3), "signal", 0.8)
        box("Cap", (x, Y(190), 434), (39, 43, 40), "enamel", 7)
        rod("Lead screw", (x, Y(165), 84), (x, Y(165), 419), 5, "alloy", 0.5)
        rod("Motor outline", (x, Y(169), 77), (x, Y(169), 140), 14, "dark", 2)

    for sign in (-1, 1):
        group("05 Front support" if sign > 0 else "13 Pelvic support")
        x = 190 * sign
        box("Sling carrier", (sign * 119, Y(151), 288), (157, 20, 22), "sea", 6)
        box("Runner", (x, Y(168), 288), (42, 56, 38), "dark", 6)
        lat("Follower", x, Y(198), 288, 13, 11, "signal", 2)
        lat("Lock", x, Y(205), 288, 6, 4, "shell")
        x = 89 if sign > 0 else -120
        box("Anchor", (x, Y(152), 288), (40, 29, 34), "dark", 5)
        box("Quick release", (x, Y(169), 288), (20, 6, 14), "signal", 2)
        lat("Lateral link", x, Y(118), 288, 9, 63, "belt", 2)
        box("Side pad", (x, Y(88), 275), (49, 13, 46), "fabric", 5)
    group("14 Right foreleaf" if s > 0 else "15 Left foreleaf")
    box("Slider", (-107, Y(70), 31), (300, 136, 12), "enamel", 4)
    box("Foam", (-107, Y(70), 39), (298, 135, 6), "pad", 2)
    box("Nose", (39, Y(70), 34), (7, 134, 13), "signal", 2)
    box("Runner", (-107, Y(142), 31), (295, 10, 9), "dark", 2)
    for x in range(-232, 30, 22):
        box("Flex grip", (x, Y(70), 42), (2, 120, 0.7), "sea", 0.3)
    group("06 Guides")
    box("Slide housing", (42, Y(155), 30), (596, 18, 17), "dark", 4)
    group("06 Guides")
    box("Track outer", (0, Y(164), 55), (688, 16, 34), "enamel", 5)
    for z in [44, 66]:
        box("Lip", (0, Y(150), z), (680, 15, 6), "dark", 2)
    box("Catch", (337, Y(156), 55), (22, 29, 43), "dark", 5)
    box("Lock marker", (339, Y(172), 55), (12, 5, 16), "signal", 2)
    for x in [-190, 190]:
        box("Foot", (x, Y(173), 64), (40, 42, 37), "dark", 6)
        lat("Anchor", x, Y(196), 63, 8, 5, "alloy")
    group("07 Case")
    lat("Side cheek", -335, Y(156), 128, 86, 12, "enamel", 3, 80)
    lat("Medallion", -335, Y(164), 128, 55, 6, "dark", 2)
    lat("Inspection", -335, Y(168), 128, 33, 5, "sea", 2)
    group("09 Raceway")
    line(
        "Spiral slot",
        [(track(-j * 3)[0], Y(149), track(-j * 3)[1]) for j in range(126)],
        2,
        "signal",
    )
    group("10 Trigger")
    line(
        "Cable",
        [
            (-448, Y(55), 873),
            (-440, Y(180), 861),
            (-332, Y(183), 563),
            (-280, Y(174), 423),
            (-191, Y(167), 414),
        ],
        3,
        "dark",
    )
group("01 Frame")
rod("Back stay", (-311, -193, 435), (-311, 193, 435), 16, "shell", 3)
group("03 Pushbar")
lat("Handrail", -448, 0, 890, 15, 293, "dark", 2)
lat("Brace", -358, 0, 650, 12, 386, "alloy", 2)
box("Drive pack", (-363, 0, 658), (62, 192, 83), "dark", 17)
box("Pack face", (-395, 0, 658), (5, 160, 50), "enamel", 2)
for y in range(-45, 46, 15):
    box("Vent", (-398, y, 658), (3, 6, 30), "sea", 1)
group("10 Trigger")
box("Selector body", (-451, 0, 891), (69, 98, 43), "enamel", 10)
box("Reverse", (-463, 0, 914), (28, 48, 9), "signal", 4)
for y in [-12, 0, 12]:
    box("Thumb texture", (-463, y, 919), (17, 3, 2), "dark", 0.8)
lat("Hold to run", -470, -84, 854, 8, 99, "signal")
rod("Trigger neck", (-470, -40, 854), (-451, -40, 889), 6, "dark")
group("07 Case")
# Stationary shield, open at lower forward tangent
verts = []
faces = []
for j in range(73):
    a = (-33 + 275 * j / 72) * pi / 180
    for y in [-151, 151]:
        verts.append((-335 + 86 * cos(a), y, 128 + 86 * sin(a)))
    if j:
        faces.append((2 * j - 2, 2 * j - 1, 2 * j + 1, 2 * j))
o = smooth(mesh("Arch cover", verts, faces, "shell"))
o.modifiers.new("Wall", "SOLIDIFY").thickness = 3


def panel(n, rows, a1, a2, m):
    v = []
    f = []
    for i, (x, z, ry, rz) in enumerate(rows):
        for j in range(41):
            a = a1 + (a2 - a1) * j / 40
            v.append((x, ry * math.sin(a), z - rz * math.cos(a)))
            k = i * 41 + j
            if i and j:
                f.append((k - 42, k - 41, k, k - 1))
    o = smooth(mesh(n, v, f, m))
    o.modifiers.new("Spacer lining", "SOLIDIFY").thickness = 4
    bevel(o, 1.3)
    for a in [0, -1]:
        line(
            "Piping",
            [v[(i + 1) * 41 - 1 if a else i * 41] for i in range(len(rows))],
            3,
            "alloy",
        )
    for a in [0, len(rows) - 1]:
        line("Soft edge", v[41 * a : 41 * (a + 1) : 3], 2.7, "alloy")


group("05 Front support")
panel(
    "Rib vest",
    [(40, 253, 79, 84), (55, 253, 86, 88), (89, 253, 90, 91), (115, 254, 88, 87)],
    -pi,
    pi,
    "fabric",
)
for j in [-1, 1]:
    line(
        "Y shoulder branch",
        [
            (84, 77 * j, 300),
            (112, 71 * j, 320),
            (167, 66 * j, 315),
            (210, 45 * j, 258),
            (201, 13 * j, 208),
        ],
        13,
        "fabric",
    )
    line(
        "Reflective seam",
        [
            (84, 87 * j, 304),
            (112, 82 * j, 324),
            (167, 78 * j, 318),
            (210, 58 * j, 258),
            (203, 22 * j, 208),
        ],
        2,
        "alloy",
    )
    box("Buckle", (110, 86 * j, 304), (27, 11, 21), "dark", 4)
    box("Catch", (110, 92 * j, 304), (12, 3, 12), "signal", 1)
line("Breast bridge", [(201, 0, 215), (168, 0, 181), (109, 0, 169)], 15, "belt")
group("13 Pelvic support")
panel(
    "Pelvis cradle",
    [(-141, 252, 87, 79), (-123, 251, 90, 83), (-92, 250, 87, 82), (-75, 250, 82, 77)],
    -pi,
    pi,
    "belt",
)
panel(
    "Sacral stabilizer",
    [
        (-204, 251, 64, 54),
        (-178, 251, 86, 77),
        (-147, 250, 89, 83),
        (-116, 251, 90, 81),
    ],
    1.44,
    4.84,
    "fabric",
)
for j in [-1, 1]:
    line(
        "Hip contour",
        [
            (-91, j * 75, 204),
            (-132, j * 88, 229),
            (-161, j * 90, 248),
            (-200, j * 66, 235),
        ],
        12,
        "fabric",
    )
    group("16 Foot pockets")
    y = j * 57
    panel(
        "Padded paw pocket " + str(j),
        [
            (-216, 120, 24, 13),
            (-201, 120, 29, 18),
            (-153, 120, 28, 18),
            (-138, 120, 22, 13),
        ],
        -1.9,
        1.9,
        "fabric",
    )
    for o in list(g.objects)[-5:]:
        o.location.y += y
    group("17 Foot adjusters")
    for x in [-201, -152]:
        pipe(
            "Rear adjustable tape", (x, j * 83, 121), (x, j * 82, 247), 14, 5, "dark", 1
        )
        box("Adjustment", (x, j * 84, 160), (18, 7, 14), "alloy", 2)
    group("13 Pelvic support")
for i in range(16):
    group("%02d Slat %02d" % (30 + i, i + 1))
    box("Transverse rib", (0, 0, -1.5), (19, 282, 7), "dark" if i else "signal", 1.6)
    box("Soft top", (0, 0, 3.5), (18.8, 278, 3), "pad" if i % 4 else "cloud", 1.3)
    for side in [-1, 1]:
        lat("Guide pin", 0, 148 * side, 0, 3.5, 15, "alloy", 0.4, 16)
for down in (False, True):
    group("12 Dog lying" if down else "11 Dog standing")

    def dog():
        z = 119 if down else 253
        parts = []

        def add(p, d, a=0):
            o = ball("Volume", p, d, "bone")
            o.rotation_euler[1] = a
            parts.append(o)

        add((-20, 0, z), (195, 76, 74))
        add((-144, 0, z), (83, 84, 78))
        add((110, 0, z), (94, 83, 86))
        H = z + 111
        X = 195
        add((157, 0, z + 54), (66, 67, 108), 0.52)
        add((X, 0, H), (78, 72, 76))
        add((X + 59, 0, H - 16), (66, 45, 36))
        b.ops.object.select_all(action="DESELECT")
        for o in parts:
            o.select_set(True)
        b.context.view_layer.objects.active = parts[0]
        b.ops.object.join()
        o = parts[0]
        o.name = "Canine volume"
        b.ops.object.transform_apply(location=False, rotation=True, scale=True)
        o.data.remesh_voxel_size = 5
        b.ops.object.voxel_remesh()
        md = o.modifiers.new("Contours", "SMOOTH")
        md.factor = 0.73
        md.iterations = 5
        smooth(o)
        for s in [-1, 1]:
            o = ball("Ear", (X - 20, s * 65, H - 6), (38, 19, 69), "ear")
            o.rotation_euler[1] = 0.23
            o.rotation_euler[0] = s * 0.24
            ball("Eye", (X + 54, s * 44, H + 13), (10, 9, 10), "nose")
            ball("Glint", (X + 60, s * 49, H + 17), (3, 3, 3), "milk")
            line(
                "Mouth",
                [
                    (X + 117, s * 14, H - 31),
                    (X + 88, s * 37, H - 35),
                    (X + 61, s * 43, H - 28),
                ],
                1.7,
                "nose",
            )
        ball("Nose", (X + 117, 0, H - 6), (15, 28, 17), "nose")
        line(
            "Tail",
            [
                (-200, 0, z + 21),
                (-245, 0, z + 47),
                (-262, 0, z + 81),
                (-254, 0, z + 118),
            ],
            12,
            "bone",
        )
        ball("Tail tip", (-254, 0, z + 118), (12, 12, 12), "bone")

    dog()
group("99 Studio")


def point(o, p):
    o.rotation_euler = (Vector(p) - o.location).to_track_quat("-Z", "Y").to_euler()


for i, (p, pow, size) in enumerate(
    [
        ((400, -900, 1600), 24, 1100),
        ((-800, 900, 1380), 32, 950),
        ((1100, 600, 700), 12, 700),
    ]
):
    d = b.data.lights.new("Softbox", "AREA")
    d.energy = pow * 1000000
    d.shape = "DISK"
    d.size = size
    o = tag(b.data.objects.new("Light", d), "Studio", None)
    o.location = p
    point(o, (0, 0, 290))
cam = tag(b.data.objects.new("Lens", b.data.cameras.new("Studio")), "Lens", None)
sc.camera = cam
cam.data.type = "PERSP"
cam.data.lens = 52
cam.data.clip_end = 15000
b.ops.mesh.primitive_plane_add(size=50000, location=(0, 0, -0.1))
floor = tag(b.context.object, "Contact shadows", "shell")
floor.is_shadow_catcher = True


def view(a, p, w):
    cam.location = Vector(p) + Vector(a).normalized() * w * 52 / 36
    point(cam, p)
    cam.data.ortho_scale = w


b.context.view_layer.update()
base = {
    o: o.location.copy()
    for k, co in groups.items()
    if not k.startswith("99")
    for o in co.objects
}

rot = {o: o.rotation_euler.copy() for o in base}


def move(k, stage, dog):
    n = int(k[:2])
    if n in (11, 12) and (not dog or (n == 11) != (stage < 4)):
        return None
    if n in (5, 13):
        return (0, 0, -100 if stage == 4 else 0)
    if n == 12:
        return (0, 0, 30)
    if n == 8:
        return (0, 0, -11 if stage else 0)
    if n in (14, 15) and stage >= (2 if n == 15 else 3):
        return (290, 0, 18)
    if n == 16 and stage == 4:
        return (0, 0, -40)
    if n == 17 and stage == 4:
        return (0, 0, -40)
    return (0, 0, 0)


def setstage(stage, dog=False, slide=None, cut=False):
    for k, co in groups.items():
        if k.startswith("99"):
            continue
        n = int(k[:2])
        v = move(k, stage, dog)
        co.hide_render = co.hide_viewport = v is None or (
            cut and n in [1, 2, 3, 4, 5, 7, 8, 10]
        )
        for o in co.objects:
            if n == 17 and stage == 4:
                o.location = Vector(
                    (base[o].x, base[o].y, 81 + (base[o].z - 121) * 66 / 126)
                )
                o.scale.z = 66 / 126
                continue
            if n == 17:
                o.scale.z = 1
            if 30 <= n < 46:
                from mathutils import Matrix, Euler

                x, z, a = pose(n - 30, float(stage >= 1) if slide == None else slide)
                M = Matrix.Rotation(a, 3, "Y")
                o.location = M @ base[o] + Vector((x, 0, z))
                o.rotation_euler = (M @ rot[o].to_matrix()).to_euler()
            else:
                o.location = base[o] + Vector(v or (0, 0, 0))
    b.context.view_layer.update()


def export():
    import numpy as np, struct

    doc = {
        "asset": {"version": "2.0", "generator": "Bubuan P021"},
        "buffers": [{}],
        "bufferViews": [],
        "accessors": [],
        "materials": [],
        "meshes": [],
        "nodes": [],
        "scenes": [{"nodes": []}],
        "scene": 0,
    }
    raw = bytearray()

    def addarr(A):
        a = A.astype("<f4")
        idx = len(doc["bufferViews"])
        doc["bufferViews"].append(
            dict(buffer=0, byteOffset=len(raw), byteLength=a.nbytes, target=34962)
        )
        raw.extend(a.tobytes())
        doc["accessors"].append(
            dict(
                bufferView=idx,
                componentType=5126,
                count=len(a),
                type="VEC3",
                min=a.min(0).tolist(),
                max=a.max(0).tolist(),
            )
        )
        return idx

    for k, m in mats.items():
        bs = m.node_tree.nodes.get("Principled BSDF").inputs
        doc["materials"].append(
            dict(
                name=k,
                pbrMetallicRoughness=dict(
                    baseColorFactor=list(m.diffuse_color),
                    roughnessFactor=bs["Roughness"].default_value,
                    metallicFactor=bs["Metallic"].default_value,
                ),
                doubleSided=True,
            )
        )
    dg = b.context.evaluated_depsgraph_get()
    for k, co in groups.items():
        if k.startswith("99"):
            continue
        arrays = {}
        for ob in co.objects:
            o = ob.evaluated_get(dg)
            d = o.to_mesh()
            if not len(d.polygons):
                o.to_mesh_clear()
                continue
            d.calc_loop_triangles()
            m = ob.data.materials[0].name
            P = np.empty(len(d.vertices) * 3, np.float32)
            d.vertices.foreach_get("co", P)
            N = np.empty(len(d.loops) * 3, np.float32)
            d.corner_normals.foreach_get("vector", N)
            I = np.empty(len(d.loop_triangles) * 3, np.int32)
            d.loop_triangles.foreach_get("vertices", I)
            L = I.copy()
            d.loop_triangles.foreach_get("loops", L)
            M = np.array(o.matrix_world)
            R = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
            pts = (P.reshape(-1, 3)[I] @ M[:3, :3].T + M[:3, 3]) @ R.T / 1000
            ns = N.reshape(-1, 3)[L] @ np.linalg.inv(M[:3, :3]) @ R.T
            ns /= np.maximum(1e-8, np.linalg.norm(ns, axis=1))[:, None]
            arrays.setdefault(m, []).append((pts, ns))
            o.to_mesh_clear()
        prim = []
        for m, seq in arrays.items():
            pts, ns = zip(*seq)
            prim.append(
                dict(
                    attributes={
                        "POSITION": addarr(np.vstack(pts)),
                        "NORMAL": addarr(np.vstack(ns)),
                    },
                    material=list(mats).index(m),
                )
            )
        idx = len(doc["meshes"])
        doc["meshes"].append(dict(name=k, primitives=prim))

        def tr(a):
            return [a[0] / 1000, a[2] / 1000, -a[1] / 1000] if a else None

        doc["nodes"].append(
            dict(
                mesh=idx,
                name=k,
                extras={"poses": [tr(move(k, s, True)) for s in range(5)]},
            )
        )
        if int(k[:2]) >= 30:
            x, z, a = pose(int(k[:2]) - 30, 1)
            doc["nodes"][-1]["translation"] = [x / 1000, z / 1000, 0]
            doc["scenes"][0]["nodes"].append(idx)
        elif move(k, 4, False) != None:
            doc["scenes"][0]["nodes"].append(idx)
            doc["nodes"][-1]["translation"] = tr(move(k, 4, False))
    for item in doc["nodes"]:
        if item["name"].startswith("17 "):
            item.update(
                scale=[1, 66 / 126, 1], translation=[0, 0.081 - 0.121 * 66 / 126, 0]
            )
    doc["buffers"][0]["byteLength"] = len(raw)
    a = json.dumps(doc, separators=(",", ":")).encode()
    a += b" " * (-len(a) % 4)
    Path("model/Bubuan_P021.glb").write_bytes(
        struct.pack("<4sIIII", b"glTF", 2, 28 + len(a) + len(raw), len(a), 0x4E4F534A)
        + a
        + struct.pack("<II", len(raw), 0x004E4942)
        + raw
    )


export()


def save(stage, name):
    setstage(stage)
    view((1, -1.6, 0.78), (-40, 0, 420), 1480)
    for screen in b.data.screens:
        for ar in screen.areas:
            if ar.type == "VIEW_3D":
                sp = ar.spaces.active
                sp.clip_end = 40000
                sp.clip_start = 1
                sp.region_3d.view_location = (-45, 0, 350)
                sp.region_3d.view_distance = 1360
                sp.region_3d.view_rotation = cam.rotation_euler.to_quaternion()
                sp.shading.color_type = "MATERIAL"
                sp.shading.show_cavity = True
                sp.overlay.show_overlays = False
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 1600
    b.ops.object.select_all(action="DESELECT")
    b.ops.wm.save_as_mainfile(filepath=str(root / "model" / name), compress=True)


save(0, "P021_walk.blend")
save(2, "P021_one_leaf.blend")
save(4, "P021_rest.blend")
for n, stage in [("walk", 0), ("left", 2), ("rest", 4)]:
    setstage(stage)
    view((1.05, -1.63, 0.96), (-42, 0, 423), 1480)
    sc.render.resolution_x = 1100
    sc.render.resolution_y = 1100
    sc.cycles.samples = int(os.getenv("P021_SAMPLES", 6))
    sc.render.filepath = str(root / "images" / (n + ".png"))
    b.ops.render.render(write_still=True)
