# European crop area and reporting coverage

A self-initiated public-data work sample by Gonzalo Villarino Pizarro. This is not commissioned work, an EPPO/MUCF collaboration or an official minor-crop assessment.

[Open the interactive Tableau dashboard](https://public.tableau.com/app/profile/gonzalo.villarino/viz/EuropeanCropAreaandReportingCoverage/Europeancropareaandcoverage) · [Read the interpretation brief](outputs/Interpretation_Brief.pdf)

## Question

How did reported area for five selected crops change between 2014 and 2023 in seven European countries, and where is reporting incomplete?

The project demonstrates a small end-to-end research workflow: retrieve official data, decode a multidimensional response, validate records, preserve missingness and flags, compare descriptive trends and communicate limitations. Tableau provides an interactive exploration layer; the CSVs and Python workflow make the results inspectable independently.

## Scope and source

- Eurostat dataset [apro_cpsh1](https://doi.org/10.2908/APRO_CPSH1), indicator `AR_THS_HA`: area (sown/harvested/production), thousand hectares.
- Crops: apples, pears, strawberries, carrots and hops. These are selected examples, not a verified list of legally designated minor crops.
- Countries: Switzerland, Germany, France, Italy, Spain, Netherlands and Poland.
- Years: 2014–2023, chosen as a fixed ten-year historical window. This is not a latest-year monitoring product.
- The raw JSON and retrieval URL, timestamp and SHA-256 are retained in `data/raw/`.
- Eurostat [crop metadata](https://ec.europa.eu/eurostat/cache/metadata/en/apro_cp_esms.htm) explain coverage and measurement definitions. Area conventions can differ by crop; the dashboard compares like crop series rather than treating all crops as interchangeable hectares.

## Reproduce

```bash
python3 scripts/build_dataset.py
```

This uses the saved snapshot. To deliberately refresh from Eurostat:

```bash
python3 scripts/build_dataset.py --refresh
```

Refreshing may change historical values and flags. Copy the raw snapshot and provenance before refreshing if you need to compare versions; the refresh command replaces them in place and regenerates the Tableau input CSV. Republish the workbook with the refreshed input to update the online view. The preparation script uses only the Python standard library. 

## Files

- `data/raw/`: unmodified API response and provenance.
- `data/processed/crop_area_long.csv`: all 350 expected country–crop–year records, including explicit missing observations.
- `data/processed/crop_area_summary.csv`: 35 country–crop summaries with coverage and fixed-endpoint changes.
- `outputs/quality_checks.json`: row, uniqueness, sign, missingness and endpoint checks.
- `outputs/`: short interpretation brief and quality checks.
- `tableau/`: the exact imported core-column CSV (regenerated and checked by the pipeline), the saved Tableau workbook and a short walkthrough. The processed audit CSV adds missing-reason and flag-label columns without changing the numerical values imported into Tableau.

## Data quality and interpretation

The snapshot contains 347 reported values out of 350 expected records. Three are unavailable: Swiss hops in 2017 (confidential), and Italian hops in 2014 and 2015 (no value supplied). Missing observations remain blank, not zero. Eight records carry source flags; these remain visible in the source CSV.

Flags in this slice: `e` estimated, `p` provisional, `n` not significant, `|C` confidential. These are reporting qualifiers, not confidence intervals. Numeric values marked `n` are counted as reported but are not evidence of exact absence. Coverage counts availability of a numeric record, not reliability or an absence of qualifications; unqualified reported-year counts are separately supplied. Swiss apple, pear, strawberry and carrot endpoint changes use estimated 2014 baselines and must be read with that qualification. The summary retains all-year flags and missing reasons, not only endpoint flags. Numerical results with qualifiers are descriptive and should retain those qualifiers when used in a report.

Hectares are calculated as thousand hectares × 1,000. Fixed-endpoint percentage change is `(area_2023 / area_2014 − 1) × 100`, only when both values exist and the baseline is at least 100 ha. This is a conservative display rule rather than a statistical significance threshold. Percentages are rounded to one decimal and absolute changes are retained. Complete three-year means at each end provide a descriptive sensitivity comparison; partial windows are not averaged. Missing years are not interpolated. No annual values are summed across years, and no cross-country ranking should silently pool different crops.

The project does not estimate production value, pesticide demand, crop-protection gaps or causes of change. Such questions require additional datasets, harmonised definitions and subject-matter validation. It does not use EUMUDA or pesticide-use data.

## Contribution and scope

This self-initiated public-data work sample combines data preparation, descriptive analysis, Tableau visualisation and documentation. It is not a client engagement.

## Reuse

Code is MIT licensed (see `LICENSE`). Eurostat data retain their own [reuse conditions](https://ec.europa.eu/eurostat/about-us/policies/copyright); cite Eurostat and preserve qualifications. This repository has no affiliation with or endorsement from Eurostat, EPPO or MUCF.
