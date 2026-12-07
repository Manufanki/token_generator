# TUI Token Generator (Blender add-on)

Designs physical tokens for the Foundry VTT module [tui-vtt](https://github.com/Manufanki/tui-vtt).
Each token has three legs. The triangle they form is unique, so the touch table can identify the mini.
Patterns are generated with the PTPG method (Huang et al., IEEE Access 2020) and the same rules as the module.

## Install
Blender 4.2+: *Edit › Preferences › Get Extensions › Install from Disk* with a zip of this folder.
Blender 3.6–4.1: *Preferences › Add-ons › Install*. The panel is in the 3D view sidebar, tab **TUI**.

## Workflow
1. **Pattern constraints**: set the base and leg diameters and the pattern distance *r* (about 3× your screen's touch error, see the module's recording overlay).
   - Turn *Avoid right triangles* on for capacitive screens. On IR frames you can turn it off to get more patterns.
2. **Generate token set** builds as many distinct tokens as fit, or *How many*. **+** adds one token as far as possible from all existing ones. Existing tokens are always respected.
3. Check the list: ↔ is the distance to the nearest other pattern and turns red if it is below *r*. **✓** checks every token against all constraints.
4. **Printable model**: base disc with an engraved ID and a front arrow (front = leg 0 = rotation 0 in Foundry), plus a *conductor* part (legs, a star of spokes and a top pad). Print the conductor in conductive filament and the base in PLA, or line the channels with copper tape. The top pad couples the legs to your finger or a metal mini, which keeps passive tokens visible on capacitive screens.
5. **Export STL files** writes one file per part, in mm. **Export for Foundry** writes a JSON file. In Foundry go to *TUI VTT › Patterns › Import patterns (JSON)*; no recording is needed if the screen is calibrated (Screen tab).

## Typical number of patterns (min side 12 mm, r = 6 mm, leg 5 mm)
| base Ø | avoid right triangles | without |
|---|---|---|
| 40 mm | ~1 | ~6 |
| 50 mm | ~4 | ~17 |
| 60 mm | ~13 | ~36 |

## Development
`ptpg.py` has no Blender dependency: `python -m unittest discover -s tests`.
