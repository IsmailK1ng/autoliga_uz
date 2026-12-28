# main/uz_map.py
"""
Our own map of Uzbekistan for /dealers/: plain SVG, no map library and no outside service.

ARCS are the borders, drawn by hand as (longitude, latitude) points. A border between two regions is one
arc used by both, so the regions always fit together. RINGS lists the arcs around each region ("-" = the
arc backwards). Because the points are real coordinates, a dealer's latitude / longitude from the admin
lands in the right place on the drawing. A simplified drawing: not for measuring, exclaves are left out.
"""

from math import cos, radians

ARCS = {
    # outer border, clockwise from the west
    'kk_kz': [(55.97, 41.31), (55.95, 43.1), (55.93, 45.0), (57.2, 45.3), (58.5, 45.59), (58.69, 45.5), (60.24, 44.78),
              (61.06, 44.41), (61.55, 43.93), (62.02, 43.5)],
    'nav_kz': [(62.02, 43.5), (63.19, 43.65), (64.45, 43.55), (64.9, 43.73), (65.5, 43.28), (65.82, 42.86), (66.1, 42.99),
               (66.02, 41.99), (66.51, 41.98), (66.68, 41.2)],
    'jiz_kz': [(66.68, 41.2), (67.3, 41.17), (67.99, 41.14), (68.08, 40.97), (68.1, 40.78)],
    'sir_kz': [(68.1, 40.78), (68.35, 40.67), (68.55, 40.73), (68.62, 40.97)],
    'tos_kz': [(68.62, 40.97), (68.77, 41.13), (68.97, 41.24), (69.07, 41.39), (69.42, 41.49), (69.75, 41.67), (70.1, 41.83),
               (70.42, 42.05), (70.75, 42.2), (70.98, 42.27), (71.25, 42.18)],
    'tos_kg': [(71.25, 42.18), (70.98, 41.98), (70.72, 41.76), (70.42, 41.55), (70.18, 41.5), (70.45, 41.38), (70.6, 41.27)],
    'nam_kg': [(70.6, 41.27), (70.82, 41.27), (71.05, 41.18), (71.3, 41.2), (71.45, 41.33), (71.68, 41.43), (71.87, 41.38),
               (71.92, 41.25), (72.1, 41.2), (72.2, 41.06)],
    'and_kg': [(72.2, 41.06), (72.45, 41.02), (72.62, 40.89), (72.9, 40.87), (73.14, 40.85), (72.95, 40.73), (72.75, 40.66),
               (72.62, 40.55), (72.42, 40.6), (72.38, 40.44), (72.18, 40.45)],
    'far_kg': [(72.18, 40.45), (72.06, 40.27), (71.86, 40.25), (71.72, 40.15), (71.4, 40.29), (71.02, 40.25), (70.6, 40.22),
               (70.38, 40.41), (70.44, 40.57), (70.62, 40.74)],
    'nam_tj': [(70.62, 40.74), (70.68, 40.89), (70.48, 41.01)],
    'tos_tj': [(70.48, 41.01), (70.2, 40.88), (69.95, 40.79), (69.65, 40.69), (69.36, 40.73), (69.4, 40.42), (69.37, 40.16), (69.1, 40.25)],
    'sir_tj': [(69.1, 40.25), (69.02, 40.15), (68.9, 40.08)],
    'jiz_tj': [(68.9, 40.08), (68.78, 39.92), (68.62, 39.76), (68.54, 39.55), (68.2, 39.57), (67.85, 39.62), (67.55, 39.6)],
    'sam_tj': [(67.55, 39.6), (67.4, 39.5), (67.44, 39.34), (67.35, 39.2)],
    'qas_tj': [(67.35, 39.2), (67.5, 39.12)],
    'sur_tj': [(67.5, 39.12), (67.7, 38.99), (68.0, 38.97), (68.17, 38.88), (68.07, 38.65), (68.25, 38.4), (68.38, 38.16), (68.15, 37.95),
               (68.05, 37.6), (67.9, 37.38), (67.82, 37.16)],
    'sur_af': [(67.82, 37.16), (67.5, 37.25), (67.08, 37.21), (66.78, 37.35), (66.52, 37.36)],
    'sur_tm': [(66.52, 37.36), (66.57, 37.65), (66.54, 37.97)],
    'qas_tm': [(66.54, 37.97), (66.2, 38.03), (65.86, 38.2), (65.6, 38.25), (65.22, 38.41), (64.75, 38.62), (64.33, 38.83)],
    'bux_tm': [(64.33, 38.83), (64.1, 38.95), (63.75, 39.18), (63.52, 39.37), (63.05, 39.63), (62.5, 39.9), (62.37, 40.06), (62.2, 40.42)],
    'xor_tm': [(62.2, 40.42), (62.08, 40.62), (61.9, 40.92), (61.55, 41.1), (61.25, 41.13), (60.95, 41.19), (60.47, 41.22), (60.12, 41.4),
               (60.1, 41.75), (60.05, 42.0)],
    'kk_tm': [(60.05, 42.0), (59.93, 42.1), (59.97, 42.22), (59.4, 42.33), (59.0, 42.52), (58.63, 42.76), (58.42, 42.66), (58.15, 42.63),
              (57.95, 42.46), (57.79, 42.18), (57.35, 42.12), (56.95, 41.85), (57.02, 41.55), (57.05, 41.27), (56.5, 41.3), (55.97, 41.31)],
    # borders between regions
    'kk_nav': [(62.02, 43.5), (62.42, 43.22), (62.05, 42.65), (61.85, 42.2), (61.76, 41.75), (62.15, 41.25)],
    'kk_bux': [(62.15, 41.25), (62.35, 41.05), (62.2, 40.85)],
    'kk_xor': [(62.2, 40.85), (61.85, 41.1), (61.42, 41.28), (61.05, 41.4), (60.72, 41.64), (60.45, 41.85), (60.05, 42.0)],
    'bux_xor': [(62.2, 40.85), (62.28, 40.65), (62.2, 40.42)],
    'nav_bux': [(62.15, 41.25), (62.6, 41.3), (63.1, 40.85), (63.65, 40.53), (64.2, 40.68), (64.6, 40.55), (64.95, 40.33), (64.74, 40.07),
                (64.68, 39.77), (65.02, 39.58), (64.9, 39.38)],
    'nav_qas': [(64.9, 39.38), (65.1, 39.44), (65.3, 39.42)],
    'nav_sam': [(65.3, 39.42), (65.3, 39.65), (65.45, 39.82), (65.75, 39.9), (66.08, 39.95), (66.22, 40.13), (66.25, 40.38), (66.5, 40.5), (66.8, 40.42)],
    'nav_jiz': [(66.8, 40.42), (66.62, 40.7), (66.58, 40.95), (66.68, 41.2)],
    'bux_qas': [(64.9, 39.38), (64.93, 39.17), (64.68, 39.03), (64.33, 38.83)],
    'sam_qas': [(65.3, 39.42), (65.55, 39.34), (65.9, 39.22), (66.3, 39.31), (66.65, 39.2), (67.0, 39.28), (67.35, 39.2)],
    'qas_sur': [(67.5, 39.12), (67.42, 38.9), (67.22, 38.7), (66.96, 38.5), (66.78, 38.25), (66.54, 37.97)],
    'sam_jiz': [(66.8, 40.42), (66.95, 40.2), (67.2, 40.07), (67.38, 39.85), (67.55, 39.6)],
    'jiz_sir': [(68.9, 40.08), (68.68, 40.16), (68.55, 40.31), (68.2, 40.36), (68.05, 40.55), (68.1, 40.78)],
    'sir_tos': [(68.62, 40.97), (68.8, 40.84), (69.0, 40.66), (69.12, 40.45), (69.1, 40.25)],
    'tos_nam': [(70.48, 41.01), (70.62, 41.13), (70.6, 41.27)],
    'nam_and': [(72.2, 41.06), (72.05, 40.96), (71.88, 40.95), (71.72, 40.8)],
    'nam_far': [(71.72, 40.8), (71.45, 40.74), (71.2, 40.76), (70.92, 40.7), (70.62, 40.74)],
    'far_and': [(72.18, 40.45), (72.05, 40.56), (71.88, 40.62), (71.72, 40.8)],
}
RINGS = {
    'qoraqalpogiston': 'kk_kz kk_nav kk_bux kk_xor kk_tm',
    'xorazm': '-kk_xor bux_xor xor_tm',
    'navoiy': 'nav_kz -nav_jiz -nav_sam -nav_qas -nav_bux -kk_nav',
    'buxoro': 'nav_bux bux_qas bux_tm -bux_xor -kk_bux',
    'samarqand': 'nav_sam sam_jiz sam_tj -sam_qas',
    'qashqadaryo': 'nav_qas sam_qas qas_tj qas_sur qas_tm -bux_qas',
    'surxondaryo': 'sur_tj sur_af sur_tm -qas_sur',
    'jizzax': 'jiz_kz -jiz_sir jiz_tj -sam_jiz nav_jiz',
    'sirdaryo': 'sir_kz sir_tos sir_tj jiz_sir',
    'toshkent-viloyati': 'tos_kz tos_kg -tos_nam tos_tj -sir_tos',
    'namangan': 'nam_kg nam_and nam_far nam_tj tos_nam',
    'andijon': 'and_kg far_and -nam_and',
    'fargona': 'far_kg -nam_far -far_and',
}
TASHKENT = [(69.13, 41.3), (69.16, 41.38), (69.28, 41.43), (69.38, 41.37), (69.39, 41.27), (69.3, 41.2), (69.19, 41.21)]
ARAL = [(58.48, 45.56), (58.66, 45.47), (58.55, 45.0), (58.62, 44.6), (58.42, 44.33), (58.25, 44.55), (58.36, 45.0)]

WEST, NORTH, UNIT = 55.75, 45.75, 76.5
SQUEEZE = cos(radians(41.5))
WIDTH, HEIGHT = 1010, 670


def project(lng, lat):
    return (float(lng) - WEST) * SQUEEZE * UNIT, (NORTH - float(lat)) * UNIT


def _mid(a, b):
    return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2


def _xy(point):
    return f'{point[0]:.1f} {point[1]:.1f}'


def _curve(points):
    """Path commands from points[0] (already reached) to points[-1]; the same line in both directions."""
    if len(points) < 3:
        return f'L{_xy(points[-1])}'
    out = []
    for i in range(1, len(points) - 1):
        a, corner, b = _mid(points[i - 1], points[i]), points[i], _mid(points[i], points[i + 1])
        # only the tips of the corners are rounded, so the outline keeps its character
        out.append(f'L{_xy(_mid(a, corner))}Q{_xy(corner)} {_xy(_mid(corner, b))}')
    return ''.join(out) + f'L{_xy(points[-1])}'


def _ring(names):
    path, last = '', None
    for name in names.split():
        points = [project(*p) for p in ARCS[name.lstrip('-')]]
        if name.startswith('-'):
            points.reverse()
        if last is None:
            path = f'M{_xy(points[0])}'
        elif last != points[0]:
            raise ValueError(f'uz_map: {name} does not continue the ring')
        path += _curve(points)
        last = points[-1]
    return path + 'Z'


def _blob(points):
    points = [project(*p) for p in points]
    start = _mid(points[-1], points[0])
    return f'M{_xy(start)}' + ''.join(
        f'Q{_xy(p)} {_xy(_mid(p, points[(i + 1) % len(points)]))}' for i, p in enumerate(points)) + 'Z'


PATHS = {region: _ring(names) for region, names in RINGS.items()}
PATHS['toshkent-shahri'] = _blob(TASHKENT)   # last: drawn over the region around it
ARAL_PATH = _blob(ARAL)
