# Generation & Emissions: Discussion Notes

Points to raise in the paper's discussion and limitations. The numbers are from `Data/Derived/genEmissions/GMSEUS_GenEmissions_Annual_Long_pvgis.csv` (PVGIS weather, Cambium Mid-case).

## 1. Historical years hold a large share of avoided CO2

Only 18.5% of lifetime generation falls before 2025, but those years account for about half of the average and long-run avoided CO2.

| | Total | Share before 2025 |
|---|---|---|
| Generation | 8,849 TWh | 18.5% |
| Avoided, average | 1,192 Mt | 46.8% |
| Avoided, long-run marginal | 1,782 Mt | 50.8% |
| Avoided, short-run marginal | 3,335 Mt | 28.6% |

The reason is that each historical MWh displaces much dirtier power. These are the effective rates in kg CO2/MWh:

| Rate | Before 2025 | 2025 on |
|---|---|---|
| Average (eGRID, then Cambium AER) | ~340 | ~90 |
| Long-run (AVERT, then Cambium LRMER) | ~550 | ~120 |
| Short-run (AVERT, then Cambium SRMER) | ~580 | ~330 |

- The projected share depends heavily on the Cambium Mid-case decarbonization path. A slower-decarbonizing scenario would raise future offsets.
- Short-run has the smallest historical share because Cambium SRMER stays high, since fossil plants remain on the margin.
- Figure suggestion: label the budget figure or its caption with "18% of generation, ~50% of avoided CO2" so readers don't read the bar split as a generation split.

## 2. Long-run seam at 2024/2025

- No historical long-run rate exists. Before 2025, both long-run and short-run use AVERT, which is a short-run (dispatch) rate.
- 2024 is interpolated from AVERT 2023 to Cambium 2025. The long-run rate drops from 575 to 339 kg/MWh, while short-run barely changes (575 to 618).
- As a result, the historical part of the long-run estimate is probably overstated. A true long-run rate would credit older arrays with less avoided CO2.
- Possible sensitivity: scale AVERT by the 2025 Cambium LR/SR ratio (about 0.55). This is an assumption, not data.

## 3. How to frame the three versions

- **Long-run marginal is the headline.** It's the best estimate of what solar changed, and it's what Gagnon & Cole (2022) recommend for long-lived assets. It's modeled, not observed.
- **Short-run marginal is the upper bound.** It assumes solar displaces whatever fossil plants are running and never changes what gets built.
- **Average is the accounting reference.** It's comparable to inventory and corporate reporting, but it isn't causal.
- About 82% of MWh is in 2025 or later, so most results rest on a model scenario rather than observed data.
