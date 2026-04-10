# Copyright (c) 2019 - 2021 Elie Michel
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the “Software”), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# The Software is provided “as is”, without warranty of any kind, express or
# implied, including but not limited to the warranties of merchantability,
# fitness for a particular purpose and noninfringement. In no event shall
# the authors or copyright holders be liable for any claim, damages or other
# liability, whether in an action of contract, tort or otherwise, arising from,
# out of or in connection with the software or the use or other dealings in the
# Software.
#
# This file is part of MapsModelsImporter, a set of addons to import 3D models
# from Maps services

import sys
import os
import subprocess

from .utils import getBinaryDir, makeTmpDir
from .preferences import getPreferences

SCRIPT_PATH = os.path.join(os.path.dirname(os.path.realpath(__file__)), "google_maps_rd.py")

MSG_CONSOLE_DEBUG_OUTPUT = """\nPlease report to MapsModelsImporter developers providing the full console log with debug information.
First turn on debug output by activating the "Debug Info"-checkbox under Edit > Preferences > Add-ons > MapsModelsImporter
On Windows systems console log is accessible in Windows > Toggle System Console (right click to copy).
On Linux systems you have to run Blender from the console to get the debug output"""
MSG_INCORRECT_RDC = """Invalid RDC capture file. Please make sure that:
1. You are using a supported RenderDoc version (1.13 ~ 1.31)
   - Engine A (built-in): renderdoc.pyd v1.31 → supports .rdc from RenderDoc 1.15 ~ 1.31
   - Engine B (built-in): renderdoc.pyd v1.14 → supports .rdc from RenderDoc 1.13 ~ 1.14
   - RenderDoc 1.32+ .rdc files are NOT yet supported (requires compiled renderdoc.pyd v1.32+)
2. You are importing from Google Maps or Google Earth web
3. You were MOVING in the 3D view while taking the capture (you can use the "Capture after delay"-button in RenderDoc).

Before opening a new Issue on GitHub please download a working sample file to check if this works on your Computer.
Please be patient. If there's no error message it might still be loading. 
It can take a minute or two to load it and Blender will get unresponsive during this time.
Find sample files here: https://github.com/eliemichel/MapsModelsImporter-samples

If it works with a sample file you most probably shouldn't open a new issue on GitHub but figure out how to use RenderDoc.
Find instructions about using RenderDoc by searching YouTube for "Capturing Google Maps with RenderDoc"

If the sample file doesn't work:""" + MSG_CONSOLE_DEBUG_OUTPUT
MSG_RDMODULE_NOT_FOUND = "Error: Can't find the RenderDoc Module." + MSG_CONSOLE_DEBUG_OUTPUT
MSG_RDMODULE_IMPORT_ERROR = "Error: Failed to load the RenderDoc Module." + MSG_CONSOLE_DEBUG_OUTPUT
MSG_UNKNOWN_ERROR = "Error: An unknown Error occurred!" + MSG_CONSOLE_DEBUG_OUTPUT

class MapsModelsImportError(Exception):
    pass

def _build_env(python_dir, addon_dir, bin_dir):
    """Build clean environment variables for a bundled Python subprocess.
    Removes all Blender/Python-related env vars to prevent interference."""
    env = os.environ.copy()
    # Remove ALL Python-related vars that Blender might have set
    for key in list(env.keys()):
        k = key.upper()
        if k.startswith("PYTHON") or k in ("VIRTUAL_ENV", "CONDA_PREFIX"):
            del env[key]
    # Set our own clean Python environment
    env["PYTHONHOME"] = python_dir
    env["PYTHONPATH"] = addon_dir + os.pathsep + python_dir + os.pathsep + bin_dir
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONNOUSERSITE"] = "1"
    env["PATH"] = python_dir + os.pathsep + bin_dir + os.pathsep + env.get("PATH", "")
    return env


def _run_with_engine(python, python_dir, addon_dir, bin_dir, filepath, prefix, max_blocks, label,
                     lod_mode='BEST', min_tex_size=0):
    """Run google_maps_rd.py with a specific Python engine. Returns (success, output_or_error)."""
    env = _build_env(python_dir, addon_dir, bin_dir)
    try:
        out = subprocess.check_output(
            [python, SCRIPT_PATH, filepath, prefix, str(max_blocks),
             lod_mode, str(min_tex_size)],
            stderr=subprocess.STDOUT, encoding='utf-8', errors='replace', env=env)
        return True, out
    except subprocess.CalledProcessError as err:
        return False, err


def captureToFiles(context, filepath, prefix, max_blocks,
                   lod_mode='BEST', min_tex_size=0):
    """Extract binary files and textures from a RenderDoc capture file.
    Uses a dual-engine approach to support .rdc files from RenderDoc 1.13 to 1.43+:
      - Engine A: Python 3.11 + renderdoc.pyd v1.31 (supports RD 1.15~1.31 .rdc)
      - Engine B: Python 3.9  + renderdoc.pyd v1.14 (supports RD 1.13~1.14 .rdc)
    Tries the newer engine first, falls back to the older one automatically."""
    pref = getPreferences(context)
    bin_dir = os.path.abspath(getBinaryDir())
    addon_dir = os.path.dirname(os.path.realpath(__file__))

    # Define available engines
    # Order: Engine B (older, precise match for old .rdc) first,
    #        Engine A (newer v1.43, broad compatibility) second.
    # This avoids v1.43 pyd parsing old .rdc files with subtly wrong constant data.
    engines = []
    py39_dir = os.path.join(bin_dir, "python39")
    py39_exe = os.path.join(py39_dir, "python.exe")
    if os.path.isfile(py39_exe):
        engines.append((py39_exe, py39_dir, "Python3.9+RD_v1.14"))

    py311_dir = os.path.join(bin_dir, "python311")
    py311_exe = os.path.join(py311_dir, "python.exe")
    if os.path.isfile(py311_exe):
        engines.append((py311_exe, py311_dir, "Python3.11+RD_v1.43"))

    if not engines:
        raise MapsModelsImportError(
            "Error: No bundled Python runtime found.\n"
            "Please ensure python39/ or python311/ directory exists inside bin/win64/.")

    last_err = None
    for python, python_dir, label in engines:
        print(f"[MapsModelsImporter] Trying engine: {label}")
        success, result = _run_with_engine(
            python, python_dir, addon_dir, bin_dir,
            filepath, prefix, max_blocks, label,
            lod_mode=lod_mode, min_tex_size=min_tex_size)

        if success:
            if pref.debug_info:
                print(f"[MapsModelsImporter] Success with {label}")
                print(result)
            return  # Done!

        err = result
        output = err.output if hasattr(err, 'output') else str(err)
        print(f"[MapsModelsImporter] Engine {label} failed (code {err.returncode})")
        if pref.debug_info or err.returncode not in (1, 20, 21):
            print(output)

        # Always try next engine — different engines have different API compatibility
        last_err = err
        continue
        continue

    # All engines failed
    if last_err is not None:
        print("\n==========================================================================================")
        print("All engines failed. Last error output:")
        print(last_err.output if hasattr(last_err, 'output') else str(last_err))
        if last_err.returncode == 20:
            ERROR_MESSAGE = MSG_RDMODULE_NOT_FOUND
        elif last_err.returncode == 21:
            ERROR_MESSAGE = MSG_RDMODULE_IMPORT_ERROR
        elif last_err.returncode == 1:
            ERROR_MESSAGE = MSG_INCORRECT_RDC
        else:
            ERROR_MESSAGE = MSG_UNKNOWN_ERROR + "\nReturncode: " + str(last_err.returncode)
    else:
        ERROR_MESSAGE = MSG_UNKNOWN_ERROR
    raise MapsModelsImportError(ERROR_MESSAGE)

# -----------------------------------------------------------------------------

import bpy
import bmesh
import pickle
from bpy_extras import object_utils
from math import floor, pi
from mathutils import Matrix
import os

def makeMatrix(mdata):
    return Matrix([
        mdata[0:4],
        mdata[4:8],
        mdata[8:12],
        mdata[12:16]
    ]).transposed()

def extractUniforms(constants, refMatrix):
    """Extract from constant buffer the model matrix and uv offset
    The reference matrix is used to cancel the view part of teh modelview matrix
    """

    # Extract constants, which have different names depending on the browser/GPU driver
    globUniforms = constants['$Globals']
    postMatrix = None
    if '_w' in globUniforms and '_s' in globUniforms:
        [ou, ov, su, sv] = globUniforms['_w']
        ov -= 1.0 / sv
        sv = -sv
        uvOffsetScale = [ou, ov, su, sv]
        matrix = makeMatrix(globUniforms['_s'])
    elif 'webgl_fa7f624db8ab37d1' in globUniforms and 'webgl_3c7b7f37a9bd4c1d' in globUniforms:
        uvOffsetScale = globUniforms['webgl_fa7f624db8ab37d1']
        matrix = makeMatrix(globUniforms['webgl_3c7b7f37a9bd4c1d'])
    elif '_webgl_fa7f624db8ab37d1' in globUniforms and '_webgl_3c7b7f37a9bd4c1d' in globUniforms:
        [ou, ov, su, sv] = globUniforms['_webgl_fa7f624db8ab37d1']
        ov -= 1.0 / sv
        sv = -sv
        uvOffsetScale = [ou, ov, su, sv]
        matrix = makeMatrix(globUniforms['_webgl_3c7b7f37a9bd4c1d'])
    elif '_uMeshToWorldMatrix' in globUniforms:
        # Google Earth
        uvOffsetScale = [0, -1, 1, -1]
        matrix = makeMatrix(globUniforms['_uMeshToWorldMatrix'])
        matrix[3] = [0, 0, 0, 1]
        #matrix = makeMatrix(globUniforms['_uModelviewMatrix']) @ matrix
    elif '_uMV' in globUniforms:
        # Mapy CZ
        uvOffsetScale = [0, -1, 1, -1]
        matrix = makeMatrix(globUniforms['_uMV'])
        postMatrix = Matrix(
            ((0.682889997959137, 0.20221230387687683, 0.7019768357276917, -0.06431722640991211),
            (0.07228320091962814, 0.9375065565109253, -0.3403771221637726, -0.11041564494371414),
            (-0.7269363403320312, 0.28318125009536743, 0.6255972981452942, -1.349690556526184),
            (0.0, 0.0, 0.0, 1.0))
            ) @ Matrix.Scale(500, 4)
    else:
        if refMatrix is None:
            print("globUniforms:")
            for k, v in globUniforms.items():
                print("  {}: {}".format(k, v))
            raise MapsModelsImportError(MSG_INCORRECT_RDC)
        else:
            return None, None, None
    
    if refMatrix is None:
        # Rotate around Y because Google Maps uses X as up axis
        try:
            refMatrix = Matrix.Rotation(-pi/2, 4, 'Y') @ matrix.inverted()
        except ValueError:
            print("Warning: matrix is singular, using identity")
            refMatrix = Matrix.Rotation(-pi/2, 4, 'Y')
    matrix = refMatrix @ matrix

    if postMatrix is not None:
        matrix = postMatrix @ matrix

    return uvOffsetScale, matrix, refMatrix

def addMesh(context, name, verts, tris, uvs):
    mesh = bpy.data.meshes.new(name)

    mesh.from_pydata(verts, [], tris)
    mesh.update()

    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            luv = l[uv_layer]
            luv.uv = tuple(uvs[l.vert.index])
    bm.to_mesh(mesh)

    obj = object_utils.object_data_add(context, mesh, operator=None)
    return obj

def addImageMaterial(name, obj, img):
    bpy.ops.material.new()
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    obj.data.materials.append(mat)
    nodes = mat.node_tree.nodes
    # Find Principled BSDF by type (name varies across Blender versions)
    principled = None
    for node in nodes:
        if node.type == 'BSDF_PRINCIPLED':
            principled = node
            break
    if principled is None:
        return
    # Blender 4.0+ renamed "Specular" to "Specular IOR Level"
    if "Specular" in principled.inputs:
        principled.inputs["Specular"].default_value = 0.0
    elif "Specular IOR Level" in principled.inputs:
        principled.inputs["Specular IOR Level"].default_value = 0.0
    if "Roughness" in principled.inputs:
        principled.inputs["Roughness"].default_value = 1.0
    if img is not None:
        texture_node = nodes.new(type="ShaderNodeTexImage")
        texture_node.image = img
        links = mat.node_tree.links
        link = links.new(texture_node.outputs[0], principled.inputs[0])

def loadData(prefix, drawcall_id):
    with open("{}{:05d}-indices.bin".format(prefix, drawcall_id), 'rb') as file:
        indices = pickle.load(file)

    with open("{}{:05d}-positions.bin".format(prefix, drawcall_id), 'rb') as file:
        positions = pickle.load(file)

    with open("{}{:05d}-uv.bin".format(prefix, drawcall_id), 'rb') as file:
        uvs = pickle.load(file)

    texture_filename = "{}{:05d}-texture.png".format(prefix, drawcall_id)
    if os.path.isfile(texture_filename):
        img = bpy.data.images.load(texture_filename)
    else:
        img = None

    with open("{}{:05d}-constants.bin".format(prefix, drawcall_id), 'rb') as file:
        constants = pickle.load(file)

    return indices, positions, uvs, img, constants

# -----------------------------------------------------------------------------

def _get_or_create_collection(context, name):
    """Get or create a collection by name, linked to the scene."""
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    context.scene.collection.children.link(col)
    return col


def _tile_size_to_lod_name(tile_size):
    """Convert tile_size (sx) to a human-readable LOD collection name."""
    if tile_size <= 0:
        return "LOD_Unknown"
    # Quantize: sizes are powers of 2 (8.83e-9, 1.77e-8, 3.53e-8, 7.06e-8)
    # Smallest = finest detail = LOD0
    import math
    # Normalize to the smallest known tile size
    base = 8.83e-9
    if tile_size < base * 0.5:
        return "LOD0_Finest"
    ratio = tile_size / base
    level = round(math.log2(max(ratio, 1)))
    if level == 0:
        return "LOD0_Finest"
    elif level == 1:
        return "LOD1_Medium"
    elif level == 2:
        return "LOD2_Coarse"
    else:
        return f"LOD{level}_VeryCoarse"


def filesToBlender(context, prefix, max_blocks=200, globalScale=1.0/256.0):
    """Import data from the files extracted by captureToFiles.
    Tiles are organized into Collections by LOD level for easy toggling."""
    import time
    refMatrix = None
    lod_collections = {}  # lod_name -> Collection
    
    if max_blocks <= 0:
        max_blocks = len([file for file in os.listdir(os.path.dirname(prefix)) if file.endswith(".bin")])

    drawcall_id = 0
    while drawcall_id < max_blocks:
        if not os.path.isfile("{}{:05d}-indices.bin".format(prefix, drawcall_id)):
            drawcall_id += 1
            continue

        t_dc = time.time()

        try:
            indices, positions, uvs, img, constants = loadData(prefix, drawcall_id)
        except FileNotFoundError as err:
            print("Skipping ({})".format(err))
            drawcall_id += 1
            continue

        uvOffsetScale, matrix, refMatrix = extractUniforms(constants, refMatrix)
        if uvOffsetScale is None:
            drawcall_id += 1
            continue
        
        n = len(indices)
        if constants["DrawCall"]["topology"] == 'TRIANGLE_STRIP':
            tris = [ [ indices[i+j] for j in [[0,1,2],[0,2,1]][i%2] ] for i in range(n - 3)]
            tris = [ t for t in tris if t[0] != t[1] and t[0] != t[2] and t[1] != t[2] ]
        else:
            tris = [ [ indices[3*i+j] for j in range(3) ] for i in range(n//3) ]

        if constants["DrawCall"]["type"] == 'Google Maps':
            verts = [ [ p[0] * 256.0, p[1] * 256.0, p[2] * 256.0 ] for p in positions ]
        else:
            verts = [ [ p[0], p[1], p[2] ] for p in positions ]

        [ou, ov, su, sv] = uvOffsetScale
        if uvs and len(uvs[0]) > 2:
            uvs = [u[:2] for u in uvs]

        if constants["DrawCall"]["type"] == 'Google Maps':
            uvs = [ [ (floor(u * 65535.0 + 0.5) + ou) * su, (floor(v * 65535.0 + 0.5) + ov) * sv ] for u, v in uvs ]
        else:
            uvs = [ [ (u + ou) * su, (v + ov) * sv ] for u, v in uvs ]

        if len(indices) == 0:
            drawcall_id += 1
            continue

        mesh_name = "BuildingMesh-{:05d}".format(drawcall_id)
        obj = addMesh(context, mesh_name, verts, tris, uvs)
        obj.matrix_world = matrix * globalScale

        mat_name = "BuildingMat-{:05d}".format(drawcall_id)
        addImageMaterial(mat_name, obj, img)

        # --- Organize into LOD Collection ---
        tile_size = constants["DrawCall"].get("tile_size", 0)
        if tile_size > 0:
            lod_name = _tile_size_to_lod_name(tile_size)
        else:
            lod_name = "LOD0_Finest"
        if lod_name not in lod_collections:
            lod_collections[lod_name] = _get_or_create_collection(context, lod_name)
        col = lod_collections[lod_name]
        # Remove from ALL existing collections first
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)

        drawcall_id += 1

    # Print collection summary
    if lod_collections:
        print(f"[MapsModelsImporter] LOD Collections created:")
        for name, col in sorted(lod_collections.items()):
            print(f"  {name}: {len(col.objects)} objects")

    # Save reference matrix
    if refMatrix:
        values = sum([list(v) for v in refMatrix], [])
        context.scene.maps_models_importer_ref_matrix = values
        context.scene.maps_models_importer_is_ref_matrix_valid = True

    return None

# -----------------------------------------------------------------------------

def importCapture(context, filepath, max_blocks, pref,
                  lod_mode='BEST', min_tex_size=0):
    import time
    prefix = makeTmpDir(pref, filepath)

    print(f"[MapsModelsImporter] Step 1: captureToFiles (lod_mode={lod_mode}, min_tex={min_tex_size})")
    t0 = time.time()
    captureToFiles(context, filepath, prefix, max_blocks,
                   lod_mode=lod_mode, min_tex_size=min_tex_size)
    t1 = time.time()

    print(f"[MapsModelsImporter] Step 1 done in {t1-t0:.1f}s. Starting Step 2: filesToBlender")
    filesToBlender(context, prefix, max_blocks)
    t2 = time.time()

    print(f"[MapsModelsImporter] Step 2 done in {t2-t1:.1f}s. Total: {t2-t0:.1f}s")
