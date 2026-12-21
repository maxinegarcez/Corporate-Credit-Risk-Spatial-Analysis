# Corporate-Credit-Risk-Spatial-Analysis
Interactive spatial credit risk analysis for Brazilian municipalities using Python, IBGE geographic data, synthetic corporate credit portfolios, and dynamic risk visualizations.

# Corporate Credit Risk | Spatial Analysis

An interactive geospatial analytics project designed to explore corporate credit risk across the municipalities of São Paulo, Brazil.

The project combines Python, IBGE municipal boundaries, synthetic financial data, and dynamic risk visualizations.

## Project Overview

- 645 municipalities in São Paulo
- Historical simulation covering 2021–2025
- Five corporate credit risk indicators
- Interactive municipal maps
- Dynamic data labels
- Color-coded risk classification
- Municipality search
- Reproducible synthetic data generation

## Risk Indicators

| Indicator | Description |
|---|---|
| Default Rate | Percentage of simulated companies in default |
| Financial Exposure | Total exposure at default |
| Average PD | Mean probability of default |
| High-Risk Companies | Companies with PD of at least 15% |
| Expected Credit Loss | EAD × PD × LGD, aggregated by municipality |

## Spatial Risk Visualization Gallery

The maps below illustrate corporate credit risk using synthetic data for 2025.

### Default Rate
![Default Rate](default_rate_2025.png)

### Financial Exposure
![Financial Exposure](financial_exposure_2025.png)

### Average Probability of Default (PD)
![Average PD](average_pd_2025.png)

### High-Risk Companies
![High-Risk Companies](high_risk_companies_2025.png)

### Expected Credit Loss
![Expected Credit Loss](expected_credit_loss_2025.png)

### Credit Risk Definitions

- **PD:** Probability of Default
- **EAD:** Exposure at Default
- **LGD:** Loss Given Default
- **ECL:** Expected Credit Loss

## Technology Stack

- Python
- HTML
- CSS
- JavaScript
- SVG
- IBGE Geographic Data
- Synthetic Portfolio Simulation

## Project Structure

```text
Corporate-Credit-Risk-Spatial-Analysis/
├── mapa_municipal_v3_rotulos.py
├── README.md
├── .gitignore
├── geographic/
├── data/
└── outputs/
```

The geographic, data, and output directories are generated automatically.

## Getting Started

### Requirements

Python 3.10 or newer.

### Run

```bash
python mapa_municipal_v3_rotulos.py
```

The interactive dashboard will be generated at

```text
outputs/Mapa_Municipal_Rotulos_v3.html
```

Internet access is required for the initial IBGE geographic data download.

## Interactive Dashboard

The dashboard allows users to:

- Select a year from 2021 to 2025.
- Switch between five credit risk indicators.
- Explore municipal risk classifications.
- View dynamic labels by hovering over municipalities.
- Search municipalities by name or IBGE code.
- Compare values using a consistent color scale.

## Data Source

**Geographic data**

[IBGE — Brazilian Territorial Boundaries](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html)

**Financial data**

The credit portfolio is synthetically generated for educational and analytical purposes.

## Methodology

The simulation generates eight fictional companies per municipality per year.

Municipal indicators are calculated from company-level records and displayed using geographic boundaries provided by IBGE.

The simulation uses deterministic random seeds to support reproducibility.

## Limitations

- Financial values are synthetic.
- Municipal risk classifications do not represent actual regional credit risk.
- The current version does not train machine learning models.
- Spatial autocorrelation tests are planned for future releases.

## Roadmap

- [x] Municipal geographic integration
- [x] Synthetic credit portfolio
- [x] Interactive risk maps
- [x] Dynamic labels and classification
- [ ] Global Moran's I
- [ ] Local Moran's I (LISA)
- [ ] Getis-Ord Gi* hotspot analysis
- [ ] Machine learning-based PD estimation
- [ ] Temporal model validation

## Author

Maxine Garcez, MBA

Corporate Finance | Data Science & Analytics | Credit Risk
