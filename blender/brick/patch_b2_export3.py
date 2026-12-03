import io
p = "F:\\KungfuKick\\blender\\brick\\build_b2.py"
s = io.open(p, encoding="utf-8", newline="").read()
a = "        if ob.name.startswith('KKB_'): ob.name = 'L_' + ob.name          # the export builds its own objects under the plain names\n"
b = a + "    for me in list(bpy.data.meshes):\n        if me.name.startswith('KKB_'): me.name = 'L_' + me.name\n"
a2 = a.replace("\n", "\r\n") if "\r\n" in s else a
b2 = b.replace("\n", "\r\n") if "\r\n" in s else b
assert s.count(a2) == 1
io.open(p, "w", encoding="utf-8", newline="").write(s.replace(a2, b2)); print("ok")
