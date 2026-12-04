"""
geocoder.py

Geocodes residency institutions in North America and preserves existing coordinates.
"""

import re
import time
from geopy.exc import GeocoderServiceError, GeocoderTimedOut
from geopy.geocoders import Nominatim

INSTITUTION_QUERY_OVERRIDES = {
    "Harvard Medical Physics Residency Program": "Massachusetts General Hospital, Boston, MA",
    "Boston Children's Hospital and Harvard Medical School": "Boston Children's Hospital, Boston, MA",
    "Mayo Clinic": "Mayo Clinic, Rochester, MN",
    "Mayo Clinic Arizona": "Mayo Clinic Hospital, Phoenix, AZ",
    "Mayo Clinic Forida": "Mayo Clinic, Jacksonville, FL",
    "Mayo Clinic Florida": "Mayo Clinic, Jacksonville, FL",
    "Memorial Sloan Kettering": "Memorial Sloan Kettering Cancer Center, New York, NY",
    "University of Texas M.D. Anderson": "1515 Holcombe Blvd, Houston, TX",
    "University of Texas M.D. Anderson Cancer Center": "1515 Holcombe Blvd, Houston, TX",
    "University of Texas Southwestern Medical Center": "5323 Harry Hines Blvd, Dallas, TX",
    "University of California at San Francisco": "UCSF Medical Center, San Francisco, CA",
    "University of California San Diego": "UC San Diego Health, La Jolla, CA",
    "University of California Irvine Medical Center": "UCI Medical Center, Orange, CA",
    "University of California Davis- UC Davis Health": "UC Davis Medical Center, Sacramento, CA",
    "University of California Davis- Sutter Health": "Sutter Medical Center, Sacramento, CA",
    "University of Toronto- Princess Margaret Cancer Centre": "Princess Margaret Cancer Centre, Toronto, ON",
    "University of Toronto- Sunnybrook-Odette Cancer Centre": "2075 Bayview Ave, Toronto, ON",
    "New York Presbyterian - Columbia University": "622 W 168th St, New York, NY",
    "New York University Langone Medical Center": "NYU Langone Health, New York, NY",
    "Dartmouth-Hitchcock Medical Center": "Dartmouth-Hitchcock Medical Center, Lebanon, NH",
    "Yale-New Haven Hospital & Yale Medical School": "Yale New Haven Hospital, New Haven, CT",
    "Yale School of Medicine-Yale New Haven Hospital": "Yale New Haven Hospital, New Haven, CT",
    "Oregon Health and Science University": "Oregon Health & Science University, Portland, OR",
    "University of Utah Huntsman Cancer Institute": "Huntsman Cancer Institute, Salt Lake City, UT",
    "University of Alabama at Birmingham": "UAB Hospital, Birmingham, AL",
    "Medical College of Wisconsin": "8701 W Watertown Plank Rd, Milwaukee, WI",
    "University of Pittsburgh Medical Center": "5115 Centre Ave, Pittsburgh, PA",
    "UPMC": "5115 Centre Ave, Pittsburgh, PA",
    "University of Pittsburgh": "5115 Centre Ave, Pittsburgh, PA",
    "Washington University School of Medicine": "660 S Euclid Ave, St. Louis, MO",
    "University of Wisconsin": "600 Highland Ave, Madison, WI",
    "University of Toledo": "3000 Arlington Ave, Toledo, OH",
    "Geisinger Health System": "Geisinger Medical Center, Danville, PA",
    "University of Louisville School of Medicine": "529 S Jackson St, Louisville, KY",
    "Colorado Associates in Medical Physics": "Colorado Springs, CO",
    "Baptist Health Wertheim Cancer Institute": "8900 N Kendall Dr, Miami, FL",
    "Thomas Jefferson University Hospital- Christiana Affiliate Residency": "Christiana Hospital, Newark, DE",
    "Thomas Jefferson University Hospital- Jefferson City": "111 S 11th St, Philadelphia, PA",
    "Thomas Jefferson University Hospital- Jefferson Lehigh": "1200 S Cedar Crest Blvd, Allentown, PA",
    "Thomas Jefferson University Hospital- Jefferson Asplundh": "3941 Commerce Ave, Willow Grove, PA",
    "Willis Knighton Cancer Center": "2600 Kings Hwy, Shreveport, LA",
    "AdventHealth RMR": "601 E Rollins St, Orlando, FL",
    "Department of Radiation Oncology at Orlando Health Cancer Institute": "1400 S Orange Ave, Orlando, FL",
    "Keck School of Medicine of USC": "1441 Eastlake Ave, Los Angeles, CA",
    "Novant Health Cancer Institute- Charlotte": "125 Queens Rd, Charlotte, NC",
    "Novant Health Cancer Institute- Wilmington": "2131 S 17th St, Wilmington, NC",
    "Texas Oncology- Austin": "901 W 38th St, Austin, TX",
    "Texas Oncology- Houston": "925 Gessner Rd, Houston, TX",
    "University of Kansas Cancer Center": "3901 Rainbow Blvd, Kansas City, KS",
    "Jaeger Corporation": "Cleveland, OH",
    "Medical & Radiation Physics Inc.": "San Antonio, TX",
    "Medical Radiation Physics Inc.": "San Antonio, TX",
    "University of Minnesota Medical School": "420 Delaware St SE, Minneapolis, MN",
    "University Hospitals Case Western Reserve University": "11100 Euclid Ave, Cleveland, OH",
    "Atrium Health Wake Forest Baptist- Charlotte Region": "1000 Blythe Blvd, Charlotte, NC",
    "Atrium Health Wake Forest Baptist- Winston-Salem Region": "1 Medical Center Blvd, Winston-Salem, NC",
    "University of Chicago Medical Center": "5841 S Maryland Ave, Chicago, IL",
    "Covenant Health Therapy": "1915 White Ave, Knoxville, TN",
    "INOVA Health System": "3300 Gallows Rd, Falls Church, VA",
    "Memorial Hermann Health System": "6411 Fannin St, Houston, TX",
    "Northwestern University Memorial Hospital": "251 E Huron St, Chicago, IL",
    "Mount Sinai Health System": "1468 Madison Ave, New York, NY",
    "University of Texas McGovern Medical School": "6431 Fannin St, Houston, TX",
    "Upstate Medical Physics": "Victor, NY",
    "Northwest Medical Physics Center": "21110 68th Ave W, Lynnwood, WA",
    "The Ottawa Hospital Cancer Center": "501 Smyth Rd, Ottawa, ON",
    "Juravinski Cancer Center": "699 Concession St, Hamilton, ON",
    "Rutgers Cancer Institute": "195 Little Albany St, New Brunswick, NJ",
    "University of Texas Health Science Center at San Antonio": "7703 Floyd Curl Dr, San Antonio, TX",
    "Cancer Centre of Southeastern Ontario": "25 King St W, Kingston, ON",
    "London Regional Cancer Program": "790 Commissioners Rd E, London, ON",
    "One Physics - Missouri/Illinois": "St. Louis, MO",
    "One Physics - North Dakota": "Fargo, ND",
    "One Physics - West Ohio": "Dayton, OH",
    "Astarita Associates Inc.": "Smithtown, NY",
    "Waterloo Regional Health Network": "835 King St W, Kitchener, ON",
    "Halifax Radiation Oncology Physics Residency Program": "5820 University Ave, Halifax, NS",
    "University of Florida Health Proton Therapy Institute": "2015 N Jefferson St, Jacksonville, FL",
    "Advanced Medical Physics Inc.": "Houston, TX",
    "Lykes Radiation Pavilion BayCare-Morton Plant Hospital": "300 Pinellas St, Clearwater, FL",
    "West Physics": "Atlanta, GA",
    "Beaumont University Hospital/Corewell Health": "3601 W 13 Mile Rd, Royal Oak, MI",
    "Corewell Health William Beaumont Hospital": "3601 W 13 Mile Rd, Royal Oak, MI",
    "Genesis Healthcare Partners and Affiliate": "San Diego, CA",
    "Michigan Healthcare Professionals Radiation Oncology Institute": "Farmington Hills, MI",
    "Minneapolis Radiation Oncology": "Minneapolis, MN",
    "Northern Ontario School of Medicine University": "935 Ramsey Lake Rd, Sudbury, ON",
    "Provision Healthcare and Erlanger Healthcare": "975 E 3rd St, Chattanooga, TN",
    "Stony Brook University Medical Center": "101 Nicolls Rd, Stony Brook, NY",
    "World Wide Medical Physics": "Ann Arbor, MI",
    "Corwin Health Physics Inc.": "Centralia, WA",
    "Medical Physics Consultants Inc.": "Ann Arbor, MI",
    "PMIO": "Grand Rapids, MI",
    "Southern California Permanente Medical Group": "4950 Sunset Blvd, Los Angeles, CA",
    "University of Rochester": "601 Elmwood Ave, Rochester, NY",
        "City of Hope Comprehensive Cancer Center": "1500 E Duarte Rd, Duarte, CA",
    "AdventHealth RMR": "2525 S Downing St, Denver, CO",
    "Covenant Health Therapy": "3615 19th St, Lubbock, TX",
    "US Oncology": "Newburgh, IN",
    "Jaeger Corporation": "Omaha, NE",
    "Medical Radiation Physics Inc.": "Milford, OH",
    "Advanced Medical Physics Inc.": "Jacksonville, FL",
    "Corwin Health Physics Inc.": "Dallas, TX",
    "Medical Physics Consultants Inc.": "Nashville, TN",
    "One Physics - North Dakota": "Bismarck, ND",
    "University of Arkansas": "4301 W Markham St, Little Rock, AR",
    "Northwell Health": "450 Lakeville Rd, Lake Success, NY",
    "World Wide Medical Physics": "Perrysburg, OH",
    "PMIO": "Vancouver, BC",
}


def clean_institution_name(program_name: str, city: str | None = None, state: str | None = None) -> str:
    cleaned = re.sub(r"\s*\([^)]*\)", "", program_name).strip()
    cleaned = re.sub(r"\s+\d+\s+years?$", "", cleaned, flags=re.IGNORECASE).strip()
    if cleaned in INSTITUTION_QUERY_OVERRIDES:
        return INSTITUTION_QUERY_OVERRIDES[cleaned]
    if city and state and city.lower() != "multiple":
        return f"{cleaned}, {city}, {state}"
    return cleaned


def geocode_missing_programs(programs: list[dict], force_refresh: bool = False) -> int:
    """Fills missing (latitude, longitude) coordinates in place; returns newly geocoded count."""
    geolocator = Nominatim(user_agent="medphys_match_simulator_geocoder_v3")
    cache: dict[str, tuple[float | None, float | None]] = {}
    updated = 0

    for entry in programs:
        name = str(entry.get("program_name", "")).strip()
        if not force_refresh and entry.get("latitude") is not None and entry.get("longitude") is not None:
            continue
        if not name or "Ireland" in name:
            entry["latitude"] = None
            entry["longitude"] = None
            continue

        query = clean_institution_name(name, entry.get("city"), entry.get("state"))
        if query not in cache:
            lat, lon = None, None
            for attempt in range(3):
                try:
                    loc = geolocator.geocode(query, country_codes=["us", "ca", "mx"], timeout=10)
                    if loc is not None:
                        lat, lon = round(float(loc.latitude), 5), round(float(loc.longitude), 5)
                    break
                except (GeocoderTimedOut, GeocoderServiceError):
                    time.sleep(2.0 * (attempt + 1))
            cache[query] = (lat, lon)
            print(f"Geocoded: {query} -> ({lat}, {lon})")
            time.sleep(1.1)

        entry["latitude"], entry["longitude"] = cache[query]
        if entry["latitude"] is not None:
            updated += 1

    return updated