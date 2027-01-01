"""
Explicit, documented IPL venue normalization layer.

Preserves original venue and city strings, normalizes whitespace and known
spelling/suffix variants (including Dataset B's appended ', City' suffixes),
and keeps distinct physical stadiums strictly separate.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VenueMapping:
    venue_id: str
    venue_canonical: str
    city_canonical: str
    country: str
    note: str = ""


# Canonical definitions for every physical stadium appearing in IPL 2008-2026.
_STADIUMS: dict[str, VenueMapping] = {
    "DELHI_AJ": VenueMapping("DELHI_AJ", "Arun Jaitley Stadium", "Delhi", "India", "Renamed from Feroz Shah Kotla in 2019"),
    "CUTTACK_BB": VenueMapping("CUTTACK_BB", "Barabati Stadium", "Cuttack", "India"),
    "GUWAHATI_BC": VenueMapping("GUWAHATI_BC", "Barsapara Cricket Stadium", "Guwahati", "India"),
    "LUCKNOW_EK": VenueMapping("LUCKNOW_EK", "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium", "Lucknow", "India"),
    "MUMBAI_BS": VenueMapping("MUMBAI_BS", "Brabourne Stadium", "Mumbai", "India"),
    "EAST_LONDON_BP": VenueMapping("EAST_LONDON_BP", "Buffalo Park", "East London", "South Africa"),
    "KIMBERLEY_DO": VenueMapping("KIMBERLEY_DO", "De Beers Diamond Oval", "Kimberley", "South Africa"),
    "NAVI_MUMBAI_DP": VenueMapping("NAVI_MUMBAI_DP", "Dr DY Patil Sports Academy", "Navi Mumbai", "India"),
    "VISAKH_VDCA": VenueMapping("VISAKH_VDCA", "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium", "Visakhapatnam", "India"),
    "DUBAI_DIC": VenueMapping("DUBAI_DIC", "Dubai International Cricket Stadium", "Dubai", "UAE"),
    "KOLKATA_EG": VenueMapping("KOLKATA_EG", "Eden Gardens", "Kolkata", "India"),
    "KANPUR_GP": VenueMapping("KANPUR_GP", "Green Park", "Kanpur", "India"),
    "DHARAMSALA_HPCA": VenueMapping("DHARAMSALA_HPCA", "Himachal Pradesh Cricket Association Stadium", "Dharamsala", "India"),
    "INDORE_HS": VenueMapping("INDORE_HS", "Holkar Cricket Stadium", "Indore", "India"),
    "RANCHI_JSCA": VenueMapping("RANCHI_JSCA", "JSCA International Stadium Complex", "Ranchi", "India"),
    "DURBAN_KM": VenueMapping("DURBAN_KM", "Kingsmead", "Durban", "South Africa"),
    "BLR_MCS": VenueMapping("BLR_MCS", "M Chinnaswamy Stadium", "Bengaluru", "India"),
    "CHENNAI_MAC": VenueMapping("CHENNAI_MAC", "MA Chidambaram Stadium", "Chennai", "India"),
    "MULLANPUR_MYS": VenueMapping("MULLANPUR_MYS", "Maharaja Yadavindra Singh International Cricket Stadium", "New Chandigarh", "India", "Mullanpur / New Chandigarh refer to same stadium"),
    "PUNE_MCA": VenueMapping("PUNE_MCA", "Maharashtra Cricket Association Stadium", "Pune", "India", "Formerly Subrata Roy Sahara Stadium"),
    "AHMEDABAD_NMS": VenueMapping("AHMEDABAD_NMS", "Narendra Modi Stadium", "Ahmedabad", "India", "Rebuilt on site of Sardar Patel Stadium, Motera"),
    "KOCHI_NS": VenueMapping("KOCHI_NS", "Nehru Stadium", "Kochi", "India"),
    "JOBURG_NW": VenueMapping("JOBURG_NW", "New Wanderers Stadium", "Johannesburg", "South Africa"),
    "CAPETOWN_NL": VenueMapping("CAPETOWN_NL", "Newlands", "Cape Town", "South Africa"),
    "BLOEM_OO": VenueMapping("BLOEM_OO", "OUTsurance Oval", "Bloemfontein", "South Africa"),
    "MOHALI_PCA": VenueMapping("MOHALI_PCA", "Punjab Cricket Association IS Bindra Stadium", "Mohali", "India"),
    "HYDERABAD_RGI": VenueMapping("HYDERABAD_RGI", "Rajiv Gandhi International Stadium", "Hyderabad", "India"),
    "RAJKOT_SCA": VenueMapping("RAJKOT_SCA", "Saurashtra Cricket Association Stadium", "Rajkot", "India"),
    "JAIPUR_SMS": VenueMapping("JAIPUR_SMS", "Sawai Mansingh Stadium", "Jaipur", "India"),
    "RAIPUR_SVNS": VenueMapping("RAIPUR_SVNS", "Shaheed Veer Narayan Singh International Stadium", "Raipur", "India"),
    "SHARJAH_SCS": VenueMapping("SHARJAH_SCS", "Sharjah Cricket Stadium", "Sharjah", "UAE"),
    "ABUDHABI_SZS": VenueMapping("ABUDHABI_SZS", "Sheikh Zayed Stadium", "Abu Dhabi", "UAE", "Also listed as Zayed Cricket Stadium, Abu Dhabi"),
    "PE_SGP": VenueMapping("PE_SGP", "St George's Park", "Port Elizabeth", "South Africa"),
    "CENTURION_SSP": VenueMapping("CENTURION_SSP", "SuperSport Park", "Centurion", "South Africa"),
    "NAGPUR_VCA": VenueMapping("NAGPUR_VCA", "Vidarbha Cricket Association Stadium", "Nagpur", "India"),
    "MUMBAI_WS": VenueMapping("MUMBAI_WS", "Wankhede Stadium", "Mumbai", "India"),
}


# Explicit raw venue string -> canonical stadium key (all 60 raw Dataset A venues).
RAW_VENUE_TO_ID: dict[str, str] = {
    "Arun Jaitley Stadium": "DELHI_AJ",
    "Arun Jaitley Stadium, Delhi": "DELHI_AJ",
    "Feroz Shah Kotla": "DELHI_AJ",
    "Barabati Stadium": "CUTTACK_BB",
    "Barsapara Cricket Stadium, Guwahati": "GUWAHATI_BC",
    "Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium, Lucknow": "LUCKNOW_EK",
    "Brabourne Stadium": "MUMBAI_BS",
    "Brabourne Stadium, Mumbai": "MUMBAI_BS",
    "Buffalo Park": "EAST_LONDON_BP",
    "De Beers Diamond Oval": "KIMBERLEY_DO",
    "Dr DY Patil Sports Academy": "NAVI_MUMBAI_DP",
    "Dr DY Patil Sports Academy, Mumbai": "NAVI_MUMBAI_DP",
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium": "VISAKH_VDCA",
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium, Visakhapatnam": "VISAKH_VDCA",
    "Dubai International Cricket Stadium": "DUBAI_DIC",
    "Eden Gardens": "KOLKATA_EG",
    "Eden Gardens, Kolkata": "KOLKATA_EG",
    "Green Park": "KANPUR_GP",
    "Himachal Pradesh Cricket Association Stadium": "DHARAMSALA_HPCA",
    "Himachal Pradesh Cricket Association Stadium, Dharamsala": "DHARAMSALA_HPCA",
    "Holkar Cricket Stadium": "INDORE_HS",
    "JSCA International Stadium Complex": "RANCHI_JSCA",
    "Kingsmead": "DURBAN_KM",
    "M Chinnaswamy Stadium": "BLR_MCS",
    "M Chinnaswamy Stadium, Bengaluru": "BLR_MCS",
    "M.Chinnaswamy Stadium": "BLR_MCS",
    "MA Chidambaram Stadium": "CHENNAI_MAC",
    "MA Chidambaram Stadium, Chepauk": "CHENNAI_MAC",
    "MA Chidambaram Stadium, Chepauk, Chennai": "CHENNAI_MAC",
    "Maharaja Yadavindra Singh International Cricket Stadium, Mullanpur": "MULLANPUR_MYS",
    "Maharaja Yadavindra Singh International Cricket Stadium, New Chandigarh": "MULLANPUR_MYS",
    "Maharashtra Cricket Association Stadium": "PUNE_MCA",
    "Maharashtra Cricket Association Stadium, Pune": "PUNE_MCA",
    "Subrata Roy Sahara Stadium": "PUNE_MCA",
    "Narendra Modi Stadium, Ahmedabad": "AHMEDABAD_NMS",
    "Sardar Patel Stadium, Motera": "AHMEDABAD_NMS",
    "Nehru Stadium": "KOCHI_NS",
    "New Wanderers Stadium": "JOBURG_NW",
    "Newlands": "CAPETOWN_NL",
    "OUTsurance Oval": "BLOEM_OO",
    "Punjab Cricket Association IS Bindra Stadium": "MOHALI_PCA",
    "Punjab Cricket Association IS Bindra Stadium, Mohali": "MOHALI_PCA",
    "Punjab Cricket Association IS Bindra Stadium, Mohali, Chandigarh": "MOHALI_PCA",
    "Punjab Cricket Association Stadium, Mohali": "MOHALI_PCA",
    "Rajiv Gandhi International Stadium": "HYDERABAD_RGI",
    "Rajiv Gandhi International Stadium, Uppal": "HYDERABAD_RGI",
    "Rajiv Gandhi International Stadium, Uppal, Hyderabad": "HYDERABAD_RGI",
    "Saurashtra Cricket Association Stadium": "RAJKOT_SCA",
    "Sawai Mansingh Stadium": "JAIPUR_SMS",
    "Sawai Mansingh Stadium, Jaipur": "JAIPUR_SMS",
    "Shaheed Veer Narayan Singh International Stadium": "RAIPUR_SVNS",
    "Shaheed Veer Narayan Singh International Stadium, Raipur": "RAIPUR_SVNS",
    "Sharjah Cricket Stadium": "SHARJAH_SCS",
    "Sheikh Zayed Stadium": "ABUDHABI_SZS",
    "Zayed Cricket Stadium, Abu Dhabi": "ABUDHABI_SZS",
    "St George's Park": "PE_SGP",
    "SuperSport Park": "CENTURION_SSP",
    "Vidarbha Cricket Association Stadium, Jamtha": "NAGPUR_VCA",
    "Wankhede Stadium": "MUMBAI_WS",
    "Wankhede Stadium, Mumbai": "MUMBAI_WS",
}


def _clean_whitespace(value: str) -> str:
    return " ".join(value.strip().split())


def normalize_venue(raw_venue: str | None, raw_city: str | None = None) -> VenueMapping:
    """
    Resolve a raw venue string to its canonical VenueMapping.

    First checks exact normalized whitespace match; then retries after stripping
    a trailing ', City' suffix (for Dataset B compatibility). Unknown venues are
    returned explicitly with venue_id='UNKNOWN'.
    """
    if raw_venue is None or not raw_venue.strip():
        return VenueMapping(
            venue_id="UNKNOWN",
            venue_canonical="Unknown Venue",
            city_canonical=_clean_whitespace(raw_city) if raw_city else "Unknown",
            country="Unknown",
            note="Missing raw venue name",
        )

    cleaned = _clean_whitespace(raw_venue)
    if cleaned in RAW_VENUE_TO_ID:
        return _STADIUMS[RAW_VENUE_TO_ID[cleaned]]

    # Fallback: strip trailing ', City' suffix (e.g. Dataset B style) and check exact match.
    if "," in cleaned:
        base = _clean_whitespace(cleaned.rsplit(",", 1)[0])
        if base in RAW_VENUE_TO_ID:
            return _STADIUMS[RAW_VENUE_TO_ID[base]]

    return VenueMapping(
        venue_id="UNKNOWN",
        venue_canonical=cleaned,
        city_canonical=_clean_whitespace(raw_city) if raw_city else "Unknown",
        country="Unknown",
        note=f"Unmapped venue encountered: {cleaned!r}",
    )


def get_venue_mapping_records() -> list[dict[str, str]]:
    """Return serializable mapping records for documentation and auditing."""
    records: list[dict[str, str]] = []
    for raw, vid in sorted(RAW_VENUE_TO_ID.items()):
        v = _STADIUMS[vid]
        records.append(
            {
                "raw_venue": raw,
                "venue_id": v.venue_id,
                "venue_canonical": v.venue_canonical,
                "city_canonical": v.city_canonical,
                "country": v.country,
                "note": v.note,
            }
        )
    return records
