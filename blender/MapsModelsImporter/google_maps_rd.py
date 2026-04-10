# Copyright (c) 2019 - 2021 Elie Michel
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# The Software is provided "as is", without warranty of any kind, express or
# implied, including but not limited to the warranties of merchantability,
# fitness for a particular purpose and noninfringement. In no event shall
# the authors or copyright holders be liable for any claim, damages or other
# liability, whether in an action of contract, tort or otherwise, arising from,
# out of or in connection with the software or the use or other dealings in the
# Software.
#
# This file is part of MapsModelsImporter, a set of addons to import 3D models
# from Maps services

MSG_RD_IMPORT_FAILED = """Error: Failed to load the RenderDoc Module. It however seems to exist.
This might be due to one of the following reasons:
 - Your Blender version uses another version of python than used to build the RenderDoc Module
 - An additional file required by the RenderDoc Module is missing (i.E. renderdoc.dll)
 - Something completely different

Remember, you must use exactly the same version of python to load the RenderDoc Module as was used to build it.
Find more information about building the RenderDoc Module here: https://github.com/baldurk/renderdoc/blob/v1.x/docs/CONTRIBUTING/Compiling.md\n"""

import sys
import pickle
import struct
import time

try:
    import renderdoc as rd
except ModuleNotFoundError as err:
    print("Error: Can't find the RenderDoc Module.")
    print("sys.path contains the following paths:\n")
    print(*sys.path, sep = "\n")
    sys.exit(20)
except ImportError as err:
    print(MSG_RD_IMPORT_FAILED)
    print("sys.platform: ", sys.platform)
    print("Python version: ",sys.version)
    print("err.name: ",err.name)
    print("err.path: ",err.path)
    print("Error Message: ", err,"\n")
    sys.exit(21)

from meshdata import MeshData, makeMeshData
from rdutils import CaptureWrapper

_, CAPTURE_FILE, FILEPREFIX, MAX_BLOCKS_STR = sys.argv[:4]
MAX_BLOCKS = int(MAX_BLOCKS_STR)

# LOD / texture filter parameters (passed from Blender UI)
LOD_MODE = sys.argv[4] if len(sys.argv) > 4 else 'BEST'   # BEST, ALL, HIGH, LOW
MIN_TEX_SIZE = int(sys.argv[5]) if len(sys.argv) > 5 else 0

# Max texture resolution: skip textures larger than this to prevent Blender freeze
MAX_TEXTURE_PIXELS = 2048 * 2048

# ---- RenderDoc API Compatibility Layer ----

# v1.32+ renamed GetDrawcalls -> GetRootActions
_USE_NEW_ACTION_API = hasattr(rd.ReplayController, 'GetRootActions')

# v1.14+ renamed VarType.Int -> VarType.SInt
_VAR_TYPE_SINT = rd.VarType.SInt if hasattr(rd.VarType, 'SInt') else rd.VarType.Int

# v1.32+ GetCBufferVariableContents added ShaderStage parameter
_CBUFFER_NEEDS_STAGE = _USE_NEW_ACTION_API

print(f"[Compat] NewActionAPI={_USE_NEW_ACTION_API}, CBufferNeedsStage={_CBUFFER_NEEDS_STAGE}")


def _get_drawcalls(controller):
    """Get flat list of drawcalls, compatible with all RenderDoc versions."""
    if _USE_NEW_ACTION_API:
        sf = controller.GetStructuredFile()
        def flatten(actions, result):
            for a in actions:
                name = a.GetName(sf)
                setattr(a, 'name', name.split('::', 1)[-1])
                result.append(a)
                flatten(a.children, result)
            return result
        return flatten(controller.GetRootActions(), [])
    else:
        return controller.GetDrawcalls()


def _get_cbuffer_variables(controller, state, shader, ep, cbn, cb, cbuff):
    """Get CBuffer variables, compatible with all RenderDoc versions."""
    pipeline = state.GetGraphicsPipelineObject()
    res_id = cbuff.descriptor.resource if hasattr(cbuff, 'descriptor') else cbuff.resourceId

    if _CBUFFER_NEEDS_STAGE:
        bind = cbn if not hasattr(cb, 'bindPoint') else cb.bindPoint
        variables = controller.GetCBufferVariableContents(
            pipeline, shader, rd.ShaderStage.Vertex, ep,
            bind, res_id, 0, 0
        )
    else:
        variables = controller.GetCBufferVariableContents(
            pipeline, shader, ep,
            cb.bindPoint, res_id, 0, 0
        )

    # v1.43 + ANGLE: Pipeline may be null, causing all values to be zero.
    if variables and _all_vars_zero(variables):
        raw_vars = _parse_cbuffer_from_raw(controller, cb, res_id)
        if raw_vars is not None:
            return raw_vars

    return variables


def _all_vars_zero(variables):
    """Check if all variable values are zero."""
    for var in variables:
        if var.members:
            for m in var.members:
                vals = m.value.f32v[:max(m.rows * m.columns, 1)]
                if any(v != 0.0 for v in vals):
                    return False
        else:
            vals = var.value.f32v[:max(var.rows * var.columns, 1)]
            if any(v != 0.0 for v in vals):
                return False
    return True


def _parse_cbuffer_from_raw(controller, cb, res_id):
    """Parse CBuffer variables from raw buffer data using reflection layout."""
    try:
        buf_data = bytes(controller.GetBufferData(res_id, 0, 0))
        if not buf_data:
            return None
    except Exception:
        return None

    class FakeVar:
        def __init__(self, name, var_type, rows, cols, f32_vals):
            self.name = name
            self.type = var_type
            self.rows = rows
            self.columns = cols
            self.members = []
            self.value = type('V', (), {'f32v': f32_vals, 's32v': []})()

    result = []
    for sc in cb.variables:
        offset = sc.byteOffset
        t = sc.type
        rows = t.rows
        cols = t.columns
        elements = t.elements if hasattr(t, 'elements') else 1

        if elements > 1 and rows > 0 and cols > 0:
            members = []
            for ei in range(elements):
                arr_offset = offset + ei * 16
                vals = _read_raw_floats(buf_data, arr_offset, rows, cols)
                m = FakeVar(f"{sc.name}[{ei}]", rd.VarType.Float, rows, cols, vals)
                members.append(m)
            parent = FakeVar(sc.name, rd.VarType.Float, 0, 0, [])
            parent.members = members
            result.append(parent)
        elif rows > 0 and cols > 0:
            vals = _read_raw_floats(buf_data, offset, rows, cols)
            # HLSL cbuffer stores matrices in column-major order.
            # GetCBufferVariableContents transposes them to row-major automatically,
            # but raw buffer doesn't, so we must transpose here to match.
            if rows == cols and rows >= 2:
                vals = _transpose_matrix(vals, rows, cols)
            result.append(FakeVar(sc.name, rd.VarType.Float, rows, cols, vals))
        else:
            result.append(FakeVar(sc.name, rd.VarType.Float, 1, 1, [0.0]))

    return result


def _read_raw_floats(buf_data, offset, rows, cols):
    """Read float values from raw buffer, respecting HLSL 16-byte row alignment."""
    vals = []
    for r in range(rows):
        row_offset = offset + r * 16
        end = row_offset + cols * 4
        if end <= len(buf_data):
            row_vals = struct.unpack(f'<{cols}f', buf_data[row_offset:end])
            vals.extend(row_vals)
        else:
            vals.extend([0.0] * cols)
    return vals


def _transpose_matrix(vals, rows, cols):
    """Transpose a flat matrix from column-major to row-major order."""
    result = [0.0] * (rows * cols)
    for r in range(rows):
        for c in range(cols):
            result[r * cols + c] = vals[c * rows + r]
    return result


def _read_var_value(var):
    """Read a ShaderVariable value."""
    if var.type == rd.VarType.Float:
        return var.value.f32v[:var.rows * var.columns]
    elif var.type == _VAR_TYPE_SINT:
        return var.value.s32v[:var.rows * var.columns]
    else:
        print(f"Unsupported type: {var.type}")
        return 0

# ---- End Compatibility Layer ----


class CaptureScraper():
    def __init__(self, controller):
        self.controller = controller
        # Cache for hasUniform results: eventId -> constants dict
        self._constants_cache = {}

    def findDrawcallBatch(self, drawcalls, first_call_prefix, drawcall_prefix, last_call_prefix):
        batch = []
        has_batch_started = False
        for last_call_index, draw in enumerate(drawcalls):
            if has_batch_started:
                if not draw.name.startswith(drawcall_prefix):
                    if draw.name.startswith(last_call_prefix) and batch != []:
                        break
                    else:
                        continue  # removed noisy print
                batch.append(draw)
            if draw.name.startswith(first_call_prefix):
                has_batch_started = True
                if draw.name.startswith(drawcall_prefix):
                    if not has_batch_started:
                        pass  # already appended above
                    elif draw not in batch:
                        batch.append(draw)
        return batch, last_call_index

    def getVertexShaderConstants(self, draw, state=None):
        controller = self.controller
        if state is None:
            controller.SetFrameEvent(draw.eventId, True)
            state = controller.GetPipelineState()

        shader = state.GetShader(rd.ShaderStage.Vertex)
        ep = state.GetShaderEntryPoint(rd.ShaderStage.Vertex)
        ref = state.GetShaderReflection(rd.ShaderStage.Vertex)
        constants = {}
        for cbn, cb in enumerate(ref.constantBlocks):
            block = {}
            cbuff = (state.GetConstantBlock if hasattr(state, 'GetConstantBlock') else state.GetConstantBuffer)(rd.ShaderStage.Vertex, cbn, 0)
            variables = _get_cbuffer_variables(
                controller, state, shader, ep, cbn, cb, cbuff
            )
            for var in variables:
                val = 0
                if var.members:
                    val = [_read_var_value(member) for member in var.members]
                else:
                    val = _read_var_value(var)
                block[var.name] = val
            constants[cb.name] = block
        return constants

    def hasUniform(self, draw, uniform):
        """Check if a drawcall has a specific uniform. Uses cache to avoid repeated replay."""
        eid = draw.eventId
        if eid not in self._constants_cache:
            self._constants_cache[eid] = self.getVertexShaderConstants(draw)
        constants = self._constants_cache[eid]
        return '$Globals' in constants and uniform in constants['$Globals']

    def hasUniformFast(self, draw, uniform):
        """Fast check: only inspect shader reflection, no replay needed.
        Returns True if the shader declares the uniform (doesn't check value)."""
        controller = self.controller
        controller.SetFrameEvent(draw.eventId, True)
        state = controller.GetPipelineState()
        ref = state.GetShaderReflection(rd.ShaderStage.Vertex)
        if not ref:
            return False
        for cb in ref.constantBlocks:
            if cb.name == '$Globals':
                for var in cb.variables:
                    if var.name == uniform:
                        return True
        return False

    def extractRelevantCalls(self, drawcalls, _strategy=4):
        """List the drawcalls related to drawing the 3D meshes."""
        first_call = ""
        last_call = "glDrawArrays(4)"
        drawcall_prefix = "glDrawElements"
        min_drawcall = 0
        capture_type = "Google Maps"
        if _strategy == 0:
            first_call = "glClear(Color = <0.000000, 0.000000, 0.000000, 1.000000>, Depth = <1.000000>)"
        elif _strategy == 1:
            first_call = "glClear(Color = <0.000000, 0.000000, 0.000000, 1.000000>, Depth = <1.000000>, Stencil = <0x00>)"
        elif _strategy == 2:
            first_call = "glClear(Color = <0.000000, 0.000000, 0.000000, 1.000000>, Depth = <0.000000>)"
        elif _strategy == 3:
            first_call = "glClear(Color = <0.000000, 0.000000, 0.000000, 1.000000>, Depth = <0.000000>, Stencil = <0x00>)"
        elif _strategy == 4:
            first_call = ""
            last_call = "ClearDepthStencilView"
            drawcall_prefix = "DrawIndexed"
            capture_type = "Mapy CZ"
        elif _strategy == 5:
            # Google Earth: find second batch of DrawIndexed with _uMeshToWorldMatrix
            first_call = "DrawIndexed"
            last_call = ""
            drawcall_prefix = "DrawIndexed"
            capture_type = "Google Earth"
            min_drawcall = 0
            while True:
                skipped_drawcalls, new_min_drawcall = self.findDrawcallBatch(drawcalls[min_drawcall:], first_call, drawcall_prefix, last_call)
                if not skipped_drawcalls:
                    break
                # Use fast check (reflection only, no buffer read) to find the right batch
                if self.hasUniformFast(skipped_drawcalls[0], "_uMeshToWorldMatrix"):
                    break
                min_drawcall += new_min_drawcall
        elif _strategy == 6:
            first_call = "DrawIndexed"
            last_call = ""
            drawcall_prefix = "DrawIndexed"
            capture_type = "Google Earth (single)"
        elif _strategy == 7:
            first_call = "ClearRenderTargetView(0.000000, 0.000000, 0.000000"
            last_call = "Draw(4)"
            drawcall_prefix = "DrawIndexed"
        elif _strategy == 8:
            first_call = ""
            last_call = "Draw(4)"
            drawcall_prefix = "DrawIndexed"
        else:
            print("Error: Could not find the beginning of the relevant 3D draw calls")
            return [], "none"

        print(f"Trying scraping strategy #{_strategy}...")
        relevant_drawcalls, _ = self.findDrawcallBatch(
            drawcalls[min_drawcall:],
            first_call,
            drawcall_prefix,
            last_call)
        
        if not relevant_drawcalls:
            return self.extractRelevantCalls(drawcalls, _strategy=_strategy+1)

        if capture_type == "Mapy CZ" and not self.hasUniformFast(relevant_drawcalls[0], "_uMV"):
            return self.extractRelevantCalls(drawcalls, _strategy=_strategy+1)

        if capture_type == "Google Earth (single)":
            if not self.hasUniformFast(relevant_drawcalls[0], "_uMeshToWorldMatrix"):
                return self.extractRelevantCalls(drawcalls, _strategy=_strategy+1)
            else:
                capture_type = "Google Earth"

        if capture_type == "Google Earth":
            # Use fast reflection check to filter — much faster than full hasUniform
            relevant_drawcalls = [
                call for call in relevant_drawcalls
                if self.hasUniformFast(call, "_uMeshToWorldMatrix")
            ]

        return relevant_drawcalls, capture_type

    def run(self):
        controller = self.controller
        t_start = time.time()
        drawcalls = _get_drawcalls(controller)
        print(f"[Timing] Got {len(drawcalls)} drawcalls in {time.time()-t_start:.1f}s")

        t_find = time.time()
        relevant_drawcalls, capture_type = self.extractRelevantCalls(drawcalls)
        print(f"[Timing] Found {len(relevant_drawcalls)} relevant calls in {time.time()-t_find:.1f}s")
        print(f"Scraping capture from {capture_type}...")
        print(f"[Filter] LOD mode={LOD_MODE}, min_tex={MIN_TEX_SIZE}")

        # Pre-cache texture info
        textures_cache = {}
        if hasattr(controller, 'GetTextures'):
            textures_cache = {t.resourceId: t for t in controller.GetTextures()}

        # --- Phase 1: Collect tile metadata for LOD deduplication ---
        is_earth = capture_type in ("Google Earth", "Google Earth (single)")
        tile_infos = []  # list of (draw, state_data)

        if is_earth and LOD_MODE != 'ALL':
            print("[LOD] Scanning tile positions for deduplication...")
            t_scan = time.time()
            for draw in relevant_drawcalls:
                controller.SetFrameEvent(draw.eventId, True)
                state = controller.GetPipelineState()
                scale, pos_key, tile_size = self._getTileInfo(state)
                tex_rid = self._getTextureResourceId(state, 0)
                tex_w = 0
                if tex_rid and tex_rid in textures_cache:
                    tex_w = max(textures_cache[tex_rid].width, textures_cache[tex_rid].height)
                tile_infos.append({
                    'draw': draw, 'scale': scale or 0,
                    'pos_key': pos_key, 'tex_w': tex_w,
                    'tile_size': tile_size or 0
                })
            print(f"[LOD] Scanned {len(tile_infos)} tiles in {time.time()-t_scan:.1f}s")

            # Deduplicate: for each position, pick the best tile
            filtered = self._filterTiles(tile_infos)
            print(f"[LOD] After filtering: {len(filtered)} tiles (removed {len(tile_infos)-len(filtered)} duplicates)")
        elif is_earth:
            # ALL mode: still scan tile_size for Collection grouping, but no dedup
            print("[LOD] Scanning tile sizes for Collection grouping...")
            t_scan = time.time()
            for draw in relevant_drawcalls:
                controller.SetFrameEvent(draw.eventId, True)
                state = controller.GetPipelineState()
                scale, pos_key, tile_size = self._getTileInfo(state)
                tile_infos.append({
                    'draw': draw, 'scale': scale or 0,
                    'pos_key': pos_key, 'tex_w': 0,
                    'tile_size': tile_size or 0
                })
            filtered = tile_infos
            print(f"[LOD] Scanned {len(filtered)} tiles in {time.time()-t_scan:.1f}s (no dedup)")
        else:
            # Non-Earth (Google Maps etc): no tile_size scan
            filtered = [{'draw': d, 'scale': 0, 'pos_key': None, 'tex_w': 0, 'tile_size': 0}
                        for d in relevant_drawcalls]

        if MAX_BLOCKS > 0:
            filtered = filtered[:MAX_BLOCKS]

        # --- Phase 2: Export filtered tiles ---
        exported = 0
        skipped_tex = 0

        for info in filtered:
            draw = info['draw']
            controller.SetFrameEvent(draw.eventId, True)
            state = controller.GetPipelineState()

            # Texture size filter
            if MIN_TEX_SIZE > 0:
                tex_rid = self._getTextureResourceId(state, exported)
                if tex_rid and tex_rid in textures_cache:
                    t = textures_cache[tex_rid]
                    if max(t.width, t.height) < MIN_TEX_SIZE:
                        skipped_tex += 1
                        continue

            ib = state.GetIBuffer()
            vbs = state.GetVBuffers()
            attrs = state.GetVertexInputs()
            meshes = [makeMeshData(attr, ib, vbs, draw) for attr in attrs]

            try:
                m = meshes[0]
                m.fetchTriangle(controller)
                indices = m.fetchIndices(controller)
                with open("{}{:05d}-indices.bin".format(FILEPREFIX, exported), 'wb') as file:
                    pickle.dump(indices, file)
                unpacked = m.fetchData(controller)
                with open("{}{:05d}-positions.bin".format(FILEPREFIX, exported), 'wb') as file:
                    pickle.dump(unpacked, file)

                m = meshes[2 if capture_type == "Google Earth" else 1]
                m.fetchTriangle(controller)
                unpacked = m.fetchData(controller)
                with open("{}{:05d}-uv.bin".format(FILEPREFIX, exported), 'wb') as file:
                    pickle.dump(unpacked, file)
            except Exception as err:
                print(f"(Skipping: {err})")
                continue

            constants = self.getVertexShaderConstants(draw, state=state)
            constants["DrawCall"] = {
                "topology": 'TRIANGLE_STRIP' if state.GetPrimitiveTopology() == rd.Topology.TriangleStrip else 'TRIANGLES',
                "type": capture_type,
                "tile_size": info.get('tile_size', 0),
                "scale": info.get('scale', 0),
            }
            with open("{}{:05d}-constants.bin".format(FILEPREFIX, exported), 'wb') as file:
                pickle.dump(constants, file)

            self.extractTexture(exported, state)
            exported += 1
            if exported % 50 == 0:
                print(f"  [Progress] Exported {exported} tiles...")

        print(f"[Timing] Total scraping: {time.time()-t_start:.1f}s")
        print(f"[Stats] Exported={exported}, Skipped(tex)={skipped_tex}")

    def _getTileInfo(self, state):
        """Get tile metadata from _uMeshToWorldMatrix for LOD deduplication.
        Returns (scale, pos_key, tile_size) or (None, None, None).
        - scale: LOD indicator (higher = more detail)
        - pos_key: (tx, ty, tz) spatial position
        - tile_size: abs(sx) from matrix col0[0], indicates tile footprint size
        """
        try:
            ref = state.GetShaderReflection(rd.ShaderStage.Vertex)
            if not ref:
                return None, None, None
            for cb in ref.constantBlocks:
                if cb.name == '$Globals':
                    for var in cb.variables:
                        if var.name == '_uMeshToWorldMatrix':
                            cbuff = (state.GetConstantBlock if hasattr(state, 'GetConstantBlock')
                                     else state.GetConstantBuffer)(rd.ShaderStage.Vertex, 0, 0)
                            res_id = cbuff.descriptor.resource if hasattr(cbuff, 'descriptor') else cbuff.resourceId
                            buf = bytes(self.controller.GetBufferData(res_id, 0, 0))
                            off = var.byteOffset
                            if off + 64 <= len(buf):
                                # col0[0] = sx (tile scale/size)
                                sx = abs(struct.unpack('<f', buf[off : off + 4])[0])
                                # col0[3]=tx, col1[3]=ty, col2[3]=tz, col3[3]=scale
                                tx = struct.unpack('<f', buf[off + 12 : off + 16])[0]
                                ty = struct.unpack('<f', buf[off + 28 : off + 32])[0]
                                tz = struct.unpack('<f', buf[off + 44 : off + 48])[0]
                                scale = struct.unpack('<f', buf[off + 60 : off + 64])[0]
                                pos_key = (round(tx, 7), round(ty, 7), round(tz, 7))
                                return scale, pos_key, sx
            return None, None, None
        except Exception:
            return None, None, None

    def _filterTiles(self, tile_infos):
        """LOD filtering with spatial deduplication and auto-fill.
        
        Modes:
        - BEST: per position, keep highest-detail tile only
        - LOD0/LOD1/LOD2: keep tiles of target LOD level,
          auto-fill missing areas from nearest available LOD
        - ALL: no filtering
        """
        import math
        from collections import defaultdict

        if not tile_infos or LOD_MODE == 'ALL':
            return tile_infos

        # --- Step 1: Classify each tile into LOD level by tile_size ---
        base_size = 8.83e-9  # smallest known tile size
        for t in tile_infos:
            sz = t.get('tile_size', 0)
            if sz > base_size * 0.5:
                t['lod_level'] = round(math.log2(max(sz / base_size, 1)))
            else:
                t['lod_level'] = 0

        lod_levels_found = sorted(set(t['lod_level'] for t in tile_infos))
        print(f"[LOD] Levels found: {lod_levels_found}")
        for lv in lod_levels_found:
            cnt = sum(1 for t in tile_infos if t['lod_level'] == lv)
            print(f"  Level {lv}: {cnt} tiles")

        # --- Step 2: Group by exact position ---
        groups = defaultdict(list)
        no_pos = []
        for t in tile_infos:
            if t['pos_key'] is not None:
                groups[t['pos_key']].append(t)
            else:
                no_pos.append(t)

        # --- Step 3: Filter based on mode ---
        result = []

        if LOD_MODE == 'BEST':
            # Per position: keep highest scale (finest detail)
            for pos, tiles in groups.items():
                result.append(max(tiles, key=lambda t: t['scale']))

        elif LOD_MODE in ('LOD0', 'LOD1', 'LOD2'):
            target_level = int(LOD_MODE[-1])  # 0, 1, or 2

            kept_target = 0
            filled_up = 0
            filled_down = 0

            for pos, tiles in groups.items():
                # Try to find a tile at the target LOD level
                target_tiles = [t for t in tiles if t['lod_level'] == target_level]
                if target_tiles:
                    # Got one at target level — keep best
                    result.append(max(target_tiles, key=lambda t: t['scale']))
                    kept_target += 1
                else:
                    # No tile at target level — auto-fill from nearest LOD
                    # Priority: search upward (finer) first, then downward (coarser)
                    best_fill = None
                    best_dist = 999

                    for t in tiles:
                        dist = abs(t['lod_level'] - target_level)
                        # Prefer finer (lower level number) over coarser
                        priority = dist * 2 + (1 if t['lod_level'] > target_level else 0)
                        if priority < best_dist or (priority == best_dist and t['scale'] > (best_fill['scale'] if best_fill else -1)):
                            best_fill = t
                            best_dist = priority

                    if best_fill:
                        result.append(best_fill)
                        if best_fill['lod_level'] < target_level:
                            filled_up += 1
                        else:
                            filled_down += 1

            print(f"[LOD] Target LOD{target_level}: {kept_target} tiles at target, "
                  f"{filled_up} filled from finer, {filled_down} filled from coarser")

        result.extend(no_pos)
        result.sort(key=lambda t: t['draw'].eventId)

        dupes = len(tile_infos) - len(result)
        print(f"[LOD] {len(groups)} unique positions → {len(result)} tiles (removed {dupes})")
        return result

    def extractTexture(self, drawcallId, state):
        """Save the texture in a png file, with size limit to prevent Blender freeze."""
        controller = self.controller
        try:
            rid = self._getTextureResourceId(state, drawcallId)
            if rid is None:
                return

            # --- SIZE CHECK: skip oversized textures to prevent Blender freeze ---
            tex_desc = self._getTextureDesc(rid)
            mip = 0
            if tex_desc is not None:
                w, h = tex_desc.width, tex_desc.height
                if w * h > MAX_TEXTURE_PIXELS:
                    print(f"  Warning: Texture {drawcallId} is {w}x{h}, downsampling.")
                    mip = min(1, tex_desc.mips - 1) if tex_desc.mips > 1 else 0
                    # If even mip1 is too large, skip entirely
                    if mip == 0 and w * h > MAX_TEXTURE_PIXELS * 4:
                        print(f"  Skipping oversized texture.")
                        return

            texsave = rd.TextureSave()
            texsave.resourceId = rid
            texsave.mip = mip
            texsave.slice.sliceIndex = 0
            texsave.alpha = rd.AlphaMapping.Preserve
            texsave.destType = rd.FileType.PNG
            controller.SaveTexture(texsave, "{}{:05d}-texture.png".format(FILEPREFIX, drawcallId))
        except Exception as e:
            print(f"  Warning: Texture extraction failed for drawcall {drawcallId}: {e}")

    def _getTextureDesc(self, rid):
        """Get texture descriptor by resource ID, compatible with all versions."""
        controller = self.controller
        if hasattr(controller, 'GetTexture'):
            # v1.13~v1.31
            return controller.GetTexture(rid)
        elif hasattr(controller, 'GetTextures'):
            # v1.43+: iterate all textures to find matching one
            for tex in controller.GetTextures():
                if tex.resourceId == rid:
                    return tex
        return None

    def _getTextureResourceId(self, state, drawcallId):
        """Get texture resource ID, compatible with all RenderDoc versions.
        For Google Earth v1.43: RO[0]=drape overlay, RO[1]=satellite texture.
        We want the satellite texture (last one with actual image data)."""
        if hasattr(state, 'GetBindpointMapping'):
            # v1.13~v1.31
            bindpoints = state.GetBindpointMapping(rd.ShaderStage.Fragment)
            if not bindpoints.samplers:
                return None
            texture_bind = bindpoints.samplers[-1].bind
            resources = state.GetReadOnlyResources(rd.ShaderStage.Fragment)
            return resources[texture_bind].resources[0].resourceId
        else:
            # v1.43+: get the LAST texture resource (satellite map, not drape overlay)
            ref = state.GetShaderReflection(rd.ShaderStage.Fragment)
            if not ref or not ref.readOnlyResources:
                return None
            ro = state.GetReadOnlyResources(rd.ShaderStage.Fragment, False)
            if not ro:
                return None
            # Iterate in reverse to get the satellite texture (last bound)
            rid = None
            for desc in reversed(ro):
                if hasattr(desc, 'descriptor'):
                    rid = desc.descriptor.resource
                    break
                elif hasattr(desc, 'resourceId'):
                    rid = desc.resourceId
                    break
            return rid


def main(controller):
    scraper = CaptureScraper(controller)
    scraper.run()

if __name__ == "__main__":
    if 'pyrenderdoc' in globals():
        pyrenderdoc.Replay().BlockInvoke(main)
    else:
        print("Loading capture from {}...".format(CAPTURE_FILE))
        with CaptureWrapper(CAPTURE_FILE) as controller:
            if controller is None:
                print("ERROR: Failed to open capture for replay. The .rdc file may be from an incompatible version.")
                sys.exit(1)
            main(controller)
