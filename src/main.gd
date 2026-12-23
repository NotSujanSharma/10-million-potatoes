extends Node
## Boots the world and the HUD.
var world: World
var hud: Hud
func _ready() -> void:
	get_tree().auto_accept_quit = true
	if Game.settings.fullscreen and not Game.headless_sim: DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	world = World.new(); add_child(world)
	hud = Hud.new(); hud.world = world; add_child(hud)
var _slow_t := 0.0
func _process(dt: float) -> void:   # drop graphics quality by itself if the machine cannot keep up
	if not Game.settings.auto_quality or Game.settings.quality == 0 or Game.headless_sim or not get_window().has_focus(): return
	_slow_t = maxf(0.0, _slow_t + (dt if Engine.get_frames_per_second() < 34 else -dt * 2.0))
	if Game.stats.played > 5.0 and _slow_t > 7.0:
		_slow_t = 0.0; Game.settings.quality -= 1; world.apply_quality(); hud.toast("Graphics turned down", "To keep things smooth. Change it in the Menu.", "clock")
