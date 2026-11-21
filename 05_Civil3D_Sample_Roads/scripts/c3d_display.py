# Dynamo for Civil 3D 2026 - Python Script node (CPython3)
#
# Makes the sample roads visible in regulating_check.dwg:
#   - rebuilds every Sxx_EG / Sxx_DESIGN / Sxx_VOL surface and gives it a visible style
#   - draws the carriageway outline as a closed polyline on layer ROAD-CARRIAGEWAY
#   - creates the road alignment (stationed centreline) and its existing-ground profile
# Every step is guarded; a full log is written to civil3d_inputs/c3d_display_log.txt.
# IN[0] : folder path of civil3d_inputs (string)

import clr
import csv
import os
import traceback

BASE = IN[0]
LOG = []


def log(msg):
    LOG.append(str(msg))


def flush():
    with open(os.path.join(BASE, "c3d_display_log.txt"), "w") as f:
        f.write("\n".join(LOG))


try:
    clr.AddReference("AcMgd")
    clr.AddReference("AcCoreMgd")
    clr.AddReference("AcDbMgd")
    clr.AddReference("AecBaseMgd")
    clr.AddReference("AeccDbMgd")
    from Autodesk.AutoCAD.ApplicationServices import Application
    from Autodesk.AutoCAD.DatabaseServices import OpenMode, Polyline, ObjectId, LayerTableRecord
    from Autodesk.AutoCAD.Colors import Color, ColorMethod
    from Autodesk.AutoCAD.Geometry import Point2d
    from Autodesk.Civil.ApplicationServices import CivilApplication
    from Autodesk.Civil.DatabaseServices import Alignment, Profile
    try:
        from Autodesk.Civil.DatabaseServices import PolylineOptions
    except ImportError:
        from Autodesk.Civil import PolylineOptions
    log("imports ok")
except Exception:
    log("IMPORT FAILED\n" + traceback.format_exc())
    flush()
    raise

adoc = Application.DocumentManager.MdiActiveDocument
cdoc = CivilApplication.ActiveDocument
db = adoc.Database


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def ids_of(collection):
    out = []
    try:
        for i in collection:
            out.append(i)
    except Exception:
        n = collection.Count
        for k in range(n):
            out.append(collection.get_Item(k))
    return out


def safe_name(t, i):
    try:
        return t.GetObject(i, OpenMode.ForRead).Name
    except Exception:
        try:
            return i.GetObject(OpenMode.ForRead).Name
        except Exception:
            return ""


def pick(t, collection, wanted):
    ids = ids_of(collection)
    names = [safe_name(t, i) for i in ids]
    log("  styles available: " + ", ".join(n for n in names if n)[:400])
    for w in wanted:
        for i, nme in zip(ids, names):
            if w.lower() in nme.lower():
                return i, nme
    return ids[0], names[0]


def ensure_layer(t, name, aci):
    lt = t.GetObject(db.LayerTableId, OpenMode.ForRead)
    for lid in lt:
        if safe_name(t, lid) == name:
            return lid
    lt.UpgradeOpen()
    rec = LayerTableRecord()
    rec.Name = name
    rec.Color = Color.FromColorIndex(ColorMethod.ByAci, aci)
    lid = lt.Add(rec)
    t.AddNewlyCreatedDBObject(rec, True)
    return lid


try:
    with adoc.LockDocument():
        # ---- styles and surfaces
        with db.TransactionManager.StartTransaction() as t:
            ss_eg, n1 = pick(t, cdoc.Styles.SurfaceStyles, ["Contours 1m and 5m", "Contours", "Triangles"])
            ss_ds, n2 = pick(t, cdoc.Styles.SurfaceStyles, ["Triangles", "Border"])
            ss_vol, n3 = pick(t, cdoc.Styles.SurfaceStyles, ["Elevation Banding", "Banding", "Border"])
            log("surface styles: EG=%s DESIGN=%s VOL=%s" % (n1, n2, n3))
            nsurf = 0
            for sid in ids_of(cdoc.GetSurfaceIds()):
                s = t.GetObject(sid, OpenMode.ForWrite)
                sname = safe_name(t, sid)
                try:
                    s.Rebuild()
                except Exception as e:
                    log(sname + " rebuild failed: " + str(e)[:100])
                if sname.endswith("_EG"):
                    s.StyleId = ss_eg
                elif sname.endswith("_DESIGN"):
                    s.StyleId = ss_ds
                elif sname.endswith("_VOL"):
                    s.StyleId = ss_vol
                nsurf += 1
            t.Commit()
        log("surfaces rebuilt and styled: %d" % nsurf)
        flush()

        # ---- carriageway outlines and alignments, one transaction per sample
        with db.TransactionManager.StartTransaction() as t:
            lay_cw = ensure_layer(t, "ROAD-CARRIAGEWAY", 2)
            lay_al = ensure_layer(t, "ROAD-ALIGNMENT", 1)
            al_style, an = pick(t, cdoc.Styles.AlignmentStyles, ["Proposed", "Basic", "Standard"])
            al_lset, ln = pick(t, cdoc.Styles.LabelSetStyles.AlignmentLabelSetStyles, ["Major and Minor", "All", "Standard"])
            pr_style, pn = pick(t, cdoc.Styles.ProfileStyles, ["Existing Ground", "Basic", "Standard"])
            pr_lset, pln = pick(t, cdoc.Styles.LabelSetStyles.ProfileLabelSetStyles, ["Standard", "_No Labels"])
            t.Commit()
        log("alignment style=%s labels=%s profile style=%s labels=%s" % (an, ln, pn, pln))
        with db.TransactionManager.StartTransaction() as t:
            surf_by_name = {}
            for i in ids_of(cdoc.GetSurfaceIds()):
                surf_by_name[safe_name(t, i)] = i
            t.Commit()
        for r in rows(os.path.join(BASE, "c3d_batch.csv")):
            sid = r["sample_id"]
            d = os.path.join(BASE, sid)
            try:
                with db.TransactionManager.StartTransaction() as t:
                    ms = t.GetObject(db.CurrentSpaceId, OpenMode.ForWrite)
                    pl = Polyline()
                    for i, p in enumerate(rows(os.path.join(d, sid + "_boundary.csv"))[::2]):
                        pl.AddVertexAt(i, Point2d(float(p["x"]), float(p["y"])), 0, 0, 0)
                    pl.Closed = True
                    pl.LayerId = lay_cw
                    ms.AppendEntity(pl)
                    t.AddNewlyCreatedDBObject(pl, True)
                    cl = Polyline()
                    for i, p in enumerate(rows(os.path.join(d, sid + "_alignment_xy.csv"))):
                        cl.AddVertexAt(i, Point2d(float(p["x"]), float(p["y"])), 0, 0, 0)
                    ms.AppendEntity(cl)
                    t.AddNewlyCreatedDBObject(cl, True)
                    t.Commit()
                    cl_id = cl.ObjectId
                log(sid + " outline ok")
            except Exception:
                log(sid + " outline FAILED\n" + traceback.format_exc())
                continue
            try:
                with db.TransactionManager.StartTransaction() as t:
                    opts = PolylineOptions()
                    opts.PlineId = cl_id
                    opts.AddCurvesBetweenTangents = False
                    opts.EraseExistingEntities = True
                    al_id = Alignment.Create(cdoc, opts, sid + " centreline", ObjectId.Null, "ROAD-ALIGNMENT",
                                             al_style, al_lset)
                    if (sid + "_EG") in surf_by_name:
                        Profile.CreateFromSurface(sid + " EG", al_id, surf_by_name[sid + "_EG"], lay_al, pr_style, pr_lset)
                    t.Commit()
                log(sid + " alignment + profile ok")
            except Exception:
                log(sid + " alignment FAILED\n" + traceback.format_exc())
            flush()
except Exception:
    log("FAILED\n" + traceback.format_exc())
flush()
OUT = LOG
