# Guelph Transit Network Analysis
**Rajin Uddin, B.Comp. Computer Science, University of Guelph** · Project brief, November 2026

## The question
Which Guelph Transit routes could keep the same coverage with fewer bus kilometres, and what would that save in fuel, emissions and cost?

## Inspiration
The City of Calgary recently featured YYC Bus Audit, an independent analysis of Calgary Transit by citizen Blessing Udor, built entirely from the city's open data ("An Aha! Commute Moment", calgary.ca). It suggested the network could run about 10% fewer bus km a year. It showed what one person can do with open data, and also left room for a more rigorous method: uncertainty ranges and a check that results hold across service periods. This project applies that idea to Guelph with that rigour built in from the start.

## What is already built for Guelph
* A staged, documented pipeline (each stage has written inputs, outputs and a review checkpoint).
* Working code that downloads Guelph Transit's GTFS schedule, computes trips, service hours and annual revenue km per route, measures each route's 400 m walking catchment and how much of it no other route covers, and logs live bus positions every 30 seconds.
* Tests that run the whole pipeline on a sample feed.

## Data (all open, no personal data)
Guelph Transit GTFS schedule and realtime feeds, City of Guelph open data (streets, wards), and the 2021 Census at the dissemination area level. **Gap:** route level ridership is not public. A request to the City is planned; until then demand is estimated with a proxy.

## Where your expertise would matter most
1. **Integrating the data.** Schedules, live bus positions and census areas use different keys and time scales. What is a sound way to link stops to census dissemination areas, and to match logged bus positions to scheduled trips?
2. **Demand without ridership.** Is a proxy (service frequency combined with census population within 400 m of stops) defensible, or should conclusions wait for City data?
3. **Uncertainty and validation.** Is a sensitivity sweep enough, or should I bootstrap over days of realtime data for confidence intervals? And is setting the rules on one service period, then testing them on the next, a sound design?

## What collaboration could look like
Any one of these, whatever fits your time:
* **Advice:** a few short check ins on method at key stages.
* **Supervision:** an independent study in Winter 2027.
* **Output:** a short paper, poster or public report, with results shared with the City of Guelph.

## Timeline
| When | What |
|---|---|
| Nov to Dec 2026 | Finish data pipeline, start 4+ weeks of live bus logging |
| Jan to Feb 2027 | Analysis: coverage, reliability, candidate routes, savings with ranges |
| Mar 2027 | Interactive map and report, shared with the City of Guelph |
| Apr 2027 | Final write up before I graduate in May 2027 |
