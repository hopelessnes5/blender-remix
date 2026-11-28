import bpy
import os
import json
import time
from bpy.utils import previews
from .. import core_utils
from ..thumbnail_dds import icon_pixels
from .operators.capture_ops import *
from .operators.capture_ops import _scan_capture_folder_impl
from .operators.utility_ops import *

# Global preview collection
preview_collections = {}
_preview_sources = {}

# Thumbnail cache: skip work when active capture index+path unchanged
_last_thumb_key = None
_thumb_retry_at = 0.0


class PT_RemixCapturePanel(bpy.types.Panel):
    """Panel for managing RTX Remix capture imports"""
    bl_label = "Captures"
    bl_idname = "SCENE_PT_remix_capture"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "RTX Remix"
    bl_order = 0
    bl_context = ""

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        setup = layout.box()
        header = setup.row(align=True)
        header.label(text="Game and Capture Setup", icon='SETTINGS')
        quick = setup.row(align=True)
        quick.menu('REMIX_MT_remix_saved_games',
                   text='Saved Projects  |  ' + (scene.remix_saved_game_label or 'Choose Game'),
                   icon='FILE_FOLDER')
        if scene.remix_saved_game_choice not in ('', '__NO_SAVED_GAME__'):
            quick.operator('remix.remove_saved_game', text='', icon='REMOVE')
        if scene.remix_setup_finished:
            header.prop(scene, 'remix_setup_finished', text='Edit Setup', icon='PREFERENCES', toggle=True)
            if scene.remix_mod_file_path:
                setup.label(text=f'Active mod: {os.path.basename(os.path.dirname(bpy.path.abspath(scene.remix_mod_file_path)))}', icon='CHECKMARK')
            else:
                setup.label(text='No mod selected', icon='INFO')
            setup.label(text='Workspace is in RTX Remix Project.', icon='FILE_3D')
            return
        row_game = setup.row(align=True)
        row_game.prop(scene, 'remix_game_folder_path', text='Game Folder')
        row_game.operator('remix.rescan_game_folder', text='', icon='FILE_REFRESH')
        save_row = setup.row(align=True)
        save_row.prop(scene, 'remix_saved_game_label', text='Name')
        save_row.operator('remix.save_game_location', text='Save / Rename', icon='ADD')
        if scene.remix_saved_games_status:
            setup.label(text=scene.remix_saved_games_status, icon='INFO')
        if scene.remix_discovery_status:
            setup.label(text=scene.remix_discovery_status, icon='CHECKMARK' if scene.remix_remix_folder_path else 'INFO')
        if scene.remix_remix_folder_path:
            game_root = scene.remix_detected_game_root or scene.remix_game_folder_path
            for name, folder in [('RTX Remix', scene.remix_remix_folder_path), ('Mods', scene.remix_mods_folder_path), ('Captures', scene.remix_capture_folder_path)]:
                if not folder:
                    continue
                try:
                    relative = os.path.relpath(folder, bpy.path.abspath(game_root))
                except (ValueError, OSError):
                    relative = folder
                setup.label(text=f'{name}: {relative}', icon='FILE_FOLDER')
            if scene.remix_mods_folder_path:
                try:
                    mods = len(json.loads(scene.remix_available_mods_json or '[]'))
                except (ValueError, TypeError):
                    mods = 0
                setup.menu('REMIX_MT_remix_detected_mods', text=f'Active Mod  |  {os.path.basename(os.path.dirname(scene.remix_mod_file_path)) if scene.remix_mod_file_path else "Select mod"} ({mods})', icon='FILE_3D')
            if scene.remix_mod_file_path:
                setup.label(text=f'Chosen mod: {os.path.basename(os.path.dirname(bpy.path.abspath(scene.remix_mod_file_path)))}', icon='CHECKMARK')
        else:
            setup.label(text='Select a game containing an rtx-remix folder.', icon='INFO')
        if scene.remix_mod_load_status:
            setup.label(text=scene.remix_mod_load_status, icon='ERROR')
        if scene.remix_capture_folder_path:
            row_captures = setup.row(align=True)
            row_captures.operator(ScanCaptureFolder.bl_idname, icon='FILE_REFRESH', text='Refresh')
        else:
            setup.label(text='No captures folder found.', icon='INFO')
        footer = setup.row()
        footer.enabled = bool(scene.remix_mod_file_path)
        footer.prop(scene, 'remix_setup_finished', text='Finish Setup - Work with Mod', icon='CHECKMARK', toggle=True)
        box = layout.box()
        rowu = box.row(align=True)
        rowu.scale_y = 0.85
        rowu.operator(ClearMaterialCache.bl_idname, icon='TRASH', text="Clear Cache")
        rowu.operator(FixBrokenTextures.bl_idname, icon='TEXTURE', text="Fix Textures")
        if scene.remix_capture_folder_path:
            settings_box = layout.box()
            settings_box.label(text="Import Settings", icon='SETTINGS')
            col = settings_box.column(align=True)
            col.prop(scene, "remix_capture_scene_scale", text="Scale")
            col.prop(scene, "remix_capture_import_materials", text="Materials")
            col.prop(scene, "remix_capture_import_lights", text="Lights")
        captures_box = layout.box()
        captures_box.label(text="Available Captures", icon='FILE_3D')
        available_captures = scene.remix_captures
        if not available_captures:
            if scene.remix_capture_folder_path:
                captures_box.label(text="No captures found.", icon='INFO')
            else:
                captures_box.label(text="Set Game Folder above.", icon='INFO')
        else:
            header_row = captures_box.row(align=True)
            header_row.label(text=f"{len(available_captures)} captures")
            selected_count = len([c for c in available_captures if c.is_selected])
            if selected_count > 0:
                header_row.operator("remix.batch_import_selected_captures", text=f"Import {selected_count}")
            else:
                header_row.operator("remix.batch_import_all_captures", text="Import All")
            header_row.operator(ClearCaptureList.bl_idname, icon='TRASH', text="")
            imported_cameras_exist = any(obj.type == 'CAMERA' and 'is_remix_camera' in obj.data for obj in context.scene.objects)
            row = captures_box.row()
            row.enabled = imported_cameras_exist
            row.menu("UI_MT_remix_camera_menu", text="Align View to Camera", icon='CAMERA_DATA')
            captures_box.template_list("REMIX_UL_capture_list", "", scene, "remix_captures", scene, "remix_captures_index", rows=10)
            active_capture_index = scene.remix_captures_index
            if 0 <= active_capture_index < len(available_captures):
                active_capture = available_captures[active_capture_index]
                pcoll = preview_collections.get("main")
                if pcoll is not None and active_capture.full_path in pcoll:
                    preview_image = pcoll[active_capture.full_path]
                    preview_box = captures_box.box()
                    preview_box.template_icon(icon_value=preview_image.icon_id, scale=4)
                else:
                    preview_box = captures_box.box()
                    preview_box.label(text="No preview", icon='INFO')


def register_previews():
    pcoll = previews.new()
    pcoll.my_previews_dir = ""
    preview_collections["main"] = pcoll


@bpy.app.handlers.persistent
def _capture_load_post(_scene=None):
    """Auto-populate captures once after .blend load (no periodic timer)."""
    try:
        if bpy.app.background:
            return
    except Exception:
        return
    scene = None
    try:
        scene = bpy.context.scene
    except Exception:
        scene = None
    if scene is None:
        return
    capture_folder = bpy.path.abspath(getattr(scene, "remix_capture_folder_path", "") or "")
    if not capture_folder:
        return
    try:
        if os.path.exists(capture_folder):
            sig = capture_folder + "|" + str(int(os.path.getmtime(capture_folder)))
        else:
            sig = capture_folder + "|0"
    except Exception:
        sig = capture_folder + "|0"
    stored = scene.get("remix_captures_scan_signature")
    if stored == sig or (isinstance(stored, str) and stored == "failed:" + sig):
        return
    try:
        ok, result = _scan_capture_folder_impl(scene)
        if not ok:
            print(f"[RTX Remix] Capture load scan failed: {result}")
            try:
                scene["remix_captures_scan_signature"] = "failed:" + sig
            except Exception:
                pass
        else:
            try:
                scene["remix_captures_scan_signature"] = sig
            except Exception:
                pass
    except Exception as e:
        print(f"[RTX Remix] Capture load scan failed: {e}")
        try:
            scene["remix_captures_scan_signature"] = "failed:" + sig
        except Exception:
            pass


def register_capture_handlers():
    if _capture_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_capture_load_post)


def unregister_capture_handlers():
    try:
        if _capture_load_post in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.remove(_capture_load_post)
    except ValueError as e:
        print(f"[RTX Remix] warning - failed to remove capture load_post handler: {e}")


def unregister_previews():
    global _last_thumb_key, _thumb_retry_at
    for pcoll in preview_collections.values():
        try:
            previews.remove(pcoll)
        except Exception:
            pass
    preview_collections.clear()
    _preview_sources.clear()
    _last_thumb_key = None
    _thumb_retry_at = 0.0


def load_thumbnail(capture_path):
    """Read the capture's DDS directly; keep only the Blender icon in memory. Returns True on successful load."""
    pcoll = preview_collections.get("main")
    if pcoll is None or not capture_path:
        return False
    thumb_path = core_utils.get_thumbnail_preview(capture_path)
    try:
        stat = os.stat(thumb_path) if thumb_path else None
        signature = (thumb_path, stat.st_mtime_ns, stat.st_size) if stat else None
    except OSError:
        signature = None
    if capture_path in _preview_sources and _preview_sources[capture_path] == signature:
        return capture_path in pcoll
    if capture_path in pcoll:
        try:
            del pcoll[capture_path]
        except Exception:
            pass
    _preview_sources[capture_path] = signature
    if signature is None:
        return False
    try:
        pixels = icon_pixels(thumb_path)
        preview = pcoll.new(capture_path)
        preview.icon_size = (256, 256)
        preview.icon_pixels_float = pixels
        preview.image_size = (256, 256)
        preview.image_pixels_float = pixels
        return True
    except (OSError, ValueError, RuntimeError, TypeError) as error:
        if capture_path in pcoll:
            try:
                del pcoll[capture_path]
            except Exception:
                pass
        print(f"Cannot load capture thumbnail '{thumb_path}': {error}")
        return False


@bpy.app.handlers.persistent
def on_depsgraph_update(scene):
    """Check for active capture and load its thumbnail if needed."""
    global _last_thumb_key, _thumb_retry_at
    try:
        ctx_scene = bpy.context.scene
    except Exception:
        ctx_scene = None
    if ctx_scene is None:
        return
    if not hasattr(ctx_scene, "remix_captures"):
        return
    captures = ctx_scene.remix_captures
    index = ctx_scene.remix_captures_index
    if not (0 <= index < len(captures)):
        _last_thumb_key = None
        return
    capture = captures[index]
    full_path = getattr(capture, "full_path", "") or ""
    key = (index, full_path)
    now = time.monotonic()
    if key == _last_thumb_key:
        if now < _thumb_retry_at:
            return
        _thumb_retry_at = now + 5.0
    else:
        _thumb_retry_at = now + 5.0
    ok = load_thumbnail(full_path)
    _last_thumb_key = key
