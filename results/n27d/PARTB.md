# N27-D PART B — placement features

Frame: the contact points' asset_bbox_centered frame (the benchmark's fem_surface mesh, bbox-centred). Axis = the principal axis of largest spread of the mesh vertices, through the volume centroid. z = position along it (signed), r = distance from it, phi = angle between the two contacts around it (0–180°), w = distance between the contacts, line angle = angle between the line p1–p2 and the axis (0–90°). z1 <= z2 (r carried along), so the features ignore which finger is which and turns about the axis. GAP ONLY = w. Object-frame distance (N27-A PART 3) = pairing-independent distance between the two point pairs.

## Axes from the geometry

| object | mesh vertices | axis (unit, asset frame) | axis through | spreads (sd, mm) | z range, mm | widest r 60–85 % of the way to the + tip / − tip, mm | which end |
|---|---|---|---|---|---|---|---|
| Egg | 2946 | (+0.0000, +0.0000, +1.0000) | (+0.00, +0.00, +0.71) mm | 16.0/13.0/13.0 | -28.9 to +27.5 | 17.7 / 16.6 | +z blunt, −z sharp |
| Strawberry | 387 | (-0.1809, -0.0263, -0.9831) | (-0.14, -0.04, +1.10) mm | 12.6/7.3/5.7 | -19.0 to +21.1 | 9.8 / 12.3 | no blunt/sharp ends defined (sign of axis arbitrary) |
| Potato | 2142 | (-0.6177, +0.1125, +0.7784) | (+0.29, +1.13, +0.30) mm | 12.6/11.0/9.0 | -20.6 to +22.1 | 14.8 / 15.3 | no blunt/sharp ends defined (sign of axis arbitrary) |

## Feature summaries (5th percentile / median / 95th percentile)

| object | set | n | z1 mm | z2 mm | r1 mm | r2 mm | phi ° | w mm | line angle ° |
|---|---|---|---|---|---|---|---|---|---|
| Egg | all records | 3277 | -10.2/1.9/9.7 | 2.1/10.0/16.8 | 20.2/21.9/22.3 | 18.1/21.0/22.2 | 160.6/174.7/180.0 | 40.3/43.8/45.8 | 65.2/80.8/86.9 |
| Egg | RAW direct bracketed | 3013 | -9.5/1.9/9.6 | 2.1/9.8/16.7 | 20.5/21.9/22.3 | 18.2/21.1/22.2 | 160.7/175.1/180.0 | 40.3/43.9/45.7 | 65.4/80.8/86.9 |
| Egg | COUPLED direct bracketed | 878 | -10.0/2.3/9.6 | 2.6/9.9/16.2 | 20.4/21.8/22.2 | 18.4/21.1/22.1 | 159.4/174.5/180.0 | 40.3/43.7/45.8 | 64.3/81.3/87.0 |
| Strawberry | all records | 110 | -3.2/-2.0/-0.2 | -2.3/-0.5/0.2 | 9.5/9.8/10.2 | 9.4/10.1/10.3 | 116.3/177.5/179.7 | 17.1/19.7/20.1 | 83.7/87.1/89.7 |
| Strawberry | RAW direct bracketed | 107 | -3.2/-2.0/-0.2 | -2.4/-0.5/0.1 | 9.5/9.8/10.2 | 9.4/10.1/10.3 | 115.3/177.6/179.7 | 17.0/19.7/20.1 | 83.7/87.1/89.7 |
| Strawberry | COUPLED direct bracketed | 62 | -3.2/-1.9/-0.9 | -2.0/-0.5/-0.1 | 9.5/9.7/10.1 | 9.3/10.2/10.2 | 131.4/178.7/179.7 | 18.1/19.8/20.1 | 83.4/86.5/89.6 |
| Potato | all records | 352 | -9.5/-5.4/-2.8 | -5.2/-1.9/4.8 | 13.8/16.4/16.8 | 13.5/16.1/16.8 | 151.5/163.3/175.0 | 30.0/32.0/32.7 | 69.1/86.5/89.7 |
| Potato | RAW direct bracketed | 333 | -9.5/-4.1/-2.7 | -5.2/-2.1/3.5 | 13.8/16.4/16.8 | 13.5/16.1/16.8 | 151.5/163.3/175.0 | 30.0/32.0/32.7 | 71.6/86.8/89.7 |
| Potato | COUPLED direct bracketed | 127 | -9.5/-3.7/-2.7 | -3.7/-2.8/-1.9 | 13.8/15.7/16.6 | 15.4/16.5/16.7 | 151.5/162.6/171.1 | 30.0/31.3/32.5 | 77.1/86.8/89.9 |

## Object-frame distance between grasps (RAW direct bracketed; distinct-episode pairs, 5th / median / 95th percentile, mm)

| object | pairs | object-frame distance | symmetric-feature distance (unit sd) | gap difference |w − w'| mm |
|---|---|---|---|---|
| Egg | 4533540 | 4.67/13.97/26.97 | 0.70/2.65/5.52 | 0.12/1.57/4.95 |
| Strawberry | 5545 | 0.40/2.37/9.55 | 0.65/3.13/6.94 | 0.02/0.27/3.45 |
| Potato | 54977 | 0.87/7.20/14.39 | 0.44/3.83/5.58 | 0.03/1.00/2.64 |
