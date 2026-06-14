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
