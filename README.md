# Football transfer networks

Reproduce the six-season analysis, randomisation checks and figures with Python 3.12. Place the original football_transfers_six_seasons.csv in the repository root or its parent. The repository copy takes priority. The CSV and generated outputs are ignored by Git. Preserve row order to reproduce seeded simulations.

## Data sources

The dataset contains 33,422 player movements across 31 professional football leagues, 26 football systems and four confederations over six selected seasons between 2017/18 and 2023/24.

The data were compiled from two sources:

- Cumetti, T. Football Transfers Dataset (2005–2024). Zenodo. https://doi.org/10.5281/zenodo.17921143
Contributions from 24 leagues (26,175 movements).

- Transfermarkt. Seasonal transfer tables. Supplementary records from seven leagues (7,247 movements). Individual source URLs are recorded in the source_url column of the dataset.

The original records were filtered, combined and processed to construct seasonal directed, weighted
football transfer networks. Duplicate movements were removed and clubs were assigned to football
systems and confederations.

The record_source and source_url columns identify the provenance of each movement.

