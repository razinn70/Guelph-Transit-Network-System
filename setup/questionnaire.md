# Setup Questionnaire (answered once, used by every stage)

| Question | Answer |
|---|---|
| City | Guelph, Ontario |
| Agency | Guelph Transit (GTFS agency in the feed) |
| Owner | Rajin Uddin, University of Guelph, B.Comp. Computer Science |
| Faculty advisor | Dr. Luiza Antonie (CIS*4020), pending reply |
| Primary question | Which routes can keep the same coverage with fewer annual bus km? |
| Units | kilometres, litres, tonnes CO2e, CAD |
| Projected CRS | EPSG:26917 (NAD83 / UTM 17N) |
| Analysis year | The service period in the downloaded GTFS feed, annualized |
| Licence | City of Guelph Open Data Licence v2 (based on OGL Canada 2.0) |
| Inspiration | YYC Bus Audit by Blessing Udor (not Rajin's work), featured by the City of Calgary |

## Known data gap

Route and stop level ridership is not on the open data portal (only system totals are public,
7,444,064 riders in 2025 on the city's progress dashboard). A data request goes to
opengov@guelph.ca. Until it arrives, stage 05 uses a demand proxy (frequency and census
population within 400 m of stops) and says so in every output.
