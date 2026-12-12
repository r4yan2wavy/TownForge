#!/usr/bin/env python3
"""Convert kit-cidade-lowpoly GLBs for the Ep1 Workbench street.

Own GLB parser (no repo code run). For each primitive:
  * material pbrMetallicRoughness.baseColorFactor -> COLOR_0 vertex colors
    (normalized uint8 VEC4, same linear values, flat per primitive)
  * all materials collapsed to ONE white material (vertex color multiplies)
  * uniform scale baked into POSITION data + accessor min/max
    (kit files: single node, no TRS/matrix, POSITION+NORMAL only,
     no textures -- verified by inspect step; script asserts this shape
     and refuses anything else rather than silently mangling it)

Usage:
  convert_glb_vertex_colors.py IN.glb OUT.glb SCALE
  convert_glb_vertex_colors.py --batch MANIFEST.json SRC_ROOT OUT_DIR
Manifest: {"props": [{"src": "residencial/casa_simples.glb", "scale": 4.7, ...}]}
"""
import json, os, struct, sys
import numpy as np

def read_glb(path):
    d = open(path, "rb").read()
    assert d[:4] == b"glTF", path
    version, length = struct.unpack("<II", d[4:12])
    assert version == 2 and length == len(d), path
    jlen, jtype = struct.unpack("<II", d[12:20])
    assert jtype == 0x4E4F534A  # JSON
    gltf = json.loads(d[20:20 + jlen])
    off = 20 + jlen
    blen, btype = struct.unpack("<II", d[off:off + 8])
    assert btype == 0x004E4942  # BIN\0
    binchunk = d[off + 8:off + 8 + blen]
    assert len(gltf.get("buffers", [])) == 1
    assert gltf["buffers"][0].get("byteLength", blen) <= blen
    return gltf, bytearray(binchunk[:gltf["buffers"][0]["byteLength"]])

def accessor_array(gltf, binchunk, idx):
    a = gltf["accessors"][idx]
    bv = gltf["bufferViews"][a["bufferView"]]
    assert bv.get("byteStride") in (None, 12), "strided POSITION unsupported"
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    dtype = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[a["componentType"]]
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    arr = np.frombuffer(bytes(binchunk), dtype=dtype, count=a["count"] * ncomp,
                        offset=start).reshape(a["count"], ncomp)
    return arr

def append_view(gltf, binchunk, data, target=34962):
    while len(binchunk) % 4:
        binchunk.append(0)
    off = len(binchunk)
    binchunk.extend(data)
    gltf["bufferViews"].append({"buffer": 0, "byteOffset": off,
                                "byteLength": len(data), "target": target})
    return len(gltf["bufferViews"]) - 1

def convert(src, dst, scale):
    gltf, binchunk = read_glb(src)
    # shape guards (verified for all 35 selected kit files)
    assert not gltf.get("textures") and not gltf.get("images"), src
    for n in gltf.get("nodes", []):
        assert "matrix" not in n and "scale" not in n and "rotation" not in n, (src, n)
        if "translation" in n:
            n["translation"] = [v * scale for v in n["translation"]]
    mats = gltf.get("materials", [])
    tris = verts = 0
    mn = [1e18] * 3; mx = [-1e18] * 3
    for mesh in gltf["meshes"]:
        for prim in mesh["primitives"]:
            assert set(prim["attributes"]) <= {"POSITION", "NORMAL", "TEXCOORD_0"}, src
            pos_idx = prim["attributes"]["POSITION"]
            pos = accessor_array(gltf, binchunk, pos_idx).astype(np.float64)
            count = len(pos)
            verts += count
            if "indices" in prim:
                tris += gltf["accessors"][prim["indices"]]["count"] // 3
            # scaled positions as a NEW accessor (original bytes left in place)
            scaled = (pos * scale).astype("<f4")
            for i in range(3):
                mn[i] = min(mn[i], float(scaled[:, i].min()))
                mx[i] = max(mx[i], float(scaled[:, i].max()))
            bv = append_view(gltf, binchunk, scaled.tobytes())
            gltf["accessors"].append({
                "bufferView": bv, "componentType": 5126, "count": count,
                "type": "VEC3",
                "min": [float(scaled[:, i].min()) for i in range(3)],
                "max": [float(scaled[:, i].max()) for i in range(3)]})
            prim["attributes"]["POSITION"] = len(gltf["accessors"]) - 1
            # baseColorFactor -> COLOR_0
            mat = mats[prim["material"]] if "material" in prim else {}
            rgba = mat.get("pbrMetallicRoughness", {}).get(
                "baseColorFactor", [1, 1, 1, 1])
            col = np.tile((np.clip(rgba, 0, 1) * 255).round().astype(np.uint8),
                          (count, 1))
            bv = append_view(gltf, binchunk, col.tobytes())
            gltf["accessors"].append({
                "bufferView": bv, "componentType": 5121, "count": count,
                "type": "VEC4", "normalized": True})
            prim["attributes"]["COLOR_0"] = len(gltf["accessors"]) - 1
            prim["material"] = 0
            prim["attributes"].pop("TEXCOORD_0", None)
    gltf["materials"] = [{
        "name": "vertex_color_workbench",
        "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1],
                                 "metallicFactor": 0.0, "roughnessFactor": 0.9},
        "doubleSided": True}]
    gltf.setdefault("asset", {})["generator"] = \
        "ep1-v7-props convert_glb_vertex_colors.py (CC0 kit-cidade-lowpoly)"
    gltf["buffers"][0]["byteLength"] = len(binchunk)
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    binchunk += b"\0" * (-len(binchunk) % 4)
    total = 12 + 8 + len(js) + 8 + len(binchunk)
    with open(dst, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack("<II", len(binchunk), 0x004E4942)); f.write(binchunk)
    return {"tris": tris, "verts": verts,
            "dims_scaled": [round(mx[i] - mn[i], 2) for i in range(3)],
            "min_scaled": [round(v, 2) for v in mn],
            "bytes": total}

if __name__ == "__main__":
    if sys.argv[1] == "--batch":
        manifest = json.load(open(sys.argv[2]))
        src_root, out_dir = sys.argv[3], sys.argv[4]
        os.makedirs(out_dir, exist_ok=True)
        for p in manifest["props"]:
            name = os.path.splitext(os.path.basename(p["src"]))[0] + "_vc.glb"
            info = convert(os.path.join(src_root, p["src"]),
                           os.path.join(out_dir, name), p["scale"])
            p.update(info); p["out"] = name
            print(name, "scale", p["scale"], "dims", info["dims_scaled"],
                  "tris", info["tris"])
        json.dump(manifest, open(sys.argv[2], "w"), indent=1)
    else:
        print(convert(sys.argv[1], sys.argv[2], float(sys.argv[3])))
