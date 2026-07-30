"""Maya PBR Wrangler.

A small Maya plugin inspired by Blender's Node Wrangler PBR setup workflow.
Select an object, choose PBR texture files, and the tool creates or updates an
Arnold aiStandardSurface material using the maps it can identify.
"""

from __future__ import annotations

from contextlib import contextmanager
import os
import re

import maya.cmds as cmds
import maya.mel as mel


PLUGIN_NAME = "Maya PBR Wrangler"
PLUGIN_VERSION = "1.1.0"
WINDOW_NAME = "mayaPbrWranglerWindow"
WINDOW_WIDTH = 430

COLORS = {
    "background": (0.105, 0.118, 0.133),
    "panel": (0.145, 0.16, 0.18),
    "panel_alt": (0.18, 0.20, 0.22),
    "accent": (0.05, 0.55, 0.72),
    "secondary": (0.24, 0.27, 0.30),
    "disabled": (0.16, 0.17, 0.18),
}

_UI = {}
_LAST_TEXTURE_DIRECTORY = None


MAP_RULES = {
    "displacement": {
        "label": "Displacement",
        "socket": "Displacement",
        "tags": "disp displacement height",
        "colorspace": "Raw",
    },
    "base_color": {
        "label": "Base Color",
        "socket": "Base Color",
        "tags": "base basecolor diffuse diff albedo color col",
        "colorspace": "sRGB",
    },
    "subsurface_color": {
        "label": "Subsurface Color",
        "socket": "Subsurface Color",
        "tags": "sss subsurface",
        "colorspace": "sRGB",
    },
    "metallic": {
        "label": "Metallic",
        "socket": "Metallic",
        "tags": "metallic metalness metal mtl",
        "colorspace": "Raw",
    },
    "specular": {
        "label": "Specular",
        "socket": "Specular",
        "tags": "specular spec spc",
        "colorspace": "Raw",
    },
    "roughness": {
        "label": "Roughness",
        "socket": "Roughness",
        "tags": "rough roughness rgh",
        "colorspace": "Raw",
    },
    "gloss": {
        "label": "Gloss",
        "socket": "Roughness",
        "tags": "gloss glossy glossiness",
        "colorspace": "Raw",
        "invert_to": "roughness",
    },
    "normal": {
        "label": "Normal",
        "socket": "Normal",
        "tags": "normal nor nrm nrml norm",
        "colorspace": "Raw",
    },
    "bump": {
        "label": "Bump",
        "socket": "Normal",
        "tags": "bump bmp",
        "colorspace": "Raw",
    },
    "transmission": {
        "label": "Transmission",
        "socket": "Transmission",
        "tags": "transmission transparency",
        "colorspace": "Raw",
    },
    "emission": {
        "label": "Emission",
        "socket": "Emission",
        "tags": "emission emissive emit",
        "colorspace": "sRGB",
    },
    "alpha": {
        "label": "Alpha",
        "socket": "Alpha",
        "tags": "alpha opacity",
        "colorspace": "Raw",
    },
    "ambient_occlusion": {
        "label": "Ambient Occlusion",
        "socket": "Ambient Occlusion",
        "tags": "ao ambient occlusion",
        "colorspace": "Raw",
    },
}

NODE_WRANGLER_MATCH_ORDER = (
    "displacement",
    "base_color",
    "subsurface_color",
    "metallic",
    "specular",
    "roughness",
    "gloss",
    "normal",
    "bump",
    "transmission",
    "emission",
    "alpha",
    "ambient_occlusion",
)


def initializePlugin(plugin):
    """Maya plugin entry point."""
    del plugin
    cmds.evalDeferred(show)


def uninitializePlugin(plugin):
    """Maya plugin exit point."""
    del plugin
    if cmds.window(WINDOW_NAME, exists=True):
        cmds.deleteUI(WINDOW_NAME)


def show():
    """Show the tool window."""
    if cmds.window(WINDOW_NAME, exists=True):
        cmds.deleteUI(WINDOW_NAME)

    _UI.clear()
    window = cmds.window(
        WINDOW_NAME,
        title="{0}  ·  v{1}".format(PLUGIN_NAME, PLUGIN_VERSION),
        sizeable=False,
        widthHeight=(WINDOW_WIDTH, 440),
        backgroundColor=COLORS["background"],
    )

    root = cmds.columnLayout(
        adjustableColumn=True,
        rowSpacing=0,
        columnAttach=("both", 0),
        backgroundColor=COLORS["background"],
    )

    _build_header()
    _build_selection_panel()
    _build_action_panel()
    _build_supported_maps_panel()

    cmds.setParent(root)
    cmds.separator(height=10, style="none")
    cmds.text(
        label="Arnold  ·  aiStandardSurface  ·  Un solo paso, un solo Undo",
        align="center",
        height=22,
        font="smallPlainLabelFont",
    )

    cmds.scriptJob(event=("SelectionChanged", _refresh_selection_ui), parent=window)
    cmds.showWindow(window)
    _refresh_selection_ui()


def _build_header():
    cmds.frameLayout(
        labelVisible=False,
        borderVisible=False,
        marginWidth=18,
        marginHeight=15,
        backgroundColor=COLORS["panel"],
    )
    cmds.columnLayout(adjustableColumn=True, rowSpacing=3)
    cmds.text(
        label="MAYA  PBR WRANGLER",
        align="left",
        height=28,
        font="boldLabelFont",
    )
    cmds.text(
        label="Creá redes PBR para Arnold con la velocidad de Node Wrangler.",
        align="left",
        height=20,
        font="smallPlainLabelFont",
    )
    cmds.setParent("..")
    cmds.setParent("..")


def _build_selection_panel():
    cmds.separator(height=10, style="none")
    cmds.frameLayout(
        labelVisible=False,
        borderVisible=False,
        marginWidth=14,
        marginHeight=11,
        backgroundColor=COLORS["panel_alt"],
    )
    cmds.columnLayout(adjustableColumn=True, rowSpacing=4)
    cmds.text(
        label="SELECCIÓN",
        align="left",
        height=18,
        font="smallBoldLabelFont",
    )
    _UI["selection_title"] = cmds.text(
        label="Ningún mesh seleccionado",
        align="left",
        height=22,
        font="boldLabelFont",
    )
    _UI["selection_detail"] = cmds.text(
        label="Seleccioná uno o más objetos para comenzar.",
        align="left",
        height=20,
        font="smallPlainLabelFont",
    )
    cmds.setParent("..")
    cmds.setParent("..")


def _build_action_panel():
    cmds.separator(height=10, style="none")
    cmds.frameLayout(
        labelVisible=False,
        borderVisible=False,
        marginWidth=14,
        marginHeight=12,
        backgroundColor=COLORS["panel"],
    )
    cmds.columnLayout(adjustableColumn=True, rowSpacing=8)
    cmds.text(
        label="ELEGÍ UNA ACCIÓN",
        align="left",
        height=18,
        font="smallBoldLabelFont",
    )
    _UI["create_button"] = cmds.iconTextButton(
        style="textOnly",
        label="CREAR MATERIAL + CONECTAR TEXTURAS",
        height=44,
        backgroundColor=COLORS["accent"],
        annotation="Crea un aiStandardSurface, conecta los mapas detectados y lo asigna a la selección.",
        command=lambda *_: create_material_from_selected_textures(),
    )
    _UI["update_button"] = cmds.iconTextButton(
        style="textOnly",
        label="ACTUALIZAR MATERIAL EXISTENTE",
        height=38,
        backgroundColor=COLORS["secondary"],
        annotation="Conecta o reemplaza mapas en el material Arnold del primer objeto seleccionado.",
        command=lambda *_: update_existing_material_from_selected_textures(),
    )
    cmds.text(
        label="Después del clic, seleccioná todos los mapas del set en el explorador.",
        align="left",
        wordWrap=True,
        height=30,
        font="smallPlainLabelFont",
    )
    cmds.setParent("..")
    cmds.setParent("..")


def _build_supported_maps_panel():
    cmds.separator(height=10, style="none")
    cmds.frameLayout(
        label="  MAPAS COMPATIBLES",
        collapsable=True,
        collapse=True,
        borderVisible=True,
        marginWidth=12,
        marginHeight=8,
        backgroundColor=COLORS["panel"],
    )
    cmds.text(
        label=(
            "Base Color  ·  AO  ·  Roughness  ·  Gloss  ·  Metallic  ·  Specular\n"
            "Normal  ·  Bump  ·  Height / Displacement  ·  Transmission\n"
            "Emission  ·  Alpha / Opacity  ·  Subsurface Color"
        ),
        align="left",
        wordWrap=True,
        height=54,
        font="smallPlainLabelFont",
    )
    cmds.setParent("..")


def _refresh_selection_ui(*_):
    """Keep selection feedback and action availability in sync with Maya."""
    selection = _selected_mesh_transforms()
    create_enabled = bool(selection)
    update_enabled = False

    if selection:
        count = len(selection)
        label = "1 mesh listo" if count == 1 else "{0} meshes listos".format(count)
        short_names = [_short_node_name(node) for node in selection[:3]]
        detail = ", ".join(short_names)
        if count > 3:
            detail += "  +{0} más".format(count - 3)

        material, _ = _material_from_object(selection[0])
        if material and _is_supported_material(material):
            detail += "  ·  Material: {0}".format(_short_node_name(material))
            update_enabled = True
        elif material:
            detail += "  ·  Material no compatible"
        else:
            detail += "  ·  Sin material Arnold"
    else:
        label = "Ningún mesh seleccionado"
        detail = "Seleccioná uno o más objetos para comenzar."

    if _ui_control_exists(_UI.get("selection_title")):
        cmds.text(_UI["selection_title"], edit=True, label=label)
    if _ui_control_exists(_UI.get("selection_detail")):
        cmds.text(_UI["selection_detail"], edit=True, label=detail)
    if _ui_control_exists(_UI.get("create_button")):
        cmds.iconTextButton(
            _UI["create_button"],
            edit=True,
            enable=create_enabled,
            backgroundColor=COLORS["accent"] if create_enabled else COLORS["disabled"],
        )
    if _ui_control_exists(_UI.get("update_button")):
        cmds.iconTextButton(
            _UI["update_button"],
            edit=True,
            enable=update_enabled,
            backgroundColor=COLORS["secondary"] if update_enabled else COLORS["disabled"],
        )


def _ui_control_exists(control):
    return bool(control and cmds.control(control, exists=True))


def create_material_from_selected_textures():
    selection = _selected_mesh_transforms()
    if not selection:
        _warn("Seleccioná al menos un objeto mesh antes de crear el material.")
        return

    if not _ensure_mtoa_loaded():
        return

    texture_paths = _pick_texture_files()
    if not texture_paths:
        return

    maps = _classify_texture_paths(texture_paths)
    if not maps:
        _warn("No pude reconocer ningún mapa por nombre de archivo.")
        return

    try:
        with _undo_chunk("Create PBR material"):
            material, shading_group = _create_ai_standard_surface(selection[0])
            _connect_maps_to_material(material, shading_group, maps)
            cmds.sets(selection, edit=True, forceElement=shading_group)
    except RuntimeError as error:
        _warn("No se pudo crear el material: {0}".format(error))
        return

    _success(
        "Material {0} creado · {1}".format(
            _short_node_name(material),
            _map_summary(maps),
        )
    )
    _refresh_selection_ui()


def update_existing_material_from_selected_textures():
    selection = _selected_mesh_transforms()
    if not selection:
        _warn("Seleccioná un objeto mesh con material asignado.")
        return

    material, shading_group = _material_from_object(selection[0])
    if not material or not shading_group:
        _warn("El objeto seleccionado no tiene un material compatible asignado.")
        return
    if not _is_supported_material(material):
        _warn("El material debe ser aiStandardSurface o standardSurface.")
        return

    texture_paths = _pick_texture_files()
    if not texture_paths:
        return

    maps = _classify_texture_paths(texture_paths)
    if not maps:
        _warn("No pude reconocer ningún mapa por nombre de archivo.")
        return

    try:
        with _undo_chunk("Update PBR material"):
            _connect_maps_to_material(material, shading_group, maps)
    except RuntimeError as error:
        _warn("No se pudo actualizar el material: {0}".format(error))
        return

    _success(
        "Material {0} actualizado · {1}".format(
            _short_node_name(material),
            _map_summary(maps),
        )
    )


def _selected_mesh_transforms():
    transforms = []
    for item in cmds.ls(selection=True, long=True) or []:
        if cmds.nodeType(item) == "mesh":
            parent = cmds.listRelatives(item, parent=True, fullPath=True) or []
            transforms.extend(parent)
        elif cmds.listRelatives(item, shapes=True, type="mesh", fullPath=True):
            transforms.append(item)
    return list(dict.fromkeys(transforms))


def _pick_texture_files():
    global _LAST_TEXTURE_DIRECTORY

    filters = "Image Files (*.exr *.tx *.tif *.tiff *.png *.jpg *.jpeg *.tga *.bmp);;All Files (*.*)"
    dialog_options = {
        "caption": "Seleccioná todos los mapas del set PBR",
        "fileMode": 4,
        "fileFilter": filters,
        "okCaption": "Conectar texturas",
    }
    if _LAST_TEXTURE_DIRECTORY and os.path.isdir(_LAST_TEXTURE_DIRECTORY):
        dialog_options["startingDirectory"] = _LAST_TEXTURE_DIRECTORY

    paths = cmds.fileDialog2(**dialog_options) or []
    if paths:
        _LAST_TEXTURE_DIRECTORY = os.path.dirname(paths[0])
    return paths


def _create_ai_standard_surface(transform=None):
    material_name = "PBR_Arnold_MAT"
    if transform:
        material_name = "{0}_PBR_MAT".format(_safe_node_name(_short_node_name(transform)))

    material = cmds.shadingNode("aiStandardSurface", asShader=True, name=material_name)
    shading_group = cmds.sets(
        renderable=True,
        noSurfaceShader=True,
        empty=True,
        name="{0}SG".format(material),
    )
    cmds.connectAttr("{0}.outColor".format(material), "{0}.surfaceShader".format(shading_group), force=True)
    return material, shading_group


def _material_from_object(transform):
    shapes = cmds.listRelatives(transform, shapes=True, fullPath=True, type="mesh") or []
    shading_groups = []
    for shape in shapes:
        shading_groups.extend(cmds.listConnections(shape, type="shadingEngine") or [])
    if not shading_groups:
        return None, None

    candidates = []
    for shading_group in list(dict.fromkeys(shading_groups)):
        materials = cmds.listConnections(
            "{0}.surfaceShader".format(shading_group),
            source=True,
            destination=False,
        ) or []
        for material in materials:
            candidates.append((material, shading_group))

    for material, shading_group in candidates:
        if _is_supported_material(material):
            return material, shading_group
    return candidates[0] if candidates else (None, None)


def _connect_maps_to_material(material, shading_group, maps):
    if "base_color" in maps:
        color_output = _file_out_color(maps["base_color"], "baseColor")
        if "ambient_occlusion" in maps:
            ao_output = _file_out_alpha(maps["ambient_occlusion"], "ao")
            multiply = cmds.shadingNode("multiplyDivide", asUtility=True, name="{0}_AO_multiply".format(material))
            cmds.setAttr("{0}.operation".format(multiply), 1)
            cmds.connectAttr(color_output, "{0}.input1".format(multiply), force=True)
            cmds.connectAttr(ao_output, "{0}.input2X".format(multiply), force=True)
            cmds.connectAttr(ao_output, "{0}.input2Y".format(multiply), force=True)
            cmds.connectAttr(ao_output, "{0}.input2Z".format(multiply), force=True)
            _connect_attr("{0}.output".format(multiply), material, ("baseColor", "color"))
        else:
            _connect_attr(color_output, material, ("baseColor", "color"))

    if "roughness" in maps:
        _connect_attr(_file_out_alpha(maps["roughness"], "roughness"), material, ("specularRoughness", "roughness"))

    elif "gloss" in maps:
        reverse = cmds.shadingNode("reverse", asUtility=True, name="{0}_gloss_to_roughness".format(material))
        cmds.connectAttr(_file_out_alpha(maps["gloss"], "gloss"), "{0}.inputX".format(reverse), force=True)
        _connect_attr("{0}.outputX".format(reverse), material, ("specularRoughness", "roughness"))

    if "metallic" in maps:
        _connect_attr(_file_out_alpha(maps["metallic"], "metallic"), material, ("metalness", "metallic"))

    if "specular" in maps:
        _connect_attr(_file_out_alpha(maps["specular"], "specular"), material, ("specular", "specularWeight"))

    if "subsurface_color" in maps:
        _connect_attr(_file_out_color(maps["subsurface_color"], "subsurface"), material, ("subsurfaceColor",))

    if "transmission" in maps:
        _connect_attr(_file_out_alpha(maps["transmission"], "transmission"), material, ("transmission", "transmissionWeight"))

    if "normal" in maps:
        bump = cmds.shadingNode("bump2d", asUtility=True, name="{0}_normal".format(material))
        cmds.setAttr("{0}.bumpInterp".format(bump), 1)
        cmds.setAttr("{0}.bumpDepth".format(bump), 1.0)
        cmds.connectAttr(_file_out_alpha(maps["normal"], "normal"), "{0}.bumpValue".format(bump), force=True)
        _connect_attr("{0}.outNormal".format(bump), material, ("normalCamera",))

    if "bump" in maps and "normal" not in maps:
        bump = cmds.shadingNode("bump2d", asUtility=True, name="{0}_bump".format(material))
        cmds.setAttr("{0}.bumpInterp".format(bump), 0)
        cmds.setAttr("{0}.bumpDepth".format(bump), 0.1)
        cmds.connectAttr(_file_out_alpha(maps["bump"], "bump"), "{0}.bumpValue".format(bump), force=True)
        _connect_attr("{0}.outNormal".format(bump), material, ("normalCamera",))

    if "displacement" in maps:
        displacement = cmds.shadingNode("displacementShader", asShader=True, name="{0}_displacement".format(material))
        cmds.setAttr("{0}.scale".format(displacement), 0.1)
        cmds.connectAttr(_file_out_alpha(maps["displacement"], "displacement"), "{0}.displacement".format(displacement), force=True)
        cmds.connectAttr(
            "{0}.displacement".format(displacement),
            "{0}.displacementShader".format(shading_group),
            force=True,
        )

    if "emission" in maps:
        _connect_attr(_file_out_color(maps["emission"], "emission"), material, ("emissionColor",))
        if cmds.attributeQuery("emission", node=material, exists=True):
            cmds.setAttr("{0}.emission".format(material), 1.0)

    if "alpha" in maps:
        opacity = _file_out_alpha(maps["alpha"], "alpha")
        for channel in ("opacityR", "opacityG", "opacityB"):
            attr = "{0}.{1}".format(material, channel)
            if cmds.objExists(attr):
                cmds.connectAttr(opacity, attr, force=True)


def _file_out_color(path, role):
    file_node = _create_file_node(path, role)
    return "{0}.outColor".format(file_node)


def _file_out_alpha(path, role):
    file_node = _create_file_node(path, role)
    if cmds.objExists("{0}.alphaIsLuminance".format(file_node)):
        cmds.setAttr("{0}.alphaIsLuminance".format(file_node), True)
    return "{0}.outAlpha".format(file_node)


def _create_file_node(path, role):
    file_node = cmds.shadingNode("file", asTexture=True, isColorManaged=True, name="PBR_{0}_file".format(role))
    place2d = cmds.shadingNode("place2dTexture", asUtility=True, name="{0}_place2d".format(file_node))
    _connect_place2d(place2d, file_node)
    cmds.setAttr("{0}.fileTextureName".format(file_node), path, type="string")
    map_type = _classify_texture_paths([path]).keys()
    colorspace = "Raw"
    for key in map_type:
        colorspace = MAP_RULES[key]["colorspace"]
        break
    _set_color_space(file_node, colorspace)
    return file_node


def _connect_place2d(place2d, file_node):
    pairs = (
        ("coverage", "coverage"),
        ("translateFrame", "translateFrame"),
        ("rotateFrame", "rotateFrame"),
        ("mirrorU", "mirrorU"),
        ("mirrorV", "mirrorV"),
        ("stagger", "stagger"),
        ("wrapU", "wrapU"),
        ("wrapV", "wrapV"),
        ("repeatUV", "repeatUV"),
        ("offset", "offset"),
        ("rotateUV", "rotateUV"),
        ("noiseUV", "noiseUV"),
        ("vertexUvOne", "vertexUvOne"),
        ("vertexUvTwo", "vertexUvTwo"),
        ("vertexUvThree", "vertexUvThree"),
        ("vertexCameraOne", "vertexCameraOne"),
        ("outUV", "uv"),
        ("outUvFilterSize", "uvFilterSize"),
    )
    for src, dst in pairs:
        if cmds.objExists("{0}.{1}".format(place2d, src)) and cmds.objExists("{0}.{1}".format(file_node, dst)):
            cmds.connectAttr("{0}.{1}".format(place2d, src), "{0}.{1}".format(file_node, dst), force=True)


def _connect_attr(source_attr, target_node, target_attrs):
    for attr in target_attrs:
        target_attr = "{0}.{1}".format(target_node, attr)
        if cmds.objExists(target_attr):
            cmds.connectAttr(source_attr, target_attr, force=True)
            return True
    return False


def _classify_texture_paths(paths):
    """Assign each texture to its strongest matching map type.

    A file is deliberately used only once. This prevents broad tokens such as
    ``color`` from making ``asset_subsurface_color`` drive two shader inputs.
    """
    classified = {}
    order = {map_type: index for index, map_type in enumerate(NODE_WRANGLER_MATCH_ORDER)}

    for texture_path in paths:
        components = set(_split_into_node_wrangler_components(os.path.basename(texture_path)))
        matches = []
        for map_type, rule in MAP_RULES.items():
            matching_tags = components.intersection(rule["tags"].split())
            if matching_tags:
                score = sum(len(tag) for tag in matching_tags)
                matches.append((score, -order[map_type], map_type))

        if matches:
            map_type = max(matches)[2]
            classified.setdefault(map_type, texture_path)
    return classified


def _split_into_node_wrangler_components(filename):
    """Match Blender Node Wrangler's Principled Setup filename tokenizing."""
    name = os.path.splitext(filename)[0]
    name = "".join(char for char in name if not char.isdigit())
    name = re.sub(r"([a-z])([A-Z])", r"\g<1> \g<2>", name)
    for separator in ("_", ".", "-", "__", "--", "#"):
        name = name.replace(separator, " ")
    return [component.lower() for component in name.split(" ") if component]


def _set_color_space(file_node, color_space):
    attr = "{0}.colorSpace".format(file_node)
    if not cmds.objExists(attr):
        return
    try:
        cmds.setAttr(attr, color_space, type="string")
    except RuntimeError:
        pass


def _ensure_mtoa_loaded():
    if cmds.pluginInfo("mtoa", query=True, loaded=True):
        return True
    try:
        cmds.loadPlugin("mtoa", quiet=True)
    except RuntimeError:
        _warn("No pude cargar mtoa/Arnold. Revisá que Arnold esté instalado y habilitado.")
        return False
    return True


def _is_supported_material(material):
    try:
        return cmds.nodeType(material) in ("aiStandardSurface", "standardSurface")
    except RuntimeError:
        return False


def _short_node_name(node):
    return node.rsplit("|", 1)[-1].rsplit(":", 1)[-1]


def _safe_node_name(value):
    safe_name = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    return safe_name or "PBR"


def _map_summary(maps):
    labels = [MAP_RULES[key]["label"] for key in NODE_WRANGLER_MATCH_ORDER if key in maps]
    noun = "mapa" if len(labels) == 1 else "mapas"
    return "{0} {1}: {2}".format(len(labels), noun, ", ".join(labels))


@contextmanager
def _undo_chunk(label):
    cmds.undoInfo(openChunk=True, chunkName="{0}: {1}".format(PLUGIN_NAME, label))
    try:
        yield
    finally:
        cmds.undoInfo(closeChunk=True)


def _warn(message):
    cmds.warning("[{0}] {1}".format(PLUGIN_NAME, message))


def _info(message):
    mel.eval('print "[{0}] {1}\\n"'.format(PLUGIN_NAME, message.replace('"', '\\"')))


def _success(message):
    _info(message)
    try:
        cmds.inViewMessage(
            statusMessage="<hl>{0}</hl>".format(message),
            position="botCenter",
            fade=True,
            fadeStayTime=2200,
        )
    except RuntimeError:
        pass


if __name__ == "__main__":
    show()
