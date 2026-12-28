# Football transfer networks

Reproduce the six-season analysis, randomisation checks and figures with Python 3.12.
Place the original football_transfers_six_seasons.csv in the repository root
or its parent. The repository copy takes priority. The CSV and generated
outputs are ignored by Git. Preserve row order to reproduce seeded simulations.

## Run from the repository root in PowerShell

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\run_all.py
~~~

## Individual steps

- src/analysis.py reads the movement CSV and writes output_data/analysis_results.json.
  Four chains per season generate 1,000 retained draws per season. The optional
  --quick flag skips randomisation and writes quick.json separately.
- src/build.py reads the full JSON. Run it alone after changing plot styling.
  It produces profile.csv, checks.csv, periods.csv and routes.csv in output_data,
  four LaTeX files in output_tables and four Results PDFs in output_plot.
  Table captions and layouts come from templates/tables.
- src/plot_network.py generates the grouped background figure and an alternative
  unconstrained layout as PDF and PNG files. The grouped layout imposes
  confederation separation. In 2020/21 the sample contains 550 clubs,
  4,441 directed links and 5,154 movements.

## Overleaf

Copy degree.pdf, mixing.pdf, modularity.pdf, randomisation.pdf and
network-2020-21-grouped.pdf from output_plot into figures/.
Copy all four output_tables/*.tex files into tables/. The report loads
tables/profile_table and tables/checks_table, which include the generated rows.
The randomisation caption should describe vermilion dots and charcoal bars.
