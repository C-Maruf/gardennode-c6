# tools

These Python scripts generate and check the GardenNode-C6 design. `design.py` holds the netlist and BOM, and every other script builds on it.

Most scripts need KiCad 7's Python module (`pcbnew`), so run them with the system Python that KiCad installs (usually `/usr/bin/python3`). The render scripts also need `cairosvg`, `numpy`, `scipy` and `Pillow`, and the router needs `scikit-image`.

## Libraries

- **KiCad symbols and footprints:** read from `/usr/share/kicad/`. Set `KICAD7_SYMBOL_DIR` if your symbols are somewhere else.
- **Espressif library** (ESP32-C6-WROOM-1 symbol and footprint): get it from [espressif/kicad-libraries](https://github.com/espressif/kicad-libraries). Either put it in `lib/espressif/` or set `ESPRESSIF_KICAD_LIB` to its folder.

## Pipeline

The steps run roughly in this order. Each board script takes an input `.kicad_pcb` and writes an output one.

| Stage | Script | What it does |
|---|---|---|
| Netlist | `design.py` | Parts, footprints, pin-to-net map and BOM data. Run it on its own to print every net. |
| Schematic | `gen_sch.py` | Generates the label-style schematic in `hw/` |
| | `check_net.py` | Checks an exported netlist (`hw/gardennode.net`) against `design.py` |
| Placement | `gen_pcb.py` | Places the parts, outline and U1 escape stubs. Can also import a routed `.ses` |
| | `add_battery_protection.py` | Adds Q3/R25 reverse-battery protection next to the cell holder |
| Routing | `fanout_stubs.py` | Fixed fan-out stubs at J1 (USB-C) and U1 pin 13 |
| | `router.py` | 2-layer grid A* autorouter for everything except GND |
| | `prune_stubs.py` | Removes U1 escape stubs that ended up going nowhere |
| | `fanout_stubs_restore.py` | Re-adds J1 stubs for nets the router ripped up |
| Ground | `pours.py` | GND pours on both layers, stitching vias, zone fill |
| | `gnd_cleanup.py` | Ties EPAD vias to pads, fixes unconnected GND pads, drops orphan stitch vias |
| | `gndfix.py` | Refills, then links any GND pad still unconnected to a nearby via |
| | `islands.py` | Stitches F.Cu pour fragments that have no GND via |
| Finishing | `refine.py` | Widens power tracks where clearance allows, adds per-pin silk labels |
| | `clip_silk.py` | Trims footprint silkscreen 0.2 mm short of copper pads |
| | `place_refs.py` | Places reference designators clear of pads, silk and each other |
| | `review_fixes.py` | Rev A review fixes: antenna keep-out, U1 thermal vias, U4 pin-1 mark |
| Outputs | `export.py` | Gerbers, drill, pick-and-place, BOM and assembly PDF into `fab/` |
| | `render.py` | Photo-style top render (`pcb/render_top.png`) from per-layer SVG plots |
| | `render_xray.py` | The same render with bottom-layer traces overlaid in blue |
| Helper | `sexp.py` | Minimal s-expression parser used by the schematic and netlist scripts |

## Renders

The render scripts read per-layer SVGs. Make them with `kicad-cli`, then run the renders:

```bash
for L in F.Cu F.Mask F.SilkS Edge.Cuts B.Cu; do
  kicad-cli pcb export svg --layers "$L" --page-size-mode 2 --exclude-drawing-sheet --black-and-white -o svg/$L.svg pcb/gardennode.kicad_pcb
done
python3 tools/render.py pcb/gardennode.kicad_pcb svg pcb/render_top.png
python3 tools/render_xray.py pcb/gardennode.kicad_pcb svg pcb/render_both_layers.png pcb/render_top.png
```
