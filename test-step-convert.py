"""Local test for app/step_convert.py (runs in the Linux CAD venv)."""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "app"))
from step_convert import convert_cad_to_stl_bytes


def stl_triangles(data):
    assert data[:5] != b"solid" or len(data) < 84, "unexpected ascii stl"
    (n,) = struct.unpack_from("<I", data, 80)
    assert 84 + 50 * n == len(data), "size mismatch: n=%d len=%d" % (n, len(data))
    return n


fails = 0
# 1. Real STEP: tip housing (10")
step = "/home/hatch/workspace/goals/esp32-s3/files/enclosure-v3/enclosure-v3-housing-tip-10inch.step"
data = convert_cad_to_stl_bytes(step)
n = stl_triangles(data)
print("STEP housing-tip-10inch -> STL triangles:", n, "bytes:", len(data))
if n < 1000:
    print("FAIL: too few triangles"); fails += 1
else:
    print("PASS step")

# 2. IGES round-trip: write a box to IGES with OCP, convert it back.
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.IGESControl import IGESControl_Writer
from OCP.Interface import Interface_Static

w = IGESControl_Writer()
w.AddShape(BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 0), 10.0, 20.0, 30.0).Shape())
iges_path = "/tmp/test-box.iges"
assert w.Write(iges_path), "iges write failed"
data2 = convert_cad_to_stl_bytes(iges_path)
n2 = stl_triangles(data2)
print("IGES box 10x20x30 -> STL triangles:", n2, "bytes:", len(data2))
if n2 != 12:
    print("FAIL: box must be 12 triangles"); fails += 1
else:
    print("PASS iges")

# 3. Unsupported extension must raise.
try:
    convert_cad_to_stl_bytes("/tmp/x.txt")
    print("FAIL: txt should raise"); fails += 1
except ValueError as e:
    print("PASS unsupported raises:", e)

print("FAILURES:", fails)
sys.exit(1 if fails else 0)
