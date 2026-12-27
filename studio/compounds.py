"""The GT Auto compound indices and purchased serials in this game build."""
GRADES = {
    "normal": ("Normal (original)", None),
    "sports": ("Sports", "CT-TSP-2A0-2-J"),
    "hard": ("Racing Hard", "CT-THD-2B0-2-A"),
    "medium": ("Racing Medium", "CT-TMD-0-2-P"),
    "soft": ("Racing Soft", "CT-TSF-4N0-2-A"),
    "super_soft": ("Racing Super Soft", "CT-TSS-0-2-9"),
}
CODES = {part.split("-")[1]:grade for grade, (_,part) in GRADES.items() if part}
def fitted(k):
    return next((CODES[p.split("-")[1]] for p in k["parts"] if p.split("-")[1] in CODES), "normal")
def replace_tires(k, grade):
    _,part = GRADES[grade]
    parts = [p for p in k["parts"] if p.split("-")[1] not in CODES]
    return dict(k, parts=parts+([part] if part else []))
