--!strict
-- UI THEME SWITCH (batch AC12). ONE line picks the look of every screen built through UIStyle:
--   "Cartoon" = STYLE v1 "Stylized & Cartoon": cream panels, 4 px ink outline, 20-24 px corners, chunky ink shadow, LuckiestGuy titles /
--               numbers / buttons, FredokaOne body text, white text with a thin ink outline, glossy gradient buttons.
--   "Classic" = the UI exactly as it was before batch AC12 (dark navy panels, heavy Nunito).
-- Nothing of the old UI was removed: UIStyle reads this table when it builds a box, a button or a text.
local UITheme = {}

UITheme.Name = "Cartoon" -- <- change to "Classic" to get the old UI back

export type Theme = {
	colors: { [string]: string }, -- overrides of UIStyle.C (hex)
	face: Font, -- body text
	title: Font, -- titles, numbers, button labels
	titleFrom: number, -- UIStyle.text uses the title font from this text size up
	textStroke: (number) -> number, -- ink outline thickness by text size
	boxStroke: number?, -- fixed ink outline of boxes (nil = as asked by the caller)
	radius: ((number) -> number)?, -- corner radius remap
	shadow: ((number) -> number)?, -- hard shadow depth remap
	gloss: boolean, -- vertical gradient + shine strip on coloured boxes and buttons
	buttonText: Color3?, -- button label colour (nil = ink, no outline)
}

local NUNITO = Font.new("rbxasset://fonts/families/Nunito.json", Enum.FontWeight.Heavy)

UITheme.Themes = {
	Classic = {
		colors = { kick = "E5383B", barBack = "0B1020", barFill = "39B6FF", barFill2 = "39B6FF" },
		face = NUNITO,
		title = NUNITO,
		titleFrom = 1e9,
		textStroke = function(size: number): number
			return if size >= 80 then 10 elseif size >= 30 then 6 elseif size >= 18 then 4 else 2.5
		end,
		gloss = false,
	} :: Theme,
	Cartoon = {
		colors = {
			ink = "14112B", panel = "FFF8EA", panel2 = "F3E3C2", gold = "FFC83D", goldLight = "FFE27A", green = "7CF29A", greenLight = "D9FFE2",
			red = "FF5A4E", blue = "6FE3FF", purple = "9B7BFF", sub = "E9E4FF", locked = "B9B2C9", pink = "FF6F9E",
			kick = "FFD24D", barBack = "2A2440", barFill = "7FF6FF", barFill2 = "22C8E8",
		},
		face = Font.fromEnum(Enum.Font.FredokaOne),
		title = Font.fromEnum(Enum.Font.LuckiestGuy),
		titleFrom = 22,
		textStroke = function(size: number): number
			return if size >= 80 then 5 elseif size >= 30 then 3 elseif size >= 18 then 2.5 else 2
		end,
		boxStroke = 4,
		radius = function(r: number): number
			return if r >= 16 and r <= 24 then math.clamp(r + 4, 20, 24) else r
		end,
		shadow = function(d: number): number
			return if d >= 5 then math.clamp(d, 6, 7) else d
		end,
		gloss = true,
		buttonText = Color3.new(1, 1, 1),
	} :: Theme,
}

function UITheme.get(): Theme
	return UITheme.Themes[UITheme.Name] or UITheme.Themes.Classic
end

return UITheme
