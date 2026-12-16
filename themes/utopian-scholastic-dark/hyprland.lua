-- Utopian Scholastic Dark — Planetarium & Illuminated Museum Window Framing.
-- Focused windows glow with a 4-stop luminous museum prism border
-- (Cerulean -> Aquarium Turquoise -> Rainforest Emerald -> Astrolabe Gold)
-- over deep #101622 midnight-indigo surfaces and Cinzel serif chapter tabs.
local active_border_color = {
  colors = {
    "rgba(58A6F7ff)",
    "rgba(46C4D4ff)",
    "rgba(4FC284ff)",
    "rgba(E5B44Aff)",
  },
  angle = 45,
}
local inactive_border_color = "rgba(2A3852cc)"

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
      text_color = "rgb(FFFDF8)",
      text_color_inactive = "rgba(F4F1E899)",
      col = {
        active = "rgba(1E375Cee)",
        inactive = "rgba(0B101Acc)",
      },
    },
  },

  decoration = {
    rounding = 6,
    dim_inactive = true,
    dim_strength = 0.08,
    shadow = {
      enabled = true,
      range = 24,
      render_power = 3,
      color = "rgba(58A6F740)",
      color_inactive = "rgba(070B1288)",
    },
    blur = {
      enabled = true,
      size = 6,
      passes = 2,
      vibrancy = 0.22,
    },
  },
})
