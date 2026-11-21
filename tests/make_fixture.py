"""Build a tiny fake Guelph GTFS feed so the pipeline can be tested offline.

Route 99 has a shape. Route 50U has no shape (tests the stop distance fallback) and a trip
that runs past midnight (tests 24:00+ times). Family Day is removed via calendar_dates.
Route HM has one normal trip and one single stop trip. Route HZ has only a single stop trip.
Both test the invalid_duration flag (D10).
"""
from pathlib import Path

D = Path(__file__).parent / "fixtures" / "mini_gtfs"
D.mkdir(parents=True, exist_ok=True)

files = {
    "agency.txt": "agency_id,agency_name,agency_url,agency_timezone\nGT,Guelph Transit,https://guelph.ca,America/Toronto\n",
    "routes.txt": "route_id,agency_id,route_short_name,route_long_name,route_type\n99,GT,99,Mainline,3\n50U,GT,50U,Scottsdale,3\n"
                  "HM,GT,HM,Hogg Mixed,3\nHZ,GT,HZ,Hogg Single,3\n",
    "calendar.txt": (
        "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
        "WKDY,1,1,1,1,1,0,0,20260105,20260201\n"
        "SAT,0,0,0,0,0,1,0,20260105,20260201\n"
    ),
    "calendar_dates.txt": "service_id,date,exception_type\nWKDY,20260119,2\n",
    "stops.txt": (
        "stop_id,stop_name,stop_lat,stop_lon\n"
        "S1,Guelph Central Station,43.5446,-80.2482\n"
        "S2,Gordon at Stone,43.5320,-80.2280\n"
        "S3,Gordon at Clair,43.5000,-80.2050\n"
        "S4,University Centre,43.5305,-80.2262\n"
        "S5,Scottsdale at Stone,43.5260,-80.2440\n"
    ),
    "trips.txt": (
        "route_id,service_id,trip_id,shape_id\n"
        "99,WKDY,T99_1,SH99\n99,WKDY,T99_2,SH99\n99,SAT,T99_3,SH99\n"
        "50U,WKDY,T50_1,\n50U,WKDY,T50_2,\n"
        "HM,WKDY,THM_1,SH99\nHM,WKDY,THM_2,SH99\nHZ,WKDY,THZ_1,SH99\n"
    ),
    "stop_times.txt": (
        "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
        "T99_1,07:00:00,07:00:00,S1,1\nT99_1,07:10:00,07:10:00,S2,2\nT99_1,07:22:00,07:22:00,S3,3\n"
        "T99_2,08:00:00,08:00:00,S1,1\nT99_2,08:10:00,08:10:00,S2,2\nT99_2,08:22:00,08:22:00,S3,3\n"
        "T99_3,09:00:00,09:00:00,S1,1\nT99_3,09:10:00,09:10:00,S2,2\nT99_3,09:22:00,09:22:00,S3,3\n"
        "T50_1,12:00:00,12:00:00,S4,1\nT50_1,12:08:00,12:08:00,S5,2\n"
        "T50_2,23:55:00,23:55:00,S4,1\nT50_2,24:03:00,24:03:00,S5,2\n"
        "THM_1,10:00:00,10:00:00,S1,1\nTHM_1,10:10:00,10:10:00,S2,2\nTHM_1,10:22:00,10:22:00,S3,3\n"
        "THM_2,11:00:00,11:00:00,S1,1\n"
        "THZ_1,14:40:00,14:40:00,S1,1\n"
    ),
    "shapes.txt": (
        "shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence\n"
        "SH99,43.5446,-80.2482,1\nSH99,43.5400,-80.2400,2\nSH99,43.5320,-80.2280,3\n"
        "SH99,43.5150,-80.2160,4\nSH99,43.5000,-80.2050,5\n"
    ),
}
for name, text in files.items():
    (D / name).write_text(text)
print(f"Fixture written to {D}")
