from pathlib import Path

import bpy

from ...rtxio import SPLIT_SIZES_MB, pack_mod_textures


class PackRemixRTXIO(bpy.types.Operator):
    bl_idname = "remix.pack_rtxio_textures"
    bl_label = "Pack RTXIO Textures"
    bl_description = "Package the active mod's DDS textures using NVIDIA's RTXIO packager"

    split_size: bpy.props.EnumProperty(
        name="Split Size",
        items=[("0", "No split", "Generate a single RTXIO package")] + [
            (str(size), f"{size // 1024} GB", f"Limit each part to {size} MB")
            for size in SPLIT_SIZES_MB
        ],
        default="0",
    )

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.remix_mod_file_path)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        mod_file = Path(bpy.path.abspath(context.scene.remix_mod_file_path))
        packager = Path(__file__).resolve().parents[2] / "rtxio_bin" / "RtxIoResourcePackager.exe"
        try:
            outputs = pack_mod_textures(mod_file, packager, int(self.split_size) or None)
        except (OSError, RuntimeError, ValueError) as error:
            print(f"RTXIO packaging failed: {error}")
            self.report({"ERROR"}, str(error).splitlines()[0])
            return {"CANCELLED"}
        self.report({"INFO"}, f"Created {outputs[-1]} ({len(outputs)} file(s))")
        return {"FINISHED"}
