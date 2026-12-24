extends Node
## Autoload "Sfx": one-shot sounds, loops and cross-fading music.
var _pool: Array[AudioStreamPlayer] = []
var _cache := {}
var _last := {}
var _music: AudioStreamPlayer
var _track := ""
var peel: AudioStreamPlayer
var crisp: AudioStreamPlayer   # skin giving way, on top of the glide of the blade
var sizzle: AudioStreamPlayer
var boil: AudioStreamPlayer    # the fryer on the counter, close by

func _ready() -> void:
	for b in ["Music", "Fx"]: AudioServer.add_bus(); AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
	for i in 14: var p := AudioStreamPlayer.new(); p.bus = "Fx"; add_child(p); _pool.append(p)
	peel = _loop("res://audio/peel_loop.wav"); crisp = _loop("res://audio/crisp_loop.wav"); sizzle = _loop("res://audio/sizzle_loop.ogg"); boil = _loop("res://audio/boil_loop.ogg")
	apply()

func _loop(path: String) -> AudioStreamPlayer:
	var s = load(path)
	if s is AudioStreamWAV: s.loop_mode = AudioStreamWAV.LOOP_FORWARD; s.loop_end = int(s.get_length() * s.mix_rate)
	else: s.loop = true
	var p := AudioStreamPlayer.new(); p.stream = s; p.bus = "Fx"; p.volume_db = -80; add_child(p)
	return p

func apply() -> void:
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Music"), linear_to_db(maxf(0.0001, Game.settings.music * 0.55)))
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Fx"), linear_to_db(maxf(0.0001, Game.settings.sfx)))

func play(id: String, pitch := 1.0, db := 0.0, gap := 0.03) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if now - _last.get(id, -9.0) < gap: return
	_last[id] = now
	if not _cache.has(id): _cache[id] = load("res://audio/%s.wav" % id)
	for p in _pool:
		if not p.playing: p.stream = _cache[id]; p.pitch_scale = pitch; p.volume_db = db; p.play(); return

func loop_level(p: AudioStreamPlayer, level: float, pitch := 1.0) -> void:
	if level > 0.01 and not p.playing: p.play()
	elif level <= 0.01 and p.playing and p.volume_db < -45: p.stop()
	p.volume_db = lerpf(p.volume_db, linear_to_db(maxf(level, 0.0005)), 0.25); p.pitch_scale = pitch

func music(track: String) -> void:
	if track == _track: return
	_track = track
	if _music:
		var old := _music; var t := create_tween(); t.tween_property(old, "volume_db", -60.0, 1.6); t.tween_callback(old.queue_free)
	_music = null
	if track == "": return
	var s: AudioStreamOggVorbis = load("res://audio/music_%s.ogg" % track); s.loop = true
	_music = AudioStreamPlayer.new(); _music.stream = s; _music.bus = "Music"; _music.volume_db = -40; add_child(_music); _music.play()
	create_tween().tween_property(_music, "volume_db", 0.0, 1.6)
