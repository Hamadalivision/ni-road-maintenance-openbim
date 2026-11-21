# Dynamo for Civil 3D 2026 - Python Script node (engine: CPython3 or PythonNet3)
#
# Civil 3D check of the regulating volumes computed in Python (geometry.py / export_c3d.py).
# For every overlay sample listed in civil3d_inputs/c3d_batch.csv:
#   1. EG surface      : TIN from the 1 m LiDAR DEM (<sid>_dtm.asc), clipped to the carriageway boundary
#   2. DESIGN surface  : TIN from the design points (<sid>_design_points.csv), same boundary
#   3. VOL surface     : TIN volume surface EG -> DESIGN; Civil 3D reports fill, cut and net volume
#   4. Alignment + EG profile from the centreline (for drawings and figures; optional)
# Results are written to civil3d_inputs/c3d_results.csv and returned as OUT.
#
# IN[0] : folder path of civil3d_inputs (string). Open a drawing set to TM65 Irish Grid first.

import clr
import csv
import os
import traceback

clr.AddReference("AcMgd")
clr.AddReference("AcCoreMgd")
clr.AddReference("AcDbMgd")
clr.AddReference("AecBaseMgd")
clr.AddReference("AecPropDataMgd")
clr.AddReference("AeccDbMgd")

from Autodesk.AutoCAD.ApplicationServices import Application
from Autodesk.AutoCAD.DatabaseServices import OpenMode, Polyline, BlockTableRecord, ObjectId
from Autodesk.AutoCAD.Geometry import Point2d, Point3d, Point2dCollection, Point3dCollection
from Autodesk.Civil.ApplicationServices import CivilApplication
from Autodesk.Civil.DatabaseServices import TinSurface, TinVolumeSurface, Alignment, Profile
try:
    from Autodesk.Civil import SurfaceBoundaryType
except ImportError:
    from Autodesk.Civil.DatabaseServices import SurfaceBoundaryType
try:
    from Autodesk.Civil.DatabaseServices import PolylineOptions
except ImportError:
    from Autodesk.Civil import PolylineOptions

BASE = IN[0]
adoc = Application.DocumentManager.MdiActiveDocument
cdoc = CivilApplication.ActiveDocument
db = adoc.Database


def read_rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def boundary_collection(d, sid, step=5):
    ring = read_rows(os.path.join(d, sid + "_boundary.csv"))
    pts = ring[::step]
    if pts[-1] is not ring[-1]:
        pts.append(ring[-1])
    pc = Point2dCollection()
    for p in pts:
        pc.Add(Point2d(float(p["x"]), float(p["y"])))
    return pc


batch = read_rows(os.path.join(BASE, "c3d_batch.csv"))
results = []
with adoc.LockDocument():
    for row in batch:
        sid = row["sample_id"]
        d = os.path.join(BASE, sid)
        res = {"sample_id": sid, "status": "", "fill_m3": "", "cut_m3": "", "net_m3": "",
               "py_regulating_m3": row["py_regulating_m3"],
               "py_net_design_minus_raw_m3": row["py_net_design_minus_raw_m3"],
               "alignment": "", "error": ""}
        try:
            with db.TransactionManager.StartTransaction() as t:
                bnd = boundary_collection(d, sid)
                # 1. existing ground from the LiDAR DEM
                eg_id = TinSurface.Create(db, sid + "_EG")
                eg = t.GetObject(eg_id, OpenMode.ForWrite)
                eg.DEMFilesDefinition.AddDEMFile(os.path.join(d, sid + "_dtm.asc"))
                eg.BoundariesDefinition.AddBoundaries(bnd, 0.1, SurfaceBoundaryType.Outer, True)
                # 2. design surface from points
                ds_id = TinSurface.Create(db, sid + "_DESIGN")
                ds = t.GetObject(ds_id, OpenMode.ForWrite)
                p3 = Point3dCollection()
                for p in read_rows(os.path.join(d, sid + "_design_points.csv")):
                    p3.Add(Point3d(float(p["x"]), float(p["y"]), float(p["z"])))
                ds.AddVertices(p3)
                ds.BoundariesDefinition.AddBoundaries(bnd, 0.1, SurfaceBoundaryType.Outer, True)
                # 3. volume surface
                vol_id = TinVolumeSurface.Create(sid + "_VOL", eg_id, ds_id)
                vol = t.GetObject(vol_id, OpenMode.ForRead)
                vp = vol.GetVolumeProperties()
                res["fill_m3"] = round(vp.UnadjustedFillVolume, 2)
                res["cut_m3"] = round(vp.UnadjustedCutVolume, 2)
                res["net_m3"] = round(vp.UnadjustedNetVolume, 2)
                # 4. alignment and EG profile (optional, for drawings)
                try:
                    bt = t.GetObject(db.BlockTableId, OpenMode.ForRead)
                    ms = t.GetObject(bt[BlockTableRecord.ModelSpace], OpenMode.ForWrite)
                    pl = Polyline()
                    for i, p in enumerate(read_rows(os.path.join(d, sid + "_alignment_xy.csv"))):
                        pl.AddVertexAt(i, Point2d(float(p["x"]), float(p["y"])), 0, 0, 0)
                    ms.AppendEntity(pl)
                    t.AddNewlyCreatedDBObject(pl, True)
                    opts = PolylineOptions()
                    opts.PlineId = pl.ObjectId
                    opts.AddCurvesBetweenTangents = False
                    opts.EraseExistingEntities = True
                    al_id = Alignment.Create(cdoc, opts, sid, ObjectId.Null, "0",
                                             cdoc.Styles.AlignmentStyles[0],
                                             cdoc.Styles.LabelSetStyles.AlignmentLabelSetStyles[0])
                    Profile.CreateFromSurface(sid + " EG", al_id, eg_id, db.Clayer,
                                              cdoc.Styles.ProfileStyles[0],
                                              cdoc.Styles.LabelSetStyles.ProfileLabelSetStyles[0])
                    res["alignment"] = "ok"
                except Exception as e:  # alignment is optional
                    res["alignment"] = "failed: " + str(e)[:120]
                t.Commit()
            res["status"] = "ok"
        except Exception as e:
            res["status"] = "failed"
            res["error"] = (str(e) + " | " + traceback.format_exc().splitlines()[-1])[:300]
        results.append(res)

out_path = os.path.join(BASE, "c3d_results.csv")
with open(out_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    w.writeheader()
    w.writerows(results)
OUT = [out_path] + [str(r) for r in results]
