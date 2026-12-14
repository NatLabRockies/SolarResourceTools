                                         SERI-QC SOFTWARE VERSION 1.1.0: 
                           Automated Irradiance Data Quality Assessment Tool Package

Data quality assessment for irradiance measurement is a method by which particular errors of irradiance data can be detected by automatic screening algorithms. One of these algorithms is SERI-QC. The original SERI-QC software package which was written in the C programming language, was developed by the Solar Energy Research Institute (SERI) now the National Renewable Energy Laboratory (NREL) to address the need for performing quality assessment on large sets of irradiance measurement (Maxwell et al. 1993). NREL also applied subsequent visual changes to the software by including color-coded plots of SERI QC flags (Wilcox, 1996). The original SERI QC and associated programs are available from https://www.osti.gov/biblio/1231498-seri-qc-solar-data-quality-assessment-software. The original package also includes a companion program, QCFIT, which is a standalone Windows application that provides support files for the SERI QC function (data quality boundaries). The QCFIT software can also be used as an analytical tool for visualizing solar data quality independent of the SERI QC function.
The new version 1.1.0 is written in Python programming language by NREL and contains SERI-QC and QCFIT software. Further, this new version compared to the original package, contains few changes which are detailed below.

About QCFIT:

QCFIT is a stand-alone utility to assist users of SERI QC in selecting Ktmax and Knmax limits and Gompertz boundaries that define the limits of expected solar irradiance data for a solar monitoring site. By examining subsets of a site's historical solar data, best-fit limits and Gompertz boundaries can be selected for each of the three SERI QC air mass ranges associated within a station data (Maxwell, 1993). The data output by QCFIT is required by the SERI-QC to assess global, direct, and diffuse irradiance data.
QCFIT displays a Kt versus Kn scatter plot of the data and provides several options for fitting predefined curve shapes to the plot. If no limits have been defined, QCFIT automatically makes an initial fit. The user may adjust the automatic fit or use other boundaries based on experience and known attributes of the data.

Advanced features:
- data formatting is not required for input file (illustrated in instruction manual.) 
- included elevation as a parameter while creating a new QA0 file
- covers extra points with Kt and Kn >=0
- displays the points those fails by 3-component filtering 
- data point list saved as *.csv and *.txt

(As of Oct 7 2026, QAFIT upgraded from QCFIT)
- wider Ktmax and Knmax readouts in all three main-window panels accommodate three-digit values
- the main window title shows the selected station's code and description
- new QA0 files use aligned air-mass headers and `Kn-Kt S-PP S-PP;` groups, with two-digit Kn and three-digit Kt fields; unconfigured months retain `00-000 0-00 0-00;` defaults
- Save writes the same monthly row format; existing QA0 files without a final semicolon remain readable
- malformed QA0 files show a `QA0 File Error` dialog with the file path and the invalid field or boundary row; opening and saving stop without overwriting the file
- boundary-value errors identify the month, air-mass range, field, and offending value; separator errors are reported separately
- Help -> About displays the entire disclaimer image, resized proportionally to fit its panel when the window is resized
- QAFIT excludes points with unrounded Kn <= 0.01 (1%) from all K-space plots and automatic curve fitting, in every air-mass range and plane; the Y-axis still starts at zero
- QAFIT filters input immediately after SZA calculation: only rows with calculated SZA < 80 degrees and positive extraterrestrial irradiance proceed to K-space processing, fitting, and graphing
- curve positions are one-based: position 1 has no horizontal shift, and each subsequent position adds 2.5 percentage points; plotted boundaries and Configure adjustments use the same shift as automatic fitting
- fitting area tables include all 8 left curves and 7 right curves at positions 1 through 30; both initial fitting and Configure refitting look up areas by curve and position

Application icons:

QAFIT uses Tk photo icons generated from `dataFiles/qafit-icon.ico` for its windows, including dialogs and plot windows. Native window-icon visibility depends on the desktop environment; macOS does not show ordinary title-bar icons.

The macOS build workflow converts the same artwork to ICNS and embeds it in the `.app` bundle for Finder and Dock. Rebuild and launch the packaged app to see the new bundle icon; running the Python script directly does not set the Finder icon of the Python executable. The Windows build embeds the ICO in the executable.

Testing:

From the repository root, using the application's Python environment:

```bash
python -m pip install "pytest>=8,<10"
python -m pytest tests -v
```

The GitHub Actions `Run Python tests` workflow runs the tests on pushes, pull requests, and manual dispatches using Python 3.10. QA0 samples are embedded in the tests; external data files and GUI access are not required.

About SERI-QC:

SERI-QC is a mathematical software package that assesses the quality of solar radiation data. Flags are set to inform the user of any departure of the data from expected values. These flags indicate the magnitude and direction of such departures. Flags only indicate that data do or do not fall within expected ranges. This does not mean that the data are or are not valid. Check Maxwell, 1993 for description of flags.

Advanced features:
- data formatting is not required for input file (illustrated in instruction manual.)
- provides UI based selection (no programing experience required)
- gives a color-coded cylinder plot of all the flags
- gives a *.csv file with all the calculations happened during the QC process

References:

• Maxwell, E., Wilcox, S., Rymes, M., 1993. Users Manual for SERI QC Software: Assessing the Quality of Solar Radiation Data: Nrel/tp-463-5608 de93018210. https://docs.nrel.gov/docs/legosti/old/5608.pdf.

• Wilcox, S., A Visual Quality Assessment Tool for Solar Radiation Data, Proceedings of the 1996 Annual Conference of the American Solar Energy Society, Boulder, Colorado, April 1996

• Wilcox, S.M., McCormack, P., 2011. Implementing Best Practices for Data Quality Assessment of the National Renewable Energy Laboratory’s Solar Resource and Meteorological Assessment Project.

• Reda, I.; Andreas, A. (2003). Solar Position Algorithm for Solar Radiation Applications. 55 pp.; NREL Report No. TP-560-34302, Revised January 2008.PDF

• solar position package - https://github.nrel.gov/PXS/nsrdb/tree/master/nsrdb/solar_position
