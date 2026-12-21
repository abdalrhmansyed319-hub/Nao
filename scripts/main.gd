extends Node
## Main — boots the world and the UI. Everything else assembles itself.

var world: World
var ui: UIRoot

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	world = World.new()
	world.name = "World"
	add_child(world)

	ui = UIRoot.new()
	ui.name = "UI"
	ui.world = world
	add_child(ui)

	# keep autoloads alive while paused
	EventBus.process_mode = Node.PROCESS_MODE_ALWAYS
	Data.process_mode = Node.PROCESS_MODE_ALWAYS
	GameState.process_mode = Node.PROCESS_MODE_ALWAYS
	TimeSys.process_mode = Node.PROCESS_MODE_ALWAYS
	AudioSys.process_mode = Node.PROCESS_MODE_ALWAYS
	SaveManager.process_mode = Node.PROCESS_MODE_ALWAYS

	print("[Main] world + ui ready — the endless sea awaits.")
