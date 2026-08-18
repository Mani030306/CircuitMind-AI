"""
Circuit Design Recommender
===========================
Given basic user requirements for ANY circuit project (charger, generic PCB,
laptop motherboard, power supply, etc.), this engine returns THREE tiered
build recommendations:

    1. BUDGET   -> cheapest viable circuit, lower component quality (explicitly flagged)
    2. MEDIUM   -> balanced cost vs. quality
    3. PREMIUM  -> highest quality components, highest cost, best warranty/reliability

For "charger" circuits specifically, it cross-references a curated dataset of
~18 currently popular commercial chargers (data/chargers_dataset.csv) compiled
from 2026 product-review sources (Tom's Hardware, Engadget, Alphonsolabs,
SmartGadgetKit, Digital NPQ, The Gadgeteer, Digitech Bytes — see the "source"
column in the CSV for the specific article each row came from).

For any OTHER circuit type (generic PCB, laptop board, power supply, etc.)
there is no public retail price list to cross-reference, so the engine uses
built-in ENGINEERING TEMPLATES (typical component classes + typical price
bands for that tier) based on standard electronics design practice. This is
clearly labeled in the output so it is never confused with scraped market data.
"""

import csv
import os
from dataclasses import dataclass, field
from typing import Optional

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "chargers_dataset.csv")


# ---------------------------------------------------------------------------
# 1. USER REQUIREMENTS
# ---------------------------------------------------------------------------
@dataclass
class Requirements:
    circuit_type: str                 # "charger", "pcb", "laptop_board", "generic"
    power_watts: float = 0            # required wattage / power budget
    ports_or_interfaces: int = 1      # number of outputs / connectors / interfaces
    protocols: list = field(default_factory=list)   # e.g. ["PD 3.0", "PPS"] or ["USB", "I2C"]
    max_budget_usd: Optional[float] = None
    notes: str = ""


# ---------------------------------------------------------------------------
# 2. CHARGER DATASET LOOKUP
# ---------------------------------------------------------------------------
def load_charger_dataset():
    rows = []
    with open(DATA_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            r["wattage"] = float(r["wattage"])
            r["ports"] = int(r["ports"])
            r["price_usd"] = float(r["price_usd"])
            r["warranty_months"] = int(r["warranty_months"])
            rows.append(r)
    return rows


def pick_charger_tier(rows, req: Requirements, tier: str):
    """Pick the best-fit charger row for a given quality tier that still
    meets the user's minimum wattage / port requirements."""
    candidates = [
        r for r in rows
        if r["quality_tier"] == tier
        and r["wattage"] >= req.power_watts
        and r["ports"] >= req.ports_or_interfaces
    ]
    if not candidates:
        # relax the port constraint first, then the wattage constraint
        candidates = [r for r in rows if r["quality_tier"] == tier and r["wattage"] >= req.power_watts]
    if not candidates:
        candidates = [r for r in rows if r["quality_tier"] == tier]
    if not candidates:
        return None
    # within a tier, prefer the cheapest option that clears the requirement
    return sorted(candidates, key=lambda r: r["price_usd"])[0]


# ---------------------------------------------------------------------------
# 3. GENERIC ENGINEERING TEMPLATES (used for non-charger circuit types, and
#    as the fallback narrative layer for chargers too)
# ---------------------------------------------------------------------------
TEMPLATES = {
    "charger": {
        "budget": dict(
            quality_note="Lowest acceptable quality tier. Works, but tighter tolerances, "
                          "weaker protection circuitry, and shorter real-world lifespan. "
                          "Acceptable for light/occasional use, NOT recommended for expensive devices.",
            components=[
                "Generic/unbranded PWM or PD controller IC (loose datasheet tolerances)",
                "Silicon MOSFETs (not GaN) -> more heat, bulkier heatsinking needed",
                "Single or double-layer PCB, thin copper (0.5-1oz)",
                "Basic electrolytic capacitors (non-branded, lower ripple current rating)",
                "Minimal protection: over-current protection (OCP) only, often no OTP/OVP",
                "Small ferrite-core flyback transformer, low insulation margin",
            ],
            price_band="$8 - $22",
            warranty="0-18 months (often none, or short seller-only warranty)",
        ),
        "medium": dict(
            quality_note="Balanced tier: name-brand components, GaN or hybrid GaN/Si switching, "
                          "solid protection stack. Good for daily use across phones/tablets/light laptops.",
            components=[
                "Branded PD 3.0 / PPS controller IC with documented tolerances",
                "GaN FET primary switch (cooler running, smaller form factor) or high-grade Si",
                "3-4 layer PCB, 1oz+ copper, better thermal relief",
                "Solid polymer or branded electrolytic capacitors",
                "Full protection stack: OCP + OVP + OTP + short-circuit protection (SCP)",
                "Multi-output flyback design if multi-port, with basic dynamic power allocation",
            ],
            price_band="$22 - $60",
            warranty="12-24 months",
        ),
        "premium": dict(
            quality_note="Highest quality tier: premium GaN, multi-layer PCB, full smart "
                          "protection/monitoring stack, longest warranty. Recommended for expensive "
                          "laptops, multi-device charging, and long service life.",
            components=[
                "Advanced multi-port PMIC with dynamic power allocation across ports",
                "Premium-grade GaN FETs (higher switching frequency, lower losses)",
                "4-6 layer PCB, thick copper, dedicated thermal vias",
                "Automotive/industrial-grade capacitors and inductors",
                "Full active protection: OCP + OVP + OTP + SCP + real-time thermal throttling, "
                "sometimes with a status display / per-port monitoring MCU",
                "EPR (Extended Power Range) PD 3.1 support for 100-240W class output",
            ],
            price_band="$56 - $110+",
            warranty="24 months (often extendable)",
        ),
    },
    "pcb": {
        "budget": dict(
            quality_note="Prototype/hobby-grade. Fine for proof-of-concept, not for production or "
                          "high-reliability use.",
            components=[
                "2-layer FR-4 (standard Tg ~130-140C), 1oz copper",
                "HASL (Hot Air Solder Leveling) surface finish",
                "±10% tolerance passive components (generic resistors/capacitors)",
                "No conformal coating, no impedance control",
                "Basic silkscreen, no gold fingers unless explicitly needed",
            ],
            price_band="$1 - $5 per board (in small proto runs of 5-10)",
            warranty="None (fabricator replaces only for verified fab defects)",
        ),
        "medium": dict(
            quality_note="Solid small-batch production quality. Good documentation and repeatable "
                          "process control.",
            components=[
                "4-layer FR-4 (high-Tg 150-170C), 1-2oz copper",
                "ENIG (Immersion Gold) surface finish for reliable soldering",
                "±5% or better tolerance passives, name-brand ICs with full datasheets",
                "Basic controlled impedance on high-speed traces",
                "AOI (Automated Optical Inspection) included by most fab houses at this tier",
            ],
            price_band="$3 - $15 per board (batches of 10-50)",
            warranty="Fab defect warranty, typically 6-12 months on assembly",
        ),
        "premium": dict(
            quality_note="Production/industrial grade. Suitable for products shipped to customers, "
                          "or safety-critical/medical/automotive-adjacent designs.",
            components=[
                "6+ layer high-Tg FR-4 or Rogers/PTFE for RF sections",
                "ENIG or ENEPIG finish, controlled impedance across all high-speed nets",
                "±1% precision passives, automotive/industrial-grade ICs (AEC-Q qualified where relevant)",
                "Full conformal coating + thermal via arrays for power sections",
                "100% E-test + AOI + X-ray inspection on BGA/QFN parts",
            ],
            price_band="$15 - $60+ per board (depends heavily on layer count & tolerances)",
            warranty="12-24 months on assembly + component manufacturer warranties",
        ),
    },
    "laptop_board": {
        "budget": dict(
            quality_note="Entry-level motherboard-class design. Functional but limited power "
                          "delivery headroom and thinner thermal/VRM design.",
            components=[
                "4-layer PCB, budget VRM (3-4 phase) with generic MOSFETs",
                "Basic PMIC without advanced dynamic voltage scaling",
                "Standard SO-DIMM/soldered RAM controller traces, no strict length-matching review",
                "Minimal EMI shielding, basic ferrite beads only",
            ],
            price_band="$25 - $50 (bare board, small-batch fab + basic assembly)",
            warranty="Fab/assembly defect warranty only, ~6 months",
        ),
        "medium": dict(
            quality_note="Balanced mainstream laptop-board quality — what most mid-range consumer "
                          "laptops actually ship with.",
            components=[
                "6-8 layer PCB with proper stack-up for signal integrity",
                "6+ phase VRM, name-brand MOSFETs and inductors",
                "Full PMIC with dynamic voltage/frequency scaling support",
                "Length-matched high-speed traces (RAM, PCIe) reviewed against datasheet rules",
                "Standard EMI shielding cans over RF/PMIC sections",
            ],
            price_band="$50 - $120 (bare board + assembly, small-batch)",
            warranty="12 months typical on assembly",
        ),
        "premium": dict(
            quality_note="High-end/workstation-class board design — the tier used for gaming or "
                          "professional workstation laptops.",
            components=[
                "10-14 layer PCB, controlled impedance across all high-speed buses",
                "10+ phase VRM, premium (often DrMOS) power stages",
                "Advanced multi-rail PMIC with per-core/per-rail voltage control",
                "Rigorous signal integrity simulation on RAM/PCIe/Thunderbolt traces",
                "Full EMI shielding, vapor-chamber-ready thermal pad zones",
            ],
            price_band="$120 - $300+ (bare board + assembly, small-batch)",
            warranty="24 months on assembly + component-level manufacturer warranties",
        ),
    },
    "generic": {
        "budget": dict(
            quality_note="Lowest-cost viable build. Loosely toleranced generic parts; fine for "
                          "prototyping or low-stakes hobby projects, not for production.",
            components=[
                "Generic/unbranded ICs and passives (wide tolerance bands)",
                "Minimal protection circuitry (fuse or basic OCP only)",
                "Lowest layer-count PCB the design allows",
                "No conformal coating / no extensive test coverage",
            ],
            price_band="Low (roughly 40-60% of the medium tier cost)",
            warranty="Little to none",
        ),
        "medium": dict(
            quality_note="Balanced cost vs. quality — name-brand core ICs, adequate protection, "
                          "good for small-batch production or serious personal projects.",
            components=[
                "Branded core IC(s) with documented tolerances",
                "Standard protection stack appropriate to the circuit (OCP/OVP/ESD as relevant)",
                "PCB layer count sized to the signal complexity, ENIG finish",
                "Basic test coverage (continuity + functional test)",
            ],
            price_band="Moderate (baseline reference cost)",
            warranty="6-12 months typical",
        ),
        "premium": dict(
            quality_note="Highest-quality build — tightest tolerances, most robust protection, "
                          "best for products that must be reliable in the field.",
            components=[
                "Automotive/industrial-grade core ICs and passives",
                "Full protection + monitoring stack",
                "Higher layer-count PCB with controlled impedance where relevant",
                "100% functional test + burn-in where applicable",
            ],
            price_band="High (roughly 2-3x the medium tier cost)",
            warranty="12-24 months",
        ),
    },
}


# ---------------------------------------------------------------------------
# 4. RECOMMENDATION BUILDER
# ---------------------------------------------------------------------------
def build_recommendation(req: Requirements):
    circuit_type = req.circuit_type.lower().strip()
    if circuit_type not in TEMPLATES:
        circuit_type = "generic"

    template = TEMPLATES[circuit_type]
    result = {"circuit_type": circuit_type, "tiers": {}}

    charger_rows = None
    if circuit_type == "charger":
        charger_rows = load_charger_dataset()

    for tier in ("budget", "medium", "premium"):
        entry = dict(template[tier])  # copy the engineering-template narrative
        if charger_rows:
            match = pick_charger_tier(charger_rows, req, tier)
            if match:
                entry["reference_product"] = match["product_name"]
                entry["reference_price_usd"] = match["price_usd"]
                entry["reference_warranty_months"] = match["warranty_months"]
                entry["reference_specs"] = (
                    f"{match['wattage']:.0f}W, {match['ports']} port(s), "
                    f"{match['fast_charge_protocols']}, {match['transformer_gan_or_si']} switching, "
                    f"{match['pcb_layers']} PCB, {match['protection_features']}"
                )
                entry["reference_source"] = match["source"]
        result["tiers"][tier] = entry

    return result


# ---------------------------------------------------------------------------
# 5. REPORT FORMATTER
# ---------------------------------------------------------------------------
def format_report(req: Requirements, rec: dict) -> str:
    lines = []
    lines.append("=" * 78)
    lines.append(f"CIRCUIT DESIGN RECOMMENDATION — {req.circuit_type.upper()}")
    lines.append("=" * 78)
    lines.append(f"Requirement: {req.power_watts:.0f}W | {req.ports_or_interfaces} port(s)/interface(s) "
                 f"| protocols: {', '.join(req.protocols) if req.protocols else 'none specified'}")
    if req.max_budget_usd:
        lines.append(f"Budget cap given by user: ${req.max_budget_usd:.2f}")
    if req.notes:
        lines.append(f"Notes: {req.notes}")
    lines.append("")

    tier_titles = {
        "budget": "1) BUDGET-FRIENDLY  (lower component quality — flagged explicitly)",
        "medium": "2) BALANCED / MEDIUM COST  (balanced cost vs. quality)",
        "premium": "3) PREMIUM / HIGH QUALITY  (highest cost, highest quality)",
    }

    for tier in ("budget", "medium", "premium"):
        entry = rec["tiers"][tier]
        lines.append("-" * 78)
        lines.append(tier_titles[tier])
        lines.append("-" * 78)
        lines.append(f"Quality note: {entry['quality_note']}")
        lines.append("Components / build spec:")
        for c in entry["components"]:
            lines.append(f"   - {c}")
        lines.append(f"Typical price band (engineering estimate): {entry['price_band']}")
        lines.append(f"Typical warranty: {entry['warranty']}")
        if "reference_product" in entry:
            lines.append("")
            lines.append(f"Closest real-world reference product: {entry['reference_product']}")
            lines.append(f"   Price: ${entry['reference_price_usd']:.2f}  |  "
                         f"Warranty: {entry['reference_warranty_months']} months")
            lines.append(f"   Specs: {entry['reference_specs']}")
            lines.append(f"   Source: {entry['reference_source']}")
        lines.append("")

    lines.append("=" * 78)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 6. SIMPLE CLI ENTRY POINT
# ---------------------------------------------------------------------------
def interactive_run():
    print("Circuit Design Recommender")
    print("Supported circuit_type values: charger, pcb, laptop_board, generic\n")
    circuit_type = input("Circuit type (charger/pcb/laptop_board/generic): ").strip() or "generic"
    power = input("Power requirement in watts (e.g. 65): ").strip()
    power = float(power) if power else 0
    ports = input("Number of ports/interfaces needed (e.g. 2): ").strip()
    ports = int(ports) if ports else 1
    protocols_raw = input("Protocols/features needed, comma separated (e.g. PD 3.0, PPS) [optional]: ").strip()
    protocols = [p.strip() for p in protocols_raw.split(",")] if protocols_raw else []
    budget_raw = input("Max budget in USD [optional, press enter to skip]: ").strip()
    max_budget = float(budget_raw) if budget_raw else None
    notes = input("Any other notes [optional]: ").strip()

    req = Requirements(
        circuit_type=circuit_type,
        power_watts=power,
        ports_or_interfaces=ports,
        protocols=protocols,
        max_budget_usd=max_budget,
        notes=notes,
    )
    rec = build_recommendation(req)
    print("\n" + format_report(req, rec))


if __name__ == "__main__":
    interactive_run()
