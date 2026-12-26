class_name KidTake extends Resource
## What the game knows about the film of the Tray Kid (tray_kid.gd) besides its pictures, picture by picture. Made by tools/kid_pack.gd.

@export var clips := {}                          # name -> [first picture, how many]
@export var marks := {}                          # name -> [picture on which the carton comes into his hand, on which it leaves it]
@export var size := Vector2()                    # of the window, in tangents
@export var span := 2.6                          # metres from black to white in the depth sheets
@export var corner := PackedVector2Array()       # its top left corner
@export var deep := PackedFloat32Array()         # how far from the camera he is himself
@export var tray := PackedFloat32Array()         # twelve numbers each: three columns and a place
@export var hand := PackedFloat32Array()
@export var bib := PackedFloat32Array()
@export var figure: ArrayMesh                    # a coarse figure of him, for his shadow
@export var moves: ImageTexture                  # and where its points are: a row for every picture

static func at(a: PackedFloat32Array, k: int) -> Transform3D:
	var i := k * 12; return Transform3D(Vector3(a[i], a[i + 1], a[i + 2]), Vector3(a[i + 3], a[i + 4], a[i + 5]), Vector3(a[i + 6], a[i + 7], a[i + 8]), Vector3(a[i + 9], a[i + 10], a[i + 11]))
