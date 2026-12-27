"""Van and taxi (A6): to park, to drive and for the traffic, with the car maker of build_cars_turin.py.

    blender --background --python art/tools/build_work_vehicles.py            (`-- none`: only the files; `-- draft`: small pictures)

    SM_Car_Van    large panel van, medium length and height     5.41 x 2.05 x 2.52 m, wheelbase 3.45
    SM_Car_Taxi   the plain five-door supermini in white with the sign on the roof, as Turin's taxis are white

Real data: size, wheelbase and overhang of the class of van most sold in Italy (published figures of the medium length and
height); white as the colour of the taxis (national rule of 1992). Invented details: the shapes, which copy no real
model; the taxi carries no number and no arms of the city; no company's name on the van.
Same contract as build_cars_turin.py: <name> complete, <name>_Body without wheels, the paint is the first slot.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import build_cars_turin as cars  # noqa: E402
import nt_art as nt  # noqa: E402
from build_cars_turin import AMBER, BLACK, GREY, RED, WHITE, ellipse, level, model, rounded, slab  # noqa: E402


def van():
    L, w = 5.413, 1.025
    y = level(1.16, 1.12, L)

    def extra(car, a):
        for z in (0.72, 0.80):  # rubbing strips along the load space
            car.both(a, slab(-2.42, z - 0.018, 0.70, z + 0.018, 0.01), BLACK, 0.010)
        for s, view in ((1, 'left'), (-1, 'right')):  # rails of the sliding door
            car.lay(a, view, slab(-1.95, 1.30, -0.62, 1.335, 0.01), BLACK, 0.008)
        car.lay(a, 'rear', slab(-0.42, 2.36, 0.42, 2.40, 0.01), RED, 0.010)  # third stop light

    return model('SM_Car_Van', 'M_Paint_White', (L, 2.05, 2.524), 3.45, 0.948, 0.343, 1.05, (0.62, 1.28), (1.42, 2.22), 2.15, (0.05, 2.46), (0.02, 1.20),
                 (1.16, 1.12), 0.24, (0.90, 0.84, 0.76, 0.86, 0.80),
                 [(0.86, 0.90, 1.92, 1.40)],
                 dict(side=dict(joints=[[(0.78, 2.12), (0.76, 0.42)], [(0.76, 0.42), (1.46, 0.42)], [(2.02, y(2.02)), (1.98, 0.86)],
                                        [(0.68, 2.20), (0.68, 0.40)], [(-0.60, 2.20), (-0.60, 0.40)], [(-0.60, 2.20), (0.68, 2.20)], [(-0.60, 0.40), (0.68, 0.40)]],
                                handles=[(0.94, 1.02), (0.52, 1.06)], mirror=(1.72, 1.20), handle=BLACK, skirt=(0.50, 0.075)),
                      screens=[(0, 1.42, 0, 2.02, 0.84, 0.70, 'above', 0.05)],
                      front=[(slab(-w * 0.62, 0.72, w * 0.62, 0.98, 0.05), BLACK, 0.006, False),
                             (slab(-w * 0.56, 0.84, w * 0.56, 0.862, 0.005), GREY, 0.011, False), (slab(-w * 0.56, 0.91, w * 0.56, 0.932, 0.005), GREY, 0.011, False),
                             (rounded([(w * 0.66, 0.84), (w * 0.86, 0.88), (w * 0.86, 1.10), (w * 0.72, 1.04)], 0.04), BLACK, 0.006, True),
                             (rounded([(w * 0.69, 0.87), (w * 0.84, 0.90), (w * 0.84, 1.01), (w * 0.72, 0.98)], 0.03), WHITE, 0.011, True),
                             (rounded([(w * 0.745, 1.012), (w * 0.84, 1.035), (w * 0.84, 1.075), (w * 0.76, 1.045)], 0.01), AMBER, 0.011, True),
                             (slab(-w * 0.86, 0.36, w * 0.86, 0.66, 0.06), BLACK, 0.012, False), (ellipse(w * 0.70, 0.50, 0.05, 0.045), WHITE, 0.016, True)],
                      rear=[(slab(w * 0.80, 0.78, w * 0.90, 1.42, 0.02), BLACK, 0.005, True), (slab(w * 0.81, 1.10, w * 0.89, 1.40, 0.012), RED, 0.010, True),
                            (slab(w * 0.81, 0.95, w * 0.89, 1.08, 0.012), AMBER, 0.010, True), (slab(w * 0.81, 0.80, w * 0.89, 0.93, 0.012), WHITE, 0.010, True),
                            (slab(-0.005, 0.56, 0.005, 2.32, 0), BLACK, 0.006, False), (slab(w * 0.76, 0.56, w * 0.768, 2.32, 0), BLACK, 0.006, True),
                            (slab(-w * 0.76, 2.312, w * 0.76, 2.32, 0), BLACK, 0.006, False), (slab(0.05, 1.05, 0.085, 1.25, 0.01), BLACK, 0.014, False),
                            (slab(-w * 0.88, 0.40, w * 0.88, 0.55, 0.03), BLACK, 0.014, False)],
                      plates=[(0.58, 'front'), (0.72, 'rear')], aerial=1.10, mirror=BLACK, bonnet=[[(-0.80, 2.18), (0.80, 2.18)]]),
                 bow=0.24, stern=0.03, nose_lean=0.06, tail_lean=0.008, roof_r=0.13, flare=0.02, edge=0.05, tuck=0.03, crease=0.008, crown=0.03, extra=extra, drop=0.20)


def taxi():
    car = cars.supermini()
    car.name, car.paint = 'SM_Car_Taxi', 'M_Paint_White'

    def extra(car, a):
        z = car.hit('above', 0, -0.05)[0].z
        a.box((0.48, 0.13, 0.025), (0, 0.05, z + 0.012), BLACK, bevel=0.008)
        a.box((0.44, 0.10, 0.14), (0, 0.05, z + 0.093), 'M_Paint_White', bevel=0.022, seg=3)
        for front in (True, False):  # TAXI, cut out of a flat letter shape
            y = 0.05 + (-0.0515 if front else 0.0515)
            curve = bpy.data.curves.new('taxi', 'FONT')
            curve.body, curve.size, curve.align_x, curve.align_y, curve.resolution_u = 'TAXI', 0.150, 'CENTER', 'CENTER', 2
            ob = bpy.data.objects.new('taxi', curve)
            bpy.context.scene.collection.objects.link(ob)
            bpy.context.view_layer.update()
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            turn = Matrix.Translation((0, y, z + 0.093)) @ Matrix.Rotation(0 if front else 3.14159265, 4, 'Z') @ Matrix.Rotation(1.57079633, 4, 'X')
            import bmesh
            b = bmesh.new()
            b.from_mesh(me)
            b.transform(turn)
            bmesh.ops.recalc_face_normals(b, faces=b.faces)
            for f in b.faces:
                if (f.normal.y < 0) != front:
                    f.normal_flip()
            a._add(b, BLACK, None, smooth=False)
            bpy.data.objects.remove(ob)
    car.extra = extra
    return car


def main():
    words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    built = [m().build() for m in (van, taxi)]
    for pair in built:
        for a in pair:
            a.export()
    built[0][0].place((-1.7, 0, 0))
    built[1][0].place((1.5, 0, 0))
    nt.save('Work_Vehicles')
    nt.write_qa('A6_Work_Vehicles', [a for pair in built for a in pair])
    if 'none' in words:
        return
    k, samples = (0.6, 8) if 'draft' in words else (1.0, 20)
    nt.studio((0, 0, 0.7), (0, -10, 2), 40)
    for name, eye in (('', (-5.0, -8.2, 2.3)), ('_Back', (5.2, 8.2, 2.3))):
        nt.camera((0, 0, 1.05), eye, 38)
        nt.render(nt.ART / 'renders' / ('A6_Work_Vehicles' + name + '.jpg'), (round(1400 * k), round(800 * k)), samples)


if __name__ == '__main__':
    main()
