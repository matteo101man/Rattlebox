"""Real-time light rig (also used to bake the indirect light). Blender Z-up coords.
Point lights: radiant power in watts. Moon: irradiance in W/m^2. Colours are linear RGB."""
WARM = (1.0, 0.56, 0.26)
LAMP = (1.0, 0.66, 0.36)


def point(name, pos, color, watts, shadow, src, rng, prop=None):
    return dict(name=name, type="point", pos=pos, color=color, watts=watts, shadow=shadow, source_radius=src, range=rng, prop=prop)


ANDON = [(-6.45, -4.45), (6.45, -4.45), (6.45, 4.35), (-1.3, 4.55), (-10.6, 4.4), (-10.6, -4.4), (-1.05, 8.05), (-6.4, 5.55)]

LIGHTS = [point("lamp_andon_%d" % i, (x, y, 0.46), WARM, 70 if i < 3 else 48, i in (0, 1, 2, 3), 0.07, 8.0, "andon_%d" % i)
          for i, (x, y) in enumerate(ANDON)]
LIGHTS += [
    point("lamp_hanging_w", (-3.5, 0.0, 2.58), LAMP, 240, True, 0.05, 11.0),
    point("lamp_hanging_e", (3.5, 0.0, 2.58), LAMP, 240, True, 0.05, 11.0),
    point("lamp_desk_oil", (-9.77, 2.72, 0.66), LAMP, 30, True, 0.025, 6.0),
    point("lamp_tokonoma_candle", (3.42, 5.22, 0.74), WARM, 13, False, 0.015, 3.5),
    point("lamp_hibachi", (-2.4, 7.0, 0.42), (1.0, 0.3, 0.08), 3, False, 0.1, 2.0),
    point("lantern_garden_se", (9.95, -9.6, 0.58), WARM, 60, True, 0.09, 7.0),
    point("lantern_garden_sw", (-4.6, -9.0, 0.58), WARM, 60, False, 0.09, 7.0),
    dict(name="moon", type="directional", direction=(-0.42, 0.66, -0.62), color=(0.5, 0.65, 1.0), irradiance=1.6,
         shadow=True, source_angle_deg=0.6),
]

SKY_AMBIENT = (0.32, 0.46, 0.92)     # radiance of the dusk sky used by the bake
