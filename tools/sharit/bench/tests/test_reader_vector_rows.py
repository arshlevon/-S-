"""-=S=- (interface, 12-22, the user's "Properties-like grouped X/Y/Z rows") The layout reader folds
an array property Blender draws one number button per component (`col.prop(ob, "location")`)
into one row of the whole array, as Properties shows it: one grouped field of X, Y and Z under
the property's name, 44 pt an axis (`SKFieldStack`), with no label row of its own above it and
no rows named X, Y and Z. Only a run of every component of one array property, in order, is
folded, with the label right before it when that label names the property: its RNA name,
Blender's own array label right above the first component, or a split layout's "Location X".
Anything else stays as read (Blender's manual, Interface > Buttons > Fields: a vector is edited
as one group of fields, each axis its own number field).

Tested with Blender's own N Panel (Item's Transform, View's 3D Cursor) and the test's own add-on:
two panels, a column vector under its RNA name and under a name of its own, a split layout, and
one component alone, which stays a field of its own. (The bundled add-ons draw no vector in the
3D view's sidebar on the iPad: VR Scene Inspection's Landmarks would, but it registers only with
OpenXR, which the iPad's build has not.)"""
import time

import test_addon_sidebar as sidebar
import test_sidebar_addons_list as al
import workspace_steps as steps

AXES = ("X", "Y", "Z")
PITCH = 44.0  # (One axis row: Properties' grouped field, 44 pt to a touch.)

MODULE = "sharit_test_vector_rows"
NAME = "SHARiT Test Vector Rows"
ADDON_SOURCE = '''
bl_info = {"name": %r, "blender": (5, 0, 0), "category": "3D View"}
import bpy


class VIEW3D_PT_sharit_test_vectors_column(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "SHARiT Vectors"
    bl_label = "SHARiT Vector Column"

    def draw(self, context):
        ob = context.object
        col = self.layout.column()
        col.prop(ob, "location")
        col.prop(ob, "delta_scale", text="Size")
        row = self.layout.row()
        row.prop(ob, "delta_location", index=0, text="Only X")
        # (Single components side by side, as add-ons write them: every one, in order, then two.)
        row = self.layout.row()
        for i in range(3):
            row.prop(ob, "delta_rotation_euler", index=i, text="")
        row = self.layout.row()
        row.prop(ob, "scale", index=0, text="A")
        row.prop(ob, "scale", index=2, text="C")
        # (Four components: a quaternion, W, X, Y and Z.)
        self.layout.column().prop(ob, "rotation_quaternion", text="Quat")
        # (Every component, in order, each named by the panel: no axes, so no fold, 12-23.)
        col = self.layout.column()
        for i, n in enumerate(("Red", "Green", "Blue", "Alpha")):
            col.prop(ob, "color", index=i, text=n)


class VIEW3D_PT_sharit_test_vectors_split(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "SHARiT Vectors"
    bl_label = "SHARiT Vector Split"

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(context.object, "rotation_euler", text="Turn")


def register():
    bpy.utils.register_class(VIEW3D_PT_sharit_test_vectors_column)
    bpy.utils.register_class(VIEW3D_PT_sharit_test_vectors_split)


def unregister():
    bpy.utils.unregister_class(VIEW3D_PT_sharit_test_vectors_split)
    bpy.utils.unregister_class(VIEW3D_PT_sharit_test_vectors_column)
''' % NAME

ENABLE = ("import addon_utils, os\n"
          "_d = bpy.utils.user_resource('SCRIPTS', path='addons', create=True)\n"
          "open(os.path.join(_d, %r), 'w').write(%r)\n"
          "addon_utils.modules_refresh()\n"
          "addon_utils.enable(%r, default_set=True)\n"
          "result = %r in {a.module for a in bpy.context.preferences.addons}\n"
          % (MODULE + ".py", ADDON_SOURCE, MODULE, MODULE))
REMOVE = ("import addon_utils, os\n"
          "addon_utils.disable(%r, default_set=True)\n"
          "_p = os.path.join(bpy.utils.user_resource('SCRIPTS', path='addons'), %r)\n"
          "if os.path.exists(_p):\n    os.remove(_p)\n"
          "result = 1\n" % (MODULE, MODULE + ".py"))

def _fields(b, pane):
    return b.find(inside=b.one(ident=pane), cls="SKNumberField", shown=False)


def _labels(b, pane):
    return [v.text for v in b.find(inside=b.one(ident=pane), cls="UILabel", shown=False)]


def _grouped(b, pane, name, axes=AXES, named=True):
    """The grouped field of `name`: its axes' fields, one under the other, 44 pt apart, in one
    `SKFieldStack`; and no label row of the property's own ("Location:"). `named`: the row says
    the name (a vector drawn with no name of its own says none, its fields the property's)."""
    fields = {v.get("l"): v for v in _fields(b, pane)}
    want = ["%s %s" % (name, a) for a in axes]
    missing = [w for w in want if w not in fields]
    assert not missing, ("%s is not one grouped field" % name, missing, sorted(fields))
    axes = [fields[w] for w in want]
    for upper, lower in zip(axes, axes[1:]):
        assert abs(lower.frame[1] - upper.frame[1] - PITCH) < 1.0, \
            ("%s's axes are not 44 pt apart" % name, upper.frame, lower.frame)
        assert abs(lower.frame[0] - upper.frame[0]) < 0.5, ("%s's axes not in one column" % name)
    stacks = [s for s in b.find(inside=b.one(ident=pane), cls="SKFieldStack", shown=False)
              if s.frame[1] <= axes[0].frame[1] + 0.5 and
              s.frame[1] + s.frame[3] >= axes[-1].frame[1] + axes[-1].frame[3] - 0.5]
    assert stacks, "%s's axes are not one grouped field (SKFieldStack)" % name
    labels = _labels(b, pane)
    assert name + ":" not in labels, ("a label row of %s's own" % name, labels)
    if named:
        assert name in labels, ("%s's row has no name" % name, labels)


def _start_npanel(b, tab):
    b.reset()
    b.py(sidebar.HIDE)
    steps.open_pane(b, steps.NPANEL)
    found = b.find(text=tab, cls="SKTabButton", inside=b.one(ident=steps.NPANEL_PANE))
    assert found, "no %s tab" % tab
    b.tap(found[0], settle=1.2)


def test_items_transform_is_grouped_fields_as_in_properties(b):
    """The N Panel's Item, Transform: Location, Rotation and Scale each one grouped field of X, Y
    and Z under its name (Blender's "Location:" label row and its X, Y, Z rows before)."""
    _start_npanel(b, "Item")
    try:
        for name in ("Location", "Rotation", "Scale"):
            _grouped(b, steps.NPANEL_PANE, name)
        # (Dimensions stays as read: no array property, Blender draws three numbers of its own,
        # `uiDefButV` on a copy, so the reader has no array to fold.)
    finally:
        steps.close_pane(b, steps.NPANEL)
        b.py(sidebar.HIDE)


def test_views_3d_cursor_is_grouped_fields(b):
    """The N Panel's View, 3D Cursor: its Location and Rotation each one grouped field."""
    _start_npanel(b, "View")
    try:
        for name in ("Location", "Rotation"):
            _grouped(b, steps.NPANEL_PANE, name)
    finally:
        steps.close_pane(b, steps.NPANEL)
        b.py(sidebar.HIDE)


def test_an_add_ons_vectors_fold_and_a_lone_component_stays(b):
    """The test's add-on: a column vector under its RNA name ("Location") and under a name of its
    own ("Size", Blender's label above it), a split layout's ("Turn X", "Y", "Z"), a quaternion's
    four (W, X, Y, Z) and a row of every component side by side, each one grouped field; one
    component drawn alone ("Only X") and a row of two of scale's three stay fields of their own."""
    b.reset()
    b.py(sidebar.HIDE)
    assert b.py(ENABLE) is True
    try:
        al.open_row(b, NAME)
        time.sleep(1.0)
        for name in ("Location", "Size", "Turn"):
            _grouped(b, steps.ADDONS_PANE, name)
        _grouped(b, steps.ADDONS_PANE, "Quat", axes=("W", "X", "Y", "Z"))
        # (The row of every component, in order, folds; with no name of its own it says none and
        # its fields say the property's.)
        delta = [v.get("l") for v in _fields(b, steps.ADDONS_PANE)
                 if (v.get("l") or "").startswith("Delta Rotation")]
        assert len(delta) == 3, ("the row of delta rotation's components", delta)
        _grouped(b, steps.ADDONS_PANE, delta[0][:-2], named=False)
        # (A row of two of scale's components is no run: each stays a field of its own.)
        fields = _fields(b, steps.ADDONS_PANE)
        for lone in ("A", "C"):
            assert [v for v in fields if v.get("l") == lone], ("%s alone" % lone,
                                                               [v.get("l") for v in fields])
        # (A run the panel names element by element keeps those names, each a field of its own.)
        for n in ("Red", "Green", "Blue", "Alpha"):
            assert [v for v in fields if v.get("l") == n], ("%s kept its name" % n,
                                                            [v.get("l") for v in fields])
        alone = [v for v in _fields(b, steps.ADDONS_PANE) if v.get("l") == "Only X"]
        assert len(alone) == 1, ("the lone component", [v.get("l") for v in
                                                         _fields(b, steps.ADDONS_PANE)])
        stacks = b.find(inside=b.one(ident=steps.ADDONS_PANE), cls="SKFieldStack", shown=False)
        f = alone[0].frame
        assert not [s for s in stacks if s.frame[1] <= f[1] and
                    s.frame[1] + s.frame[3] >= f[1] + f[3]], "the lone component was grouped"
    finally:
        if steps.pane_shown(b, steps.ADDONS):
            steps.close_pane(b, steps.ADDONS)
        b.py(REMOVE)
        b.py(sidebar.HIDE)


def test_the_graph_editors_active_keyframe_keeps_blenders_labels(b):
    """-=S=- (interface, 12-23) The Graph Editor's Active Keyframe (`graph_buttons.cc`) labels
    each element of the key's `co_ui` itself, "Key Frame" and "Value", and each handle's "Frame"
    and "Value". They stay fields of their own under those labels. The landed grouping drew the
    key as one "X / Y" field, and the "Value" field was gone."""
    import test_area_sidebar as tas
    import test_drawer_regions as dr
    b.reset()
    b.py("_o = bpy.data.objects['Cube']\n_o.keyframe_insert('location', frame=1)\n"
         "_o.location.x = 2\n_o.keyframe_insert('location', frame=20)\nresult = 1")
    dr._drawer(b, "FCURVES")
    time.sleep(0.8)
    side = tas._open(b, "F-Curve")
    b.wait_for(text="Active Keyframe", cls="SKSectionHeader", inside=side, shown=False)
    fields = b.find(inside=side, cls="SKNumberField", shown=False)
    names = [v.get("l") for v in fields]
    for n in ("Key Frame", "Value"):
        assert n in names, ("%s is not one of the key's fields" % n, names)
    assert names.count("Value") >= 3 and names.count("Frame") >= 2, \
        ("the handles' Frame and Value", names)
    for axis in ("X", "Y"):
        assert axis not in names, ("the key drawn as an axis %s" % axis, names)

