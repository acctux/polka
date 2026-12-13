--##################################################
-- VARIABLES
--##################################################
local terminal = "uwsm app -- kitty"
local fileManager = "kitty yazi"
local browser = "firedragon"
local textEditor = "kitty nvim"

--##################################################
-- MODIFIERS (already implicit in Lua, but kept for reference)
--##################################################
local mainMod = "Super"
local shiftMod = mainMod .. " + Shift"

--##################################################
-- MOUSE SENSITIVITY
--##################################################
hl.device({ name = "logitech-mx-master-3s", sensitivity = -0.95 })

--##################################################
-- GESTURES
--##################################################
hl.gesture({ fingers = 3, direction = "swipe", action = "move" })
hl.gesture({ fingers = 3, direction = "pinch", action = "fullscreen" })
hl.gesture({ fingers = 4, direction = "horizontal", action = "workspace" })
-- hl.gesture({
-- 	fingers = 4,
-- 	direction = "up",
-- 	action = function()
-- 		hl.dispatch(hl.dsp.global("quickshell:overviewWorkspacesToggle"))
-- 	end,
-- })
-- hl.gesture({
-- 	fingers = 4,
-- 	direction = "down",
-- 	action = function()
-- 		hl.dispatch(hl.dsp.global("quickshell:overviewWorkspacesToggle"))
-- 	end,
-- })

--##################################################
-- KEYBOARD LANGUAGE SWITCH
--##################################################
hl.bind(
	"Alt + Space",
	hl.dsp.exec_cmd(
		"hyprctl switchxkblayout at-raw-set-2-keyboard next && pkill -RTMIN+3 waybar && ~/.local/bin/keyboard/kb-notify.sh"
	),
	{ description = "Language switch" }
)

--##################################################
-- APP LAUNCH BINDINGS
--##################################################
hl.bind(mainMod .. " + M", hl.dsp.exec_cmd("uwsm stop"))
hl.bind(mainMod .. " + Space", hl.dsp.exec_cmd(terminal))
hl.bind(mainMod .. " + E", hl.dsp.exec_cmd(fileManager))
hl.bind(mainMod .. " + B", hl.dsp.exec_cmd(browser))
hl.bind(mainMod .. " + T", hl.dsp.exec_cmd(textEditor))
hl.bind(mainMod .. " + R", hl.dsp.exec_cmd("fuzzel"))
hl.bind(shiftMod .. " + R", hl.dsp.exec_cmd("pkill -SIGUSR1 waybar"))
hl.bind(shiftMod .. " + B", hl.dsp.exec_cmd("~/.local/bin/email/neomutt_launch.sh"))
hl.bind(shiftMod .. " + T", hl.dsp.exec_cmd("~/.local/bin/keyboard/osk_handle.sh"))

--##################################################
-- WINDOW FOCUS AND SWITCHING
--##################################################
hl.bind("Alt + Tab", hl.dsp.window.cycle_next())
hl.bind(mainMod .. " + G", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mainMod .. " + D", hl.dsp.layout("togglesplit"))
hl.bind(shiftMod .. " + D", hl.dsp.window.pseudo())
hl.bind(
	mainMod .. " + F",
	hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }),
	{ description = "Fullscreen" }
)
hl.bind(mainMod .. " + Escape", hl.dsp.window.close(), { description = "Close" })
hl.bind(shiftMod .. " + Escape", hl.dsp.exec_cmd("hyprctl kill"), { description = "Forcefully zap a window" })

--##################################################
-- FUNCTION KEYS (OSD style bindings)
--##################################################
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("swayosd-client --playerctl play-pause"), { locked = true })
hl.bind("XF86AudioNext", hl.dsp.exec_cmd("swayosd-client --playerctl next"), { locked = true })
hl.bind("XF86AudioPrev", hl.dsp.exec_cmd("swayosd-client --playerctl previous"), { locked = true })
hl.bind("XF86AudioMicMute", hl.dsp.exec_cmd("~/.local/bin/keyboard/mute-input.sh"), { locked = true })
hl.bind("XF86AudioMute", hl.dsp.exec_cmd("swayosd-client --output-volume mute-toggle"), { locked = true })
hl.bind(
	"XF86AudioRaiseVolume",
	hl.dsp.exec_cmd("swayosd-client --output-volume +5 --max-volume 100"),
	{ locked = true, repeating = true }
)
hl.bind(
	"XF86AudioLowerVolume",
	hl.dsp.exec_cmd("swayosd-client --output-volume -5 --max-volume 100"),
	{ locked = true, repeating = true }
)
hl.bind(
	"XF86MonBrightnessUp",
	hl.dsp.exec_cmd("swayosd-client --brightness raise --device amdgpu_bl1"),
	{ locked = true, repeating = true }
)
hl.bind(
	"XF86MonBrightnessDown",
	hl.dsp.exec_cmd("swayosd-client --brightness lower --device amdgpu_bl1"),
	{ locked = true, repeating = true }
)
hl.bind("XF86Favorites", hl.dsp.exec_cmd("libreoffice --calc"), { locked = true })
hl.bind("XF86Calculator", hl.dsp.exec_cmd("qalculate-qt"), { locked = true })
hl.bind("Caps_Lock", hl.dsp.exec_cmd("swayosd-client --caps-lock"))
hl.bind("Num_Lock", hl.dsp.exec_cmd("swayosd-client --num-lock"))
hl.bind("Scroll_Lock", hl.dsp.exec_cmd("swayosd-client --scroll-lock"))

--##################################################
-- SCREENSHOTS
--##################################################
hl.bind("Print", hl.dsp.exec_cmd("hyprshot -m output -m active"))
hl.bind(mainMod .. " + Print", hl.dsp.exec_cmd("hyprshot -zm region"))
hl.bind(shiftMod .. " + Print", hl.dsp.exec_cmd("hyprshot -m window -m active"))
hl.bind(mainMod .. " + X", hl.dsp.exec_cmd("~/.local/bin/screenshots/screenshot_menu.py region"))
hl.bind(mainMod .. " + Z", hl.dsp.exec_cmd("~/.local/bin/screenshots/screenshot_menu.py capture"))

--##################################################
-- WORKSPACES
--##################################################
for i = 1, 4 do
	hl.bind(mainMod .. " + " .. i, hl.dsp.focus({ workspace = i }))
	hl.bind(shiftMod .. " + " .. i, hl.dsp.window.move({ workspace = i, follow = false }))
end
hl.bind(mainMod .. " + Tab", hl.dsp.focus({ workspace = "r+1" }))
hl.bind(shiftMod .. " + Tab", hl.dsp.focus({ workspace = "r-1" }))
--#/# bind = SUPER + ←/↑/→/↓,, -- Focus in direction
for i = 1, 4 do
	local arrowkey = { "Left", "Right", "Up", "Down" }
	local focusdir = { "l", "r", "u", "d" }
	hl.bind(mainMod .. " + " .. arrowkey[i], hl.dsp.focus({ direction = focusdir[i] }))
end
--#/# bind = SUPER + SHIFT, ←/↑/→/↓,, -- Move in direction
for i = 1, 4 do
	local arrowkey = { "Left", "Right", "Up", "Down" }
	local focusdir = { "l", "r", "u", "d" }
	hl.bind(shiftMod .. " + " .. arrowkey[i], hl.dsp.window.move({ direction = focusdir[i] }))
end
--# Window split ratio
hl.bind(mainMod .. " + Semicolon", hl.dsp.layout("splitratio -0.1"), { repeating = true })
hl.bind(mainMod .. " + Apostrophe", hl.dsp.layout("splitratio +0.1"), { repeating = true })

--##################################################
-- MOUSE
--##################################################
hl.bind(mainMod .. " + mouse:272", hl.dsp.window.resize(), { mouse = true, description = "Move" })
hl.bind(mainMod .. " + mouse:273", hl.dsp.window.drag(), { mouse = true, description = "Resize" })
hl.bind(mainMod .. " + mouse:274", hl.dsp.window.drag(), { mouse = true })
hl.bind(mainMod .. " + mouse_down", hl.dsp.focus({ workspace = "+1" }), { mouse = true, bypass = true })
hl.bind(mainMod .. " + mouse_up", hl.dsp.focus({ workspace = "-1" }), { mouse = true, bypass = true })
hl.bind(shiftMod .. " + mouse_down", hl.dsp.window.move({ workspace = "r+1", follow = true }))
hl.bind(shiftMod .. " + mouse_up", hl.dsp.window.move({ workspace = "r-1", follow = true }))
hl.bind(mainMod .. " + mouse_right", hl.dsp.focus({ workspace = "+1" }))
hl.bind(mainMod .. " + mouse_left", hl.dsp.focus({ workspace = "-1" }))
