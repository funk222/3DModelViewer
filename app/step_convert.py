"""Convert STEP / IGES CAD files to STL bytes with OpenCascade (build123d).

Used by the 3D Model Viewer desktop exe: the browser page cannot parse
STEP/IGES, so the Python wrapper converts them and injects the STL back
into the page through window.viewerAddMesh().

Same module runs on the Windows exe (PyInstaller bundle) and in local
tests — keep the API small: convert_cad_to_stl_bytes(path) -> bytes.
"""
import os
import tempfile

from build123d import Shape, export_stl, import_step

CAD_EXTS = (".step", ".stp", ".iges", ".igs")


def _import_iges(path):
    """build123d 0.13 has no IGES importer — read it with OCP directly."""
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.IGESControl import IGESControl_Reader

    reader = IGESControl_Reader()
    if reader.ReadFile(path) != IFSelect_RetDone:
        raise ValueError("IGES read failed: %s" % os.path.basename(path))
    reader.TransferRoots()
    shape = reader.OneShape()
    if shape is None or shape.IsNull():
        raise ValueError("IGES file contains no shape: %s" % os.path.basename(path))
    return Shape(shape)


def convert_cad_to_stl_bytes(path):
    """Read a STEP/IGES file, return STL file bytes (binary STL)."""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".step", ".stp"):
        obj = import_step(path)
    elif ext in (".iges", ".igs"):
        obj = _import_iges(path)
    else:
        raise ValueError("unsupported CAD format: %s" % ext)
    if obj is None:
        raise ValueError("no shape in file: %s" % os.path.basename(path))
    with tempfile.TemporaryDirectory() as td:
        stl_path = os.path.join(td, "out.stl")
        export_stl(obj, stl_path)
        with open(stl_path, "rb") as f:
            data = f.read()
    if len(data) < 84:
        raise ValueError("conversion produced no mesh: %s" % os.path.basename(path))
    return data
