"""
Quick non-interactive demo. Run this to see sample output without typing
anything in — useful for testing or for showing what the tool produces.
"""
from recommender import Requirements, build_recommendation, format_report

examples = [
    Requirements(
        circuit_type="charger",
        power_watts=65,
        ports_or_interfaces=2,
        protocols=["PD 3.0", "PPS"],
        notes="Need to charge a laptop + phone at once",
    ),
    Requirements(
        circuit_type="pcb",
        power_watts=0,
        ports_or_interfaces=4,
        protocols=["I2C", "USB"],
        notes="Small sensor board prototype -> production run",
    ),
    Requirements(
        circuit_type="laptop_board",
        power_watts=100,
        ports_or_interfaces=1,
        protocols=["PCIe", "DDR"],
        notes="Mid-range gaming laptop motherboard",
    ),
]

for req in examples:
    rec = build_recommendation(req)
    print(format_report(req, rec))
    print("\n")
