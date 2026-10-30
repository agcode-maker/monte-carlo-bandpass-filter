\# Monte Carlo Tolerance Analysis of an MFB Bandpass Filter



A Python-driven LTspice automation project to investigate the impact of passive component tolerances on the performance of an active Multiple Feedback (MFB) bandpass filter.



\## Project Overview



The project evaluates real-world performance variations caused by manufacturing tolerances in resistors and capacitors.



A Python automation pipeline executes 1,000 LTspice AC simulations, independently varying five passive components within ±5% of their nominal values.



The resulting frequency responses are analysed to measure variations in centre frequency, bandwidth and peak passband gain.



\## Circuit Specifications



| Parameter | Design Value |

|---|---:|

| Filter topology | Multiple Feedback (MFB) |

| Target centre frequency | 1 kHz |

| Quality factor | 5 |

| Peak gain | 2 V/V |

| R1 | 39.8 kΩ |

| R2 | 1.66 kΩ |

| R3 | 159.2 kΩ |

| C1, C2 | 10 nF |



\## Methodology



1\. \*\*Circuit Design:\*\* Design and verify the MFB bandpass filter in LTspice.

2\. \*\*Random Sampling:\*\* Generate 1,000 independent component combinations using a uniform distribution over ±5%, with a fixed seed of 42.

3\. \*\*Automated Simulation:\*\* Generate parameterised SPICE netlists and execute LTspice in batch mode.

4\. \*\*Performance Measurement:\*\* Extract peak gain, centre frequency and the lower and upper −3 dB frequencies using Python.

5\. \*\*Statistical Analysis:\*\* Calculate descriptive statistics, generate histograms and examine component-performance correlations.



\## Key Results



| Performance Metric | Relative Standard Deviation |

|---|---:|

| Centre frequency | 2.777% |

| Bandwidth | 3.459% |

| Peak gain | 4.500% |



All 1,000 simulations and measurements completed successfully.



See `results\_uniform\_5pct/summary.txt` for detailed statistical results and `reports/` for the project reports.



\## Technology Stack



\- LTspice 24.1.9

\- Python 3

\- NumPy

\- Pandas

\- Matplotlib

\- SpiceLib



\## Repository Structure



\- `bandpass mfb schematic.asc` – LTspice circuit schematic

\- `bandpass\_template.net` – Parameterised SPICE netlist

\- `step2\_sample.py` – Random component sampling

\- `step3\_simulate.py` – Automated LTspice simulations

\- `step4\_measure.py` – Frequency-response measurements

\- `step5\_report.py` – Statistical analysis and visualisations

\- `sampled\_values.csv` – Generated component combinations

\- `runs.csv` – Measured simulation results

\- `results\_uniform\_5pct/` – Statistical summaries and plots

\- `reports/` – Project reports



\## Installation



Requirements: Windows, Python 3 and LTspice.



Install Python dependencies:



`pip install -r requirements.txt`



Run the scripts in the following order:



`python step2\_sample.py`



`python step3\_simulate.py --test-one`



`python step3\_simulate.py --all`



`python step4\_measure.py --all`



`python step5\_report.py`



The LTspice executable path may need configuration in `step3\_simulate.py` depending on the installation.



\## Team



\- Akarsh Garg (25116005, ECE 2Y)

\- Drishya (25115053, EE 2Y)

\- Kavya (25116053, ECE 2Y)



\---



\*\*Project:\*\* Monte Carlo Tolerance Analysis of a Bandpass Filter

