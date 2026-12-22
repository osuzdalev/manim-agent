# Colour

Use the palette in `film_tools`, not Manim CE's constants. It holds the colours a viewer sees in 3Blue1Brown's videos.

```python
from film_tools import AREA, BAD, FOCUS, MAIN, TINT, light, words
```

| Name | Colour | Use | CE's nearest name |
| --- | --- | --- | --- |
| `FOCUS` | `#FFEF00` yellow | the object to follow, the question, the answer | `YELLOW` is `#F7D96F`, a pale gold. `PURE_YELLOW` is close |
| `MAIN` | `#4FBBDE` blue | what the film is about | `BLUE` |
| `GOOD` | `#7FB565` green | a second quantity, or yes | `GREEN` |
| `BAD` | `#FF6F53` red | the opposing quantity, or no | `RED` |
| `TEAL`, `PINK`, `ORANGE` | `#52C3B3`, `#DB5BBE`, `#FF8D2A` | when four hues are not enough | `TEAL`, `PINK`, `ORANGE` |
| `DEEP` | `#156D8A` dark blue | large solid areas, grids | CE's `BLUE_E` is `#236B8E` |
| `TEXT`, `LABEL`, `GUIDE` | `#FFFFFF`, `#BBBBBB`, `#888888` | words, secondary words, axes | `WHITE`, `GREY_B`, `GREY_C` |

`[palette]` in `config.toml` changes any of them for every film, and in `film.toml` for one. Give a quantity one colour and keep it in the diagram, the label and the formula.

## Rules

1. **Never use the `_A` and `_B` shades for accents.** On black they look faded: `YELLOW_A` has a third of the chroma of `FOCUS`. For variety, change the hue. For less weight, lower the opacity or use `DEEP`.
2. **Fill boldly.** A bar, dot or tile is solid. A region that carries meaning uses `AREA` (0.65). A box behind words uses `TINT` (0.4). Below about 0.3, a colour on black reads as dark grey.
   Yellow is the exception. Seen through, it turns olive on black. Fill it solid (0.9 or more), or use blue, teal or green for the region and keep yellow for its edge and label.
3. **Keep the outline at full colour** around a translucent fill.
4. **Put white words on a coloured fill**, not words in the same hue. On a solid or `AREA` yellow use black. If a coloured layer fades in over a label, give the label a higher `z_index`.
5. **Dim with opacity.** `set_opacity(DIM)` (0.3) keeps the hue while the viewer looks elsewhere. Do not swap in a paler shade.
6. **Glow stays in its own colour.** `light` has a solid core and a faint halo. A white centre turns a small dot white. Two translucent hues that overlap make a third one, so draw the wide mark underneath, opaque.
7. **Leave most of the frame black.** Colour only what the viewer should notice, and keep other lines white or grey.
8. **Never rely on hue alone.** With deuteranopia, `GOOD` and `BAD` are almost the same (ΔE 5), as are `BAD` and `ORANGE` (7) and `MAIN` and `PINK` (7). With tritanopia, `MAIN` and `TEAL` are (3). Yellow with blue is safe for everyone. Add a tick or cross, a label, a dash pattern or a position.

Every hue has a contrast of at least 6:1 on black.

## How it was measured

Twenty-eight evenly spaced 1080p frames were decoded from each of twelve videos: [Vectors](https://www.youtube.com/watch?v=fNk_zzaMoSs) and [Linear transformations](https://www.youtube.com/watch?v=kYB8IZa5AuE) (2016), [The essence of calculus](https://www.youtube.com/watch?v=WUvTyaaNkzM) and [Neural networks](https://www.youtube.com/watch?v=aircAruvnKk) (2017), [Fourier transform](https://www.youtube.com/watch?v=spUNpyF58BY) (2018), [Colliding blocks](https://www.youtube.com/watch?v=HEfHFsfGXjs), [Fourier series](https://www.youtube.com/watch?v=r6sGWTCMz2k) and [Bayes](https://www.youtube.com/watch?v=HZGCoVF3YvM) (2019), [Wordle](https://www.youtube.com/watch?v=v68zYyaEmEA) (2022), [Transformers](https://www.youtube.com/watch?v=wjZofJX0v4M) and [LLMs](https://www.youtube.com/watch?v=LPZh9BOjkQs) (2024), and [a 2026 lecture](https://www.youtube.com/watch?v=fsLh-NYhOoU). Only pixels whose 7 × 7 neighbourhood is flat were counted, which avoids soft edges and shared chroma samples.

| | [ManimGL](https://github.com/3b1b/manim/blob/master/manimlib/default_config.yml) constant | Seen in most videos | Seen in some videos |
| --- | --- | --- | --- |
| blue | `#58C4DD` | `#4FBBDE` | `#59C5DD` |
| mid blue | `#29ABCA` | `#1FA0CD` | `#2BA9CA` |
| dark blue | `#1C758A` | `#156D8A` | `#1D768A` |
| yellow | `#FFFF00` | `#FFEF01` | `#FDFD01` |
| green | `#83C167` | `#7FB565` | `#86BE66` |
| red | `#FC6255` | `#FF6F53` | |
| pink | `#D147BD` | `#DB5BBE` | |

The two columns differ because many of his files were converted with one colour matrix (BT.601) and labelled with another (BT.709). Converting his constants that way gives the first column to within ΔE 1. The palette uses what viewers see. Teal and orange appeared too rarely in flat areas, so they are his constants put through the same conversion.

Of 84 translucent fills on black, the middle half have an opacity between 0.47 and 0.74, with a median of 0.65. Boxes behind text are mostly 0.2 to 0.5. Text he sets aside drops to about 0.3 of white. The opacity is an estimate, because a dark shade and a translucent bright one can give the same pixel.

## The file must keep the colours

Plain `manim render` converts with BT.601 and writes no colour tags. QuickTime and Chrome then assume BT.709, a mean error of ΔE 3.5: `#FC6255` shows as `#FF7B5B` and `#888888` as `#939393`. `manim-agent render` converts with BT.709 and tags the file, including the sRGB transfer curve, which brings the error to 0.2. For another video, `inspect_video.py` reports `colour_matrix`. Expect `bt709`.
