"""System-provided starter templates, organized by trade.

Each starter is a ready-made, fully-editable checklist a company can adopt as a
draft and then tweak before publishing. They cover the common home-service trades;
the underlying inspection workflow is identical — only the checklist differs.
"""
from __future__ import annotations

STARTER_TEMPLATES: list[dict] = [
    {
        "key": "roofing_standard",
        "name": "Roof Inspection",
        "industry": "roofing",
        "description": "Exterior condition, gutters, and attic checks for a residential roof.",
        "schema": {
            "sections": [
                {
                    "key": "exterior",
                    "title": "Exterior",
                    "fields": [
                        {"key": "roof_material", "type": "select", "label": "Roof material", "options": ["Asphalt shingle", "Metal", "Tile", "Flat / Membrane", "Wood shake"], "required": True},
                        {"key": "roof_age", "type": "number", "label": "Approx. roof age (years)"},
                        {"key": "missing_shingles", "type": "boolean", "label": "Missing or damaged shingles", "required": True},
                        {"key": "damage_severity", "type": "select", "label": "Damage severity", "options": ["Minor", "Moderate", "Severe"], "visible_when": {"field": "missing_shingles", "equals": True}},
                        {"key": "flashing", "type": "pass_fail", "label": "Flashing & penetrations"},
                        {"key": "roof_photos", "type": "photo", "label": "Roof photos", "required": True},
                    ],
                },
                {
                    "key": "gutters",
                    "title": "Gutters & Drainage",
                    "fields": [
                        {"key": "gutters_condition", "type": "pass_fail", "label": "Gutter condition"},
                        {"key": "downspouts", "type": "pass_fail", "label": "Downspouts clear"},
                    ],
                },
                {
                    "key": "attic",
                    "title": "Attic / Interior",
                    "fields": [
                        {"key": "leaks", "type": "boolean", "label": "Signs of water intrusion"},
                        {"key": "notes", "type": "long_text", "label": "Notes"},
                    ],
                },
            ]
        },
    },
    {
        "key": "hvac_standard",
        "name": "HVAC System Inspection",
        "industry": "hvac",
        "description": "Heating and cooling system condition, performance, and safety.",
        "schema": {
            "sections": [
                {
                    "key": "system",
                    "title": "System",
                    "fields": [
                        {"key": "system_type", "type": "select", "label": "System type", "options": ["Central AC", "Heat pump", "Furnace", "Mini-split", "Boiler"], "required": True},
                        {"key": "unit_age", "type": "number", "label": "Unit age (years)"},
                        {"key": "filter_condition", "type": "select", "label": "Air filter", "options": ["Clean", "Dirty", "Needs replacement"]},
                        {"key": "refrigerant", "type": "pass_fail", "label": "Refrigerant charge"},
                    ],
                },
                {
                    "key": "performance",
                    "title": "Performance",
                    "fields": [
                        {"key": "supply_temp", "type": "measurement", "label": "Supply air temp", "unit": "°F"},
                        {"key": "thermostat", "type": "pass_fail", "label": "Thermostat operation"},
                        {"key": "unusual_noise", "type": "boolean", "label": "Unusual noise or vibration"},
                    ],
                },
                {
                    "key": "safety",
                    "title": "Safety",
                    "fields": [
                        {"key": "co_detector", "type": "boolean", "label": "CO detector present"},
                        {"key": "equipment_photos", "type": "photo", "label": "Equipment photos"},
                    ],
                },
            ]
        },
    },
    {
        "key": "plumbing_standard",
        "name": "Plumbing Inspection",
        "industry": "plumbing",
        "description": "Supply, fixtures, water heater, and drainage.",
        "schema": {
            "sections": [
                {
                    "key": "supply",
                    "title": "Water Supply",
                    "fields": [
                        {"key": "water_pressure", "type": "measurement", "label": "Water pressure", "unit": "psi"},
                        {"key": "visible_leaks", "type": "boolean", "label": "Visible leaks", "required": True},
                        {"key": "pipe_material", "type": "select", "label": "Pipe material", "options": ["Copper", "PEX", "PVC", "Galvanized", "Cast iron"]},
                    ],
                },
                {
                    "key": "fixtures",
                    "title": "Fixtures & Water Heater",
                    "fields": [
                        {"key": "faucets", "type": "pass_fail", "label": "Faucets & valves"},
                        {"key": "toilets", "type": "pass_fail", "label": "Toilets"},
                        {"key": "water_heater_age", "type": "number", "label": "Water heater age (years)"},
                    ],
                },
                {
                    "key": "drainage",
                    "title": "Drainage",
                    "fields": [
                        {"key": "drain_flow", "type": "pass_fail", "label": "Drain flow"},
                        {"key": "photos", "type": "photo", "label": "Photos"},
                        {"key": "notes", "type": "long_text", "label": "Notes"},
                    ],
                },
            ]
        },
    },
    {
        "key": "electrical_standard",
        "name": "Electrical Inspection",
        "industry": "electrical",
        "description": "Panel, circuits, and safety devices.",
        "schema": {
            "sections": [
                {
                    "key": "panel",
                    "title": "Service Panel",
                    "fields": [
                        {"key": "panel_type", "type": "select", "label": "Panel type", "options": ["Breaker", "Fuse", "Split-bus"]},
                        {"key": "amperage", "type": "number", "label": "Service amperage"},
                        {"key": "breakers", "type": "pass_fail", "label": "Breakers / connections"},
                        {"key": "corrosion", "type": "boolean", "label": "Corrosion or scorching", "required": True},
                    ],
                },
                {
                    "key": "circuits",
                    "title": "Circuits & Outlets",
                    "fields": [
                        {"key": "gfci", "type": "pass_fail", "label": "GFCI protection"},
                        {"key": "wiring_condition", "type": "select", "label": "Wiring condition", "options": ["Good", "Aging", "Hazardous"]},
                    ],
                },
                {
                    "key": "safety",
                    "title": "Safety",
                    "fields": [
                        {"key": "smoke_detectors", "type": "boolean", "label": "Smoke detectors present"},
                        {"key": "photos", "type": "photo", "label": "Photos"},
                    ],
                },
            ]
        },
    },
    {
        "key": "pest_standard",
        "name": "Pest Inspection",
        "industry": "pest_control",
        "description": "Activity, affected areas, and treatment recommendation.",
        "schema": {
            "sections": [
                {
                    "key": "findings",
                    "title": "Findings",
                    "fields": [
                        {"key": "pest_types", "type": "multi_select", "label": "Pests observed", "options": ["Termites", "Ants", "Roaches", "Rodents", "Bed bugs", "Wasps"]},
                        {"key": "activity_level", "type": "select", "label": "Activity level", "options": ["None", "Low", "Moderate", "Heavy"], "required": True},
                        {"key": "entry_points", "type": "boolean", "label": "Visible entry points"},
                    ],
                },
                {
                    "key": "areas",
                    "title": "Areas Inspected",
                    "fields": [
                        {"key": "kitchen", "type": "pass_fail", "label": "Kitchen"},
                        {"key": "basement", "type": "pass_fail", "label": "Basement / Crawlspace"},
                        {"key": "exterior", "type": "pass_fail", "label": "Exterior perimeter"},
                    ],
                },
                {
                    "key": "treatment",
                    "title": "Treatment",
                    "fields": [
                        {"key": "recommendation", "type": "long_text", "label": "Recommended treatment"},
                        {"key": "photos", "type": "photo", "label": "Photos"},
                    ],
                },
            ]
        },
    },
    {
        "key": "pool_standard",
        "name": "Pool Service Inspection",
        "industry": "pool_service",
        "description": "Water chemistry, equipment, and safety.",
        "schema": {
            "sections": [
                {
                    "key": "water",
                    "title": "Water Chemistry",
                    "fields": [
                        {"key": "ph", "type": "measurement", "label": "pH level", "unit": "pH"},
                        {"key": "chlorine", "type": "measurement", "label": "Chlorine", "unit": "ppm"},
                        {"key": "clarity", "type": "select", "label": "Water clarity", "options": ["Clear", "Cloudy", "Green"]},
                    ],
                },
                {
                    "key": "equipment",
                    "title": "Equipment",
                    "fields": [
                        {"key": "pump", "type": "pass_fail", "label": "Pump"},
                        {"key": "filter_condition", "type": "select", "label": "Filter", "options": ["Clean", "Needs cleaning", "Replace"]},
                        {"key": "heater", "type": "pass_fail", "label": "Heater"},
                    ],
                },
                {
                    "key": "safety",
                    "title": "Safety",
                    "fields": [
                        {"key": "fence", "type": "pass_fail", "label": "Barrier / fence"},
                        {"key": "photos", "type": "photo", "label": "Photos"},
                    ],
                },
            ]
        },
    },
    {
        "key": "chimney_standard",
        "name": "Chimney Inspection",
        "industry": "chimney",
        "description": "Structure, flue, and safety for a fireplace chimney.",
        "schema": {
            "sections": [
                {
                    "key": "structure",
                    "title": "Structure",
                    "fields": [
                        {"key": "masonry", "type": "select", "label": "Masonry condition", "options": ["Good", "Minor cracks", "Deteriorating"]},
                        {"key": "cap_present", "type": "boolean", "label": "Chimney cap present"},
                        {"key": "crown_cracks", "type": "boolean", "label": "Crown cracks"},
                    ],
                },
                {
                    "key": "flue",
                    "title": "Flue",
                    "fields": [
                        {"key": "creosote", "type": "select", "label": "Creosote level", "options": ["Light", "Moderate", "Heavy (Stage 3)"], "required": True},
                        {"key": "blockage", "type": "boolean", "label": "Blockage / obstruction"},
                        {"key": "liner", "type": "pass_fail", "label": "Liner condition"},
                    ],
                },
                {
                    "key": "safety",
                    "title": "Notes",
                    "fields": [
                        {"key": "photos", "type": "photo", "label": "Photos"},
                        {"key": "notes", "type": "long_text", "label": "Notes"},
                    ],
                },
            ]
        },
    },
    {
        "key": "home_inspection_standard",
        "name": "General Home Inspection",
        "industry": "home_inspection",
        "description": "Whole-home overview: exterior, interior, and major systems.",
        "schema": {
            "sections": [
                {
                    "key": "exterior",
                    "title": "Exterior",
                    "fields": [
                        {"key": "roof_condition", "type": "select", "label": "Roof condition", "options": ["Good", "Fair", "Poor"]},
                        {"key": "siding", "type": "pass_fail", "label": "Siding / cladding"},
                        {"key": "foundation_cracks", "type": "boolean", "label": "Foundation cracks"},
                    ],
                },
                {
                    "key": "interior",
                    "title": "Interior",
                    "fields": [
                        {"key": "walls_ceilings", "type": "pass_fail", "label": "Walls & ceilings"},
                        {"key": "floors", "type": "pass_fail", "label": "Floors"},
                        {"key": "windows_doors", "type": "pass_fail", "label": "Windows & doors"},
                    ],
                },
                {
                    "key": "systems",
                    "title": "Systems",
                    "fields": [
                        {"key": "hvac", "type": "pass_fail", "label": "HVAC"},
                        {"key": "electrical", "type": "pass_fail", "label": "Electrical"},
                        {"key": "plumbing", "type": "pass_fail", "label": "Plumbing"},
                        {"key": "photos", "type": "photo", "label": "Photos"},
                    ],
                },
            ]
        },
    },
    {
        "key": "solar_standard",
        "name": "Solar Installation Inspection",
        "industry": "solar",
        "description": "Array, electrical, and mounting for a residential PV system.",
        "schema": {
            "sections": [
                {
                    "key": "array",
                    "title": "Array",
                    "fields": [
                        {"key": "panel_count", "type": "number", "label": "Panel count"},
                        {"key": "shading", "type": "select", "label": "Shading", "options": ["None", "Partial", "Significant"]},
                        {"key": "panel_condition", "type": "pass_fail", "label": "Panel condition"},
                    ],
                },
                {
                    "key": "electrical",
                    "title": "Electrical",
                    "fields": [
                        {"key": "inverter", "type": "pass_fail", "label": "Inverter operation"},
                        {"key": "output", "type": "measurement", "label": "Measured output", "unit": "kW"},
                        {"key": "wiring", "type": "pass_fail", "label": "Wiring & conduit"},
                    ],
                },
                {
                    "key": "mounting",
                    "title": "Mounting & Roof",
                    "fields": [
                        {"key": "penetrations", "type": "boolean", "label": "Sealed roof penetrations"},
                        {"key": "photos", "type": "photo", "label": "Photos"},
                    ],
                },
            ]
        },
    },
    {
        "key": "home_inspection_sop",
        "name": "Home Inspection (Standards of Practice)",
        "industry": "home_inspection",
        "description": "General residential inspection covering the standard systems (InterNACHI/ASHI-aligned).",
        "schema": {
            "sections": [
                {"key": "exterior", "title": "Exterior & Grounds", "fields": [
                    {"key": "grading", "type": "pass_fail", "label": "Grading & drainage"},
                    {"key": "siding", "type": "pass_fail", "label": "Siding / cladding"},
                    {"key": "walkways", "type": "pass_fail", "label": "Walkways & driveway"},
                    {"key": "ext_photos", "type": "photo", "label": "Exterior photos"},
                ]},
                {"key": "roof", "title": "Roof", "fields": [
                    {"key": "roof_covering", "type": "pass_fail", "label": "Roof covering"},
                    {"key": "flashing", "type": "pass_fail", "label": "Flashing & penetrations"},
                    {"key": "gutters", "type": "pass_fail", "label": "Gutters & downspouts"},
                ]},
                {"key": "structure", "title": "Structure & Foundation", "fields": [
                    {"key": "foundation", "type": "pass_fail", "label": "Foundation"},
                    {"key": "framing", "type": "pass_fail", "label": "Framing (visible)"},
                    {"key": "cracks", "type": "boolean", "label": "Notable cracks / movement"},
                ]},
                {"key": "electrical", "title": "Electrical", "fields": [
                    {"key": "panel", "type": "pass_fail", "label": "Service panel"},
                    {"key": "gfci", "type": "pass_fail", "label": "GFCI/AFCI protection"},
                    {"key": "wiring", "type": "pass_fail", "label": "Visible wiring"},
                ]},
                {"key": "plumbing", "title": "Plumbing", "fields": [
                    {"key": "supply", "type": "pass_fail", "label": "Supply lines"},
                    {"key": "drains", "type": "pass_fail", "label": "Drains / waste"},
                    {"key": "water_heater", "type": "pass_fail", "label": "Water heater"},
                ]},
                {"key": "hvac", "title": "Heating & Cooling", "fields": [
                    {"key": "heating", "type": "pass_fail", "label": "Heating system"},
                    {"key": "cooling", "type": "pass_fail", "label": "Cooling system"},
                ]},
                {"key": "interior", "title": "Interior", "fields": [
                    {"key": "walls_ceilings", "type": "pass_fail", "label": "Walls & ceilings"},
                    {"key": "windows_doors", "type": "pass_fail", "label": "Windows & doors"},
                    {"key": "smoke_co", "type": "pass_fail", "label": "Smoke / CO detectors"},
                    {"key": "summary", "type": "long_text", "label": "Summary & recommendations"},
                ]},
            ]
        },
    },
    {
        "key": "wdi_termite",
        "name": "Wood-Destroying Insect (WDI) Report",
        "industry": "pest_control",
        "description": "Termite / WDI inspection in the NPMA-33 style.",
        "schema": {
            "sections": [
                {"key": "findings", "title": "Inspection Findings", "fields": [
                    {"key": "visible_evidence", "type": "boolean", "label": "Visible evidence of WDI", "required": True},
                    {"key": "wdi_type", "type": "select", "label": "Organism", "options": ["Subterranean termites", "Drywood termites", "Carpenter ants", "Wood-boring beetles", "Fungus / dry rot"], "visible_when": {"field": "visible_evidence", "equals": True}},
                    {"key": "live_activity", "type": "boolean", "label": "Live activity observed"},
                    {"key": "prior_treatment", "type": "boolean", "label": "Evidence of prior treatment"},
                    {"key": "damage", "type": "boolean", "label": "Visible damage present"},
                    {"key": "location", "type": "long_text", "label": "Location(s) of findings"},
                    {"key": "photos", "type": "photo", "label": "Photos"},
                ]},
                {"key": "conditions", "title": "Conducive Conditions", "fields": [
                    {"key": "moisture", "type": "boolean", "label": "Excess moisture / wood-soil contact"},
                    {"key": "recommendations", "type": "long_text", "label": "Recommendations"},
                ]},
            ]
        },
    },
    {
        "key": "wind_mitigation",
        "name": "Wind Mitigation Inspection",
        "industry": "home_inspection",
        "description": "Insurance wind-mitigation verification (roof, openings, attachments).",
        "schema": {
            "sections": [
                {"key": "roof", "title": "Roof", "fields": [
                    {"key": "roof_covering", "type": "select", "label": "Roof covering", "options": ["FBC equivalent", "Non-FBC", "Other"]},
                    {"key": "deck_attachment", "type": "select", "label": "Roof deck attachment", "options": ["A", "B", "C", "D"]},
                    {"key": "roof_wall", "type": "select", "label": "Roof-to-wall attachment", "options": ["Toe nail", "Clips", "Single wraps", "Double wraps"]},
                    {"key": "roof_shape", "type": "select", "label": "Roof geometry", "options": ["Hip", "Gable", "Flat", "Other"]},
                ]},
                {"key": "openings", "title": "Openings", "fields": [
                    {"key": "opening_protection", "type": "select", "label": "Opening protection", "options": ["All glazed impact-rated", "All openings protected", "None"]},
                    {"key": "sec_water", "type": "boolean", "label": "Secondary water resistance (SWR)"},
                    {"key": "photos", "type": "photo", "label": "Photos"},
                ]},
            ]
        },
    },
    {
        "key": "four_point",
        "name": "4-Point Inspection",
        "industry": "home_inspection",
        "description": "Insurance 4-point: roof, electrical, plumbing, HVAC.",
        "schema": {
            "sections": [
                {"key": "roof", "title": "Roof", "fields": [
                    {"key": "material", "type": "select", "label": "Roof material", "options": ["Asphalt shingle", "Metal", "Tile", "Flat"]},
                    {"key": "age", "type": "number", "label": "Age (years)"},
                    {"key": "condition", "type": "select", "label": "Condition", "options": ["Good", "Fair", "Poor"]},
                ]},
                {"key": "electrical", "title": "Electrical", "fields": [
                    {"key": "panel_type", "type": "text", "label": "Panel brand / type"},
                    {"key": "amps", "type": "number", "label": "Service (amps)"},
                    {"key": "hazards", "type": "boolean", "label": "Known hazards (FPE/Zinsco/knob-and-tube)"},
                ]},
                {"key": "plumbing", "title": "Plumbing", "fields": [
                    {"key": "supply_material", "type": "select", "label": "Supply material", "options": ["Copper", "PEX", "CPVC", "Polybutylene", "Galvanized"]},
                    {"key": "wh_age", "type": "number", "label": "Water heater age (years)"},
                    {"key": "leaks", "type": "boolean", "label": "Active leaks"},
                ]},
                {"key": "hvac", "title": "HVAC", "fields": [
                    {"key": "type", "type": "select", "label": "System type", "options": ["Central", "Heat pump", "Mini-split", "Window units", "None"]},
                    {"key": "hvac_age", "type": "number", "label": "Age (years)"},
                    {"key": "photos", "type": "photo", "label": "Photos"},
                ]},
            ]
        },
    },
    {
        "key": "radon",
        "name": "Radon Measurement",
        "industry": "home_inspection",
        "description": "Short-term radon test placement and results.",
        "schema": {
            "sections": [
                {"key": "placement", "title": "Test Placement", "fields": [
                    {"key": "device", "type": "select", "label": "Device type", "options": ["Continuous monitor", "Charcoal canister", "Alpha track"]},
                    {"key": "location", "type": "text", "label": "Placement location (lowest livable level)"},
                    {"key": "start", "type": "date", "label": "Start date/time"},
                    {"key": "closed_conditions", "type": "boolean", "label": "Closed-building conditions maintained"},
                ]},
                {"key": "result", "title": "Result", "fields": [
                    {"key": "avg_pcil", "type": "measurement", "label": "Average result", "unit": "pCi/L"},
                    {"key": "above_action", "type": "boolean", "label": "At/above 4.0 pCi/L action level"},
                    {"key": "notes", "type": "long_text", "label": "Notes / recommendations"},
                ]},
            ]
        },
    },
]

_BY_KEY = {t["key"]: t for t in STARTER_TEMPLATES}


def list_starters(trade: str | None = None) -> list[dict]:
    """Return starter metadata, trade-matched first when a trade is given."""
    def meta(t):
        return {
            "key": t["key"],
            "name": t["name"],
            "industry": t["industry"],
            "description": t["description"],
            "section_count": len(t["schema"]["sections"]),
            "field_count": sum(len(s["fields"]) for s in t["schema"]["sections"]),
        }

    items = [meta(t) for t in STARTER_TEMPLATES]
    if trade:
        items.sort(key=lambda m: m["industry"] != trade)
    return items


def get_starter(key: str) -> dict | None:
    return _BY_KEY.get(key)


def install_starter_templates(*, organization) -> list:
    """Create and publish the trade-matched starter for a new organization."""
    from .services.manage_template import (
        CreateTemplateCommand,
        create_template,
        publish_version,
    )

    trade = getattr(organization, "trade_type", "") or ""
    match = _BY_KEY.get(f"{trade}_standard")
    starters = [match] if match else [STARTER_TEMPLATES[0]]
    installed = []
    for starter in starters:
        version = create_template(
            CreateTemplateCommand(
                organization_id=organization.id,
                name=starter["name"],
                industry=starter["industry"],
                schema=starter["schema"],
            )
        )
        installed.append(publish_version(version_id=version.id, organization_id=organization.id))
    return installed
