# Data Source Registry

Every dataset the project uses. A stage may only use a source listed here.

| Key | What | URL | Format | Refresh |
|---|---|---|---|---|
| `gtfs_static` | Schedules, routes, stops, shapes | https://gismaps.guelph.ca/Pages/GTFS/google_transit.zip | GTFS zip | Each service change (about 3 per year) |
| `rt_vehicles` | Live vehicle positions | https://glphprdtmgtfs.glphtrpcloud.com/tmgtfsrealtimewebservice/vehicle/vehiclepositions.pb | GTFS Realtime protobuf | Every 30 s |
| `rt_trips` | Live trip updates (delays) | https://glphprdtmgtfs.glphtrpcloud.com/tmgtfsrealtimewebservice/tripupdate/tripupdates.pb | GTFS Realtime protobuf | Every 30 s |
| `rt_alerts` | Service alerts | https://glphprdtmgtfs.glphtrpcloud.com/tmgtfsrealtimewebservice/alert/alerts.pb | GTFS Realtime protobuf | As issued |
| `streets` | Street centrelines | https://explore.guelph.ca (search "street centreline") | GeoJSON or shapefile | Download manually |
| `wards` | Ward boundaries | https://explore.guelph.ca (search "wards") | GeoJSON | Download manually |
| `census_da` | 2021 Census, dissemination areas | Statistics Canada, Census Profile 2021, DA level for Guelph CMA | CSV plus boundary file | Static |
| `ridership_system` | System annual ridership | https://progress.guelph.ca/kpi-28 | Web page | Yearly |
| `ridership_route` | Boardings by route and stop | **Not public.** Request via opengov@guelph.ca | Pending | |

## Notes

* The alerts URL is confirmed on the Mobility Database. The vehicle and trip update URLs follow
  the same pattern on the same host. If either returns 404, check the Mobility Database entries
  mdb-2592 (vehicle positions) and the Transitland feed `f-guelph~rt` for the current URLs,
  then update this table.
* The static feed is mirrored daily by the Mobility Database (feed mdb-3140), which is useful
  for getting older service periods.
