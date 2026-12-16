-- Utopian Scholastic — 1990s Museum & DK Eyewitness Editorial Window Framing.
-- Focused windows are framed in a 4-stop Utopian Scholastic discovery spectrum
-- (Encyclopedia Cobalt -> Aquarium Turquoise -> Rainforest Emerald -> Astrolabe Gold)
-- with clean editorial geometry, subtle sunlit sky drop shadows, and classic serif
-- obsidian-ink chapter groupbars.
local active_border_color = {
  colors = {
    "rgba(1656A3ff)",
    "rgba(127B8Aff)",
    "rgba(1E7A4Cff)",
    "rgba(B87A0Eff)",
  },
  angle = 45,
}
local inactive_border_color = "rgba(B6BEC9cc)"

hl.config({
  general = {
    border_size = 2,
    gaps_in = 6,
    gaps_out = 10,
    col = {
      active_border = active_border_color,
      inactive_border = inactive_border_color,
    },
  },

  group = {
    col = {
      border_active = active_border_color,
      border_inactive = inactive_border_color,
    },
    groupbar = {
      font_family = "Cinzel",
      font_size = 11,
      font_weight_active = "bold",
      height = 24,
      text_color = "rgb(FAF8F2)",
      text_color_inactive = "rgba(FAF8F299)",
      col = {
        active = "rgba(101622ee)",
        inactive = "rgba(28374Acc)",
      },
    },
  },

  decoration = {
    rounding = 6,
    dim_inactive = true,
    dim_strength = 0.05,
    shadow = {
      enabled = true,
      range = 20,
      render_power = 3,
      color = "rgba(1656A336)",
      color_inactive = "rgba(10162224)",
    },
    blur = {
      enabled = true,
      size = 5,
      passes = 2,
      vibrancy = 0.16,
    },
  },
})
