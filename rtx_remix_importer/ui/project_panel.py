import bpy
from .operators.project_ops import *
from .operators.sync_ops import *
from .operators.hide_ops import HideCapturedMesh, ShowCapturedMesh


def _truncate_path(path_str, keep_start=20, keep_end=24):
    """Truncate a display path with ellipsis. Never use for filesystem/operator paths."""
    if not path_str:
        return path_str
    if len(path_str) <= keep_start + keep_end + 1:
        return path_str
    return f"{path_str[:keep_start]}…{path_str[-keep_end:]}"


class PT_RemixProjectPanel(bpy.types.Panel):
    """Creates a Panel in the Scene properties window for Remix Project Management"""
    bl_label = "RTX Remix Project"
    bl_idname = "SCENE_PT_remix_project"
    # Change space and region for N-Panel (Sidebar)
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    # Add a category name for the tab in the N-Panel
    bl_category = "RTX Remix"
    bl_order = 1  # Captures (initial setup) appears before the mod workspace
    bl_context = ""

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # All game/capture discovery and mod selection belong to the initial
        # workflow in Captures. This panel is a mod-only workspace.
        box = layout.box()
        box.label(text="Selected Mod Workspace", icon='FILE_3D')

        if scene.remix_mod_file_path:
            import os
            mod_path = bpy.path.abspath(scene.remix_mod_file_path)
            try:
                relative_mod = os.path.relpath(mod_path, bpy.path.abspath(scene.remix_mods_folder_path)) \
                    if scene.remix_mods_folder_path else os.path.basename(mod_path)
            except (ValueError, OSError):
                relative_mod = os.path.basename(mod_path)
            display_mod = _truncate_path(relative_mod)
            box.label(text=f'Mod: {display_mod}', icon='CHECKMARK')
            box.label(text=f'Project Root: {scene.remix_project_root_display}', icon='FILE_FOLDER')
            if scene.remix_mod_load_status:
                box.label(text=scene.remix_mod_load_status, icon='ERROR')
        else:
            box.label(text='No mod selected.', icon='INFO')
            box.label(text='Select game and mod in Captures first.')

        row_controls = box.row(align=True)
        row_controls.operator(CreateRemixModFile.bl_idname, icon='FILE_NEW', text='Create Mod')
        load_row = row_controls.row(align=True)
        load_row.enabled = bool(scene.remix_mod_file_path)
        load_row.operator(LoadRemixProject.bl_idname, icon='FILE_REFRESH', text='Reload Mod')
        box.prop(scene, 'remix_game_name')

        # --- Button to apply mod file changes ---
        row_apply_changes = box.row(align=True)
        row_apply_changes.operator(ApplyRemixModChanges.bl_idname, icon='FILE_TICK', text="Load mod.usda Changes")
        # --- End Button ---

        # --- Button to convert DDS to PNG ---
        row_convert_dds = box.row(align=True)
        row_convert_dds.operator("remix.convert_mod_dds_to_png", icon='IMAGE_DATA', text="Convert DDS to PNG")
        # --- End Button ---


class PT_RemixSublayersPanel(bpy.types.Panel):
    bl_label = "RTX Remix Sub Layers"
    bl_idname = "SCENE_PT_remix_sublayers"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "RTX Remix"
    bl_order = 2
    bl_context = ""

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # --- Sublayer Management ---
        box_sublayers = layout.box()
        box_sublayers.label(text="Sublayer Management", icon='LINENUMBERS_ON')
        col = box_sublayers.column(align=True)
        row_create = col.row(align=True)
        row_create.enabled = bool(scene.remix_mod_file_path)  # Enable only if mod file is set
        row_create.prop(scene, "remix_new_sublayer_name", text="Sublayer name")
        row_create.operator(CreateRemixSublayer.bl_idname, icon='ADD', text="Create")

        row_add = col.row(align=True)
        row_add.enabled = bool(scene.remix_mod_file_path)
        row_add.operator(AddRemixSublayer.bl_idname, icon='FILEBROWSER', text="Add Existing Sublayer")

        # --- Sublayer List & Export ---
        if scene.remix_mod_file_path:
            box_export = layout.box()
            col = box_export.column()
            col.label(text="Sublayers (Lowest Depth First)", icon='COLLAPSEMENU')

            # Get the ordered list stored in the scene
            sublayers_ordered = scene.get("_remix_sublayers_ordered", [])

            if not sublayers_ordered:
                col.label(text=" (No sublayers found or project not loaded)", icon='ERROR')
            else:
                active_path = scene.remix_active_sublayer_path
                # Display sublayers in tree order with indentation
                for i, sublayer_data in enumerate(sublayers_ordered):
                    # Handle both dict format (new) and tuple formats (old) for compatibility
                    # ID properties return dict-like objects, so check for 'get' method instead of isinstance
                    if hasattr(sublayer_data, 'get') and callable(sublayer_data.get):
                        # New dict format from ID properties
                        # Note: ID properties may convert ints to strings, so we need to convert back
                        full_path = sublayer_data.get('full_path', '')
                        display_name = sublayer_data.get('display_name', '')
                        rel_path = sublayer_data.get('rel_path', '')

                        # Safe type conversion - handle both string and int
                        depth_val = sublayer_data.get('depth', 0)
                        depth = int(depth_val) if depth_val is not None else 0

                        has_children_val = sublayer_data.get('has_children', False)
                        # Convert string 'True'/'False' or bool to bool
                        if isinstance(has_children_val, str):
                            has_children = has_children_val.lower() in ('true', '1', 'yes')
                        else:
                            has_children = bool(has_children_val)
                    elif len(sublayer_data) == 5:
                        # Old 5-tuple format
                        full_path, display_name, rel_path, depth, has_children = sublayer_data
                    else:
                        # Really old 3-tuple format fallback
                        full_path, display_name, rel_path = sublayer_data[:3]
                        depth = 0
                        has_children = False

                    row = col.row(align=True)

                    # Add indentation based on depth (tree structure)
                    if depth > 0:
                        # Use smaller indentation factor to prevent excessive spacing
                        row.separator(factor=depth * 0.5)  # 0.5 units per depth level
                        # Add tree branch icon
                        row.label(text="", icon='FORWARD')

                    # Determine icon based on active state
                    if full_path == active_path:
                        icon = 'RADIOBUT_ON'
                    else:
                        icon = 'RADIOBUT_OFF'

                    # Show tree icon + name with tooltip showing full relative path
                    button_text = f"{display_name}"

                    # Calculate relative path from mod directory for tooltip
                    import os
                    mod_file_path = bpy.path.abspath(scene.remix_mod_file_path)
                    project_dir = os.path.dirname(mod_file_path)
                    try:
                        rel_path_from_mod = os.path.relpath(full_path, project_dir).replace('\\', '/')
                    except (ValueError, TypeError):
                        rel_path_from_mod = full_path

                    # Create operator button - Blender will show the full path in status bar on hover
                    op_row = row.row()
                    op_row.alert = False
                    # Set the row's tooltip/description by adding path info to button
                    op = op_row.operator(SetTargetSublayer.bl_idname, text=button_text, icon=icon, emboss=True)
                    op.sublayer_path = full_path

                    # Show relative path as subtle text on the same row
                    path_label = row.row()
                    path_label.scale_x = 0.6  # Make it smaller
                    path_label.enabled = False  # Gray it out
                    display_rel = _truncate_path(rel_path_from_mod)
                    path_label.label(text=f"({display_rel})")

                    # Add folder icon at the end if has children
                    if has_children:
                        row.label(text="", icon='OUTLINER_OB_GROUP_INSTANCE')

                    # Add depth level number at the end (right side) for all layers
                    depth_label = row.row()
                    depth_label.alignment = 'RIGHT'
                    depth_label.label(text=f"Depth: {depth}")

            # --- Anchoring & Export ---
            col.separator()


class PT_RemixExportPanel(bpy.types.Panel):
    bl_label = "RTX Remix Export"
    bl_idname = "SCENE_PT_remix_export"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "RTX Remix"
    bl_order = 3
    bl_context = ""

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # --- Export Section ---
        if scene.remix_mod_file_path:  # Only show if a project is loaded
            layout.separator()

            # --- Material Export Button ---
            row_material = layout.row()
            row_material.scale_y = 1.5  # Make it slightly larger
            row_material.enabled = bool(scene.remix_active_sublayer_path)
            material_op = row_material.operator("export_scene.rtx_remix_asset", text="Export Selected Materials", icon='MATERIAL')
            material_op.material_replacement_mode = True

            # --- Mesh/Light Export Button ---
            row_mesh = layout.row()
            row_mesh.scale_y = 1.5  # Make it slightly larger
            row_mesh.enabled = bool(scene.remix_active_sublayer_path)
            mesh_op = row_mesh.operator("export_scene.rtx_remix_asset", text="Export Selected Meshes/Lights", icon='EXPORT')
            mesh_op.material_replacement_mode = False

            # --- Hide / restore captured meshes (mod layer only) ---
            row_mask = layout.row(align=True)
            row_mask.scale_y = 1.3
            row_mask.operator(
                HideCapturedMesh.bl_idname,
                text="Hide Selected Meshes",
                icon='HIDE_ON',
            )
            show_row = layout.row()
            show_row.scale_y = 1.1
            show_row.operator(
                ShowCapturedMesh.bl_idname,
                text="Restore Hidden Meshes",
                icon='HIDE_OFF',
            )

            if not scene.remix_active_sublayer_path:
                # Show warning if no sublayer is selected
                warning_row = layout.row()
                warning_row.label(text="Select a layer to export", icon='INFO')


class PT_RemixExportSettingsPanel(bpy.types.Panel):
    bl_label = "RTX Remix Export Settings"
    bl_idname = "SCENE_PT_remix_export_settings"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "RTX Remix"
    bl_order = 4
    bl_context = ""

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # --- Export Settings ---
        if scene.remix_mod_file_path:  # Only show if a project is loaded
            box_export_settings = layout.box()
            box_export_settings.label(text="Export Settings", icon='EXPORT')
            row_scale = box_export_settings.row()
            row_scale.prop(scene, "remix_export_scale")
            # Add Auto Apply Transforms option
            row_transform = box_export_settings.row()
            row_transform.prop(scene, "remix_auto_apply_transforms")
            box_export_settings.prop(scene, "remix_normal_export_encoding")
            row_inherit = box_export_settings.row()
            row_inherit.prop(scene, "remix_inherit_parent_material")
            # Add Hide Original Mesh option
            row_hide_original = box_export_settings.row()
            row_hide_original.prop(scene, "remix_hide_original_mesh")
            # Add Anchor selection to the Export settings
            row_anchor = box_export_settings.row()
            row_anchor.prop(scene, "remix_anchor_object_target", text="Anchor mesh (optional)")


class PT_RemixAssetDirectoriesPanel(bpy.types.Panel):
    bl_label = "RTX Remix Asset Directories"
    bl_idname = "SCENE_PT_remix_asset_directories"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "RTX Remix"
    bl_order = 5
    bl_context = ""
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        if scene.remix_mod_file_path:  # Only show if a project is loaded
            box_export_settings = layout.box()
            # Add Asset Directory Settings
            box_export_settings.label(text="Asset Directories", icon='FILE_FOLDER')
            row_mesh_dir = box_export_settings.row()
            row_mesh_dir.prop(scene, "remix_custom_mesh_dir")
            row_texture_dir = box_export_settings.row()
            row_texture_dir.prop(scene, "remix_custom_texture_dir")


class PT_RemixExportedAssetsPanel(bpy.types.Panel):
    bl_label = "RTX Remix Exported Assets"
    bl_idname = "SCENE_PT_remix_exported_assets"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "RTX Remix"
    bl_order = 6
    bl_context = ""
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # --- Asset Management Section ---
        if scene.remix_mod_file_path:
            layout.separator()
            box_assets = layout.box()
            box_assets.label(text="Exported Assets", icon='OUTLINER_OB_MESH')

            # Scan button
            row_scan = box_assets.row()
            row_scan.operator("remix.scan_exported_assets", text="Scan Assets", icon='FILE_REFRESH')

            # Get exported assets
            exported_assets = scene.get("_remix_exported_assets", [])

            if exported_assets:
                # Filter assets based on toggle
                assets_in_scene = [a for a in exported_assets if a.get('in_scene', False)]
                show_not_in_scene = scene.remix_show_assets_not_in_scene

                # Choose which assets to display
                if show_not_in_scene:
                    assets_to_display = exported_assets
                else:
                    assets_to_display = assets_in_scene

                # Summary
                total_count = len(exported_assets)
                mesh_count = sum(1 for a in exported_assets if a.get('type') == 'MESH')
                light_count = sum(1 for a in exported_assets if a.get('type') == 'LIGHT')
                in_scene_count = len(assets_in_scene)
                not_in_scene_count = total_count - in_scene_count

                summary_row = box_assets.row()
                summary_row.label(text=f"Total: {total_count} ({in_scene_count} in scene, {not_in_scene_count} not) | {mesh_count}M, {light_count}L")

                # Add toggle for showing assets not in scene
                toggle_row = box_assets.row()
                toggle_row.prop(scene, "remix_show_assets_not_in_scene", toggle=True)

                box_assets.separator()

                # Show assets based on filter
                if assets_to_display:
                    # Create scrollable column with max height
                    col_assets = box_assets.column(align=True)

                    # Limit the number of rows visible before scrolling
                    max_rows = 10
                    for idx, asset in enumerate(assets_to_display[:max_rows * 5]):  # Allow many items but UI will scroll
                        # Find the original index in the full list for the delete operator
                        i = exported_assets.index(asset)

                        asset_name = asset.get('name', 'Unknown')
                        asset_type = asset.get('type', 'UNKNOWN')
                        sublayer = asset.get('sublayer', '')

                        row = col_assets.row(align=True)

                        # Icon based on type
                        if asset_type == 'MESH':
                            type_icon = 'MESH_DATA'
                        elif asset_type == 'LIGHT':
                            type_icon = 'LIGHT'
                        else:
                            type_icon = 'QUESTION'

                        # Status icon
                        if asset.get('in_scene', False):
                            status_icon = 'CHECKMARK'
                            row.enabled = True
                        else:
                            status_icon = 'X'
                            row.alert = True

                        # Asset name label
                        label_row = row.row()
                        label_row.label(text=asset_name, icon=type_icon)

                        # Sublayer label (smaller, grayed)
                        sublayer_row = row.row()
                        sublayer_row.scale_x = 0.6
                        sublayer_row.enabled = False
                        sublayer_row.label(text=f"({sublayer})")

                        # Status
                        status_row = row.row()
                        status_row.alignment = 'RIGHT'
                        status_row.label(text="", icon=status_icon)

                        # Select button (only enabled if asset is in scene)
                        if asset.get('in_scene', False):
                            select_op = row.operator("remix.select_exported_asset", text="", icon='RESTRICT_SELECT_OFF')
                            select_op.asset_index = i

                        # Delete button
                        delete_op = row.operator("remix.delete_exported_asset", text="", icon='TRASH')
                        delete_op.asset_index = i
                else:
                    box_assets.label(text="All assets in scene - nothing to manage!", icon='CHECKMARK')
            else:
                box_assets.label(text="No assets found. Click 'Scan Assets' to refresh.", icon='INFO')