#!/usr/bin/env python3
"""Pick-and-place files as Eagle wrote them, from a KiCad board.

    kicad_pos.py <board.kicad_pcb> <out_dir>

This is Project-Okapi's Production/tools/okapi_pos.py (b82cc18) with one change:
the files are named after the board (Margay.kicad_pcb writes Margay-top-pos.csv
and Margay-bottom-pos.csv), so the same script serves both boards. Run on
Okapi.kicad_pcb, it writes the same bytes as okapi_pos.py.

Eagle's export listed every part with at least one SMD pad, at the center of the
box through those pads' centers; kicad-cli lists parts by footprint type, at the
footprint origin. Those differ where a surface-mount part has plated holes (typed
through_hole) or an origin away from its pads. The files use kicad-cli's CSV
columns and KiCad's absolute coordinates (y negated, as kicad-cli writes it), so
the Gerbers and the placement agree. Parts excluded from position files or marked
DNP are left out.

Rotation is KiCad's, as pcbnew and `kicad-cli pcb export pos` report it, on both
sides, written in (-180, 180]. On the back this is NOT Eagle's number: a part
flipped to the back reads 180 minus Eagle's rotation. Margay's SD socket J1 reads
0 here and 180 (MR180) in Eagle's 2023 PnP_Margay_back.txt: the same part in the
same place. JP1 and JP2 read -90 and 90 here, 270 and 90 in Eagle, which agree
because 180 minus 270 is -90 and 180 minus 90 is 90.
"""
import csv, os, sys
import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
out = sys.argv[2]
name = os.path.splitext(os.path.basename(sys.argv[1]))[0]
rows = {'top': [], 'bottom': []}
for f in board.GetFootprints():
    if f.IsExcludedFromPosFiles() or f.IsDNP():
        continue
    smd = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    if not smd:
        continue
    xs = []
    ys = []
    for p in smd:
        xs.append(p.GetPosition().x)
        ys.append(p.GetPosition().y)
    cx = pcbnew.ToMM((min(xs) + max(xs)) / 2)
    cy = pcbnew.ToMM((min(ys) + max(ys)) / 2)
    side = 'bottom' if f.IsFlipped() else 'top'
    rot = f.GetOrientationDegrees()   # KiCad's convention on both sides; see the header
    if rot > 180:
        rot -= 360
    rows[side].append((f.GetReference(), f.GetValue(), str(f.GetFPID().GetLibItemName()),
                       '%.6f' % cx, '%.6f' % -cy, '%.6f' % rot, side))
for side, rs in rows.items():
    with open(os.path.join(out, '%s-%s-pos.csv' % (name, side)), 'w', newline='') as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_MINIMAL)
        w.writerow(['Ref', 'Val', 'Package', 'PosX', 'PosY', 'Rot', 'Side'])
        for r in sorted(rs, key=lambda r: (r[0].rstrip('0123456789'), int('0' + ''.join(c for c in r[0] if c.isdigit())))):
            w.writerow(r)
    print(side, len(rs))
