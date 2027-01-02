--!nonstrict
-- Native Pollen Desktop launcher provider (plugin_api = 1) for apps and tools hidden
-- from the initial launcher view by nox-launcher-filter.
-- Reads $XDG_CACHE_HOME/nox/launcher-hidden.json, reloading only when file mtime changes
-- so searches run in-memory in <1ms with zero background polling or shell forks.

local RESULT_LIMIT = 80
local CACHE_PATH = (platform.getenv("XDG_CACHE_HOME") or ((platform.getenv("HOME") or "") .. "/.cache")) .. "/nox/launcher-hidden.json"

local cachedItems = {}
local cachedMtime = -1
local cachedSize = -1
local cachedLoaded = false
local lastStatTime = -1

local function glyphForBadge(badge)
  if badge == "Steam" or badge == "Game" then
    return "device-gamepad-2"
  elseif badge == "Android" then
    return "brand-android"
  elseif badge == "Java" then
    return "coffee"
  elseif badge == "Qt" then
    return "components"
  elseif badge == "SDK" then
    return "code"
  elseif badge == "Console" then
    return "terminal-2"
  end
  return "tool"
end

local function loadCache()
  local now = os.time()
  if cachedLoaded and now == lastStatTime then
    return cachedItems
  end
  lastStatTime = now
  local info = platform.fileInfo(CACHE_PATH)
  if not info or info.isDir then
    cachedItems = {}
    cachedMtime = -1
    cachedSize = -1
    cachedLoaded = true
    return cachedItems
  end
  local fsize = info.size or -1
  if cachedLoaded and info.mtime == cachedMtime and fsize == cachedSize then
    return cachedItems
  end
  local raw = platform.readFile(CACHE_PATH)
  if type(raw) ~= "string" or raw == "" then
    cachedItems = {}
    cachedMtime = info.mtime
    cachedSize = fsize
    cachedLoaded = true
    return cachedItems
  end
  local parsed = platform.json.decode(raw)
  local prepared = {}
  if type(parsed) == "table" and type(parsed.items) == "table" then
    for _, item in ipairs(parsed.items) do
      local title = tostring(item.title or "")
      local badge = tostring(item.badge or "Tool")
      local titleLower = title:lower()
      local searchText = tostring(item.search_text or titleLower):lower()
      table.insert(prepared, {
        raw = item,
        id = tostring(item.desktop_id or title),
        title = title,
        titleLower = titleLower,
        subtitle = tostring(item.subtitle or ""),
        badge = badge,
        glyph = glyphForBadge(badge),
        icon = (type(item.icon) == "string" and item.icon ~= "") and item.icon or nil,
        searchText = searchText,
      })
    end
  end
  cachedItems = prepared
  cachedMtime = info.mtime
  cachedSize = fsize
  cachedLoaded = true
  return cachedItems
end

local function makeResult(entry, score)
  local row = {
    id = entry.id,
    title = entry.title,
    subtitle = entry.subtitle,
    category = entry.badge,
    glyph = entry.glyph,
    score = score,
  }
  if entry.icon ~= nil then
    row.icon = entry.icon
  end
  return row
end

local function splitTokens(q)
  local toks = {}
  for tok in q:gmatch("%S+") do
    table.insert(toks, tok)
  end
  return toks
end

local function computeMatchScore(q, tokens, titleLower, searchText)
  if titleLower == q then
    return 10000.0
  end
  if titleLower:sub(1, #q) == q then
    return 8000.0 - #titleLower
  end
  if titleLower:find(q, 1, true) ~= nil then
    return 6000.0 - #titleLower
  end
  local allInTitle = #tokens > 0
  local allInSearch = #tokens > 0
  for _, tok in ipairs(tokens) do
    if titleLower:find(tok, 1, true) == nil then
      allInTitle = false
    end
    if searchText:find(tok, 1, true) == nil then
      allInSearch = false
      break
    end
  end
  if allInTitle then
    return 4500.0 - #titleLower
  end
  if allInSearch then
    return 2500.0 - #titleLower
  end
  -- Tight typo-tolerant fallback only on short single-token title prefixes/matches
  if #tokens == 1 and #q >= 3 then
    local fs = platform.fuzzyScore(q, titleLower)
    if fs ~= nil and fs >= 40 then
      return fs
    end
  end
  return nil
end

function onQuery(query)
  local q = platform.string.trim(tostring(query or "")):lower()
  if q == "" then
    -- Never leak hidden apps/games/tools into an empty launcher query.
    launcher.setResults(query, {})
    return
  end

  local items = loadCache()
  local tokens = splitTokens(q)
  local scored = {}
  for _, entry in ipairs(items) do
    local s = computeMatchScore(q, tokens, entry.titleLower, entry.searchText)
    if s ~= nil then
      table.insert(scored, { entry = entry, score = s })
    end
  end

  table.sort(scored, function(a, b)
    if a.score ~= b.score then
      return a.score > b.score
    end
    return a.entry.titleLower < b.entry.titleLower
  end)

  local results = {}
  for i = 1, math.min(#scored, RESULT_LIMIT) do
    table.insert(results, makeResult(scored[i].entry, scored[i].score))
  end
  launcher.setResults(query, results)
end

function onActivate(id)
  local items = loadCache()
  local targetId = tostring(id or "")
  for _, entry in ipairs(items) do
    if entry.id == targetId then
      local item = entry.raw
      local wd = tostring(item.working_dir or "")
      if wd ~= "" then
        platform.runAsync({ "/usr/local/libexec/nox/nox-system-tools-launch", targetId })
        return
      end
      if type(item.argv) == "table" and #item.argv > 0 then
        platform.runAsync(item.argv)
        return
      end
      platform.runAsync({ "/usr/local/libexec/nox/nox-system-tools-launch", targetId })
      return
    end
  end
end
