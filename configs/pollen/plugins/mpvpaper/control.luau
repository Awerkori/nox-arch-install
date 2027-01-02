--!nonstrict
-- Control Center tile that opens the video wallpaper picker (Pollen plugin_api 1).

local function render()
  control.setLabel(platform.tr("title"))
  control.setIcon("movie")
end

render()

function onClick()
  platform.togglePanel("nox/mpvpaper:picker")
end
