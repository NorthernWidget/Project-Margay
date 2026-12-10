#!/bin/bash
# Fabrication files for the KiCad board, from Hardware/KiCAD, with kicad-cli.
#   Production/make_production.sh <tag, e.g. 4v0b> <date, e.g. 2026-12-10>
# Writes Production/Margay_<tag>_<date>.zip (Gerbers, drill, pick-and-place) and
# Production/Margay_BoM_<tag>_<date>.csv. Modeled on Project-Okapi's script of the
# same name (b82cc18, 44dad1d). Coordinates are KiCad's absolute ones in every
# file, so the Gerbers and the placement files agree; placement is at the center
# of each part's SMD pads, as Eagle's 2023 export placed it (tools/kicad_pos.py).
# Back-side rotation is KiCad's, as pcbnew and kicad-cli report it, NOT Eagle's:
# a part on the back reads 180 minus Eagle's number, so the SD socket J1 reads 0
# here and 180 in the 2023 PnP_Margay_back.txt (the same part in the same place).
# Vias are tented by the board's own setting; nothing here changes it.
set -e
cd "$(dirname "$0")/.."
TAG=$1; DATE=$2; [ -n "$TAG" ] && [ -n "$DATE" ] || { echo "usage: $0 <tag> <date>"; exit 2; }
K=Hardware/KiCAD
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
# The gate: any DRC error stops the build (exit status 5), before anything is written.
kicad-cli pcb drc --severity-error -o "$W/drc.rpt" --exit-code-violations $K/Margay.kicad_pcb || { cat "$W/drc.rpt"; exit 1; }
kicad-cli pcb export gerbers --subtract-soldermask -l F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts -o "$W/Margay_$TAG/" $K/Margay.kicad_pcb
kicad-cli pcb export drill --excellon-separate-th --format excellon -u mm -o "$W/Margay_$TAG/" $K/Margay.kicad_pcb
python3 Production/tools/kicad_pos.py $K/Margay.kicad_pcb "$W/Margay_$TAG"   # SMD-pad center, any part with an SMD pad; KiCad's rotation on the back (J1 reads 0)
rm -f "Production/Margay_${TAG}_$DATE.zip"
(cd "$W" && zip -qrX "$OLDPWD/Production/Margay_${TAG}_$DATE.zip" "Margay_$TAG")
kicad-cli sch export bom \
  --fields 'Reference,Value,Footprint,${QUANTITY},MF,MPN,DIGIKEY,ALT_MF,ALT_MPN,ALT_DIGIKEY,${DNP}' \
  --labels 'Refs,Value,Footprint,Qty,MF,MPN,DIGIKEY,ALT_MF,ALT_MPN,ALT_DIGIKEY,DNP' \
  --group-by 'Value,Footprint,MF,MPN,DIGIKEY,${DNP}' --ref-range-delimiter '' \
  -o "Production/Margay_BoM_${TAG}_$DATE.csv" $K/Margay.kicad_sch
unzip -l "Production/Margay_${TAG}_$DATE.zip"
