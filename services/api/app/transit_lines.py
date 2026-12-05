"""

Greater Cairo Public Transit Lines Network (Metro Lines 1, 2, 3 + East Nile Monorail +

Cairo Ring Road BRT + Key Downtown & New Cairo Bus/Microbus Corridors).



Enables Google-Maps-style transit discovery:

  - Given any GPS location in Greater Cairo, lists every Metro, Monorail, BRT, and Bus line

    serving that area, where it goes, headway, fare, and every station it stops at in order.

  - Computes real station-by-station transit legs (direct or 1-transfer at Sadat / Attaba /

    Nasser / Cairo Stadium) so commuters see exact stops, line color, and transfer points.

"""



from __future__ import annotations



from typing import Any, Dict, List, Optional, Tuple

from .solar_engine import haversine_m



CAIRO_TRANSIT_LINES: List[Dict[str, Any]] = [

    {

        "id": "metro_l1",

        "name": "Cairo Metro Line 1",

        "name_ar": "مترو الأنفاق — الخط الأول",

        "mode": "metro",

        "operator": "Cairo Metro (ECM)",

        "color": "#ef4444",

        "direction": "Helwan ↔ New El-Marg",

        "fare_egp": 10,

        "headway_min": 4,

        "hours": "05:15 – 00:30",

        "stops": [

            {"name": "Helwan", "name_ar": "حلوان", "coord": [31.3320, 29.8450]},

            {"name": "Ain Helwan", "name_ar": "عين حلوان", "coord": [31.3160, 29.8550]},

            {"name": "Helwan University", "name_ar": "جامعة حلوان", "coord": [31.3050, 29.8630]},

            {"name": "Wadi Hof", "name_ar": "وادي حوف", "coord": [31.2880, 29.8760]},

            {"name": "Hadayek Helwan", "name_ar": "حدائق حلوان", "coord": [31.2800, 29.8950]},

            {"name": "El-Maasara", "name_ar": "المعصرة", "coord": [31.2750, 29.9100]},

            {"name": "Tora El-Asmant", "name_ar": "طرة الأسمنت", "coord": [31.2700, 29.9250]},

            {"name": "Tora El-Balad", "name_ar": "طرة البلد", "coord": [31.2680, 29.9380]},

            {"name": "Sakanat El-Maadi", "name_ar": "سكنات المعادي", "coord": [31.2640, 29.9480]},

            {"name": "Hadayek El-Maadi", "name_ar": "حدائق المعادي", "coord": [31.2605, 29.9530]},

            {"name": "Maadi", "name_ar": "المعادي", "coord": [31.2579, 29.9600]},

            {"name": "Mar Girgis", "name_ar": "مار جرجس", "coord": [31.2294, 30.0061]},

            {"name": "El-Sayeda Zeinab", "name_ar": "السيدة زينب", "coord": [31.2354, 30.0292]},

            {"name": "Saad Zaghloul", "name_ar": "سعد زغلول", "coord": [31.2381, 30.0369]},

            {"name": "Sadat (Tahrir / AUC)", "name_ar": "السادات (التحرير)", "coord": [31.2356, 30.0444], "transfer": ["metro_l2"]},

            {"name": "Gamal Abdel Nasser", "name_ar": "جمال عبد الناصر", "coord": [31.2388, 30.0536], "transfer": ["metro_l3"]},

            {"name": "Orabi", "name_ar": "عرابي", "coord": [31.2423, 30.0572]},

            {"name": "Al-Shohadaa (Ramses)", "name_ar": "الشهداء (رمسيس)", "coord": [31.2461, 30.0620], "transfer": ["metro_l2"]},

            {"name": "Ghamra", "name_ar": "غمرة", "coord": [31.2647, 30.0690]},

            {"name": "El-Demerdash", "name_ar": "الدمرداش", "coord": [31.2778, 30.0773]},

            {"name": "Kobri El-Qobba", "name_ar": "كوبري القبة", "coord": [31.2940, 30.0870]},

            {"name": "Helmeyet El-Zaitoun", "name_ar": "حلمية الزيتون", "coord": [31.3140, 30.1135]},

            {"name": "Saray El-Qobba", "name_ar": "سراي القبة", "coord": [31.3160, 30.1150]},

            {"name": "Hammamat El-Qobba", "name_ar": "حمامات القبة", "coord": [31.3225, 30.1250]},

            {"name": "El-Matareyya", "name_ar": "المطرية", "coord": [31.3305, 30.1350]},

            {"name": "Ain Shams", "name_ar": "عين شمس", "coord": [31.3240, 30.1500]},

            {"name": "Ezbet El-Nakhl", "name_ar": "عزبة النخل", "coord": [31.3380, 30.1530]},

            {"name": "El-Marg", "name_ar": "المرج", "coord": [31.3480, 30.1570]},

            {"name": "New El-Marg", "name_ar": "المرج الجديدة", "coord": [31.3550, 30.1630]},

        ],

    },

    {

        "id": "metro_l2",

        "name": "Cairo Metro Line 2",

        "name_ar": "مترو الأنفاق — الخط الثاني",

        "mode": "metro",

        "operator": "Cairo Metro (ECM)",

        "color": "#f97316",

        "direction": "El-Mounib ↔ Shobra El-Kheima",

        "fare_egp": 10,

        "headway_min": 4,

        "hours": "05:15 – 00:30",

        "stops": [

            {"name": "El-Mounib", "name_ar": "المنيب", "coord": [31.1960, 29.9920]},

            {"name": "Sakiat Mekki", "name_ar": "ساقية مكي", "coord": [31.1990, 29.9990]},

            {"name": "Omm El-Masryeen", "name_ar": "أم المصريين", "coord": [31.2030, 30.0030]},

            {"name": "Faisal", "name_ar": "فيصل", "coord": [31.2050, 30.0075]},

            {"name": "Giza", "name_ar": "الجيزة", "coord": [31.2069, 30.0106]},

            {"name": "Cairo University", "name_ar": "جامعة القاهرة", "coord": [31.2011, 30.0260], "transfer": ["metro_l3"]},

            {"name": "Dokki", "name_ar": "الدقي", "coord": [31.2120, 30.0385]},

            {"name": "Opera (Gezira / Cairo Tower)", "name_ar": "الأوبرا (الزمالك)", "coord": [31.2252, 30.0420]},

            {"name": "Sadat (Tahrir / AUC)", "name_ar": "السادات (التحرير)", "coord": [31.2356, 30.0444], "transfer": ["metro_l1"]},

            {"name": "Mohamed Naguib", "name_ar": "محمد نجيب", "coord": [31.2442, 30.0453]},

            {"name": "Attaba", "name_ar": "العتبة", "coord": [31.2468, 30.0524], "transfer": ["metro_l3"]},

            {"name": "Al-Shohadaa (Ramses)", "name_ar": "الشهداء (رمسيس)", "coord": [31.2461, 30.0620], "transfer": ["metro_l1"]},

            {"name": "Masarra", "name_ar": "مسرة", "coord": [31.2451, 30.0709]},

            {"name": "Rod El-Farag", "name_ar": "روض الفرج", "coord": [31.2455, 30.0806]},

            {"name": "St. Teresa", "name_ar": "سانت تريزا", "coord": [31.2466, 30.0880]},

            {"name": "Khalafawy", "name_ar": "الخلفاوي", "coord": [31.2482, 30.0965]},

            {"name": "El-Mazallat", "name_ar": "المظلات", "coord": [31.2490, 30.1040]},

            {"name": "Kolleyyet El-Zeraa", "name_ar": "كلية الزراعة", "coord": [31.2505, 30.1120]},

            {"name": "Shobra El-Kheima", "name_ar": "شبرا الخيمة", "coord": [31.2510, 30.1190]},

        ],

    },

    {

        "id": "metro_l3",

        "name": "Cairo Metro Line 3 (Green Line)",

        "name_ar": "مترو الأنفاق — الخط الثالث",

        "mode": "metro",

        "operator": "RATP Dev Mobility Cairo",

        "color": "#10b981",

        "direction": "Cairo University / Kit-Kat ↔ Adly Mansour",

        "fare_egp": 15,

        "headway_min": 5,

        "hours": "05:15 – 00:30",

        "stops": [

            {"name": "Cairo University", "name_ar": "جامعة القاهرة", "coord": [31.2011, 30.0260], "transfer": ["metro_l2"]},

            {"name": "Zamalek (Safaa Hegazy)", "name_ar": "صفاء حجازي (الزمالك)", "coord": [31.2225, 30.0624]},

            {"name": "Maspero", "name_ar": "ماسبيرو", "coord": [31.2320, 30.0556]},

            {"name": "Gamal Abdel Nasser", "name_ar": "جمال عبد الناصر", "coord": [31.2388, 30.0536], "transfer": ["metro_l1"]},

            {"name": "Attaba", "name_ar": "العتبة", "coord": [31.2468, 30.0524], "transfer": ["metro_l2"]},

            {"name": "Bab El-Shaaria", "name_ar": "باب الشعرية", "coord": [31.2560, 30.0542]},

            {"name": "Abbassiya", "name_ar": "العباسية", "coord": [31.2809, 30.0720]},

            {"name": "Fair Zone", "name_ar": "أرض المعارض", "coord": [31.3009, 30.0732]},

            {"name": "Cairo Stadium (Monorail Transfer)", "name_ar": "الاستاد (تبادل المونوريل)", "coord": [31.3175, 30.0728], "transfer": ["monorail_east"]},

            {"name": "Koleyet El-Banat", "name_ar": "كلية البنات", "coord": [31.3289, 30.0837]},

            {"name": "Al-Ahram (Heliopolis)", "name_ar": "الأهرام (مصر الجديدة)", "coord": [31.3263, 30.0914]},

            {"name": "Heliopolis Square", "name_ar": "ميدان هليوبوليس", "coord": [31.3381, 30.1080]},

            {"name": "El-Nozha", "name_ar": "النزهة", "coord": [31.3500, 30.1150]},

            {"name": "Hikestep", "name_ar": "هايكستب", "coord": [31.3650, 30.1210]},

            {"name": "El-Alf Maskan", "name_ar": "الألف مسكن", "coord": [31.3780, 30.1320]},

            {"name": "El-Obour", "name_ar": "العبور", "coord": [31.3980, 30.1400]},

            {"name": "Adly Mansour (LRT Hub)", "name_ar": "عدلي منصور", "coord": [31.4212, 30.1469]},

        ],

    },

    {

        "id": "monorail_east",

        "name": "East Nile Monorail",

        "name_ar": "مونوريل شرق النيل",

        "mode": "monorail",

        "operator": "Alstom / NAT East Nile Monorail",

        "color": "#38bdf8",

        "direction": "Cairo Stadium ↔ New Cairo (Teseen / Point 90) ↔ New Capital (GIU)",

        "fare_egp": 35,

        "headway_min": 6,

        "hours": "06:00 – 23:30",

        "stops": [

            {"name": "Cairo Stadium (Metro L3 Transfer)", "name_ar": "محطة الاستاد", "coord": [31.3175, 30.0728], "transfer": ["metro_l3"]},

            {"name": "Hisham Barakat (Nasr City)", "name_ar": "هشام بركات", "coord": [31.3360, 30.0615]},

            {"name": "Al-Hay Al-Sabea (7th District)", "name_ar": "الحي السابع", "coord": [31.3520, 30.0490]},

            {"name": "Al-Moshir Tantawy", "name_ar": "المشير طنطاوي", "coord": [31.3845, 30.0250]},

            {"name": "Cairo Festival City / Ring Rd", "name_ar": "كايرو فيستيفال سيتي", "coord": [31.4095, 30.0255]},

            {"name": "North Teseen / Air Force Hospital", "name_ar": "المستشفى الجوي - التسعين الشمالي", "coord": [31.4370, 30.0245]},

            {"name": "Concord Plaza / South Teseen", "name_ar": "كونكورد بلازا - التسعين", "coord": [31.4840, 30.0235]},

            {"name": "Point 90 / AUC New Cairo", "name_ar": "بوينت 90 / الجامعة الأمريكية", "coord": [31.4945, 30.0206]},

            {"name": "Midar / Mostakbal City Gate", "name_ar": "مدينة مستقبل - ميدار", "coord": [31.6150, 30.0280]},

            {"name": "GIU / New Administrative Capital", "name_ar": "الجامعة الألمانية الدولية - العاصمة", "coord": [31.7180, 30.0095]},

            {"name": "Iconic Tower CBD (NAC)", "name_ar": "البرج الأيقوني - العاصمة الإدارية", "coord": [31.7418, 30.0074]},

        ],

    },

    {

        "id": "bus_new_cairo",

        "name": "New Cairo Feeder Bus & GUC Shuttle (M1 / Mwasalat)",

        "name_ar": "أتوبيس التجمع الخامس والجامعة الألمانية",

        "mode": "bus",

        "operator": "Mwasalat Misr / CTA / GUC Feeder",

        "color": "#a855f7",

        "direction": "GUC ↔ Arabella ↔ South Teseen ↔ Downtown Katameya ↔ Point 90",

        "fare_egp": 15,

        "headway_min": 8,

        "hours": "06:00 – 23:00",

        "stops": [

            {"name": "GUC Main Gate Shuttle Bay", "name_ar": "بوابة الجامعة الألمانية", "coord": [31.4416, 29.9866]},

            {"name": "Arabella Plaza & Rabbit Hub", "name_ar": "أرابيلا بلازا", "coord": [31.4346, 29.9936]},

            {"name": "South Teseen Microbus & Bus Hub", "name_ar": "موقف التسعين الجنوبي", "coord": [31.4488, 30.0025]},

            {"name": "Downtown Katameya Mall", "name_ar": "داون تاون القطامية", "coord": [31.4165, 30.0175]},

            {"name": "Teseen Tech Park", "name_ar": "تيك بارك التسعين", "coord": [31.4690, 30.0155]},

            {"name": "Concord Plaza", "name_ar": "كونكورد بلازا", "coord": [31.4840, 30.0235], "transfer": ["monorail_east"]},

            {"name": "Point 90 / AUC Monorail Station", "name_ar": "محطة مونوريل بوينت 90", "coord": [31.4945, 30.0206], "transfer": ["monorail_east"]},

        ],

    },

    {

        "id": "bus_downtown",

        "name": "Downtown Cairo Circular Bus & Cairo Bike Loop",

        "name_ar": "أتوبيس وسط البلد وميدان التحرير",

        "mode": "bus",

        "operator": "CTA / Mwasalat Misr / Abdel Moneim Riad Hub",

        "color": "#eab308",

        "direction": "Abdel Moneim Riad ↔ Tahrir / AUC ↔ Talaat Harb ↔ Zamalek / Cairo Tower",

        "fare_egp": 10,

        "headway_min": 5,

        "hours": "05:30 – 00:00",

        "stops": [

            {"name": "Abdel Moneim Riad Central Bus Hub", "name_ar": "موقف عبد المنعم رياض", "coord": [31.2328, 30.0497]},

            {"name": "Tahrir Square / Egyptian Museum", "name_ar": "ميدان التحرير / المتحف المصري", "coord": [31.2356, 30.0444], "transfer": ["metro_l1", "metro_l2"]},

            {"name": "AUC Tahrir Campus (Mohamed Mahmoud St)", "name_ar": "الجامعة الأمريكية بالتحرير", "coord": [31.2367, 30.0428]},

            {"name": "Talaat Harb Square (Cairo Bike Dock)", "name_ar": "ميدان طلعت حرب", "coord": [31.2383, 30.0478]},

            {"name": "Opera Square / Qasr El Nil", "name_ar": "ميدان الأوبرا / قصر النيل", "coord": [31.2468, 30.0508]},

            {"name": "Cairo Tower / Gezira (Zamalek)", "name_ar": "برج القاهرة / الزمالك", "coord": [31.2243, 30.0459]},

        ],

    },

]





def get_nearby_transit_lines(lon: float, lat: float, max_dist_m: float = 4500.0) -> List[Dict[str, Any]]:

    """

    Google-Maps-style nearby transit lines discovery: returns every Cairo Metro, Monorail,

    and Bus service near (lon, lat), with nearest boarding station, distance, direction, and full stop list.

    """

    results: List[Dict[str, Any]] = []

    for line in CAIRO_TRANSIT_LINES:

        best_stop = None

        best_idx = 0

        best_d = float("inf")

        for idx, st in enumerate(line["stops"]):

            d = haversine_m((lon, lat), (st["coord"][0], st["coord"][1]))

            if d < best_d:

                best_d = d

                best_stop = st

                best_idx = idx

        if best_stop is not None and best_d <= max_dist_m:

            results.append({

                "id": line["id"],

                "name": line["name"],

                "name_ar": line["name_ar"],

                "mode": line["mode"],

                "operator": line["operator"],

                "color": line["color"],

                "direction": line["direction"],

                "fare_egp": line["fare_egp"],

                "headway_min": line["headway_min"],

                "hours": line["hours"],

                "nearest_stop": best_stop["name"],

                "nearest_stop_ar": best_stop["name_ar"],

                "nearest_stop_coord": best_stop["coord"],

                "distance_m": round(best_d, 0),

                "nearest_stop_index": best_idx,

                "stops": line["stops"],

            })

    results.sort(key=lambda r: r["distance_m"])

    return results





def plan_transit_line_segment(

    origin: Tuple[float, float], destination: Tuple[float, float]

) -> Optional[Dict[str, Any]]:

    """

    Find the best real Cairo Metro / Monorail / Bus line (direct or 1-transfer) connecting

    origin and destination, returning exact ordered intermediate stops & coordinates.

    """

    best_direct: Optional[Dict[str, Any]] = None

    best_score = float("inf")



    for line in CAIRO_TRANSIT_LINES:

        stops = line["stops"]

        o_idx, o_d = min(

            ((i, haversine_m(origin, tuple(s["coord"]))) for i, s in enumerate(stops)),

            key=lambda x: x[1],

        )

        d_idx, d_d = min(

            ((i, haversine_m(destination, tuple(s["coord"]))) for i, s in enumerate(stops)),

            key=lambda x: x[1],

        )

        if o_idx == d_idx or o_d > 2600.0 or d_d > 2600.0:

            continue

        step = 1 if d_idx > o_idx else -1

        seg_stops = [stops[i] for i in range(o_idx, d_idx + step, step)]

        score = o_d + d_d + len(seg_stops) * 120.0

        if score < best_score:

            best_score = score

            best_direct = {

                "line_id": line["id"],

                "line_name": line["name"],

                "mode": line["mode"],

                "operator": line["operator"],

                "color": line["color"],

                "fare_egp": line["fare_egp"],

                "headway_min": line["headway_min"],

                "board_stop": stops[o_idx],

                "alight_stop": stops[d_idx],

                "stops_sequence": seg_stops,

                "board_walk_m": o_d,

                "alight_walk_m": d_d,

                "transfer_note": None,

            }



    if best_direct:

        return best_direct



    # Try 1-transfer connection across interchanges (Sadat / Attaba / Nasser / Cairo Stadium / Point 90 / Concord)

    line_map = {l["id"]: l for l in CAIRO_TRANSIT_LINES}

    best_xfer: Optional[Dict[str, Any]] = None

    best_x_score = float("inf")

    for l1 in CAIRO_TRANSIT_LINES:

        o_idx, o_d = min(

            ((i, haversine_m(origin, tuple(s["coord"]))) for i, s in enumerate(l1["stops"])),

            key=lambda x: x[1],

        )

        if o_d > 2600.0:

            continue

        for t1_idx, st1 in enumerate(l1["stops"]):

            for l2_id in st1.get("transfer", []):

                l2 = line_map.get(l2_id)

                if not l2:

                    continue

                d_idx, d_d = min(

                    ((i, haversine_m(destination, tuple(s["coord"]))) for i, s in enumerate(l2["stops"])),

                    key=lambda x: x[1],

                )

                if d_d > 2600.0:

                    continue

                t2_idx, _ = min(

                    ((i, haversine_m(tuple(st1["coord"]), tuple(s["coord"]))) for i, s in enumerate(l2["stops"])),

                    key=lambda x: x[1],

                )

                step1 = 1 if t1_idx >= o_idx else -1

                step2 = 1 if d_idx >= t2_idx else -1

                seq1 = [l1["stops"][i] for i in range(o_idx, t1_idx + step1, step1)]

                seq2 = [l2["stops"][i] for i in range(t2_idx, d_idx + step2, step2)]

                seq = seq1 + seq2[1:]

                score = o_d + d_d + len(seq) * 140.0 + 450.0

                if score < best_x_score:

                    best_x_score = score

                    best_xfer = {

                        "line_id": f"{l1['id']}+{l2['id']}",

                        "line_name": f"{l1['name']} -> {l2['name']}",

                        "mode": l1["mode"],

                        "operator": f"{l1['operator']} + {l2['operator']}",

                        "color": l2["color"],

                        "fare_egp": l1["fare_egp"] + l2["fare_egp"],

                        "headway_min": max(l1["headway_min"], l2["headway_min"]),

                        "board_stop": l1["stops"][o_idx],

                        "alight_stop": l2["stops"][d_idx],

                        "stops_sequence": seq,

                        "board_walk_m": o_d,

                        "alight_walk_m": d_d,

                        "transfer_note": f"Transfer at {st1['name']}",

                    }

    return best_xfer

