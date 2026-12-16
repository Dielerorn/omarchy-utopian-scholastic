# Utopian Scholastic for Omarchy

Two richly detailed [Omarchy](https://omarchy.org) themes — **Utopian Scholastic**
(light) and **Utopian Scholastic Dark** (midnight-indigo) — inspired by 1990s
Dorling Kindersley *Eyewitness Books*, Microsoft Encarta, sunlit science
museums, planetariums, botanical conservatories, antique cartography, and
Kester Spach's [*UTOPIAN SCHOLASTIC 1990s Nostalgic Atmospheres*](https://youtu.be/6QOUNvMX-ws).

## Previews

### Utopian Scholastic (Light — DK Eyewitness Gallery Paper)
Glossy archival-ivory reference pages (`#FAF8F2`) typeset in deep obsidian-indigo
ink (`#141D29`), crowned by the iconic Dorling Kindersley dark-ink header bar
(`#101622`) with sealing-wax crimson and encyclopedia cobalt accents.

![Utopian Scholastic](themes/utopian-scholastic/preview.png)

### Utopian Scholastic Dark (Planetarium & Midnight Museum)
Grounded in the exact midnight-indigo blue (`#101622`) of the light theme's top
bar, typeset in luminous gallery-ivory (`#F4F1E8`) with backlit Encarta cerulean,
aquarium turquoise, rainforest emerald, astrolabe brass, and nebula amethyst.

![Utopian Scholastic Dark](themes/utopian-scholastic-dark/preview.png)

## 60 Curated Chapter & Space Wallpapers

Both themes include **60 human-created photographs and archival museum plates**
(≥1920×1080, up to 4K, 8K & 3440×1440 ultrawide) spanning libraries, antique
globes and Blaeu cartography, dinosaur halls, the Louvre pyramid, tropical
coral reefs and jellyfish aquariums, Giza & Abu Simbel, Machu Picchu, Tikal,
Petra, the Parthenon, Naica's giant crystal cave, rainforest waterfalls,
red-eyed tree frogs, macaws, Kilimanjaro safari, and **26 space & planetarium
plates** (Apollo 8 Earthrise, Apollo 11, Space Shuttle *Endeavour*, ISS
spacewalks, rocket liftoffs, Voyager 2 & Neptune, New Horizons Pluto, Cassini
Saturn, Juno Jupiter, Mars Curiosity, Hubble Pillars of Creation, Orion &
Horsehead Nebulae, Whirlpool Galaxy, JWST Carina Nebula, total solar eclipses,
twin-tail comets, and ALMA/Mauna Kea observatories).

![60 Curated Wallpapers](docs/wallpapers-showcase.jpg)

## Install

```bash
git clone https://github.com/Dielerorn/omarchy-utopian-scholastic.git
cd omarchy-utopian-scholastic
./install.sh
```

The installer copies both `utopian-scholastic` and `utopian-scholastic-dark`
into `~/.config/omarchy/themes/`, resolves local asset paths, installs the
scoped GTK3/GTK4 hook and click-through `utopian-scholastic.chrome` Quickshell
service plugin, and applies **Utopian Scholastic Dark** (pass `--theme light`
to start in light mode, or `--no-apply` to skip switching). Existing configs are
backed up to `~/.local/state/omarchy-utopian-scholastic/`. Nothing under
`/usr/share/omarchy` is ever modified.

Switch variants, cycle through all 60 wallpapers, or preview the sound theme anytime:

```bash
omarchy theme set "Utopian Scholastic"
omarchy theme set "Utopian Scholastic Dark"
omarchy theme bg next
omarchy-sounds set utopian-scholastic
omarchy-sounds preview startup
```

### Uninstall

```bash
./uninstall.sh
```

## Palette

Every normal color meets WCAG AA contrast (≥4.5:1 on its ground), and body text
exceeds 15.9:1 in both light and dark editions.

| Role | Utopian Scholastic (Light) | Utopian Scholastic Dark | Inspiration |
|---|---|---|---|
| `background` | `#FAF8F2` | `#101622` | Eyewitness ivory page / DK header midnight-indigo |
| `dark_background` | `#F0ECE0` | `#0B101A` | Sunlit museum plinth / planetarium dome vault |
| `lighter_background` | `#F2EFE4` | `#192336` | Exhibit card highlight / backlit museum glass |
| `foreground` | `#141D29` | `#F4F1E8` | Deep encyclopedic ink / luminous gallery ivory |
| `accent` | `#1656A3` | `#58A6F7` | Encyclopedia cobalt / Encarta cerulean |
| `selection` | `#D3E3F2` | `#1E375C` | Airy cerulean wash / illuminated cobalt |
| `red` | `#C42E28` | `#EC645C` | DK Eyewitness sealing-wax crimson |
| `yellow` | `#A06608` | `#E5B44A` | Astrolabe & Tutankhamun brass gold |
| `orange` | `#BC4F1B` | `#E88B4B` | Geological ironstone & Giza terracotta |
| `green` | `#1E7A4C` | `#4FC284` | Rainforest conservatory & banker's-lamp emerald |
| `cyan` | `#127B8A` | `#46C4D4` | Tropical aquarium & Egyptian faience turquoise |
| `blue` | `#1656A3` | `#58A6F7` | Orbital sky & encyclopedia sapphire |
| `magenta` | `#753E96` | `#BC84E0` | Planetarium nebula & optical prism amethyst |
| `brown` | `#6D4625` | `#B5855A` | Antique globe mahogany & map walnut |

## What's Inside

- **`themes/utopian-scholastic/` & `themes/utopian-scholastic-dark/`**
  - `colors.toml` — Complete Omarchy palette with 4-stop museum discovery border gradient.
  - `shell.toml` — DK Eyewitness `#101622` obsidian header bar, glossy cards, 3px left crimson bookmark selection strips, specimen-placard tooltips, and planetarium lock card.
  - `hyprland.lua` — 4-stop Cobalt → Turquoise → Emerald → Brass active border, 6px editorial rounding, soft shadows, and `Cinzel` serif chapter groupbars.
  - `kitty.conf` — Archival cartographic compass graticule sheet (light) and midnight planetarium celestial coordinate chart (dark), both calibrated for >15:1 text legibility, paired with dark Eyewitness tab bar chrome.
  - `btop.theme`, `obsidian.css`, `chromium.theme`, `gtk-3.0.css`, `gtk-4.0.css`.
- **`sounds/utopian-scholastic/` & `tools/forge-sounds.py`** — Complete 19-event
  standalone system sound theme (48 kHz stereo Ogg Vorbis, synthesized from
  scratch in pure NumPy) for [`dielerorn.system-sounds`](https://github.com/Dielerorn/omarchy-system-sounds),
  installed into `~/.config/omarchy/sounds/utopian-scholastic/` so you can pick
  **Utopian Scholastic** straight from the existing Sound theme picker. Built
  in D Lydian from physical-model concert harp, rosewood marimba, aluminum
  vibraphone, crystalline D-50 celesta bells, breathy pan-flute, Lydian atrium
  pads, archival parchment page turns, and a vintage 35mm camera shutter.
- **`plugins/utopian-scholastic.chrome/`** — Theme-aware, 100% click-through Quickshell service plugin (dormant on every other theme and auto-hidden on fullscreen) adding the discovery-spectrum bar ribbon, astrolabe registration corner brackets, and focused-window open-encyclopedia crest.
- **`hooks/20-utopian-scholastic-chrome`** — Scoped `theme-set.d` hook that injects the matching light or dark GTK3/GTK4 CSS only while either Utopian Scholastic variant is active and strips it cleanly on any other theme.

## Credits & License

Theme configs, installer, SVG chrome assets, and Quickshell plugin are released
under the [MIT License](LICENSE). Photographs and archival museum plates are
curated from [Wallhaven](https://wallhaven.cc) and public-domain NASA/archival
works and remain the property of their respective creators.
