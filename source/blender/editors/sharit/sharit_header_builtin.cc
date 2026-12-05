/* SPDX-FileCopyrightText: 2026 SHARiT
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup edsharit
 *
 * The built-in described headers of editors other than the 3D view (`sharit_header.mm`) and the
 * popovers they open, as panel sets: a header's sections are its glass groups (`side`: leading or
 * trailing, Blender's `separator_spacer`), its rows the group's items (`kind`). Replaceable by
 * `Documents/sharit_panels/<name>.json`, as every panel set is.
 */

#include "sharit_panel_desc.hh"

namespace blender::ed::sharit {

/** The Image Editor's header (`IMAGE_HT_header`, `space_image.py`): the mode, the editor's
 * menus, UV selection (sync, the select modes, island, sticky), pivot, snapping and proportional
 * editing, the image and mask pickers, the pin, gizmos and overlays, the active UV map, the
 * render result's layers and the display channels. */
/* The Timeline's header (`DOPESHEET_HT_header` in Timeline mode, `space_dopesheet.py`, with
 * `playback_controls`, `space_time.py` 40-118, Blender 5.3): its menus, Playback, auto-keying and
 * the keying popover, the transport, playhead snapping, the current frame and the range, the
 * overlays. The transport's `screen.time_jump` buttons are Jump Back / Jump Forward: they move
 * by the scene's Jump Delta (one second by default), not by a frame. Every group needs Timeline mode: in the Dope Sheet's other modes nothing shows and
 * Blender's own header stays (they are described later). Left out: JACK's audio-sync play
 * button (one play button there, no play-reversed), and the keying popover's icon by the key
 * type (the keyframe icon always). */
static const char *const k_header_dopesheet = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "menus", "side": "leading", "when": "mode == 'TIMELINE'",
      "rows": [
        {"kind": "menus", "text": "Menus", "icon": "COLLAPSEMENU", "segments": [
          {"menu": "TIME_MT_view", "text": "View"},
          {"menu": "DOPESHEET_MT_marker", "text": "Marker", "when": "show_markers"}
        ]},
        {"kind": "popover", "text": "Playback", "popover": "TIME_PT_playback"}
      ]
    },
    {
      "id": "keying", "side": "leading", "when": "mode == 'TIMELINE'",
      "rows": [
        {"kind": "toggle", "prop": "scene.tool_settings.use_keyframe_insert_auto"},
        {"kind": "popover", "popover": "TIME_PT_keyframing", "icon": "KEYTYPE_KEYFRAME_VEC"}
      ]
    },
    {
      "id": "transport", "side": "leading", "when": "mode == 'TIMELINE'",
      "rows": [
        {"kind": "operator", "operator": "screen.frame_jump", "props": {"end": false}, "icon": "REW", "text": "Jump to Start"},
        {"kind": "operator", "operator": "screen.time_jump", "props": {"backward": true}, "icon": "FRAME_PREV", "text": "Jump Back"},
        {"kind": "operator", "operator": "screen.keyframe_jump", "props": {"next": false}, "icon": "PREV_KEYFRAME", "text": "Previous Keyframe"},
        {"kind": "operator", "operator": "screen.animation_play", "props": {"reverse": true}, "icon": "PLAY_REVERSE", "text": "Play Reversed", "when": "not window.screen.is_animation_playing"},
        {"kind": "operator", "operator": "screen.animation_play", "icon": "PLAY", "text": "Play", "when": "not window.screen.is_animation_playing"},
        {"kind": "operator", "operator": "screen.animation_pause", "icon": "PAUSE", "text": "Pause", "when": "window.screen.is_animation_playing"},
        {"kind": "operator", "operator": "screen.keyframe_jump", "props": {"next": true}, "icon": "NEXT_KEYFRAME", "text": "Next Keyframe"},
        {"kind": "operator", "operator": "screen.time_jump", "props": {"backward": false}, "icon": "FRAME_NEXT", "text": "Jump Forward"},
        {"kind": "operator", "operator": "screen.frame_jump", "props": {"end": true}, "icon": "FF", "text": "Jump to End"},
        {"kind": "popover", "popover": "TIME_PT_playback_options"}
      ]
    },
    {
      "id": "snapping", "side": "leading", "when": "mode == 'TIMELINE'",
      "rows": [
        {"kind": "toggle_popover", "prop": "scene.tool_settings.use_snap_playhead", "popover": "TIME_PT_playhead_snapping"}
      ]
    },
    {
      "id": "frame", "side": "trailing", "when": "mode == 'TIMELINE'",
      "rows": [
        {"kind": "number", "prop": "scene.frame_current", "text": "-", "when": "not scene.show_subframe"},
        {"kind": "number", "prop": "scene.frame_float", "text": "-", "when": "scene.show_subframe"},
        {"kind": "toggle", "prop": "scene.use_preview_range"},
        {"kind": "number", "prop": "scene.frame_start", "text": "Start", "when": "not scene.use_preview_range"},
        {"kind": "number", "prop": "scene.frame_end", "text": "End", "when": "not scene.use_preview_range"},
        {"kind": "number", "prop": "scene.frame_preview_start", "text": "Start", "when": "scene.use_preview_range"},
        {"kind": "number", "prop": "scene.frame_preview_end", "text": "End", "when": "scene.use_preview_range"}
      ]
    },
    {
      "id": "overlays", "side": "trailing", "when": "mode == 'TIMELINE'",
      "rows": [
        {"kind": "toggle_popover", "prop": "overlays.show_overlays", "icon": "OVERLAY", "popover": "DOPESHEET_PT_overlay"}
      ]
    }
  ]
}
)JSON";

static const char *const k_header_image = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "mode", "side": "leading",
      "rows": [
        {"kind": "enum", "prop": "ui_mode", "show_text": true, "when": "mode != 'UV'"},
        {"kind": "menus", "text": "Menus", "icon": "COLLAPSEMENU", "segments": [
          {"menu": "IMAGE_MT_view", "text": "View"},
          {"menu": "IMAGE_MT_select", "text": "Select", "when": "show_uvedit"},
          {"menu": "MASK_MT_select", "text": "Select", "when": "show_maskedit"},
          {"menu": "IMAGE_MT_image", "text": "* Image", "when": "image and image.is_dirty"},
          {"menu": "IMAGE_MT_image", "text": "Image", "when": "not (image and image.is_dirty)"},
          {"menu": "IMAGE_MT_uvs", "text": "UV", "when": "show_uvedit"},
          {"menu": "MASK_MT_add", "text": "Add", "when": "show_maskedit"},
          {"menu": "MASK_MT_mask", "text": "Mask", "when": "show_maskedit"}
        ]}
      ]
    },
    {
      "id": "uv_select", "side": "leading", "when": "show_uvedit",
      "rows": [
        {"kind": "toggle", "prop": "scene.tool_settings.use_uv_select_sync"},
        {"kind": "segments", "when": "scene.tool_settings.use_uv_select_sync", "segments": [
          {"operator": "mesh.select_mode", "props": {"type": "VERT"}, "icon": "VERTEXSEL", "text": "Vertex", "depress": "scene.tool_settings.mesh_select_mode[0]"},
          {"operator": "mesh.select_mode", "props": {"type": "EDGE"}, "icon": "EDGESEL", "text": "Edge", "depress": "scene.tool_settings.mesh_select_mode[1]"},
          {"operator": "mesh.select_mode", "props": {"type": "FACE"}, "icon": "FACESEL", "text": "Face", "depress": "scene.tool_settings.mesh_select_mode[2]"}
        ]},
        {"kind": "segments", "when": "not scene.tool_settings.use_uv_select_sync", "segments": [
          {"operator": "uv.select_mode", "props": {"type": "VERTEX"}, "icon": "UV_VERTEXSEL", "text": "Vertex", "depress": "scene.tool_settings.uv_select_mode == 'VERTEX'"},
          {"operator": "uv.select_mode", "props": {"type": "EDGE"}, "icon": "UV_EDGESEL", "text": "Edge", "depress": "scene.tool_settings.uv_select_mode == 'EDGE'"},
          {"operator": "uv.select_mode", "props": {"type": "FACE"}, "icon": "UV_FACESEL", "text": "Face", "depress": "scene.tool_settings.uv_select_mode == 'FACE'"}
        ]},
        {"kind": "toggle", "prop": "scene.tool_settings.use_uv_select_island"},
        {"kind": "enum", "prop": "scene.tool_settings.uv_sticky_select_mode"}
      ]
    },
    {
      "id": "uv_transform", "side": "leading", "when": "show_uvedit",
      "rows": [
        {"kind": "enum", "prop": "pivot_point"},
        {"kind": "toggle_popover", "prop": "scene.tool_settings.use_snap_uv", "popover": "IMAGE_PT_snapping", "popover_set": "popover_image_snapping", "popover_height": 320},
        {"kind": "toggle_popover", "prop": "scene.tool_settings.use_proportional_edit", "icon": "PROP_ON",
         "icon_when": [["scene.tool_settings.use_proportional_connected", "PROP_CON"]],
         "popover": "IMAGE_PT_proportional_edit", "popover_set": "popover_image_proportional", "popover_height": 300, "popover_prop": "scene.tool_settings.proportional_edit_falloff"}
      ]
    },
    {
      "id": "image", "side": "leading",
      "rows": [
        {"kind": "id", "prop": "image", "new": "image.new", "open": "image.open"},
        {"kind": "toggle", "prop": "use_image_pin", "when": "not show_render"}
      ]
    },
    {
      "id": "mask", "side": "leading", "when": "show_maskedit",
      "rows": [
        {"kind": "id", "prop": "mask", "new": "mask.new"},
        {"kind": "enum", "prop": "pivot_point"},
        {"kind": "toggle_popover", "prop": "scene.tool_settings.use_proportional_edit_mask", "icon": "PROP_ON",
         "popover": "IMAGE_PT_proportional_edit", "popover_set": "popover_image_proportional", "popover_height": 300, "popover_prop": "scene.tool_settings.proportional_edit_falloff"}
      ]
    },
    {
      "id": "display", "side": "trailing",
      "rows": [
        {"kind": "toggle_popover", "prop": "show_gizmo", "icon": "GIZMO", "popover": "IMAGE_PT_gizmo_display", "popover_set": "popover_image_gizmos", "popover_height": 160},
        {"kind": "toggle_popover", "prop": "overlay.show_overlays", "icon": "OVERLAY", "popover": "IMAGE_PT_overlay", "popover_set": "popover_image_overlays", "popover_height": 480}
      ]
    },
    {
      "id": "uv_map", "side": "trailing", "when": "show_uvedit and object and object.type == 'MESH'",
      "rows": [
        {"kind": "search", "prop": "object.data.uv_layers.active", "search": "object.data.uv_layers", "icon": "GROUP_UVS", "text": "UV Map"}
      ]
    },
    {
      "id": "render", "side": "trailing", "when": "image",
      "rows": [
        {"kind": "toggle", "prop": "show_sequencer_scene", "when": "show_render and sequencer_scene_differs"},
        {"kind": "toggle", "prop": "show_stereo_3d", "when": "image.is_stereo_3d"},
        {"kind": "template", "template": "image_layers", "when": "image.type == 'RENDER_RESULT' or image.type == 'MULTILAYER'"},
        {"kind": "enum", "prop": "display_channels"}
      ]
    }
  ]
}
)JSON";

/** `IMAGE_PT_snapping`. */
static const char *const k_popover_image_snapping = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "IMAGE_PT_snapping", "title": "Snapping", "closed": false, "hide_header": true, "data": "scene.tool_settings",
      "rows": [
        {"label": "Snap Target"},
        {"prop": "snap_uv_element", "text": "-", "expand": true},
        {"label": "Snap Base"},
        {"prop": "snap_target", "text": "-", "expand": true, "active": "'VERTEX' in snap_uv_element"},
        {"separator": true},
        {"label": "Affect"},
        {"prop": "use_snap_translate", "with": ["use_snap_rotate", "use_snap_scale"], "labels": ["Move", "Rotate", "Scale"], "text": "-"},
        {"label": "Rotation Increment"},
        {"prop": "snap_angle_increment_2d", "text": "-"},
        {"prop": "snap_angle_increment_2d_precision", "text": "-"}
      ]
    }
  ]
}
)JSON";

/** `IMAGE_PT_proportional_edit`. */
static const char *const k_popover_image_proportional = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "IMAGE_PT_proportional_edit", "title": "Proportional Editing", "closed": false, "hide_header": true, "data": "scene.tool_settings",
      "rows": [
        {"prop": "use_proportional_connected"},
        {"separator": true},
        {"prop": "proportional_edit_falloff", "text": "-", "expand": true},
        {"prop": "proportional_size"}
      ]
    }
  ]
}
)JSON";

/** `IMAGE_PT_gizmo_display`. */
static const char *const k_popover_image_gizmos = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "IMAGE_PT_gizmo_display", "title": "Gizmos", "closed": false, "hide_header": true, "data": "space",
      "rows": [
        {"label": "Viewport Gizmos", "active": "show_gizmo"},
        {"separator": true},
        {"prop": "show_gizmo_navigate", "text": "Navigate", "active": "show_gizmo"},
        {"prop": "show_gizmo_active_node", "active": "show_gizmo", "when": "image and image.type == 'COMPOSITING' and ui_mode in {'VIEW', 'MASK'}"}
      ]
    }
  ]
}
)JSON";

/** `IMAGE_PT_overlay` and its sub-panels (Guides, UV Stretch, Geometry for UV editing or for
 * the UVs shown in Paint, Image, the compositor's render guides, Mask Display), each greyed while
 * overlays are off, as Blender's `layout.active = overlay.show_overlays`. */
static const char *const k_popover_image_overlays = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "IMAGE_PT_overlay_guides", "title": "Guides", "closed": false, "data": "space",
      "rows": [
        {"prop": "overlay.show_grid_background", "text": "Grid", "active": "overlay.show_overlays"},
        {"prop": "uv_editor.show_grid_over_image", "text": "Over Image", "when": "overlay.show_grid_background", "active": "overlay.show_overlays and image"},
        {"prop": "uv_editor.grid_shape_source", "text": "-", "expand": true, "when": "overlay.show_grid_background", "active": "overlay.show_overlays"},
        {"prop": "uv_editor.custom_grid_subdivisions", "text": "Fixed Subdivisions", "when": "overlay.show_grid_background", "active": "overlay.show_overlays and uv_editor.grid_shape_source == 'FIXED'"},
        {"prop": "uv_editor.tile_grid_shape", "text": "Tiles", "when": "overlay.show_grid_background", "active": "overlay.show_overlays"}
      ]
    },
    {
      "id": "IMAGE_PT_overlay_uv_stretch", "title": "UV Stretch", "closed": false, "data": "space", "when": "show_uvedit",
      "rows": [
        {"prop": "uv_editor.display_stretch_type", "text": "Stretch", "leading": "uv_editor.show_stretch", "active": "overlay.show_overlays"},
        {"prop": "uv_editor.stretch_opacity", "text": "Opacity", "active": "overlay.show_overlays and uv_editor.show_stretch"}
      ]
    },
    {
      "id": "IMAGE_PT_overlay_uv_edit_geometry", "title": "Geometry", "closed": false, "data": "space", "when": "show_uvedit",
      "rows": [
        {"prop": "uv_editor.uv_opacity", "active": "overlay.show_overlays"},
        {"prop": "uv_editor.edge_display_type", "text": "-", "active": "overlay.show_overlays"},
        {"prop": "uv_editor.show_modified_edges", "text": "Modified Edges", "active": "overlay.show_overlays"},
        {"prop": "uv_editor.show_faces", "text": "Faces", "active": "overlay.show_overlays and not uv_editor.show_stretch"}
      ]
    },
    {
      "id": "IMAGE_PT_overlay_uv_display", "title": "Geometry", "closed": false, "data": "space", "when": "mode in {'UV', 'PAINT'} and not (show_uvedit or show_render)",
      "rows": [
        {"prop": "uv_editor.uv_face_opacity", "text": "Faces", "leading": "uv_editor.show_uv", "active": "overlay.show_overlays"},
        {"prop": "uv_editor.uv_edge_opacity", "text": "Edges", "active": "overlay.show_overlays and uv_editor.show_uv"}
      ]
    },
    {
      "id": "IMAGE_PT_overlay_image", "title": "Image", "closed": false, "data": "space",
      "rows": [
        {"prop": "uv_editor.show_metadata", "active": "overlay.show_overlays"}
      ]
    },
    {
      "id": "IMAGE_PT_overlay_render_guides", "title": "Guides", "closed": false, "data": "space", "when": "mode in {'MASK', 'VIEW'} and image and image.source == 'VIEWER' and image.type == 'COMPOSITING'",
      "rows": [
        {"prop": "overlay.show_text_info", "active": "overlay.show_overlays"},
        {"prop": "overlay.show_render_size", "active": "overlay.show_overlays"},
        {"prop": "overlay.passepartout_alpha", "text": "Passepartout", "active": "overlay.show_overlays and overlay.show_render_size"}
      ]
    },
    {
      "id": "IMAGE_PT_overlay_mask", "title": "Mask Display", "closed": false, "data": "space", "when": "mode == 'MASK' and mask",
      "rows": [
        {"prop": "mask_display_type", "text": "Spline", "leading": "show_mask_spline"},
        {"prop": "mask_overlay_mode", "text": "Overlay", "leading": "show_mask_overlay"},
        {"prop": "blend_factor", "text": "Blending Factor", "active": "show_mask_overlay and mask_overlay_mode == 'COMBINED'"}
      ]
    }
  ]
}
)JSON";

/** The Movie Clip editor's header (`CLIP_HT_header`, `space_clip.py`): the mode and, in Tracking,
 * the view (Clip, Graph, Dopesheet); the editor's menus; the clip and mask pickers, the pivot and
 * the mask's proportional editing; in the Graph and Dopesheet views the tracking buttons, the
 * graph's filters and curves, the dopesheet's filters and sort; in the Clip view the solve
 * error, the selection lock and Clip Display; gizmos and overlays. */
static const char *const k_header_clip = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "mode", "side": "leading",
      "rows": [
        {"kind": "enum", "prop": "mode", "show_text": true},
        {"kind": "enum", "prop": "view", "show_text": true, "when": "mode == 'TRACKING'"},
        {"kind": "menus", "text": "Menus", "icon": "COLLAPSEMENU", "segments": [
          {"menu": "CLIP_MT_view", "text": "View"},
          {"menu": "CLIP_MT_select", "text": "Select", "when": "mode == 'TRACKING' and view == 'CLIP' and clip"},
          {"menu": "CLIP_MT_select_graph", "text": "Select", "when": "mode == 'TRACKING' and view == 'GRAPH'"},
          {"menu": "MASK_MT_select", "text": "Select", "when": "mode == 'MASK' and clip"},
          {"menu": "CLIP_MT_clip", "text": "Clip", "when": "mode == 'MASK' or view == 'CLIP'"},
          {"menu": "CLIP_MT_track", "text": "Track", "when": "mode == 'TRACKING' and view == 'CLIP' and clip"},
          {"menu": "CLIP_MT_reconstruction", "text": "Reconstruction", "when": "mode == 'TRACKING' and view == 'CLIP' and clip"},
          {"menu": "MASK_MT_add", "text": "Add", "when": "mode == 'MASK' and clip"},
          {"menu": "MASK_MT_mask", "text": "Mask", "when": "mode == 'MASK' and clip"}
        ]}
      ]
    },
    {
      "id": "clip", "side": "leading", "when": "mode == 'MASK' or view == 'CLIP'",
      "rows": [
        {"kind": "id", "prop": "clip", "open": "clip.open"},
        {"kind": "id", "prop": "mask", "new": "mask.new", "when": "mode == 'MASK' and clip"},
        {"kind": "enum", "prop": "pivot_point", "when": "mode == 'TRACKING' or clip"},
        {"kind": "toggle_popover", "prop": "scene.tool_settings.use_proportional_edit_mask", "icon": "PROP_ON", "when": "mode == 'MASK' and clip",
         "popover": "CLIP_PT_proportional_edit", "popover_set": "popover_clip_proportional", "popover_height": 300, "popover_prop": "scene.tool_settings.proportional_edit_falloff"}
      ]
    },
    {
      "id": "tracking", "side": "leading", "when": "mode == 'TRACKING' and view != 'CLIP'",
      "rows": [
        {"kind": "operator", "operator": "clip.refine_markers", "props": {"backwards": true}, "icon": "TRACKING_REFINE_BACKWARDS", "text": "Refine Backwards"},
        {"kind": "operator", "operator": "clip.clear_track_path", "props": {"action": "UPTO"}, "icon": "TRACKING_CLEAR_BACKWARDS", "text": "Clear Track Path Before"},
        {"kind": "operator", "operator": "clip.track_markers", "props": {"backwards": true, "sequence": false}, "icon": "TRACKING_BACKWARDS_SINGLE", "text": "Track Backwards One Frame"},
        {"kind": "operator", "operator": "clip.track_markers", "props": {"backwards": true, "sequence": true}, "icon": "TRACKING_BACKWARDS", "text": "Track Backwards"},
        {"kind": "operator", "operator": "clip.track_markers", "props": {"backwards": false, "sequence": true}, "icon": "TRACKING_FORWARDS", "text": "Track Forwards"},
        {"kind": "operator", "operator": "clip.track_markers", "props": {"backwards": false, "sequence": false}, "icon": "TRACKING_FORWARDS_SINGLE", "text": "Track Forwards One Frame"},
        {"kind": "operator", "operator": "clip.clear_track_path", "props": {"action": "REMAINED"}, "icon": "TRACKING_CLEAR_FORWARDS", "text": "Clear Track Path After"},
        {"kind": "operator", "operator": "clip.refine_markers", "props": {"backwards": false}, "icon": "TRACKING_REFINE_FORWARDS", "text": "Refine Forwards"}
      ]
    },
    {
      "id": "solve", "side": "trailing",
      "when": "mode == 'TRACKING' and view == 'CLIP' and clip and clip.tracking.objects.active.reconstruction.is_valid",
      "rows": [
        {"kind": "label", "text": "Solve error: {:.2f} px", "prop": "clip.tracking.objects.active.reconstruction.average_error"}
      ]
    },
    {
      "id": "lock", "side": "trailing", "when": "clip and (mode == 'MASK' or view == 'CLIP')",
      "rows": [
        {"kind": "segments", "when": "lock_selection", "segments": [
          {"operator": "clip.lock_selection_toggle", "icon": "LOCKED", "text": "Lock Selection", "depress": "lock_selection"}
        ]},
        {"kind": "segments", "when": "not lock_selection", "segments": [
          {"operator": "clip.lock_selection_toggle", "icon": "UNLOCKED", "text": "Lock Selection"}
        ]},
        {"kind": "popover", "text": "Clip Display", "popover": "CLIP_PT_display", "popover_set": "popover_clip_display", "popover_height": 330}
      ]
    },
    {
      "id": "graph", "side": "trailing", "when": "clip and mode == 'TRACKING' and view == 'GRAPH'",
      "rows": [
        {"kind": "toggle", "prop": "show_graph_only_selected"},
        {"kind": "toggle", "prop": "show_graph_hidden"},
        {"kind": "toggle", "prop": "show_graph_frames", "icon": "SEQUENCE", "active": "clip.tracking.reconstruction.is_valid"},
        {"kind": "toggle", "prop": "show_graph_tracks_motion", "icon": "GRAPH"},
        {"kind": "toggle", "prop": "show_graph_tracks_error", "icon": "ANIM"}
      ]
    },
    {
      "id": "dopesheet", "side": "trailing", "when": "clip and mode == 'TRACKING' and view == 'DOPESHEET'",
      "rows": [
        {"kind": "toggle", "prop": "clip.tracking.dopesheet.show_only_selected"},
        {"kind": "toggle", "prop": "clip.tracking.dopesheet.show_hidden"},
        {"kind": "enum", "prop": "clip.tracking.dopesheet.sort_method", "show_text": true},
        {"kind": "toggle", "prop": "clip.tracking.dopesheet.use_invert_sort", "icon": "SORT_ASC",
         "icon_when": [["clip.tracking.dopesheet.use_invert_sort", "SORT_DESC"]]}
      ]
    },
    {
      "id": "display", "side": "trailing",
      "rows": [
        {"kind": "toggle_popover", "prop": "show_gizmo", "icon": "GIZMO", "popover": "CLIP_PT_gizmo_display", "popover_set": "popover_clip_gizmos", "popover_height": 160},
        {"kind": "toggle_popover", "prop": "overlay.show_overlays", "icon": "OVERLAY", "when": "mode == 'MASK' or view == 'CLIP'",
         "popover": "CLIP_PT_overlay", "popover_set": "popover_clip_overlays", "popover_height": 480}
      ]
    }
  ]
}
)JSON";

/** `CLIP_PT_proportional_edit` (the mask's: greyed while proportional editing is off). */
static const char *const k_popover_clip_proportional = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "CLIP_PT_proportional_edit", "title": "Proportional Editing", "closed": false, "hide_header": true, "data": "scene.tool_settings",
      "rows": [
        {"prop": "use_proportional_connected", "active": "use_proportional_edit_mask"},
        {"separator": true},
        {"prop": "proportional_edit_falloff", "text": "-", "expand": true, "active": "use_proportional_edit_mask"},
        {"prop": "proportional_size", "active": "use_proportional_edit_mask"}
      ]
    }
  ]
}
)JSON";

/** `CLIP_PT_display` (its one sub-panel, `CLIP_PT_clip_display`): the channels, black and white,
 * muted footage; undistorted render, the stable view, calibration; the clip's aspect. */
static const char *const k_popover_clip_display = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "CLIP_PT_clip_display", "title": "Clip Display", "closed": false, "hide_header": true, "data": "space",
      "rows": [
        {"prop": "show_red_channel", "with": ["show_green_channel", "show_blue_channel"], "labels": ["R", "G", "B"], "text": "-"},
        {"prop": "use_grayscale_preview", "text": "B/W"},
        {"prop": "use_mute_footage", "text": "Mute Footage"},
        {"separator": true},
        {"prop": "clip_user.use_render_undistorted", "text": "Render Undistorted"},
        {"prop": "show_stable", "text": "Show Stable"},
        {"prop": "use_manual_calibration", "text": "Calibration"},
        {"separator": true, "when": "clip"},
        {"prop": "clip.display_aspect", "text": "Aspect Ratio", "when": "clip"}
      ]
    }
  ]
}
)JSON";

/** `CLIP_PT_gizmo_display`. */
static const char *const k_popover_clip_gizmos = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "CLIP_PT_gizmo_display", "title": "Gizmos", "closed": false, "hide_header": true, "data": "space",
      "rows": [
        {"label": "Viewport Gizmos", "active": "show_gizmo"},
        {"separator": true},
        {"prop": "show_gizmo_navigate", "text": "Navigate", "active": "show_gizmo"}
      ]
    }
  ]
}
)JSON";

/** `CLIP_PT_overlay` and its sub-panels (Marker Display, Mask Display in Mask mode, Guides). */
static const char *const k_popover_clip_overlays = R"JSON(
{
  "root": "space",
  "sections": [
    {
      "id": "CLIP_PT_overlay_display", "title": "Marker Display", "closed": false, "data": "space",
      "rows": [
        {"prop": "show_marker_pattern", "text": "Pattern"},
        {"prop": "show_marker_search", "text": "Search"},
        {"prop": "show_track_path", "text": "Path"},
        {"prop": "path_length", "text": "Length", "active": "show_track_path"},
        {"prop": "show_disabled", "text": "Show Disabled"},
        {"prop": "show_names", "text": "Info"},
        {"prop": "show_bundles", "text": "3D Markers", "when": "mode != 'MASK'"},
        {"prop": "show_tiny_markers", "text": "Display Thin"}
      ]
    },
    {
      "id": "CLIP_PT_overlay_mask", "title": "Mask Display", "closed": false, "data": "space", "when": "mode == 'MASK' and mask",
      "rows": [
        {"prop": "mask_display_type", "text": "Spline", "leading": "show_mask_spline"},
        {"prop": "mask_overlay_mode", "text": "Overlay", "leading": "show_mask_overlay"},
        {"prop": "blend_factor", "text": "Blending Factor", "active": "show_mask_overlay and mask_overlay_mode == 'COMBINED'"}
      ]
    },
    {
      "id": "CLIP_PT_overlay_guides", "title": "Guides", "closed": false, "data": "space",
      "rows": [
        {"prop": "show_grid", "text": "Distortion Grid"},
        {"prop": "overlay.show_cursor", "text": "Cursor"},
        {"prop": "show_annotation", "text": "Annotations"}
      ]
    }
  ]
}
)JSON";

StringRef header_set_builtin(StringRef name)
{
  if (name == "header_clip_editor") {
    return k_header_clip;
  }
  if (name == "popover_clip_proportional") {
    return k_popover_clip_proportional;
  }
  if (name == "popover_clip_display") {
    return k_popover_clip_display;
  }
  if (name == "popover_clip_gizmos") {
    return k_popover_clip_gizmos;
  }
  if (name == "popover_clip_overlays") {
    return k_popover_clip_overlays;
  }
  if (name == "header_image_editor") {
    return k_header_image;
  }
  if (name == "header_dopesheet_editor") {
    return k_header_dopesheet;
  }
  if (name == "popover_image_snapping") {
    return k_popover_image_snapping;
  }
  if (name == "popover_image_proportional") {
    return k_popover_image_proportional;
  }
  if (name == "popover_image_gizmos") {
    return k_popover_image_gizmos;
  }
  if (name == "popover_image_overlays") {
    return k_popover_image_overlays;
  }
  const StringRef tool_tab2 = tooltab2_set_builtin(name);
  if (!tool_tab2.is_empty()) {
    return tool_tab2;
  }
  const StringRef tool_tab = tooltab_set_builtin(name);
  if (!tool_tab.is_empty()) {
    return tool_tab;
  }
  const StringRef more = props_more_set_builtin(name);
  if (!more.is_empty()) {
    return more;
  }
  const StringRef drafts = props_drafts_set_builtin(name);
  if (!drafts.is_empty()) {
    return drafts;
  }
  const StringRef strip = strip_set_builtin(name);
  return strip.is_empty() ? data_set_builtin(name) : strip;
}

}  // namespace blender::ed::sharit
