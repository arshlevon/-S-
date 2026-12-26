# 2. Icon map

Every icon on the Touch interface's tool column, pies, top row, mode row and the toolbar on the right, mode by mode, with what it does. The pictures here are drawn from the app's own icon files, so they match what you see on the iPad.

**Where the icons come from**

- **The tool column** (the left side of the 3D view, and from beta 1.05 the Image Editor and the Sequencer too) shows Blender's own toolbar icons in their own colors. The tool in use is lit: its icon turns yellow (#FFB02B) on a blue glass glow. Some buttons hold a group of tools: **hold** the button to pick another tool from the group (marked "In the hold menu" below).
- **The pies** (squeeze the Pencil, click the controller's stick, or tap the puck's stick) use Apple's SF Symbols, picked from each entry's name, and the app's own mask picture for the Mask. There are seven: Sculpt, Modeling (Edit Mode), and Grease Pencil's Draw, Sculpt, Weight Paint, Vertex Paint and Edit pies (the last four from beta 1.05). Pies can be edited on the iPad; this map shows them as they ship.
- **The top row and the mode row** use SF Symbols where Blender's icon has one, else Blender's own icon.
- <mark>**The toolbar on the right** shows Blender's own icons for the Outliner and Properties, an N, a bold plus and the drawer. An icon is yellow while its pane is open (1.06).</mark>
- The node editors show their tools as a row of words, and so does the Sequencer's timeline in the drawer. The Sequencer as the main editor, and its Preview in the drawer, have icon columns (1.05).
- The Desktop style shows Blender's own interface and icons, exactly as on a computer.

> The tool column shows while a 3D view is the main editor. From beta 1.05 the Image Editor has one too, both as the main editor and in the drawer, and the Sequencer's tools are native columns.

### The tool column and its own buttons

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-sharit_toolbox.svg" width="32" height="32" alt=""> | **Tools** | Shows or hides the tool column's full list. | -=S=- icon |
| <img src="icons/sf-arrow.uturn.backward.png" width="32" height="32" alt=""> | **Undo** | Undoes the last step. | SF Symbol `arrow.uturn.backward` |
| <img src="icons/sf-arrow.uturn.forward.png" width="32" height="32" alt=""> | **Redo** | Redoes the last undone step. | SF Symbol `arrow.uturn.forward` |
| <img src="icons/svg-brush_data.svg" width="32" height="32" alt=""> | **Brushes** | Opens the brush picker for the current mode. | Blender icon |

### Object Mode

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.cage.svg" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.view3d.ruler.svg" width="32" height="32" alt=""> | **Measure** | Measures distances and angles in the scene. | Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_cube_add_gizmo.svg" width="32" height="32" alt=""> | **Add Cube** | Draws a new cube: drag out the base, then the height. | Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_cone_add_gizmo.svg" width="32" height="32" alt=""> | **Add Cone** | Draws a new cone: drag out the base, then the height. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_cylinder_add_gizmo.svg" width="32" height="32" alt=""> | **Add Cylinder** | Draws a new cylinder: drag out the base, then the height. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_sphere_add_gizmo.svg" width="32" height="32" alt=""> | **Add Quad Sphere** | Draws a new sphere made of quads. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_sphere_add_gizmo.svg" width="32" height="32" alt=""> | **Add UV Sphere** | Draws a new UV sphere (rings and segments). | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_sphere_add_gizmo.svg" width="32" height="32" alt=""> | **Add Ico Sphere** | Draws a new ico sphere (triangles of even size). | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.pose.breakdowner.svg" width="32" height="32" alt=""> | **Breakdowner** | Makes an in-between pose from the poses on each side. | Blender toolbar icon |
| <img src="icons/ops.pose.push.svg" width="32" height="32" alt=""> | **Push** | Exaggerates a pose away from the rest pose. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.pose.relax.svg" width="32" height="32" alt=""> | **Relax** | Relaxes a pose toward the rest pose, or evens out geometry. | In the hold menu (hold the group's button); Blender toolbar icon |

### Edit Mode: Mesh

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.cage.svg" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.view3d.ruler.svg" width="32" height="32" alt=""> | **Measure** | Measures distances and angles in the scene. | Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_cube_add_gizmo.svg" width="32" height="32" alt=""> | **Add Cube** | Draws a new cube: drag out the base, then the height. | Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_cone_add_gizmo.svg" width="32" height="32" alt=""> | **Add Cone** | Draws a new cone: drag out the base, then the height. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_cylinder_add_gizmo.svg" width="32" height="32" alt=""> | **Add Cylinder** | Draws a new cylinder: drag out the base, then the height. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_sphere_add_gizmo.svg" width="32" height="32" alt=""> | **Add Quad Sphere** | Draws a new sphere made of quads. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_sphere_add_gizmo.svg" width="32" height="32" alt=""> | **Add UV Sphere** | Draws a new UV sphere (rings and segments). | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_sphere_add_gizmo.svg" width="32" height="32" alt=""> | **Add Ico Sphere** | Draws a new ico sphere (triangles of even size). | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.extrude_region_move.svg" width="32" height="32" alt=""> | **Extrude Region** | Extrudes the selection as one region (drag to move it). | Blender toolbar icon |
| <img src="icons/ops.mesh.extrude_manifold.svg" width="32" height="32" alt=""> | **Extrude Manifold** | Extrudes and cleans up the surrounding faces. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.extrude_region_shrink_fatten.svg" width="32" height="32" alt=""> | **Extrude Along Normals** | Extrudes the faces outward along their normals. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.extrude_faces_move.svg" width="32" height="32" alt=""> | **Extrude Individual** | Extrudes each face on its own. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.dupli_extrude_cursor.svg" width="32" height="32" alt=""> | **Extrude to Cursor** | Extrudes or adds a vertex at each tap. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.inset.svg" width="32" height="32" alt=""> | **Inset Faces** | Insets the selected faces (drag sets the thickness). | Blender toolbar icon |
| <img src="icons/ops.mesh.bevel.svg" width="32" height="32" alt=""> | **Bevel** | Bevels the selected edges or vertices (drag sets the width). | Blender toolbar icon |
| <img src="icons/ops.mesh.loopcut_slide.svg" width="32" height="32" alt=""> | **Loop Cut** | Adds an edge loop (squeeze or the bar's Confirm to finish). | Blender toolbar icon |
| <img src="icons/ops.mesh.offset_edge_loops_slide.svg" width="32" height="32" alt=""> | **Offset Edge Loop Cut** | Adds two edge loops on each side of an edge loop. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.knife_tool.svg" width="32" height="32" alt=""> | **Knife** | Cuts new edges across faces; squeeze ends the line, squeeze again makes the cut. | Blender toolbar icon |
| <img src="icons/ops.mesh.bisect.svg" width="32" height="32" alt=""> | **Bisect** | Cuts the mesh along a drawn line, as a plane. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.polybuild_hover.svg" width="32" height="32" alt=""> | **Poly Build** | Builds faces point by point (retopology). | Blender toolbar icon |
| <img src="icons/ops.mesh.spin.svg" width="32" height="32" alt=""> | **Spin** | Spins (lathes) the selection around the cursor. | Blender toolbar icon |
| <img src="icons/ops.mesh.vertices_smooth.svg" width="32" height="32" alt=""> | **Smooth** | Smooths the surface or strokes. | Blender toolbar icon |
| <img src="icons/ops.transform.vertex_random.svg" width="32" height="32" alt=""> | **Randomize** | Randomizes stroke points. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.edge_slide.svg" width="32" height="32" alt=""> | **Edge Slide** | Slides the selected edges along the surface. | Blender toolbar icon |
| <img src="icons/ops.transform.vert_slide.svg" width="32" height="32" alt=""> | **Vertex Slide** | Slides a vertex along an edge. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.shrink_fatten.svg" width="32" height="32" alt=""> | **Shrink/Fatten** | Moves vertices along their normals. | Blender toolbar icon |
| <img src="icons/ops.transform.push_pull.svg" width="32" height="32" alt=""> | **Push/Pull** | Pushes or pulls the selection from its center. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.shear.svg" width="32" height="32" alt=""> | **Shear** | Shears (slants) the selection. | Blender toolbar icon |
| <img src="icons/ops.transform.tosphere.svg" width="32" height="32" alt=""> | **To Sphere** | Rounds the selection toward a sphere. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.rip.svg" width="32" height="32" alt=""> | **Rip Region** | Rips the selection apart from its neighbors. | Blender toolbar icon |
| <img src="icons/ops.mesh.rip_edge.svg" width="32" height="32" alt=""> | **Rip Edge** | Rips an edge out of the mesh. | In the hold menu (hold the group's button); Blender toolbar icon |

### Sculpt Mode

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-brush_data.svg" width="32" height="32" alt=""> | **Brushes** | Opens the brush picker for the current mode. | Blender icon |
| <img src="icons/brush.sculpt.svg" width="32" height="32" alt=""> | **Brush** | Paints with the active brush. | Blender toolbar icon |
| <img src="icons/brush.sculpt.paint.svg" width="32" height="32" alt=""> | **Paint** | Paints color onto the mesh. | Blender toolbar icon |
| <img src="icons/brush.sculpt.mask.svg" width="32" height="32" alt=""> | **Mask** | Paints a mask: masked areas are protected from sculpting. | Blender toolbar icon |
| <img src="icons/brush.sculpt.draw_face_sets.svg" width="32" height="32" alt=""> | **Draw Face Sets** | Paints face sets (colored groups of faces). | Blender toolbar icon |
| <img src="icons/brush.sculpt.simplify.svg" width="32" height="32" alt=""> | **Density** | Adds or removes hair to reach a density. | Blender toolbar icon |
| <img src="icons/brush.sculpt.displacement_eraser.svg" width="32" height="32" alt=""> | **Multires Displacement Eraser** | Removes multiresolution detail. | Blender toolbar icon |
| <img src="icons/brush.sculpt.displacement_smear.svg" width="32" height="32" alt=""> | **Multires Displacement Smear** | Smears multiresolution detail. | Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_cube_add_gizmo.svg" width="32" height="32" alt=""> | **Add Cube** | Draws a new cube: drag out the base, then the height. | Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_cone_add_gizmo.svg" width="32" height="32" alt=""> | **Add Cone** | Draws a new cone: drag out the base, then the height. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_cylinder_add_gizmo.svg" width="32" height="32" alt=""> | **Add Cylinder** | Draws a new cylinder: drag out the base, then the height. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_sphere_add_gizmo.svg" width="32" height="32" alt=""> | **Add Quad Sphere** | Draws a new sphere made of quads. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_sphere_add_gizmo.svg" width="32" height="32" alt=""> | **Add UV Sphere** | Draws a new UV sphere (rings and segments). | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.primitive_sphere_add_gizmo.svg" width="32" height="32" alt=""> | **Add Ico Sphere** | Draws a new ico sphere (triangles of even size). | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.border_mask.svg" width="32" height="32" alt=""> | **Box Mask** | Masks the area inside a dragged box. | Blender toolbar icon |
| <img src="icons/ops.sculpt.lasso_mask.svg" width="32" height="32" alt=""> | **Lasso Mask** | Masks the area inside a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.line_mask.svg" width="32" height="32" alt=""> | **Line Mask** | Masks the geometry on one side of a line. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.polyline_mask.svg" width="32" height="32" alt=""> | **Polyline Mask** | Masks the area inside a polyline shape. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.border_hide.svg" width="32" height="32" alt=""> | **Box Hide** | Hides the geometry inside a dragged box. | Blender toolbar icon |
| <img src="icons/ops.sculpt.lasso_hide.svg" width="32" height="32" alt=""> | **Lasso Hide** | Hides the geometry inside a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.line_hide.svg" width="32" height="32" alt=""> | **Line Hide** | Hides the geometry on one side of a line. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.polyline_hide.svg" width="32" height="32" alt=""> | **Polyline Hide** | Hides the geometry inside a polyline shape. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.border_face_set.svg" width="32" height="32" alt=""> | **Box Face Set** | Makes a new face set from a dragged box. | Blender toolbar icon |
| <img src="icons/ops.sculpt.lasso_face_set.svg" width="32" height="32" alt=""> | **Lasso Face Set** | Makes a face set from a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.line_face_set.svg" width="32" height="32" alt=""> | **Line Face Set** | Makes a face set on one side of a line. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.polyline_face_set.svg" width="32" height="32" alt=""> | **Polyline Face Set** | Makes a face set from a polyline shape. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.box_trim.svg" width="32" height="32" alt=""> | **Box Trim** | Cuts away (or adds) the geometry inside a dragged box. | Blender toolbar icon |
| <img src="icons/ops.sculpt.lasso_trim.svg" width="32" height="32" alt=""> | **Lasso Trim** | Cuts away (or adds) the geometry inside a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.line_trim.svg" width="32" height="32" alt=""> | **Line Trim** | Cuts away the geometry on one side of a line. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.polyline_trim.svg" width="32" height="32" alt=""> | **Polyline Trim** | Cuts away the geometry inside a polyline shape. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sculpt.line_project.svg" width="32" height="32" alt=""> | **Line Project** | Flattens the geometry to a drawn line. | Blender toolbar icon |
| <img src="icons/ops.sculpt.mesh_filter.svg" width="32" height="32" alt=""> | **Mesh Filter** | Applies an effect (inflate, smooth, sharpen...) to the whole mesh. | Blender toolbar icon |
| <img src="icons/ops.sculpt.cloth_filter.svg" width="32" height="32" alt=""> | **Cloth Filter** | Runs a cloth simulation on the whole mesh (or the unmasked part). | Blender toolbar icon |
| <img src="icons/ops.sculpt.color_filter.svg" width="32" height="32" alt=""> | **Color Filter** | Adjusts the color of the whole mesh (hue, brightness and so on). | Blender toolbar icon |
| <img src="icons/ops.sculpt.face_set_edit.svg" width="32" height="32" alt=""> | **Edit Face Set** | Grows, shrinks or changes a face set. | Blender toolbar icon |
| <img src="icons/ops.sculpt.mask_by_color.svg" width="32" height="32" alt=""> | **Mask by Color** | Masks areas of a similar color. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |

### Vertex Paint

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-brush_data.svg" width="32" height="32" alt=""> | **Brushes** | Opens the brush picker for the current mode. | Blender icon |
| <img src="icons/brush.generic.svg" width="32" height="32" alt=""> | **Brush** | Paints with the active brush. | Blender toolbar icon |
| <img src="icons/brush.paint_vertex.blur.svg" width="32" height="32" alt=""> | **Blur** | Softens colors or weights under the brush. | Blender toolbar icon |
| <img src="icons/brush.paint_vertex.average.svg" width="32" height="32" alt=""> | **Average** | Averages the strokes' values under the brush. | Blender toolbar icon |
| <img src="icons/brush.paint_vertex.smear.svg" width="32" height="32" alt=""> | **Smear** | Smears colors or strokes. | Blender toolbar icon |
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |

### Weight Paint

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-brush_data.svg" width="32" height="32" alt=""> | **Brushes** | Opens the brush picker for the current mode. | Blender icon |
| <img src="icons/brush.generic.svg" width="32" height="32" alt=""> | **Brush** | Paints with the active brush. | Blender toolbar icon |
| <img src="icons/brush.paint_weight.blur.svg" width="32" height="32" alt=""> | **Blur** | Softens colors or weights under the brush. | Blender toolbar icon |
| <img src="icons/brush.paint_weight.average.svg" width="32" height="32" alt=""> | **Average** | Averages the strokes' values under the brush. | Blender toolbar icon |
| <img src="icons/brush.paint_weight.smear.svg" width="32" height="32" alt=""> | **Smear** | Smears colors or strokes. | Blender toolbar icon |
| <img src="icons/ops.paint.weight_gradient.svg" width="32" height="32" alt=""> | **Gradient** | Paints a gradient. | Blender toolbar icon |
| <img src="icons/ops.paint.weight_sample.svg" width="32" height="32" alt=""> | **Sample Weight** | Picks the weight under the tap. | Blender toolbar icon |
| <img src="icons/ops.paint.weight_sample_group.svg" width="32" height="32" alt=""> | **Sample Vertex Group** | Picks the vertex group under the tap. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.cage.svg" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |

### Texture Paint

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-brush_data.svg" width="32" height="32" alt=""> | **Brushes** | Opens the brush picker for the current mode. | Blender icon |
| <img src="icons/brush.generic.svg" width="32" height="32" alt=""> | **Brush** | Paints with the active brush. | Blender toolbar icon |
| <img src="icons/brush.paint_texture.soften.svg" width="32" height="32" alt=""> | **Blur** | Softens colors or weights under the brush. | Blender toolbar icon |
| <img src="icons/brush.paint_texture.smear.svg" width="32" height="32" alt=""> | **Smear** | Smears colors or strokes. | Blender toolbar icon |
| <img src="icons/brush.paint_texture.clone.svg" width="32" height="32" alt=""> | **Clone** | Paints from another part of the image or another image. | Blender toolbar icon |
| <img src="icons/brush.paint_texture.fill.svg" width="32" height="32" alt=""> | **Fill** | Fills a closed area with color. | Blender toolbar icon |
| <img src="icons/brush.paint_texture.mask.svg" width="32" height="32" alt=""> | **Mask** | Paints a mask: masked areas are protected from sculpting. | Blender toolbar icon |
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |

### Grease Pencil: Draw Mode

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-brush_data.svg" width="32" height="32" alt=""> | **Brushes** | Opens the brush picker for the current mode. | Blender icon |
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/brush.draw.svg" width="32" height="32" alt=""> | **Brush** | Paints with the active brush. | Blender toolbar icon |
| <img src="icons/brush.gpencil_draw.erase.svg" width="32" height="32" alt=""> | **Erase** | Erases. | Blender toolbar icon |
| <img src="icons/brush.gpencil_draw.fill.svg" width="32" height="32" alt=""> | **Fill** | Fills a closed area with color. | Blender toolbar icon |
| <img src="icons/ops.gpencil.primitive_box.svg" width="32" height="32" alt=""> | **Box** | Draws a rectangle stroke. | Blender toolbar icon |
| <img src="icons/ops.gpencil.primitive_circle.svg" width="32" height="32" alt=""> | **Circle** | Draws a circle stroke. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.primitive_line.svg" width="32" height="32" alt=""> | **Line** | Draws a straight stroke. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.primitive_polyline.svg" width="32" height="32" alt=""> | **Polyline** | Draws a polyline stroke. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.primitive_arc.svg" width="32" height="32" alt=""> | **Arc** | Draws an arc stroke. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.primitive_curve.svg" width="32" height="32" alt=""> | **Curve** | Draws a curved stroke. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.stroke_trim.svg" width="32" height="32" alt=""> | **Trim** | Trims strokes at their intersections. | Blender toolbar icon |
| <img src="icons/ops.gpencil.carver.svg" width="32" height="32" alt=""> | **Carver** | Cuts shapes (boxes, circles, polylines) into the mesh. | Blender toolbar icon |
| <img src="icons/ops.paint.eyedropper_add.svg" width="32" height="32" alt=""> | **Eyedropper** | Picks a color from the screen. | Blender toolbar icon |
| <img src="icons/ops.pose.breakdowner.svg" width="32" height="32" alt=""> | **Interpolate** | Makes in-between Grease Pencil frames. | Blender toolbar icon |

### Grease Pencil: Sculpt Mode

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-brush_data.svg" width="32" height="32" alt=""> | **Brushes** | Opens the brush picker for the current mode. | Blender icon |
| <img src="icons/brush.sculpt.svg" width="32" height="32" alt=""> | **Brush** | Paints with the active brush. | Blender toolbar icon |
| <img src="icons/ops.gpencil.sculpt_clone.svg" width="32" height="32" alt=""> | **Clone** | Paints from another part of the image or another image. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |

### Grease Pencil: Edit Mode

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.cage.svg" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.curve.pen.svg" width="32" height="32" alt=""> | **Pen** | Draws even lines. | Blender toolbar icon |
| <img src="icons/ops.curve.radius.svg" width="32" height="32" alt=""> | **Radius** | Changes the stroke's thickness. | Blender toolbar icon |
| <img src="icons/ops.gpencil.edit_bend.svg" width="32" height="32" alt=""> | **Bend** | Bends the selection around the 3D cursor. | Blender toolbar icon |
| <img src="icons/ops.gpencil.edit_shear.svg" width="32" height="32" alt=""> | **Shear** | Shears (slants) the selection. | Blender toolbar icon |
| <img src="icons/ops.transform.tosphere.svg" width="32" height="32" alt=""> | **To Sphere** | Rounds the selection toward a sphere. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.pose.breakdowner.svg" width="32" height="32" alt=""> | **Interpolate** | Makes in-between Grease Pencil frames. | Blender toolbar icon |
| <img src="icons/ops.paint.weight_gradient.svg" width="32" height="32" alt=""> | **Gradient** | Paints a gradient. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |

### Grease Pencil: Weight Paint

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-brush_data.svg" width="32" height="32" alt=""> | **Brushes** | Opens the brush picker for the current mode. | Blender icon |
| <img src="icons/brush.generic.svg" width="32" height="32" alt=""> | **Brush** | Paints with the active brush. | Blender toolbar icon |
| <img src="icons/ops.gpencil.sculpt_blur.svg" width="32" height="32" alt=""> | **Blur** | Softens colors or weights under the brush. | Blender toolbar icon |
| <img src="icons/ops.gpencil.sculpt_average.svg" width="32" height="32" alt=""> | **Average** | Averages the strokes' values under the brush. | Blender toolbar icon |
| <img src="icons/ops.gpencil.sculpt_smear.svg" width="32" height="32" alt=""> | **Smear** | Smears colors or strokes. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |

### Grease Pencil: Vertex Paint

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-brush_data.svg" width="32" height="32" alt=""> | **Brushes** | Opens the brush picker for the current mode. | Blender icon |
| <img src="icons/brush.generic.svg" width="32" height="32" alt=""> | **Brush** | Paints with the active brush. | Blender toolbar icon |
| <img src="icons/brush.paint_vertex.blur.svg" width="32" height="32" alt=""> | **Blur** | Softens colors or weights under the brush. | Blender toolbar icon |
| <img src="icons/brush.paint_vertex.average.svg" width="32" height="32" alt=""> | **Average** | Averages the strokes' values under the brush. | Blender toolbar icon |
| <img src="icons/brush.paint_vertex.smear.svg" width="32" height="32" alt=""> | **Smear** | Smears colors or strokes. | Blender toolbar icon |
| <img src="icons/brush.paint_vertex.replace.svg" width="32" height="32" alt=""> | **Replace** | Replaces stroke colors. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |

### Edit Mode: Curve

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.cage.svg" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.view3d.ruler.svg" width="32" height="32" alt=""> | **Measure** | Measures distances and angles in the scene. | Blender toolbar icon |
| <img src="icons/ops.curve.draw.svg" width="32" height="32" alt=""> | **Draw** | Draws or sculpts a basic stroke (the standard brush). | Blender toolbar icon |
| <img src="icons/ops.curve.pen.svg" width="32" height="32" alt=""> | **Curve Pen** | Draws and edits Bezier curves point by point. | Blender toolbar icon |
| <img src="icons/ops.curve.extrude_move.svg" width="32" height="32" alt=""> | **Extrude** | Extrudes the selection. | Blender toolbar icon |
| <img src="icons/ops.curve.extrude_cursor.svg" width="32" height="32" alt=""> | **Extrude to Cursor** | Extrudes or adds a vertex at each tap. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.curve.radius.svg" width="32" height="32" alt=""> | **Radius** | Changes the stroke's thickness. | Blender toolbar icon |
| <img src="icons/ops.transform.tilt.svg" width="32" height="32" alt=""> | **Tilt** | Tilts curve points. | Blender toolbar icon |
| <img src="icons/ops.transform.shear.svg" width="32" height="32" alt=""> | **Shear** | Shears (slants) the selection. | Blender toolbar icon |
| <img src="icons/ops.curve.vertex_random.svg" width="32" height="32" alt=""> | **Randomize** | Randomizes stroke points. | Blender toolbar icon |

### Edit Mode: Armature

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.cage.svg" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.view3d.ruler.svg" width="32" height="32" alt=""> | **Measure** | Measures distances and angles in the scene. | Blender toolbar icon |
| <img src="icons/ops.armature.bone.roll.svg" width="32" height="32" alt=""> | **Roll** | Rolls bones around their axis. | Blender toolbar icon |
| <img src="icons/ops.transform.bone_size.svg" width="32" height="32" alt=""> | **B-Bone Size** | Scales the thickness of B-Bones. | Blender toolbar icon |
| <img src="icons/ops.transform.bone_envelope.svg" width="32" height="32" alt=""> | **Bone Envelope** | Changes the size of bone envelopes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.armature.extrude_move.svg" width="32" height="32" alt=""> | **Extrude** | Extrudes the selection. | Blender toolbar icon |
| <img src="icons/ops.armature.extrude_cursor.svg" width="32" height="32" alt=""> | **Extrude to Cursor** | Extrudes or adds a vertex at each tap. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.shear.svg" width="32" height="32" alt=""> | **Shear** | Shears (slants) the selection. | Blender toolbar icon |

### Edit Mode: Text

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Text** | Selects text in a text object. | Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.view3d.ruler.svg" width="32" height="32" alt=""> | **Measure** | Measures distances and angles in the scene. | Blender toolbar icon |

### Edit Mode: Curves (hair)

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.cage.svg" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.view3d.ruler.svg" width="32" height="32" alt=""> | **Measure** | Measures distances and angles in the scene. | Blender toolbar icon |
| <img src="icons/ops.curve.draw.svg" width="32" height="32" alt=""> | **Draw** | Draws or sculpts a basic stroke (the standard brush). | Blender toolbar icon |
| <img src="icons/ops.curve.pen.svg" width="32" height="32" alt=""> | **Pen** | Draws even lines. | Blender toolbar icon |
| <img src="icons/ops.curve.radius.svg" width="32" height="32" alt=""> | **Radius** | Changes the stroke's thickness. | Blender toolbar icon |
| <img src="icons/ops.transform.tilt.svg" width="32" height="32" alt=""> | **Tilt** | Tilts curve points. | Blender toolbar icon |

### Edit Mode: Surface, Metaball, Lattice

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.cage.svg" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.view3d.ruler.svg" width="32" height="32" alt=""> | **Measure** | Measures distances and angles in the scene. | Blender toolbar icon |
| <img src="icons/ops.transform.shear.svg" width="32" height="32" alt=""> | **Shear** | Shears (slants) the selection. | Blender toolbar icon |

### Edit Mode: Point Cloud

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.cage.svg" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.view3d.ruler.svg" width="32" height="32" alt=""> | **Measure** | Measures distances and angles in the scene. | Blender toolbar icon |

### Pose Mode

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Blender toolbar icon |
| <img src="icons/ops.transform.resize.cage.svg" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.view3d.ruler.svg" width="32" height="32" alt=""> | **Measure** | Measures distances and angles in the scene. | Blender toolbar icon |
| <img src="icons/ops.pose.breakdowner.svg" width="32" height="32" alt=""> | **Breakdowner** | Makes an in-between pose from the poses on each side. | Blender toolbar icon |
| <img src="icons/ops.pose.push.svg" width="32" height="32" alt=""> | **Push** | Exaggerates a pose away from the rest pose. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.pose.relax.svg" width="32" height="32" alt=""> | **Relax** | Relaxes a pose toward the rest pose, or evens out geometry. | In the hold menu (hold the group's button); Blender toolbar icon |

### Particle Edit

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Blender toolbar icon |
| <img src="icons/brush.particle.comb.svg" width="32" height="32" alt=""> | **Comb** | Combs hair curves in the stroke's direction. | Blender toolbar icon |
| <img src="icons/brush.particle.smooth.svg" width="32" height="32" alt=""> | **Smooth** | Smooths the surface or strokes. | Blender toolbar icon |
| <img src="icons/brush.particle.add.svg" width="32" height="32" alt=""> | **Add** | Adds or increases (weight, density, value) under the brush. | Blender toolbar icon |
| <img src="icons/brush.particle.length.svg" width="32" height="32" alt=""> | **Length** | Changes the length of hair curves. | Blender toolbar icon |
| <img src="icons/brush.particle.puff.svg" width="32" height="32" alt=""> | **Puff** | Makes hair stand up from the surface. | Blender toolbar icon |
| <img src="icons/brush.particle.cut.svg" width="32" height="32" alt=""> | **Cut** | Cuts strokes or hair where the stroke passes. | Blender toolbar icon |
| <img src="icons/brush.particle.weight.svg" width="32" height="32" alt=""> | **Weight** | Paints weight. | Blender toolbar icon |

### Curves: Sculpt Mode

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-brush_data.svg" width="32" height="32" alt=""> | **Brushes** | Opens the brush picker for the current mode. | Blender icon |
| <img src="icons/brush.sculpt.svg" width="32" height="32" alt=""> | **Brush** | Paints with the active brush. | Blender toolbar icon |
| <img src="icons/ops.generic.select_paint.svg" width="32" height="32" alt=""> | **Selection Paint** | Paints a selection on hair curves. | Blender toolbar icon |
| <img src="icons/ops.curves.sculpt_density.svg" width="32" height="32" alt=""> | **Density** | Adds or removes hair to reach a density. | Blender toolbar icon |
| <img src="icons/ops.curves.sculpt_add.svg" width="32" height="32" alt=""> | **Add** | Adds or increases (weight, density, value) under the brush. | Blender toolbar icon |
| <img src="icons/ops.curves.sculpt_delete.svg" width="32" height="32" alt=""> | **Delete** | Deletes the selection (vertices, edges, faces or more). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | In the hold menu (hold the group's button); Blender toolbar icon |

### Image Editor

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.paint.weight_sample.svg" width="32" height="32" alt=""> | **Sample** | Samples a value: from the surface, or a color in the Sequencer's preview. | View; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | View; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | View; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | View; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | View; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | UV; Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | UV; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | UV; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | UV; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | UV; Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | UV; Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | UV; Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | UV; Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | UV; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | UV; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | UV; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | UV; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | UV; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.mesh.rip.svg" width="32" height="32" alt=""> | **Rip Region** | Rips the selection apart from its neighbors. | UV; Blender toolbar icon |
| <img src="icons/brush.uv_sculpt.grab.svg" width="32" height="32" alt=""> | **Grab** | Grabs and moves the surface under the brush. | UV; Blender toolbar icon |
| <img src="icons/brush.uv_sculpt.relax.svg" width="32" height="32" alt=""> | **Relax** | Relaxes a pose toward the rest pose, or evens out geometry. | UV; Blender toolbar icon |
| <img src="icons/brush.uv_sculpt.pinch.svg" width="32" height="32" alt=""> | **Pinch** | Pinches strokes or the surface together. | UV; Blender toolbar icon |
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Mask; Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | Mask; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | Mask; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | Mask; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Mask; Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Mask; Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Mask; Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Mask; Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Mask; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Mask; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | Mask; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | Mask; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | Mask; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/brush.generic.svg" width="32" height="32" alt=""> | **Brush** | Paints with the active brush. | Paint; Blender toolbar icon |
| <img src="icons/brush.paint_texture.soften.svg" width="32" height="32" alt=""> | **Blur** | Softens colors or weights under the brush. | Paint; Blender toolbar icon |
| <img src="icons/brush.paint_texture.smear.svg" width="32" height="32" alt=""> | **Smear** | Smears colors or strokes. | Paint; Blender toolbar icon |
| <img src="icons/brush.paint_texture.clone.svg" width="32" height="32" alt=""> | **Clone** | Paints from another part of the image or another image. | Paint; Blender toolbar icon |
| <img src="icons/brush.paint_texture.fill.svg" width="32" height="32" alt=""> | **Fill** | Fills a closed area with color. | Paint; Blender toolbar icon |
| <img src="icons/brush.paint_texture.mask.svg" width="32" height="32" alt=""> | **Mask** | Paints a mask: masked areas are protected from sculpting. | Paint; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Paint; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | Paint; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | Paint; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | Paint; In the hold menu (hold the group's button); Blender toolbar icon |

### Video Sequencer

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | Timeline view; Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | Timeline view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | Timeline view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sequencer.blade.svg" width="32" height="32" alt=""> | **Blade** | Cuts the strips where you tap. | Timeline view; Blender toolbar icon |
| <img src="icons/ops.sequencer.slip.svg" width="32" height="32" alt=""> | **Slip** | Slides a strip's contents inside the strip. | Timeline view; Blender toolbar icon |
| <img src="icons/ops.generic.select.svg" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Preview view; Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | Preview view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_circle.svg" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | Preview view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_lasso.svg" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | Preview view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.cursor.svg" width="32" height="32" alt=""> | **Cursor** | Places the 3D cursor where you tap. | Preview view; Blender toolbar icon |
| <img src="icons/ops.transform.translate.svg" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Preview view; Blender toolbar icon |
| <img src="icons/ops.transform.rotate.svg" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Preview view; Blender toolbar icon |
| <img src="icons/ops.transform.resize.svg" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Preview view; Blender toolbar icon |
| <img src="icons/ops.transform.transform.svg" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Preview view; Blender toolbar icon |
| <img src="icons/ops.paint.weight_sample.svg" width="32" height="32" alt=""> | **Sample** | Samples a value: from the surface, or a color in the Sequencer's preview. | Preview view; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Preview view; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | Preview view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | Preview view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | Preview view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.generic.select_box.svg" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | Timeline and Preview view; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.svg" width="32" height="32" alt=""> | **Annotate** | Draws free-hand notes over the scene (not part of the model). | Timeline and Preview view; Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.line.svg" width="32" height="32" alt=""> | **Annotate Line** | Draws straight annotation lines. | Timeline and Preview view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.poly.svg" width="32" height="32" alt=""> | **Annotate Polygon** | Draws annotation polylines, point by point. | Timeline and Preview view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.gpencil.draw.eraser.svg" width="32" height="32" alt=""> | **Annotate Eraser** | Erases annotation strokes. | Timeline and Preview view; In the hold menu (hold the group's button); Blender toolbar icon |
| <img src="icons/ops.sequencer.blade.svg" width="32" height="32" alt=""> | **Blade** | Cuts the strips where you tap. | Timeline and Preview view; Blender toolbar icon |

### Node editors, and the Sequencer's timeline in the drawer

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <em>words</em> | **Node editors: Select, Cut Links, Mute Links, Add Reroute, Lasso, Circle, Annotate** | The node editors' tools, shown as words. | words, no icon |
| <em>words</em> | **Video Sequencer in the drawer: Select, Blade, Slip** | The Sequencer timeline's tools in the drawer, shown as words. | words, no icon |

### Sculpt pie

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/sf-pencil.tip.png" width="32" height="32" alt=""> | **Draw** | Draws or sculpts a basic stroke (the standard brush). | Sculpt palette; SF Symbol `pencil.tip` |
| <img src="icons/sf-pencil.tip.crop.circle.png" width="32" height="32" alt=""> | **Draw Sharp** | Sculpts sharp lines and fine detail. | Sculpt palette; Alternate in the same pie slot; SF Symbol `pencil.tip.crop.circle` |
| <img src="icons/sf-circle.fill.png" width="32" height="32" alt=""> | **Blob** | Sculpts round, inflated blobs. | Sculpt palette; Alternate in the same pie slot; SF Symbol `circle.fill` |
| <img src="icons/sf-square.3.layers.3d.png" width="32" height="32" alt=""> | **Layer** | Builds the surface up to a fixed height, like a layer. | Sculpt palette; Alternate in the same pie slot; SF Symbol `square.3.layers.3d` |
| <img src="icons/sf-line.3.horizontal.png" width="32" height="32" alt=""> | **Clay Strips** | Builds up flat strips of clay; good for blocking forms. | Sculpt palette; SF Symbol `line.3.horizontal` |
| <img src="icons/sf-circle.bottomhalf.filled.png" width="32" height="32" alt=""> | **Clay** | Builds up clay-like volume. | Sculpt palette; Alternate in the same pie slot; SF Symbol `circle.bottomhalf.filled` |
| <img src="icons/sf-hand.thumbsup.png" width="32" height="32" alt=""> | **Clay Thumb** | Smears and flattens clay like a thumb would. | Sculpt palette; Alternate in the same pie slot; SF Symbol `hand.thumbsup` |
| <img src="icons/sf-line.diagonal.png" width="32" height="32" alt=""> | **Scene Project** | Projects the surface onto other objects. | Sculpt palette; Alternate in the same pie slot; SF Symbol `line.diagonal` |
| <img src="icons/sf-circle.circle.png" width="32" height="32" alt=""> | **Inflate/Deflate** | Inflates the surface outward (or deflates it, inverted). | Sculpt palette; SF Symbol `circle.circle` |
| <img src="icons/sf-arrow.down.right.and.arrow.up.left.png" width="32" height="32" alt=""> | **Pinch/Magnify** | Pulls the surface together (or apart, inverted). | Sculpt palette; Alternate in the same pie slot; SF Symbol `arrow.down.right.and.arrow.up.left` |
| <img src="icons/sf-chevron.down.png" width="32" height="32" alt=""> | **Crease Sharp** | Makes a sharp crease line. | Sculpt palette; Alternate in the same pie slot; SF Symbol `chevron.down` |
| <img src="icons/sf-chevron.down.png" width="32" height="32" alt=""> | **Crease Polish** | Polishes and pinches a crease. | Sculpt palette; Alternate in the same pie slot; SF Symbol `chevron.down` |
| <img src="icons/sf-rectangle.compress.vertical.png" width="32" height="32" alt=""> | **Flatten/Contrast** | Flattens the surface (or adds contrast, inverted). | Sculpt palette; SF Symbol `rectangle.compress.vertical` |
| <img src="icons/sf-arrowtriangle.down.fill.png" width="32" height="32" alt=""> | **Fill/Deepen** | Fills dips (or deepens them, inverted). | Sculpt palette; Alternate in the same pie slot; SF Symbol `arrowtriangle.down.fill` |
| <img src="icons/sf-rectangle.and.pencil.and.ellipsis.png" width="32" height="32" alt=""> | **Scrape/Fill** | Scrapes the surface flat (or fills, inverted). | Sculpt palette; Alternate in the same pie slot; SF Symbol `rectangle.and.pencil.and.ellipsis` |
| <img src="icons/sf-rectangle.png" width="32" height="32" alt=""> | **Plateau** | Flattens to a raised plateau. | Sculpt palette; Alternate in the same pie slot; SF Symbol `rectangle` |
| <img src="icons/sf-scissors.png" width="32" height="32" alt=""> | **Trim** | Trims strokes at their intersections. | Sculpt palette; SF Symbol `scissors` |
| <img src="icons/sf-rectangle.and.pencil.and.ellipsis.png" width="32" height="32" alt=""> | **Scrape Multiplane** | Scrapes two planes into a crisp edge. | Sculpt palette; Alternate in the same pie slot; SF Symbol `rectangle.and.pencil.and.ellipsis` |
| <img src="icons/sf-chevron.up.png" width="32" height="32" alt=""> | **Sharpen** | Sharpens image detail. | Sculpt palette; Alternate in the same pie slot; SF Symbol `chevron.up` |
| <img src="icons/sf-aqi.medium.png" width="32" height="32" alt=""> | **Density** | Adds or removes hair to reach a density. | Sculpt palette; Alternate in the same pie slot; SF Symbol `aqi.medium` |
| <img src="icons/sf-drop.png" width="32" height="32" alt=""> | **Smooth** | Smooths the surface or strokes. | Sculpt palette; SF Symbol `drop` |
| <img src="icons/sf-wind.png" width="32" height="32" alt=""> | **Relax Slide** | Relaxes the mesh's topology while keeping its shape. | Sculpt palette; Alternate in the same pie slot; SF Symbol `wind` |
| <img src="icons/sf-wind.png" width="32" height="32" alt=""> | **Relax Pinch** | Relaxes and pinches the surface. | Sculpt palette; Alternate in the same pie slot; SF Symbol `wind` |
| <img src="icons/sf-square.stack.3d.up.png" width="32" height="32" alt=""> | **Erase Multires Displacement** | Removes multiresolution detail under the brush. | Sculpt palette; Alternate in the same pie slot; SF Symbol `square.stack.3d.up` |
| <img src="icons/sf-hand.point.up.left.png" width="32" height="32" alt=""> | **Grab** | Grabs and moves the surface under the brush. | Move palette; SF Symbol `hand.point.up.left` |
| <img src="icons/sf-hand.point.up.left.png" width="32" height="32" alt=""> | **Grab 2D** | Grabs strokes in screen space. | Move palette; Alternate in the same pie slot; SF Symbol `hand.point.up.left` |
| <img src="icons/sf-hand.point.up.left.png" width="32" height="32" alt=""> | **Grab Silhouette** | Grabs the silhouette without changing the front. | Move palette; Alternate in the same pie slot; SF Symbol `hand.point.up.left` |
| <img src="icons/sf-arrow.up.and.down.and.arrow.left.and.right.png" width="32" height="32" alt=""> | **Elastic Grab** | Grabs and moves the surface with an elastic falloff. | Move palette; Alternate in the same pie slot; SF Symbol `arrow.up.and.down.and.arrow.left.and.right` |
| <img src="icons/sf-scribble.png" width="32" height="32" alt=""> | **Snake Hook** | Pulls the surface out into long shapes. | Move palette; SF Symbol `scribble` |
| <img src="icons/sf-scribble.png" width="32" height="32" alt=""> | **Elastic Snake Hook** | Pulls the surface out like Snake Hook, with elastic falloff. | Move palette; Alternate in the same pie slot; SF Symbol `scribble` |
| <img src="icons/sf-paintbrush.pointed.png" width="32" height="32" alt=""> | **Pull** | Pulls strokes. | Move palette; Alternate in the same pie slot; SF Symbol `paintbrush.pointed` |
| <img src="icons/sf-arrow.right.png" width="32" height="32" alt=""> | **Nudge** | Nudges the surface in the stroke's direction. | Move palette; Alternate in the same pie slot; SF Symbol `arrow.right` |
| <img src="icons/sf-hand.thumbsup.png" width="32" height="32" alt=""> | **Thumb** | Smears the surface like a thumb. | Move palette; SF Symbol `hand.thumbsup` |
| <img src="icons/sf-tornado.png" width="32" height="32" alt=""> | **Twist** | Twists strokes. | Move palette; Alternate in the same pie slot; SF Symbol `tornado` |
| <img src="icons/sf-figure.arms.open.png" width="32" height="32" alt=""> | **Pose** | Poses the mesh like a limb around a pivot. | Move palette; SF Symbol `figure.arms.open` |
| <img src="icons/sf-square.dashed.png" width="32" height="32" alt=""> | **Boundary** | Deforms the mesh from its open boundary (edge of a hole). | Move palette; Alternate in the same pie slot; SF Symbol `square.dashed` |
| <img src="icons/sf-square.stack.3d.up.png" width="32" height="32" alt=""> | **Smear Multires Displacement** | Smears multiresolution detail. | Move palette; SF Symbol `square.stack.3d.up` |
| <img src="icons/svg-sharit_mask.svg" width="32" height="32" alt=""> | **Mask** | Paints a mask: masked areas are protected from sculpting. | Select palette; -=S=- icon |
| <img src="icons/sf-rectangle.dashed.png" width="32" height="32" alt=""> | **Box Mask** | Masks the area inside a dragged box. | Select palette; Alternate in the same pie slot; SF Symbol `rectangle.dashed` |
| <img src="icons/sf-lasso.png" width="32" height="32" alt=""> | **Lasso Mask** | Masks the area inside a drawn lasso. | Select palette; Alternate in the same pie slot; SF Symbol `lasso` |
| <img src="icons/sf-point.3.connected.trianglepath.dotted.png" width="32" height="32" alt=""> | **Polyline Mask** | Masks the area inside a polyline shape. | Select palette; Alternate in the same pie slot; SF Symbol `point.3.connected.trianglepath.dotted` |
| <img src="icons/sf-line.diagonal.png" width="32" height="32" alt=""> | **Line Mask** | Masks the geometry on one side of a line. | Select palette; SF Symbol `line.diagonal` |
| <img src="icons/sf-square.grid.3x3.png" width="32" height="32" alt=""> | **Face Set Paint** | Paints face sets. | Select palette; SF Symbol `square.grid.3x3` |
| <img src="icons/sf-square.grid.3x3.png" width="32" height="32" alt=""> | **Box Face Set** | Makes a new face set from a dragged box. | Select palette; Alternate in the same pie slot; SF Symbol `square.grid.3x3` |
| <img src="icons/sf-square.grid.3x3.png" width="32" height="32" alt=""> | **Lasso Face Set** | Makes a face set from a drawn lasso. | Select palette; Alternate in the same pie slot; SF Symbol `square.grid.3x3` |
| <img src="icons/sf-square.grid.3x3.png" width="32" height="32" alt=""> | **Edit Face Set** | Grows, shrinks or changes a face set. | Select palette; Alternate in the same pie slot; SF Symbol `square.grid.3x3` |
| <img src="icons/sf-square.grid.3x3.png" width="32" height="32" alt=""> | **Polyline Face Set** | Makes a face set from a polyline shape. | Select palette; SF Symbol `square.grid.3x3` |
| <img src="icons/sf-square.grid.3x3.png" width="32" height="32" alt=""> | **Line Face Set** | Makes a face set on one side of a line. | Select palette; Alternate in the same pie slot; SF Symbol `square.grid.3x3` |
| <img src="icons/sf-eye.slash.png" width="32" height="32" alt=""> | **Box Hide** | Hides the geometry inside a dragged box. | Select palette; SF Symbol `eye.slash` |
| <img src="icons/sf-eye.slash.png" width="32" height="32" alt=""> | **Lasso Hide** | Hides the geometry inside a drawn lasso. | Select palette; Alternate in the same pie slot; SF Symbol `eye.slash` |
| <img src="icons/sf-eye.slash.png" width="32" height="32" alt=""> | **Polyline Hide** | Hides the geometry inside a polyline shape. | Select palette; Alternate in the same pie slot; SF Symbol `eye.slash` |
| <img src="icons/sf-eye.slash.png" width="32" height="32" alt=""> | **Line Hide** | Hides the geometry on one side of a line. | Select palette; Alternate in the same pie slot; SF Symbol `eye.slash` |
| <img src="icons/sf-scissors.png" width="32" height="32" alt=""> | **Box Trim** | Cuts away (or adds) the geometry inside a dragged box. | Edit palette; SF Symbol `scissors` |
| <img src="icons/sf-scissors.png" width="32" height="32" alt=""> | **Lasso Trim** | Cuts away (or adds) the geometry inside a drawn lasso. | Edit palette; Alternate in the same pie slot; SF Symbol `scissors` |
| <img src="icons/sf-scissors.png" width="32" height="32" alt=""> | **Polyline Trim** | Cuts away the geometry inside a polyline shape. | Edit palette; Alternate in the same pie slot; SF Symbol `scissors` |
| <img src="icons/sf-scissors.png" width="32" height="32" alt=""> | **Line Trim** | Cuts away the geometry on one side of a line. | Edit palette; Alternate in the same pie slot; SF Symbol `scissors` |
| <img src="icons/sf-line.diagonal.png" width="32" height="32" alt=""> | **Line Project** | Flattens the geometry to a drawn line. | Edit palette; SF Symbol `line.diagonal` |
| <img src="icons/sf-slider.horizontal.3.png" width="32" height="32" alt=""> | **Mesh Filter** | Applies an effect (inflate, smooth, sharpen...) to the whole mesh. | Edit palette; SF Symbol `slider.horizontal.3` |
| <img src="icons/sf-tshirt.png" width="32" height="32" alt=""> | **Cloth Filter** | Runs a cloth simulation on the whole mesh (or the unmasked part). | Edit palette; Alternate in the same pie slot; SF Symbol `tshirt` |
| <img src="icons/sf-slider.horizontal.3.png" width="32" height="32" alt=""> | **Color Filter** | Adjusts the color of the whole mesh (hue, brightness and so on). | Edit palette; Alternate in the same pie slot; SF Symbol `slider.horizontal.3` |
| <img src="icons/sf-arrow.up.and.down.and.arrow.left.and.right.png" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Edit palette; SF Symbol `arrow.up.and.down.and.arrow.left.and.right` |
| <img src="icons/sf-arrow.trianglehead.2.clockwise.rotate.90.png" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Edit palette; Alternate in the same pie slot; SF Symbol `arrow.trianglehead.2.clockwise.rotate.90` |
| <img src="icons/sf-arrow.up.left.and.arrow.down.right.png" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Edit palette; Alternate in the same pie slot; SF Symbol `arrow.up.left.and.arrow.down.right` |
| <img src="icons/sf-move.3d.png" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Edit palette; Alternate in the same pie slot; SF Symbol `move.3d` |
| <img src="icons/sf-hand.point.up.left.png" width="32" height="32" alt=""> | **Grab Cloth** | Cloth brush: grabs cloth. | Cloth palette; SF Symbol `hand.point.up.left` |
| <img src="icons/sf-hand.point.up.left.png" width="32" height="32" alt=""> | **Grab Planar Cloth** | Cloth brush: grabs cloth on a plane. | Cloth palette; Alternate in the same pie slot; SF Symbol `hand.point.up.left` |
| <img src="icons/sf-hand.point.up.left.png" width="32" height="32" alt=""> | **Grab Random Cloth** | Cloth brush: grabs with random variation. | Cloth palette; Alternate in the same pie slot; SF Symbol `hand.point.up.left` |
| <img src="icons/sf-tshirt.png" width="32" height="32" alt=""> | **Drag Cloth** | Cloth brush: drags cloth in the stroke's direction. | Cloth palette; Alternate in the same pie slot; SF Symbol `tshirt` |
| <img src="icons/sf-arrow.left.arrow.right.png" width="32" height="32" alt=""> | **Push Cloth** | Cloth brush: pushes cloth. | Cloth palette; SF Symbol `arrow.left.arrow.right` |
| <img src="icons/sf-circle.circle.png" width="32" height="32" alt=""> | **Inflate Cloth** | Cloth brush: inflates cloth. | Cloth palette; Alternate in the same pie slot; SF Symbol `circle.circle` |
| <img src="icons/sf-tshirt.png" width="32" height="32" alt=""> | **Expand/Contract Cloth** | Cloth brush: grows or shrinks the cloth area. | Cloth palette; Alternate in the same pie slot; SF Symbol `tshirt` |
| <img src="icons/sf-arrow.down.right.and.arrow.up.left.png" width="32" height="32" alt=""> | **Pinch Folds Cloth** | Cloth brush: pinches into folds. | Cloth palette; SF Symbol `arrow.down.right.and.arrow.up.left` |
| <img src="icons/sf-arrow.down.right.and.arrow.up.left.png" width="32" height="32" alt=""> | **Pinch Point Cloth** | Cloth brush: pinches to a point. | Cloth palette; Alternate in the same pie slot; SF Symbol `arrow.down.right.and.arrow.up.left` |
| <img src="icons/sf-tshirt.png" width="32" height="32" alt=""> | **Stretch/Move Cloth** | Cloth brush: stretches or moves cloth. | Cloth palette; SF Symbol `tshirt` |
| <img src="icons/sf-tshirt.png" width="32" height="32" alt=""> | **Bend/Twist Cloth** | Cloth brush: bends or twists a cloth area. | Cloth palette; Alternate in the same pie slot; SF Symbol `tshirt` |
| <img src="icons/sf-tshirt.png" width="32" height="32" alt=""> | **Bend Boundary Cloth** | Cloth brush: bends the mesh from its open boundary. | Cloth palette; SF Symbol `tshirt` |
| <img src="icons/sf-tshirt.png" width="32" height="32" alt=""> | **Twist Boundary Cloth** | Cloth brush: twists the boundary. | Cloth palette; Alternate in the same pie slot; SF Symbol `tshirt` |
| <img src="icons/sf-paintbrush.png" width="32" height="32" alt=""> | **Paint Hard** | Paints with a hard edge. | Paint palette; SF Symbol `paintbrush` |
| <img src="icons/sf-paintbrush.png" width="32" height="32" alt=""> | **Paint Soft** | Paints with a soft edge. | Paint palette; Alternate in the same pie slot; SF Symbol `paintbrush` |
| <img src="icons/sf-paintbrush.png" width="32" height="32" alt=""> | **Paint Square** | Paints with a square tip. | Paint palette; Alternate in the same pie slot; SF Symbol `paintbrush` |
| <img src="icons/sf-paintbrush.pointed.png" width="32" height="32" alt=""> | **Airbrush** | Paints with a soft, continuous spray that builds up while held. | Paint palette; Alternate in the same pie slot; SF Symbol `paintbrush.pointed` |
| <img src="icons/sf-paintbrush.png" width="32" height="32" alt=""> | **Paint Hard Pressure** | Paints a hard edge; strength follows pressure. | Paint palette; SF Symbol `paintbrush` |
| <img src="icons/sf-paintbrush.png" width="32" height="32" alt=""> | **Paint Soft Pressure** | Paints a soft edge; strength follows pressure. | Paint palette; Alternate in the same pie slot; SF Symbol `paintbrush` |
| <img src="icons/sf-paintbrush.png" width="32" height="32" alt=""> | **Paint Blend** | Paints with blending. | Paint palette; SF Symbol `paintbrush` |
| <img src="icons/sf-paintbrush.pointed.png" width="32" height="32" alt=""> | **Blend Hard** | Blends vertex colors with a hard edge. | Paint palette; Alternate in the same pie slot; SF Symbol `paintbrush.pointed` |
| <img src="icons/sf-paintbrush.pointed.png" width="32" height="32" alt=""> | **Blend Soft** | Blends vertex colors with a soft edge. | Paint palette; Alternate in the same pie slot; SF Symbol `paintbrush.pointed` |
| <img src="icons/sf-paintbrush.pointed.png" width="32" height="32" alt=""> | **Blend Square** | Blends with a square tip. | Paint palette; Alternate in the same pie slot; SF Symbol `paintbrush.pointed` |
| <img src="icons/sf-paintbrush.pointed.png" width="32" height="32" alt=""> | **Blur** | Softens colors or weights under the brush. | Paint palette; SF Symbol `paintbrush.pointed` |
| <img src="icons/sf-hand.draw.png" width="32" height="32" alt=""> | **Smear** | Smears colors or strokes. | Paint palette; SF Symbol `hand.draw` |

### Modeling pie

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/sf-arrow.left.and.right.png" width="32" height="32" alt=""> | **Vertex Slide** | Slides a vertex along an edge. | Vertex palette; SF Symbol `arrow.left.and.right` |
| <img src="icons/sf-drop.png" width="32" height="32" alt=""> | **Smooth Vertices** | Smooths the selected vertices. | Vertex palette; Alternate in the same pie slot; SF Symbol `drop` |
| <img src="icons/sf-bolt.png" width="32" height="32" alt=""> | **Rip Region** | Rips the selection apart from its neighbors. | Vertex palette; Alternate in the same pie slot; SF Symbol `bolt` |
| <img src="icons/sf-arrow.triangle.merge.png" width="32" height="32" alt=""> | **Merge at Center** | Merges the selection at its center. | Vertex palette; SF Symbol `arrow.triangle.merge` |
| <img src="icons/sf-arrow.triangle.merge.png" width="32" height="32" alt=""> | **Merge at Cursor** | Merges the selection at the 3D cursor. | Vertex palette; Alternate in the same pie slot; SF Symbol `arrow.triangle.merge` |
| <img src="icons/sf-arrow.down.right.and.arrow.up.left.png" width="32" height="32" alt=""> | **Collapse** | Merges the selected edges or faces to a single point each. | Vertex palette; Alternate in the same pie slot; SF Symbol `arrow.down.right.and.arrow.up.left` |
| <img src="icons/sf-arrow.triangle.merge.png" width="32" height="32" alt=""> | **Merge by Distance** | Merges vertices that are very close. | Vertex palette; Alternate in the same pie slot; SF Symbol `arrow.triangle.merge` |
| <img src="icons/sf-point.3.connected.trianglepath.dotted.png" width="32" height="32" alt=""> | **Connect Vertex Path** | Connects the selected vertices with new edges along a path. | Vertex palette; SF Symbol `point.3.connected.trianglepath.dotted` |
| <img src="icons/sf-point.3.connected.trianglepath.dotted.png" width="32" height="32" alt=""> | **Connect Vertices** | Splits faces by joining the selected vertices. | Vertex palette; Alternate in the same pie slot; SF Symbol `point.3.connected.trianglepath.dotted` |
| <img src="icons/sf-arrow.up.square.png" width="32" height="32" alt=""> | **Extrude Vertices** | Extrudes the selected points. | Vertex palette; SF Symbol `arrow.up.square` |
| <img src="icons/sf-arrow.up.square.png" width="32" height="32" alt=""> | **Extrude to Cursor** | Extrudes or adds a vertex at each tap. | Vertex palette; Alternate in the same pie slot; SF Symbol `arrow.up.square` |
| <img src="icons/sf-circle.dotted.png" width="32" height="32" alt=""> | **Dissolve Vertices** | Removes vertices and joins the faces around them. | Vertex palette; SF Symbol `circle.dotted` |
| <img src="icons/sf-trash.png" width="32" height="32" alt=""> | **Delete Vertices** | Deletes the selected vertices. | Vertex palette; Alternate in the same pie slot; SF Symbol `trash` |
| <img src="icons/sf-rhombus.png" width="32" height="32" alt=""> | **Bevel Vertices** | Bevels the selected vertices. | Vertex palette; SF Symbol `rhombus` |
| <img src="icons/sf-rhombus.png" width="32" height="32" alt=""> | **Bevel** | Bevels the selected edges or vertices (drag sets the width). | Edge palette; SF Symbol `rhombus` |
| <img src="icons/sf-rhombus.png" width="32" height="32" alt=""> | **Bevel Edges** | Bevels the selected edges. | Edge palette; Alternate in the same pie slot; SF Symbol `rhombus` |
| <img src="icons/sf-square.split.2x1.png" width="32" height="32" alt=""> | **Loop Cut** | Adds an edge loop (squeeze or the bar's Confirm to finish). | Edge palette; SF Symbol `square.split.2x1` |
| <img src="icons/sf-square.split.1x2.png" width="32" height="32" alt=""> | **Offset Edge Loop Cut** | Adds two edge loops on each side of an edge loop. | Edge palette; Alternate in the same pie slot; SF Symbol `square.split.1x2` |
| <img src="icons/sf-link.png" width="32" height="32" alt=""> | **Bridge Edge Loops** | Connects two edge loops with faces. | Edge palette; SF Symbol `link` |
| <img src="icons/sf-square.grid.3x3.png" width="32" height="32" alt=""> | **Grid Fill** | Fills a hole with a grid of quads. | Edge palette; Alternate in the same pie slot; SF Symbol `square.grid.3x3` |
| <img src="icons/sf-square.fill.png" width="32" height="32" alt=""> | **Fill Faces** | Fills a closed edge loop with faces. | Edge palette; Alternate in the same pie slot; SF Symbol `square.fill` |
| <img src="icons/sf-arrow.left.and.right.png" width="32" height="32" alt=""> | **Edge Slide** | Slides the selected edges along the surface. | Edge palette; SF Symbol `arrow.left.and.right` |
| <img src="icons/sf-arrow.trianglehead.2.clockwise.rotate.90.png" width="32" height="32" alt=""> | **Rotate Edge** | Turns an edge between its two faces. | Edge palette; Alternate in the same pie slot; SF Symbol `arrow.trianglehead.2.clockwise.rotate.90` |
| <img src="icons/sf-square.grid.2x2.png" width="32" height="32" alt=""> | **Subdivide** | Subdivides the selected edges or faces. | Edge palette; SF Symbol `square.grid.2x2` |
| <img src="icons/sf-square.png" width="32" height="32" alt=""> | **Un-Subdivide** | Reduces the mesh's subdivision. | Edge palette; Alternate in the same pie slot; SF Symbol `square` |
| <img src="icons/sf-circle.dotted.png" width="32" height="32" alt=""> | **Dissolve Edges** | Removes edges and joins their faces. | Edge palette; SF Symbol `circle.dotted` |
| <img src="icons/sf-trash.png" width="32" height="32" alt=""> | **Delete Edges** | Deletes the selected edges. | Edge palette; Alternate in the same pie slot; SF Symbol `trash` |
| <img src="icons/sf-scissors.badge.ellipsis.png" width="32" height="32" alt=""> | **Mark Seam** | Marks the selected edges as UV seams. | Edge palette; Alternate in the same pie slot; SF Symbol `scissors.badge.ellipsis` |
| <img src="icons/sf-triangle.png" width="32" height="32" alt=""> | **Mark Sharp** | Marks the selected edges as sharp. | Edge palette; Alternate in the same pie slot; SF Symbol `triangle` |
| <img src="icons/sf-arrow.up.square.png" width="32" height="32" alt=""> | **Extrude Region** | Extrudes the selection as one region (drag to move it). | Face palette; SF Symbol `arrow.up.square` |
| <img src="icons/sf-arrow.up.square.png" width="32" height="32" alt=""> | **Extrude Along Normals** | Extrudes the faces outward along their normals. | Face palette; Alternate in the same pie slot; SF Symbol `arrow.up.square` |
| <img src="icons/sf-arrow.up.square.png" width="32" height="32" alt=""> | **Extrude Individual** | Extrudes each face on its own. | Face palette; Alternate in the same pie slot; SF Symbol `arrow.up.square` |
| <img src="icons/sf-arrow.up.square.png" width="32" height="32" alt=""> | **Extrude Manifold** | Extrudes and cleans up the surrounding faces. | Face palette; Alternate in the same pie slot; SF Symbol `arrow.up.square` |
| <img src="icons/sf-rectangle.inset.filled.png" width="32" height="32" alt=""> | **Inset Faces** | Insets the selected faces (drag sets the thickness). | Face palette; SF Symbol `rectangle.inset.filled` |
| <img src="icons/sf-asterisk.png" width="32" height="32" alt=""> | **Poke Faces** | Splits each face into a fan around its center. | Face palette; SF Symbol `asterisk` |
| <img src="icons/sf-triangle.png" width="32" height="32" alt=""> | **Triangulate** | Turns faces into triangles. | Face palette; Alternate in the same pie slot; SF Symbol `triangle` |
| <img src="icons/sf-square.png" width="32" height="32" alt=""> | **Tris to Quads** | Joins triangles into quads. | Face palette; Alternate in the same pie slot; SF Symbol `square` |
| <img src="icons/sf-square.stack.3d.down.right.png" width="32" height="32" alt=""> | **Solidify** | Gives the selected faces thickness. | Face palette; SF Symbol `square.stack.3d.down.right` |
| <img src="icons/sf-cube.transparent.png" width="32" height="32" alt=""> | **Wireframe** | Turns faces into a wireframe of struts. | Face palette; Alternate in the same pie slot; SF Symbol `cube.transparent` |
| <img src="icons/sf-circle.dotted.png" width="32" height="32" alt=""> | **Dissolve Faces** | Merges the selected faces into one. | Face palette; SF Symbol `circle.dotted` |
| <img src="icons/sf-trash.png" width="32" height="32" alt=""> | **Delete Faces** | Deletes the selected faces. | Face palette; Alternate in the same pie slot; SF Symbol `trash` |
| <img src="icons/sf-arrow.up.arrow.down.png" width="32" height="32" alt=""> | **Flip Normals** | Flips the direction of the selected faces. | Face palette; SF Symbol `arrow.up.arrow.down` |
| <img src="icons/sf-arrow.clockwise.png" width="32" height="32" alt=""> | **Recalculate Normals** | Makes the normals point consistently outward. | Face palette; Alternate in the same pie slot; SF Symbol `arrow.clockwise` |
| <img src="icons/sf-circle.fill.png" width="32" height="32" alt=""> | **Shade Smooth** | Shades the selection smooth. | Face palette; Alternate in the same pie slot; SF Symbol `circle.fill` |
| <img src="icons/sf-hexagon.png" width="32" height="32" alt=""> | **Shade Flat** | Shades the selection flat. | Face palette; Alternate in the same pie slot; SF Symbol `hexagon` |
| <img src="icons/sf-scissors.png" width="32" height="32" alt=""> | **Knife** | Cuts new edges across faces; squeeze ends the line, squeeze again makes the cut. | Mesh palette; SF Symbol `scissors` |
| <img src="icons/sf-line.diagonal.png" width="32" height="32" alt=""> | **Bisect** | Cuts the mesh along a drawn line, as a plane. | Mesh palette; Alternate in the same pie slot; SF Symbol `line.diagonal` |
| <img src="icons/sf-plus.square.on.square.png" width="32" height="32" alt=""> | **Duplicate** | Duplicates the selection and moves the copy. | Mesh palette; SF Symbol `plus.square.on.square` |
| <img src="icons/sf-square.split.diagonal.png" width="32" height="32" alt=""> | **Separate Selection** | Separates the selection into a new object. | Mesh palette; Alternate in the same pie slot; SF Symbol `square.split.diagonal` |
| <img src="icons/sf-square.split.diagonal.2x2.png" width="32" height="32" alt=""> | **Split** | Splits the selection from the mesh. | Mesh palette; Alternate in the same pie slot; SF Symbol `square.split.diagonal.2x2` |
| <img src="icons/sf-arrow.triangle.2.circlepath.png" width="32" height="32" alt=""> | **Spin** | Spins (lathes) the selection around the cursor. | Mesh palette; SF Symbol `arrow.triangle.2.circlepath` |
| <img src="icons/sf-tornado.png" width="32" height="32" alt=""> | **Screw** | Makes a screw shape from the selection. | Mesh palette; Alternate in the same pie slot; SF Symbol `tornado` |
| <img src="icons/sf-arrow.left.and.right.righttriangle.left.righttriangle.right.png" width="32" height="32" alt=""> | **Symmetrize** | Makes the mesh symmetrical. | Mesh palette; SF Symbol `arrow.left.and.right.righttriangle.left.righttriangle.right` |
| <img src="icons/sf-arrow.left.and.right.righttriangle.left.righttriangle.right.png" width="32" height="32" alt=""> | **Snap to Symmetry** | Snaps vertices to their mirror positions. | Mesh palette; Alternate in the same pie slot; SF Symbol `arrow.left.and.right.righttriangle.left.righttriangle.right` |
| <img src="icons/sf-arrow.triangle.merge.png" width="32" height="32" alt=""> | **Merge by Distance** | Merges vertices that are very close. | Mesh palette; SF Symbol `arrow.triangle.merge` |
| <img src="icons/sf-trash.png" width="32" height="32" alt=""> | **Delete Loose** | Deletes loose vertices and edges. | Mesh palette; Alternate in the same pie slot; SF Symbol `trash` |
| <img src="icons/sf-pencil.and.outline.png" width="32" height="32" alt=""> | **Poly Build** | Builds faces point by point (retopology). | Mesh palette; SF Symbol `pencil.and.outline` |
| <img src="icons/sf-drop.png" width="32" height="32" alt=""> | **Smooth** | Smooths the surface or strokes. | Mesh palette; Alternate in the same pie slot; SF Symbol `drop` |
| <img src="icons/sf-dice.png" width="32" height="32" alt=""> | **Randomize** | Randomizes stroke points. | Mesh palette; Alternate in the same pie slot; SF Symbol `dice` |
| <img src="icons/sf-arrow.down.right.and.arrow.up.left.png" width="32" height="32" alt=""> | **Shrink/Fatten** | Moves vertices along their normals. | Mesh palette; Alternate in the same pie slot; SF Symbol `arrow.down.right.and.arrow.up.left` |
| <img src="icons/sf-rectangle.dashed.png" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | Transform palette; SF Symbol `rectangle.dashed` |
| <img src="icons/sf-circle.dashed.png" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | Transform palette; Alternate in the same pie slot; SF Symbol `circle.dashed` |
| <img src="icons/sf-lasso.png" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | Transform palette; Alternate in the same pie slot; SF Symbol `lasso` |
| <img src="icons/sf-cursorarrow.png" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Transform palette; Alternate in the same pie slot; SF Symbol `cursorarrow` |
| <img src="icons/sf-arrow.up.and.down.and.arrow.left.and.right.png" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Transform palette; SF Symbol `arrow.up.and.down.and.arrow.left.and.right` |
| <img src="icons/sf-arrow.trianglehead.2.clockwise.rotate.90.png" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Transform palette; SF Symbol `arrow.trianglehead.2.clockwise.rotate.90` |
| <img src="icons/sf-arrow.up.left.and.arrow.down.right.png" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Transform palette; SF Symbol `arrow.up.left.and.arrow.down.right` |
| <img src="icons/sf-square.dashed.png" width="32" height="32" alt=""> | **Scale Cage** | Scales the selection inside a box cage. | Transform palette; Alternate in the same pie slot; SF Symbol `square.dashed` |
| <img src="icons/sf-move.3d.png" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Transform palette; SF Symbol `move.3d` |
| <img src="icons/sf-arrow.left.arrow.right.png" width="32" height="32" alt=""> | **Push/Pull** | Pushes or pulls the selection from its center. | Transform palette; SF Symbol `arrow.left.arrow.right` |
| <img src="icons/sf-skew.png" width="32" height="32" alt=""> | **Shear** | Shears (slants) the selection. | Transform palette; Alternate in the same pie slot; SF Symbol `skew` |
| <img src="icons/sf-globe.png" width="32" height="32" alt=""> | **To Sphere** | Rounds the selection toward a sphere. | Transform palette; Alternate in the same pie slot; SF Symbol `globe` |

### Grease Pencil Draw pie

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/sf-pencil.png" width="32" height="32" alt=""> | **Pencil** | Draws pencil-like lines. | Draw palette; SF Symbol `pencil` |
| <img src="icons/sf-pencil.line.png" width="32" height="32" alt=""> | **Pencil Soft** | Draws soft pencil lines. | Draw palette; Alternate in the same pie slot; SF Symbol `pencil.line` |
| <img src="icons/sf-pencil.tip.png" width="32" height="32" alt=""> | **Pen** | Draws even lines. | Draw palette; SF Symbol `pencil.tip` |
| <img src="icons/sf-paintbrush.pointed.png" width="32" height="32" alt=""> | **Ink Pen** | Draws ink-like lines. | Draw palette; SF Symbol `paintbrush.pointed` |
| <img src="icons/sf-paintbrush.pointed.fill.png" width="32" height="32" alt=""> | **Ink Pen Rough** | Draws rough ink lines. | Draw palette; Alternate in the same pie slot; SF Symbol `paintbrush.pointed.fill` |
| <img src="icons/sf-highlighter.png" width="32" height="32" alt=""> | **Marker Bold** | Draws a bold marker line. | Draw palette; SF Symbol `highlighter` |
| <img src="icons/sf-pencil.tip.crop.circle.png" width="32" height="32" alt=""> | **Marker Chisel** | Draws a chisel-tip marker line. | Draw palette; Alternate in the same pie slot; SF Symbol `pencil.tip.crop.circle` |
| <img src="icons/sf-aqi.medium.png" width="32" height="32" alt=""> | **Airbrush** | Paints with a soft, continuous spray that builds up while held. | Draw palette; SF Symbol `aqi.medium` |
| <img src="icons/sf-eraser.png" width="32" height="32" alt=""> | **Eraser Soft** | Erases strokes with a soft edge. | Draw palette; SF Symbol `eraser` |
| <img src="icons/sf-eraser.fill.png" width="32" height="32" alt=""> | **Eraser Hard** | Erases strokes with a hard edge. | Draw palette; Alternate in the same pie slot; SF Symbol `eraser.fill` |
| <img src="icons/sf-eraser.line.dashed.png" width="32" height="32" alt=""> | **Eraser Stroke** | Erases whole strokes it touches. | Draw palette; Alternate in the same pie slot; SF Symbol `eraser.line.dashed` |
| <img src="icons/sf-drop.fill.png" width="32" height="32" alt=""> | **Fill** | Fills a closed area with color. | Fill palette; SF Symbol `drop.fill` |
| <img src="icons/sf-paintpalette.png" width="32" height="32" alt=""> | **Tint** | Tints strokes with color. | Fill palette; SF Symbol `paintpalette` |
| <img src="icons/sf-eyedropper.png" width="32" height="32" alt=""> | **Eyedropper** | Picks a color from the screen. | Fill palette; SF Symbol `eyedropper` |
| <img src="icons/sf-line.diagonal.png" width="32" height="32" alt=""> | **Line** | Draws a straight stroke. | Shapes palette; SF Symbol `line.diagonal` |
| <img src="icons/sf-point.topleft.down.to.point.bottomright.curvepath.png" width="32" height="32" alt=""> | **Polyline** | Draws a polyline stroke. | Shapes palette; Alternate in the same pie slot; SF Symbol `point.topleft.down.to.point.bottomright.curvepath` |
| <img src="icons/sf-rectangle.png" width="32" height="32" alt=""> | **Box** | Draws a rectangle stroke. | Shapes palette; SF Symbol `rectangle` |
| <img src="icons/sf-circle.png" width="32" height="32" alt=""> | **Circle** | Draws a circle stroke. | Shapes palette; SF Symbol `circle` |
| <img src="icons/sf-circle.bottomhalf.filled.png" width="32" height="32" alt=""> | **Arc** | Draws an arc stroke. | Shapes palette; SF Symbol `circle.bottomhalf.filled` |
| <img src="icons/sf-scribble.png" width="32" height="32" alt=""> | **Curve** | Draws a curved stroke. | Shapes palette; Alternate in the same pie slot; SF Symbol `scribble` |
| <img src="icons/sf-scissors.png" width="32" height="32" alt=""> | **Trim** | Trims strokes at their intersections. | Edit palette; SF Symbol `scissors` |
| <img src="icons/sf-scissors.badge.ellipsis.png" width="32" height="32" alt=""> | **Carver** | Cuts shapes (boxes, circles, polylines) into the mesh. | Edit palette; Alternate in the same pie slot; SF Symbol `scissors.badge.ellipsis` |
| <img src="icons/sf-arrow.left.and.right.png" width="32" height="32" alt=""> | **Interpolate** | Makes in-between Grease Pencil frames. | Edit palette; SF Symbol `arrow.left.and.right` |
| <img src="icons/sf-cursorarrow.png" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Edit palette; SF Symbol `cursorarrow` |
| <img src="icons/sf-rectangle.dashed.png" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | Edit palette; Alternate in the same pie slot; SF Symbol `rectangle.dashed` |
| <img src="icons/sf-lasso.png" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | Edit palette; Alternate in the same pie slot; SF Symbol `lasso` |
| <img src="icons/sf-circle.dashed.png" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | Edit palette; Alternate in the same pie slot; SF Symbol `circle.dashed` |

### Grease Pencil Sculpt pie

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/sf-wand.and.rays.png" width="32" height="32" alt=""> | **Smooth** | Smooths the surface or strokes. | Sculpt palette; SF Symbol `wand.and.rays` |
| <img src="icons/sf-lineweight.png" width="32" height="32" alt=""> | **Thickness** | Makes the strokes under the brush thicker or thinner. | Sculpt palette; SF Symbol `lineweight` |
| <img src="icons/sf-circle.lefthalf.filled.png" width="32" height="32" alt=""> | **Strength** | Changes how strong (opaque) the strokes are under the brush. | Sculpt palette; SF Symbol `circle.lefthalf.filled` |
| <img src="icons/sf-dice.png" width="32" height="32" alt=""> | **Randomize** | Randomizes stroke points. | Sculpt palette; SF Symbol `dice` |
| <img src="icons/sf-hand.draw.png" width="32" height="32" alt=""> | **Grab** | Grabs and moves the surface under the brush. | Sculpt palette; SF Symbol `hand.draw` |
| <img src="icons/sf-arrow.up.right.png" width="32" height="32" alt=""> | **Pull** | Pulls strokes. | Sculpt palette; Alternate in the same pie slot; SF Symbol `arrow.up.right` |
| <img src="icons/sf-tornado.png" width="32" height="32" alt=""> | **Twist** | Twists strokes. | Sculpt palette; SF Symbol `tornado` |
| <img src="icons/sf-arrow.down.right.and.arrow.up.left.png" width="32" height="32" alt=""> | **Pinch** | Pinches strokes or the surface together. | Sculpt palette; Alternate in the same pie slot; SF Symbol `arrow.down.right.and.arrow.up.left` |
| <img src="icons/sf-plus.square.on.square.png" width="32" height="32" alt=""> | **Clone** | Paints from another part of the image or another image. | Sculpt palette; SF Symbol `plus.square.on.square` |

### Grease Pencil Weight Paint pie

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/sf-paintbrush.png" width="32" height="32" alt=""> | **Paint** | Paints color onto the mesh. | Weight palette; SF Symbol `paintbrush` |
| <img src="icons/sf-drop.png" width="32" height="32" alt=""> | **Blur** | Softens colors or weights under the brush. | Weight palette; SF Symbol `drop` |
| <img src="icons/sf-equal.circle.png" width="32" height="32" alt=""> | **Average** | Averages the strokes' values under the brush. | Weight palette; SF Symbol `equal.circle` |
| <img src="icons/sf-hand.point.up.left.png" width="32" height="32" alt=""> | **Smear** | Smears colors or strokes. | Weight palette; SF Symbol `hand.point.up.left` |

### Grease Pencil Vertex Paint pie

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/sf-paintbrush.png" width="32" height="32" alt=""> | **Paint** | Paints color onto the mesh. | Vertex palette; SF Symbol `paintbrush` |
| <img src="icons/sf-drop.png" width="32" height="32" alt=""> | **Blur** | Softens colors or weights under the brush. | Vertex palette; SF Symbol `drop` |
| <img src="icons/sf-equal.circle.png" width="32" height="32" alt=""> | **Average** | Averages the strokes' values under the brush. | Vertex palette; SF Symbol `equal.circle` |
| <img src="icons/sf-hand.point.up.left.png" width="32" height="32" alt=""> | **Smear** | Smears colors or strokes. | Vertex palette; SF Symbol `hand.point.up.left` |
| <img src="icons/sf-arrow.triangle.2.circlepath.png" width="32" height="32" alt=""> | **Replace** | Replaces stroke colors. | Vertex palette; SF Symbol `arrow.triangle.2.circlepath` |

### Grease Pencil Edit pie

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/sf-cursorarrow.png" width="32" height="32" alt=""> | **Tweak** | Selects with a tap, moves with a drag (the default select tool). | Select palette; SF Symbol `cursorarrow` |
| <img src="icons/sf-rectangle.dashed.png" width="32" height="32" alt=""> | **Select Box** | Selects with a dragged box. | Select palette; SF Symbol `rectangle.dashed` |
| <img src="icons/sf-lasso.png" width="32" height="32" alt=""> | **Select Lasso** | Selects with a drawn lasso. | Select palette; SF Symbol `lasso` |
| <img src="icons/sf-circle.dashed.png" width="32" height="32" alt=""> | **Select Circle** | Selects with a circle brush. | Select palette; SF Symbol `circle.dashed` |
| <img src="icons/sf-arrow.up.and.down.and.arrow.left.and.right.png" width="32" height="32" alt=""> | **Move** | Moves the selection (with the move gizmo). | Transform palette; SF Symbol `arrow.up.and.down.and.arrow.left.and.right` |
| <img src="icons/sf-arrow.triangle.2.circlepath.png" width="32" height="32" alt=""> | **Rotate** | Rotates the selection (with the rotate gizmo). | Transform palette; SF Symbol `arrow.triangle.2.circlepath` |
| <img src="icons/sf-arrow.up.left.and.arrow.down.right.png" width="32" height="32" alt=""> | **Scale** | Scales the selection (with the scale gizmo). | Transform palette; SF Symbol `arrow.up.left.and.arrow.down.right` |
| <img src="icons/sf-move.3d.png" width="32" height="32" alt=""> | **Transform** | Moves, rotates and scales with one gizmo. | Transform palette; Alternate in the same pie slot; SF Symbol `move.3d` |
| <img src="icons/sf-lineweight.png" width="32" height="32" alt=""> | **Radius** | Changes the stroke's thickness. | Transform palette; SF Symbol `lineweight` |
| <img src="icons/sf-arrow.turn.up.right.png" width="32" height="32" alt=""> | **Bend** | Bends the selection around the 3D cursor. | Transform palette; SF Symbol `arrow.turn.up.right` |
| <img src="icons/sf-skew.png" width="32" height="32" alt=""> | **Shear** | Shears (slants) the selection. | Transform palette; SF Symbol `skew` |
| <img src="icons/sf-circle.circle.png" width="32" height="32" alt=""> | **To Sphere** | Rounds the selection toward a sphere. | Transform palette; Alternate in the same pie slot; SF Symbol `circle.circle` |
| <img src="icons/sf-pencil.tip.png" width="32" height="32" alt=""> | **Pen** | Draws even lines. | Stroke palette; SF Symbol `pencil.tip` |
| <img src="icons/sf-arrow.left.and.right.png" width="32" height="32" alt=""> | **Interpolate** | Makes in-between Grease Pencil frames. | Stroke palette; SF Symbol `arrow.left.and.right` |
| <img src="icons/sf-square.righthalf.filled.png" width="32" height="32" alt=""> | **Gradient** | Paints a gradient. | Stroke palette; SF Symbol `square.righthalf.filled` |

### Top row

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-sharit_mark.svg" width="32" height="32" alt=""> | **-=S=-** | The S menu: Splash Screen, About, Install Application Template, System. | -=S=- icon |
| <img src="icons/sf-doc.badge.plus.png" width="32" height="32" alt=""> | **New** | Starts a new file. | SF Symbol `doc.badge.plus` |
| <img src="icons/sf-folder.png" width="32" height="32" alt=""> | **Open** | Opens a file (Files app picker). | SF Symbol `folder` |
| <img src="icons/svg-sharit_save.svg" width="32" height="32" alt=""> | **Save** | Saves the file (the floppy disk). | -=S=- icon |
| <img src="icons/sf-square.and.arrow.down.png" width="32" height="32" alt=""> | **Import** | Imports a file (the picker reads the type from the file). | SF Symbol `square.and.arrow.down` |
| <img src="icons/sf-square.and.arrow.up.png" width="32" height="32" alt=""> | **Export** | Exports the scene (FBX, OBJ, USD, glTF and more). | SF Symbol `square.and.arrow.up` |
| <img src="icons/sf-ellipsis.png" width="32" height="32" alt=""> | **Menus** | File, Edit, Render, Window and Help (plus Puck Size, Reports, Statistics). | SF Symbol `ellipsis` |
| <img src="icons/svg-workspace.svg" width="32" height="32" alt=""> | **Workspace** | Switches workspace (Layout, Modeling, Sculpting, ...). | Blender icon |
| <img src="icons/sf-gamecontroller.png" width="32" height="32" alt=""> | **Game controller** | Shows when a game controller is connected; tap for its status and mapping. | SF Symbol `gamecontroller` |
| <img src="icons/sf-hand.point.down.png" width="32" height="32" alt=""> | **Touch mode** | The top row's mode button in Touch mode (a hand): fingers do the work. Tap it with the Apple Pencil to switch to Pencil mode. <mark>A small pencil beside the hand shows the Apple Pencil's battery (1.06).</mark> | SF Symbol `hand.point.down` |
| <img src="icons/sf-applepencil.png" width="32" height="32" alt=""> | **Pencil mode** | The mode button in Pencil mode (the Apple Pencil): the Pencil works and fingers navigate. Tap it to go back to Touch mode. <mark>Its fill shows the Apple Pencil's battery (1.06).</mark> | SF Symbol `applepencil` |
| <img src="icons/svg-scene_data.svg" width="32" height="32" alt=""> | **Scene** | Scene and view layer switch. | Blender icon |
| <img src="icons/sf-camera.png" width="32" height="32" alt=""> | **Render** | Render: Render Image, Render Animation, View Render. | SF Symbol `camera` |
| <img src="icons/sf-questionmark.circle.png" width="32" height="32" alt=""> | **Help** | Help: the -=S=- Guide, the Blender Manual, the -=S=- website, the -=S=- Discord, Report a Bug. | SF Symbol `questionmark.circle` |
| <img src="icons/sf-gearshape.png" width="32" height="32" alt=""> | **Preferences** | Opens Preferences. | SF Symbol `gearshape` |

### Mode row

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-object_datamode.svg" width="32" height="32" alt=""> | **Mode: Object** | Switches to Object Mode. | Blender icon |
| <img src="icons/svg-editmode_hlt.svg" width="32" height="32" alt=""> | **Mode: Edit** | Switches to Edit Mode. | Blender icon |
| <img src="icons/svg-sculptmode_hlt.svg" width="32" height="32" alt=""> | **Mode: Sculpt** | Switches to Sculpt Mode. | Blender icon |
| <img src="icons/svg-vpaint_hlt.svg" width="32" height="32" alt=""> | **Mode: Vertex Paint** | Switches to Vertex Paint. | Blender icon |
| <img src="icons/svg-wpaint_hlt.svg" width="32" height="32" alt=""> | **Mode: Weight Paint** | Switches to Weight Paint. | Blender icon |
| <img src="icons/svg-tpaint_hlt.svg" width="32" height="32" alt=""> | **Mode: Texture Paint** | Switches to Texture Paint. | Blender icon |
| <img src="icons/svg-particlemode.svg" width="32" height="32" alt=""> | **Mode: Particle Edit** | Switches to Particle Edit. | Blender icon |
| <img src="icons/svg-pose_hlt.svg" width="32" height="32" alt=""> | **Mode: Pose** | Switches to Pose Mode. | Blender icon |
| <img src="icons/sf-ellipsis.png" width="32" height="32" alt=""> | **Editor menus** | The editor's menus (View, Select, Add, Object, ...) behind a More button. | SF Symbol `ellipsis` |
| <img src="icons/sf-arrow.down.right.and.arrow.up.left.png" width="32" height="32" alt=""> | **Exit Full Screen** | Leaves the full-screen editor. | SF Symbol `arrow.down.right.and.arrow.up.left` |
| <img src="icons/svg-snap_off.svg" width="32" height="32" alt=""> | **Snap** | Turns snapping on or off; hold for what it snaps to. | Blender icon |
| <img src="icons/svg-prop_off.svg" width="32" height="32" alt=""> | **Proportional Editing** | Turns proportional editing on or off; hold for the falloff. | Blender icon |
| <img src="icons/sf-eye.png" width="32" height="32" alt=""> | **Selectability & Visibility** | Which object types can be seen and selected. | SF Symbol `eye` |
| <img src="icons/svg-gizmo.svg" width="32" height="32" alt=""> | **Gizmos** | Turns the viewport's gizmos on or off; hold for options. | Blender icon |
| <img src="icons/svg-overlay.svg" width="32" height="32" alt=""> | **Overlays** | Turns overlays on or off; hold for options. | Blender icon |
| <img src="icons/svg-editmode_hlt.svg" width="32" height="32" alt=""> | **Mode Overlays** | Overlays for the current mode. | Blender icon |
| <img src="icons/svg-xray.svg" width="32" height="32" alt=""> | **X-Ray** | Turns X-Ray on or off (see and select through the mesh). | Blender icon |
| <img src="icons/sf-cube.png" width="32" height="32" alt=""> | **Shading: Wireframe** | Wireframe shading. | SF Symbol `cube` |
| <img src="icons/sf-cube.fill.png" width="32" height="32" alt=""> | **Shading: Solid** | Solid shading. | SF Symbol `cube.fill` |
| <img src="icons/sf-circle.lefthalf.filled.png" width="32" height="32" alt=""> | **Shading: Material Preview** | Material Preview shading. | SF Symbol `circle.lefthalf.filled` |
| <img src="icons/sf-sun.max.fill.png" width="32" height="32" alt=""> | **Shading: Rendered** | Rendered shading (EEVEE or Cycles). | SF Symbol `sun.max.fill` |
| <img src="icons/sf-slider.horizontal.3.png" width="32" height="32" alt=""> | **Mode Options** | The mode's options. | SF Symbol `slider.horizontal.3` |

### The toolbar on the right

| Icon | Name | What it does | Notes |
|---|---|---|---|
| <img src="icons/svg-mod_mirror.svg" width="32" height="32" alt=""> | **Symmetry** | A tap switches the mirror on or off; a hold opens X, Y, Z and its options. | Sculpt Mode only; Blender icon |
| <img src="icons/sf-divide.png" width="32" height="32" alt=""> | **Subdivision** | Divide: multiresolution levels (subdivide, unsubdivide, rebuild). | Sculpt Mode only; SF Symbol `divide` |
| <img src="icons/svg-outliner.svg" width="32" height="32" alt=""> | **Outliner** | Opens or closes the Outliner, a pane in the column on the right. | Blender icon |
| <img src="icons/svg-properties.svg" width="32" height="32" alt=""> | **Properties** | Opens or closes Properties, in the same column. | Blender icon |
| <img src="icons/own-n_panel.svg" width="32" height="32" alt=""> | **N Panel** | <mark>Opens or closes the main editor's sidebar (the N key does the same). Dimmed when that editor has none (1.06).</mark> | -=S=- icon |
| <img src="icons/sf-plus.png" width="32" height="32" alt=""> | **Add-ons** | <mark>Opens or closes the list of the add-ons that have panels in the main editor's sidebar (1.06).</mark> | SF Symbol `plus` |
| <img src="icons/own-drawer.svg" width="32" height="32" alt=""> | **Drawer** | <mark>Opens or closes the drawer. It always opens: with the editor you last had in one, or the Timeline (1.06).</mark> | -=S=- icon |
