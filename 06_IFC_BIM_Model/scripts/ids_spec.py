"""Information requirements of the two IFC models as IDS 1.0 (used by validate_ifc.py, fault_tests.py and the decision tool)."""
from ifctester import ids
V = ["IFC4X3_ADD2"]


def rng(lo=None, hi=None, above=None):
    o = {k: v for k, v in {"minInclusive": lo, "maxInclusive": hi, "minExclusive": above}.items() if v is not None}
    return ids.Restriction(base="double", options=o)


one_of = lambda *v: ids.Restriction(base="string", options={"enumeration": list(v)})


def S(name, *applies):
    s = ids.Specification(name=name, ifcVersion=V, minOccurs=1, maxOccurs="unbounded"); s.applicability += list(applies); return s


def req(s, pset, prop, dtype=None, value=None):
    s.requirements.append(ids.Property(propertySet=pset, baseName=prop, dataType=dtype, value=value, cardinality="required"))


def doc(title):
    return ids.Ids(title=title, author="research@example.org", description="Required properties, value ranges and allowed values")


def network_spec(carbon=True):
    d = doc("NI road maintenance: network model")
    s1 = S("Road section inventory", ids.Entity(name="IFCROADPART"))
    for p in ["SectionCode", "CouncilArea", "SectionType"]: req(s1, "NIRM_SectionInventory", p, "IFCLABEL")
    req(s1, "NIRM_SectionInventory", "RoadClass", "IFCLABEL", one_of("A", "B", "C", "M"))
    req(s1, "Pset_RoadDesignCriteriaCommon", "Crossfall", None, rng(0.0, 0.1))
    s2 = S("Pavement condition, size and geometry factor", ids.Entity(name="IFCPAVEMENT", predefinedType="FLEXIBLE"))
    req(s2, "Pset_Condition", "AssessmentCondition", None, one_of("Good", "Average", "Poor", "not modelled"))
    req(s2, "Pset_Condition", "AssessmentDate")
    req(s2, "Qto_PavementBaseQuantities", "NetArea", None, rng(above=0.0)); req(s2, "Pset_PavementCommon", "NominalWidth", None, rng(2.0, 40.0))
    for p in ["OverlayTonnesFactor", "OverlayTonnesFactor_RecordedPractice"]: req(s2, "NIRM_GeometryFactor", p, "IFCREAL", rng(1.0, 2.0))
    s3 = S("Maintenance task quantities", ids.Entity(name="IFCTASK"))
    req(s3, "NIRM_TreatmentQuantities", "Treatment", "IFCLABEL", one_of("surface_dressing", "resurfacing_40mm", "structural_overlay_100mm"))
    req(s3, "NIRM_TreatmentQuantities", "Area_m2", "IFCAREAMEASURE", rng(above=0.0))
    for p in ["Mass_Simple", "Mass_Geometry", "Mass_RecordedPractice"]: req(s3, "NIRM_TreatmentQuantities", p, "IFCMASSMEASURE", rng(0.0))
    req(s3, "NIRM_TreatmentQuantities", "Cost_GBP", "IFCMONETARYMEASURE", rng(above=0.0)); req(s3, "NIRM_TreatmentQuantities", "FinancialYear", "IFCLABEL")
    d.specifications += [s1, s2, s3]
    if carbon:
        s4 = S("Maintenance task carbon", ids.Entity(name="IFCTASK"))
        for p in ["Carbon_Simple_kgCO2e", "Carbon_Geometry_kgCO2e", "Carbon_RecordedPractice_kgCO2e"]: req(s4, "NIRM_CarbonA1A3", p, None, rng(0.0))
        req(s4, "NIRM_CarbonA1A3", "LifeCycleStage", None, "A1-A3"); d.specifications.append(s4)
    return d


def sample_spec():
    d = doc("NI road maintenance: sample roads")
    s1 = S("Sample road inventory", ids.Entity(name="IFCROADPART"))
    for p in ["SectionCode", "CouncilArea", "SectionType"]: req(s1, "NIRM_SectionInventory", p, "IFCLABEL")
    req(s1, "NIRM_SectionInventory", "RoadClass", "IFCLABEL", one_of("A", "B", "C", "M"))
    s2 = S("Overlay course quantities", ids.Entity(name="IFCCOURSE", predefinedType="PAVEMENT"))
    for p in ["Length", "Width", "Thickness", "Volume", "Weight"]: req(s2, "Qto_CourseBaseQuantities", p, None, rng(0.0))
    s3 = S("Course carbon", ids.Entity(name="IFCCOURSE", predefinedType="PAVEMENT")); req(s3, "NIRM_CarbonA1A3", "Carbon_kgCO2e", None, rng(0.0))
    d.specifications += [s1, s2, s3]
    return d
