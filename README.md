<!-- SAGNIK10-STYLE-HEADER -->
<div align="center">
  <a href="https://github.com/sagnik10"><img src="https://img.shields.io/badge/Sagnik_Sen-Data%20Analytics%20%26%20ML-275cce?style=flat-square" alt="Category" /></a>
  <img src="https://img.shields.io/badge/Stack-Python-192a43?style=flat-square" alt="Stack" />
  <img src="https://img.shields.io/badge/License-MIT-54647a?style=flat-square" alt="License" />
</div>

<p align="center">
  <a href="https://sagnik10.github.io/SagnikSenPortfolio/">Portfolio</a> ·
  <a href="https://github.com/sagnik10">GitHub Profile</a> ·
  <a href="https://github.com/sagnik10/sagnik-sen-antigravity-plugin">Antigravity Plugin</a>
</p>

---
<!-- /SAGNIK10-STYLE-HEADER -->
# HantaVirusDataAnalysis

Polished Python analysis of a curated global hantavirus event registry. The script reads the registry CSV, repairs common text encoding issues, exports summary tables, generates analytical charts, and builds a styled PDF report.

## Repository Name

`HantaVirusDataAnalysis`

## Dataset

Primary input:

- `Hantavirus_Andes_Global_Registry.csv`

The registry includes event name, country, region, year/month, outbreak type, virus species, reservoir host, transmission route, cases, deaths, CFR, coordinates, source URL, and notes.

## Outputs

Running the script creates:

- `outputs/Hantavirus_Global_Registry_Report.pdf`
- `outputs/charts/*.png`
- `outputs/tables/*.csv`

## Quick Start

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py Hanta_Virus_Data_Analyis.py
```

If you use `python` instead of the Windows launcher:

```bash
python -m pip install -r requirements.txt
python Hanta_Virus_Data_Analyis.py
```

## Analysis Included

- Country-level case burden and CFR
- Virus species case/death comparison
- Event severity scatterplot
- Event timeline
- Monthly seasonality signal
- Transmission-route CFR
- Reservoir host burden
- Geographic footprint
- Event-type case mix
- Largest event ranking
- Exported country, species, and transmission summary tables

## Project Structure

```text
.
├── Hanta_Virus_Data_Analyis.py
├── Hantavirus_Andes_Global_Registry.csv
├── requirements.txt
├── README.md
└── outputs/
    ├── charts/
    ├── tables/
    └── Hantavirus_Global_Registry_Report.pdf
```

## Notes

This is a descriptive registry analysis, not a population incidence model. CFR views are paired with burden charts because small case counts can make fatality rates volatile.


<!-- SAGNIK10-STYLE-FOOTER -->
---
<p align="center">
  Maintained by <a href="https://github.com/sagnik10"><strong>Sagnik Sen</strong></a> ·
  <a href="https://sagnik10.github.io/SagnikSenPortfolio/">Portfolio &amp; 1-on-1 Teaching</a> ·
  <a href="https://www.linkedin.com/in/sagnik-sen-0a70431a8/">LinkedIn</a>
</p>
<!-- /SAGNIK10-STYLE-FOOTER -->