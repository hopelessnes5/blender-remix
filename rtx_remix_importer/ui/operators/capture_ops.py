import bpy
import os
import traceback
from ...import_core import import_rtx_remix_usd_with_materials, USDImportError

try:
    from pxr import Usd
    USD_AVAILABLE = True
except ImportError:
    USD_AVAILABLE = False

if USD_AVAILABLE:
    from ...nvidia_core.capture import is_capture_file
else:  # pragma: no cover - Blender always ships pxr
    is_capture_file = None


def auto_scan_capture_folder(self, context):
    """Auto-scan capture folder when path changes"""
    if USD_AVAILABLE and getattr(self, 'remix_capture_folder_path', None) and context:
        try:
            bpy.ops.remix.scan_capture_folder()
        except Exception:
            if hasattr(context.scene, "remix_captures"):
                context.scene.remix_captures.clear()


def _scan_capture_folder_impl(scene, force=False):
    """Perform capture folder scan; returns (ok, count_or_msg)."""
    if not USD_AVAILABLE:
        return False, "USD Python libraries (pxr) not available."
    capture_folder = bpy.path.abspath(scene.remix_capture_folder_path or "")
    try:
        if capture_folder and os.path.exists(capture_folder):
            sig = capture_folder + "|" + str(int(os.path.getmtime(capture_folder)))
        else:
            sig = (capture_folder or "") + "|0"
    except Exception:
        sig = (capture_folder or "") + "|0"
    if not force:
        stored = scene.get("remix_captures_scan_signature")
        if stored == sig or (isinstance(stored, str) and stored == "failed:" + sig):
            return True, len(scene.remix_captures)
    if not capture_folder or not os.path.exists(capture_folder):
        try:
            scene["remix_captures_scan_signature"] = "failed:" + sig
        except Exception:
            pass
        return False, f"Capture folder not found: {capture_folder}"
    usd_files = []
    supported_extensions = ['.usd', '.usda', '.usdc']
    try:
        prev_selected = set()
        prev_active_path = None
        try:
            for it in scene.remix_captures:
                if getattr(it, 'is_selected', False):
                    prev_selected.add(it.full_path)
            old_idx = int(getattr(scene, 'remix_captures_index', 0) or 0)
            if 0 <= old_idx < len(scene.remix_captures):
                prev_active_path = scene.remix_captures[old_idx].full_path
        except Exception:
            prev_selected = set()
            prev_active_path = None

        for file in os.listdir(capture_folder):
            if any(file.lower().endswith(ext) for ext in supported_extensions):
                full_path = os.path.join(capture_folder, file)
                if os.path.isfile(full_path):
                    if not is_capture_file(full_path):
                        continue
                    try:
                        stat = os.stat(full_path)
                        size_mb = stat.st_size / (1024 * 1024)
                        mod_time = stat.st_mtime
                        usd_files.append({
                            'name': file,
                            'full_path': full_path,
                            'rel_path': file,
                            'size_mb': size_mb,
                            'mod_time': mod_time
                        })
                    except OSError:
                        continue
        usd_files.sort(key=lambda x: x['mod_time'], reverse=True)
        scene.remix_captures.clear()
        new_active_idx = 0
        for i, f in enumerate(usd_files):
            item = scene.remix_captures.add()
            item.name = f['name']
            item.full_path = f['full_path']
            item.size_mb = f['size_mb']
            if f['full_path'] in prev_selected:
                try:
                    item.is_selected = True
                except Exception:
                    pass
            if prev_active_path and f['full_path'] == prev_active_path:
                new_active_idx = i
        try:
            scene.remix_captures_index = new_active_idx if scene.remix_captures else 0
        except Exception:
            pass
        index = scene.remix_captures_index
        if 0 <= index < len(scene.remix_captures):
            try:
                from ..capture_panel import load_thumbnail
                load_thumbnail(scene.remix_captures[index].full_path)
            except Exception:
                pass
        try:
            scene["remix_captures_scan_signature"] = sig
        except Exception:
            pass
        return True, len(usd_files)
    except Exception as e:
        try:
            scene["remix_captures_scan_signature"] = "failed:" + sig
        except Exception:
            pass
        return False, str(e)


class ScanCaptureFolder(bpy.types.Operator):
    """Refresh the capture folder scan for available USD files"""
    bl_idname = "remix.scan_capture_folder"
    bl_label = "Refresh Capture Folder"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return USD_AVAILABLE and context.scene.remix_capture_folder_path

    def execute(self, context):
        ok, result = _scan_capture_folder_impl(context.scene, force=True)
        if not ok:
            self.report({'ERROR'}, str(result))
            return {'CANCELLED'}
        self.report({'INFO'}, f"Found {result} RTX Remix capture files in capture folder")
        return {'FINISHED'}


class ImportCaptureFile(bpy.types.Operator):
    """Import a selected RTX Remix capture file"""
    bl_idname = "remix.import_capture"
    bl_label = "Import RTX Remix Capture"

    filepath: bpy.props.StringProperty(subtype="FILE_PATH")

    def execute(self, context):
        if not self.filepath:
            self.report({'ERROR'}, "Filepath not set.")
            return {'CANCELLED'}

        try:
            new_objects, new_lights, new_cameras, message = import_rtx_remix_usd_with_materials(
                context,
                self.filepath,
                import_materials=context.scene.remix_capture_import_materials,
                import_lights=context.scene.remix_capture_import_lights,
                scene_scale=context.scene.remix_capture_scene_scale
            )

            if new_objects is not None:
                self.report({'INFO'}, f"Imported capture: {message}")
                if new_cameras:
                    context.scene.remix_last_imported_camera = list(new_cameras)[0].name
                return {'FINISHED'}
            else:
                self.report({'ERROR'}, f"Failed to import capture: {message}")
                return {'CANCELLED'}

        except USDImportError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        except Exception as e:
            self.report({'ERROR'}, f"An unexpected error occurred: {e}")
            import traceback
            traceback.print_exc()
            return {'CANCELLED'}


class ClearCaptureList(bpy.types.Operator):
    """Clear the scanned capture file list"""
    bl_idname = "remix.clear_capture_list"
    bl_label = "Clear Capture List"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        context.scene.remix_captures.clear()
        self.report({'INFO'}, "Cleared capture file list")
        return {'FINISHED'}


class ToggleCaptureSelection(bpy.types.Operator):
    """Toggle capture selection for batch import"""
    bl_idname = "remix.toggle_capture_selection"
    bl_label = "Toggle Capture Selection"
    bl_options = {'REGISTER', 'UNDO'}

    capture_file_path: bpy.props.StringProperty(
        name="Capture File Path",
        description="Full path to the capture USD file"
    )

    def execute(self, context):
        return {'FINISHED'}


class BatchImportAllCaptures(bpy.types.Operator):
    """Import all available capture files"""
    bl_idname = "remix.batch_import_all_captures"
    bl_label = "Batch Import All Captures"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        captures_to_import = context.scene.remix_captures
        if not captures_to_import:
            self.report({'ERROR'}, "No captures available to import.")
            return {'CANCELLED'}

        for capture in captures_to_import:
            capture.is_selected = True

        return bpy.ops.remix.batch_import_selected_captures('EXEC_DEFAULT')


class BatchImportSelectedCaptures(bpy.types.Operator):
    """Import only the selected capture files"""
    bl_idname = "remix.batch_import_selected_captures"
    bl_label = "Batch Import Selected"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return any(c.is_selected for c in context.scene.remix_captures)

    def execute(self, context):
        captures_to_import = [c for c in context.scene.remix_captures if c.is_selected]

        if not captures_to_import:
            self.report({'ERROR'}, "No captures were selected for import.")
            return {'CANCELLED'}

        total_count = len(captures_to_import)
        imported_count = 0
        total_new_objects = set()
        total_new_lights = set()

        self.report({'INFO'}, f"Batch import started for {total_count} selected captures.")

        viewport_state = {
            'use_simplify': context.scene.render.use_simplify,
            'simplify_subdivision': context.scene.render.simplify_subdivision,
        }
        context.scene.render.use_simplify = True
        context.scene.render.simplify_subdivision = 0

        try:
            for i, capture in enumerate(captures_to_import):
                try:
                    new_objects, new_lights, new_cameras, message = import_rtx_remix_usd_with_materials(
                        context,
                        capture.full_path,
                        import_materials=context.scene.remix_capture_import_materials,
                        import_lights=context.scene.remix_capture_import_lights,
                        scene_scale=context.scene.remix_capture_scene_scale
                    )
                    if new_objects is not None:
                        total_new_objects.update(new_objects)
                        total_new_lights.update(new_lights)
                        if new_cameras:
                            context.scene.remix_last_imported_camera = list(new_cameras)[0].name
                        imported_count += 1
                    else:
                        self.report({'WARNING'}, f"Could not import {capture.name}: {message}")
                except Exception as e:
                    self.report({'ERROR'}, f"Error importing {capture.name}: {e}")
                    import traceback
                    traceback.print_exc()

        finally:
            context.scene.render.use_simplify = viewport_state['use_simplify']
            context.scene.render.simplify_subdivision = viewport_state['simplify_subdivision']
            for area in context.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
            for capture in captures_to_import:
                capture.is_selected = False

        summary_message = f"Batch import complete. Imported {imported_count}/{total_count} captures. Created {len(total_new_objects)} objects and {len(total_new_lights)} lights."
        self.report({'INFO'}, summary_message)

        return {'FINISHED'}
