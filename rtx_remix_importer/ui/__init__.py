import bpy
from .operators.rtxio_ops import PackRemixRTXIO
from .properties import (
    register_properties,
    unregister_properties,
)
from .operators.project_ops import (
    LoadRemixProject,
    SetTargetSublayer,
    CreateRemixSublayer,
    AddRemixSublayer,
    CreateRemixModFile,
)
from .operators.sync_ops import (
    ApplyRemixModChanges,
)
from .operators.asset_ops import (
    SelectObjectByName,
    InvalidateRemixSingleAsset,
)
from .operators.hide_ops import (
    HideCapturedMesh,
    ShowCapturedMesh,
)
from .operators.capture_ops import (
    ScanCaptureFolder,
    ImportCaptureFile,
    ClearCaptureList,
    ToggleCaptureSelection,
    BatchImportAllCaptures,
    BatchImportSelectedCaptures,
)
from .operators.utility_ops import (
    ClearMaterialCache,
    FixBrokenTextures,
    ConvertModDDSToPNG,
)
from .operators.camera_ops import (
    AlignViewToCamera,
)
from .operators.asset_manager_ops import (
    ScanExportedAssets,
    DeleteExportedAsset,
    SelectExportedAsset,
)
from . import camera_menu
from .project_panel import (
    PT_RemixProjectPanel,
    PT_RemixSublayersPanel,
    PT_RemixExportPanel,
    PT_RemixAssetDirectoriesPanel,
    PT_RemixLegacyAssetToolsPanel,
)
from .capture_panel import (
    PT_RemixCapturePanel,
    register_previews,
    unregister_previews,
    on_depsgraph_update,
    register_capture_handlers,
    unregister_capture_handlers,
)
from .capture_list import (
    RemixCaptureListItem,
    REMIX_UL_CaptureList,
)
from .material_panel import (
    PT_RemixMaterialPanel,
)

# List of all operator classes for registration
operator_classes = [
    PackRemixRTXIO,
    LoadRemixProject,
    SetTargetSublayer,
    CreateRemixSublayer,
    AddRemixSublayer,
    CreateRemixModFile,
    ApplyRemixModChanges,
    SelectObjectByName,
    InvalidateRemixSingleAsset,
    HideCapturedMesh,
    ShowCapturedMesh,
    ScanCaptureFolder,
    ImportCaptureFile,
    ClearCaptureList,
    ToggleCaptureSelection,
    BatchImportAllCaptures,
    BatchImportSelectedCaptures,
    ClearMaterialCache,
    FixBrokenTextures,
    ConvertModDDSToPNG,
    AlignViewToCamera,
    ScanExportedAssets,
    DeleteExportedAsset,
    SelectExportedAsset,
]

# List of all panel classes for registration
panel_classes = [
    PT_RemixProjectPanel,
    PT_RemixSublayersPanel,
    PT_RemixExportPanel,
    PT_RemixAssetDirectoriesPanel,
    PT_RemixLegacyAssetToolsPanel,
    PT_RemixCapturePanel,
    PT_RemixMaterialPanel,
]

# List of all Menu classes
menu_classes = [
    camera_menu.UI_MT_RemixCameraMenu,
]

# List of all UIList classes
ui_list_classes = [
    REMIX_UL_CaptureList,
]

# List of all PropertyGroup classes
property_group_classes = [
    RemixCaptureListItem,
]

def register():
    """Register all UI components."""
    for cls in property_group_classes:
        bpy.utils.register_class(cls)
    register_properties()
    for cls in operator_classes:
        bpy.utils.register_class(cls)
    for cls in ui_list_classes:
        bpy.utils.register_class(cls)
    for cls in panel_classes:
        bpy.utils.register_class(cls)
    for cls in menu_classes:
        bpy.utils.register_class(cls)
    register_previews()
    if on_depsgraph_update not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(on_depsgraph_update)
    register_capture_handlers()

def unregister():
    """Unregister all UI components."""
    try:
        if on_depsgraph_update in bpy.app.handlers.depsgraph_update_post:
            bpy.app.handlers.depsgraph_update_post.remove(on_depsgraph_update)
    except Exception as e:
        print(f"[RTX Remix] warning - failed to remove on_depsgraph_update handler: {e}")
    try:
        unregister_capture_handlers()
    except Exception as e:
        print(f"[RTX Remix] warning - unregister_capture_handlers failed: {e}")
    try:
        unregister_previews()
    except Exception as e:
        print(f"[RTX Remix] warning - unregister_previews failed: {e}")
    for cls in reversed(menu_classes):
        bpy.utils.unregister_class(cls)
    for cls in reversed(panel_classes):
        bpy.utils.unregister_class(cls)
    for cls in reversed(ui_list_classes):
        bpy.utils.unregister_class(cls)
    for cls in reversed(operator_classes):
        bpy.utils.unregister_class(cls)
    unregister_properties()
    for cls in reversed(property_group_classes):
        bpy.utils.unregister_class(cls)
