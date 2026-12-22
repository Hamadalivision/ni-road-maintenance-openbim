"""Shared IFC set-up for Step 06: SI units in metres and georeferencing to EPSG:29902."""
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.api.root, ifcopenshell.api.unit, ifcopenshell.api.context, ifcopenshell.api.georeference  # noqa: E401

E0, N0 = 300000.0, 370000.0      # local origin, Irish Grid metres


def new_model(project_name, site_name):
    A = ifcopenshell.api
    f = ifcopenshell.file(schema="IFC4X3_ADD2")
    project = A.root.create_entity(f, ifc_class="IfcProject", name=project_name)
    u = A.unit
    length = u.add_si_unit(f, unit_type="LENGTHUNIT")                     # metre
    units = [length, u.add_si_unit(f, unit_type="AREAUNIT"), u.add_si_unit(f, unit_type="VOLUMEUNIT"),
             u.add_si_unit(f, unit_type="MASSUNIT", prefix="KILO"), u.add_si_unit(f, unit_type="PLANEANGLEUNIT"),
             u.add_si_unit(f, unit_type="TIMEUNIT"), u.add_monetary_unit(f, currency="GBP")]
    A.unit.assign_unit(f, units=units)
    model = A.context.add_context(f, context_type="Model")
    body = A.context.add_context(f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=model)
    A.context.add_context(f, context_type="Model", context_identifier="Axis", target_view="GRAPH_VIEW", parent=model)
    A.georeference.add_georeferencing(f)
    A.georeference.edit_georeferencing(f, projected_crs={"Name": "EPSG:29902", "Description": "TM65 / Irish Grid"},
                                       coordinate_operation={"Eastings": E0, "Northings": N0, "OrthogonalHeight": 0.0,
                                                             "Scale": 1.0})
    f.by_type("IfcProjectedCRS")[0].MapUnit = length
    site = A.root.create_entity(f, ifc_class="IfcSite", name=site_name)
    ifcopenshell.api.aggregate.assign_object(f, relating_object=project, products=[site])
    ax0 = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    site.ObjectPlacement = f.createIfcLocalPlacement(None, ax0)
    return f, project, site, body
