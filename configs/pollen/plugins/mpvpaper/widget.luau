--!nonstrict
-- Bar widget that opens the video wallpaper picker (Pollen plugin_api 1).

local glyph = platform.getConfig("glyph") or "movie"

local function render()
  barWidget.setGlyph(glyph)
  barWidget.setTooltip(platform.tr("title"))
end

function update()
  render()
end

function onClick()
  platform.togglePanel("nox/mpvpaper:picker")
end

render()
