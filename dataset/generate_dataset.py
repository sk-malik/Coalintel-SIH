"""
Synthetic training dataset generator for the CoalIntel AI document classifier.

IMPORTANT: This dataset is entirely SYNTHETIC (template-generated with randomized
mine names / years / figures). It is NOT real CMPDI/CIL data. It exists only to
give the classifier enough labeled examples per category to train on, since no
official dataset was available. Every row is tagged is_synthetic=True.

Run:
    python -m dataset.generate_dataset
Produces:
    dataset/mining_documents.csv   (columns: id, text, category, is_synthetic)
"""

import random
import csv
import os

random.seed(42)  # reproducible dataset across runs

OUT_PATH = os.path.join(os.path.dirname(__file__), "mining_documents.csv")  # lives in dataset/

SAMPLES_PER_CATEGORY = 18  # within the requested 15-20 range

MINES = [
    "Rajmahal OCP", "Jharia Underground Mine", "Talcher Coalfield Block C",
    "Korba Coalfield Complex", "North Karanpura Extension", "Gevra Opencast Project",
    "Amrapali Mine", "Kusmunda OCP", "Dipka Mine", "Sonepur Bazari Mine",
    "Bina Coal Mine", "Manikpur Colliery", "Piparwar OCP", "Chirimiri Colliery",
]

YEARS = list(range(2019, 2027))


def pick_mine():
    return random.choice(MINES)


def pick_year():
    return random.choice(YEARS)


def num(lo, hi, decimals=0):
    val = random.uniform(lo, hi)
    return round(val, decimals) if decimals else int(val)


# --- Per-category sentence pools. Each generator returns a fresh randomized paragraph. ---

def production_report():
    mine, year = pick_mine(), pick_year()
    raw = num(120000, 220000)
    target = raw + num(-15000, 20000)
    ob = num(4, 12, 1)
    dispatch = num(3500, 7000)
    grade = random.choice(["G8", "G9", "G10", "G11", "G12"])
    return (
        f"Monthly Coal Production Report for {mine}, reporting period {year}. "
        f"Total raw coal produced during the period was {raw} tonnes against a targeted output "
        f"of {target} tonnes. Overburden removal stood at {ob} lakh cubic metres for the quarter. "
        f"Daily average dispatch to the nearest railway siding was recorded at {dispatch} tonnes. "
        f"The majority grade of coal produced was {grade}, consistent with the seam quality profile "
        f"of this block. Production figures are reconciled with the weighbridge and dispatch registers."
    )


def safety_report():
    mine, year = pick_mine(), pick_year()
    compliance = num(88, 99)
    drill_time = num(4, 9, 1)
    incidents = random.choice(["zero reportable incidents", "one minor first-aid case",
                                "two near-miss events with no injury"])
    return (
        f"Mine Safety Incident and Compliance Report, {mine}, {year}. "
        f"During the reporting period there were {incidents}, and no lost-time injury was recorded. "
        f"PPE compliance audits across all shifts showed an overall compliance rate of {compliance} percent. "
        f"Methane monitoring readings remained within permissible limits throughout the period. "
        f"A mock evacuation drill was conducted with an average evacuation time of {drill_time} minutes. "
        f"Recommendations include renewing fire extinguisher certification and reviewing refuge chamber "
        f"capacity before the next safety inspection cycle."
    )


def geological_report():
    mine, year = pick_mine(), pick_year()
    seam_thick = num(2, 8, 1)
    dip = num(4, 12)
    ash = num(20, 34, 1)
    cal = num(3800, 5200)
    return (
        f"Geological Survey Report for the {mine} block, survey year {year}. "
        f"The stratigraphic sequence comprises sandstone interbedded with carbonaceous shale, with a "
        f"principal coal seam averaging {seam_thick} metres in thickness. Core samples from multiple "
        f"boreholes indicate a gentle dip of {dip} degrees with no major faulting observed within the "
        f"surveyed block. Ash content averaged {ash} percent, while calorific value was recorded at "
        f"{cal} kcal/kg. Geotechnical assessment indicates broadly stable roof conditions suitable for "
        f"further development, with localized weak bands noted near select boreholes."
    )


def environmental_report():
    mine, year = pick_mine(), pick_year()
    pm10 = num(85, 145)
    water_treated = num(1.2, 2.8, 1)
    afforest = num(6, 20)
    noise = num(52, 68)
    return (
        f"Environmental Impact and Monitoring Report, {mine}, {year}. "
        f"Ambient air quality monitoring recorded average PM10 levels of {pm10} microgram per cubic "
        f"metre, within prescribed CPCB limits for industrial areas. Mine water discharge treatment "
        f"processed {water_treated} million litres per day, meeting prescribed effluent standards. "
        f"Afforestation drive during the period covered {afforest} hectares of reclaimed overburden "
        f"dumps with native saplings. Noise levels near residential clusters remained within the "
        f"daytime limit of {noise} dB(A), and water quality parameters stayed within acceptable range."
    )


def exploration_report():
    mine, year = pick_mine(), pick_year()
    boreholes = num(10, 24)
    proved = num(25, 60)
    indicated = num(10, 30)
    return (
        f"Mineral Exploration Report, {mine} Extension Block, phase {year}. "
        f"A total of {boreholes} exploratory boreholes were drilled during the period at an average "
        f"spacing of 300 metres. Preliminary reserve estimation indicates a proved geological reserve "
        f"of {proved} million tonnes and an additional indicated reserve of {indicated} million tonnes "
        f"within the explored grid. Coal quality analysis from fresh core samples places the deposit "
        f"predominantly in the thermal-grade category. Further exploration is recommended along the "
        f"boundary zones where seam continuity remains unconfirmed."
    )


def equipment_report():
    mine, year = pick_mine(), pick_year()
    avail = num(70, 95)
    fuel = num(3.5, 6.2, 2)
    unit = random.choice(["HD-1200", "CAT-789", "BH-45", "EX-2500"])
    return (
        f"Heavy Earth Moving Machinery Status Report, {mine}, {year}. "
        f"Fleet availability for the period stood at {avail} percent across dumpers, shovels and "
        f"drilling rigs. Dumper unit {unit} underwent unscheduled maintenance during the period; "
        f"repair was completed using in-house workshop facilities. Scheduled preventive maintenance "
        f"was completed on all major equipment, with mechanical availability tracked against the "
        f"annual maintenance plan. Fuel consumption for the fleet totalled {fuel} lakh litres for "
        f"the reporting period, reflecting operator fuel-efficiency practices."
    )


def mine_development():
    mine, year = pick_mine(), pick_year()
    depth = num(20, 60)
    planned = depth + num(10, 30)
    capex = num(45, 85)
    return (
        f"Mine Development Progress Report, {mine}, phase {year}. "
        f"Box-cut excavation has progressed to a depth of {depth} metres against a planned final depth "
        f"of {planned} metres, with lateral development proceeding on both flanks as per schedule. "
        f"Haul road construction connecting the pit face to the surface crusher was completed during "
        f"the period, reducing average haulage distance. Capital expenditure utilisation for the "
        f"development phase stands at {capex} percent of the sanctioned project cost, broadly in line "
        f"with physical progress achieved on site."
    )


def other_documents():
    year = pick_year()
    topics = [
        ("Revised Shift Timings and Canteen Facility Update",
         "the general shift timing at all subsidiary offices will be revised to align with regional "
         "daylight hours, and the workers' canteen facility will undergo renovation for three weeks"),
        ("Annual Handbook Directory Update",
         "all department heads are requested to submit updated contact directories to the "
         "establishment section for the annual handbook update"),
        ("Office Holiday Calendar Circular",
         "the list of gazetted and restricted holidays for the upcoming year has been finalized and "
         "circulated to all subsidiary offices for planning purposes"),
        ("Training Nomination Circular",
         "nominations are invited from eligible staff for the upcoming skill development and safety "
         "refresher training programme scheduled at the regional training institute"),
    ]
    title, body = random.choice(topics)
    return (
        f"General Administrative Circular, {year}. Subject: {title}. "
        f"This circular is issued for the general information and compliance of all concerned staff. "
        f"As per the notice, {body}. All queries regarding this circular may be routed through the "
        f"respective departmental administrative officer."
    )


CATEGORY_GENERATORS = {
    "Production Report": production_report,
    "Safety Report": safety_report,
    "Geological Report": geological_report,
    "Environmental Report": environmental_report,
    "Exploration Report": exploration_report,
    "Equipment Report": equipment_report,
    "Mine Development": mine_development,
    "Other Mining Documents": other_documents,
}


def generate():
    rows = []
    row_id = 1
    for category, generator_fn in CATEGORY_GENERATORS.items():
        seen = set()
        attempts = 0
        while len([r for r in rows if r["category"] == category]) < SAMPLES_PER_CATEGORY:
            attempts += 1
            text = generator_fn()
            if text in seen:  # avoid exact duplicates from unlucky random draws
                if attempts > SAMPLES_PER_CATEGORY * 10:
                    break
                continue
            seen.add(text)
            rows.append({
                "id": row_id,
                "text": text,
                "category": category,
                "is_synthetic": True,
            })
            row_id += 1
    return rows


def main():
    rows = generate()
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "text", "category", "is_synthetic"])
        writer.writeheader()
        writer.writerows(rows)

    counts = {}
    for r in rows:
        counts[r["category"]] = counts.get(r["category"], 0) + 1

    print(f"Wrote {len(rows)} synthetic samples to {OUT_PATH}")
    for cat, c in counts.items():
        print(f"  {cat}: {c}")


if __name__ == "__main__":
    main()
