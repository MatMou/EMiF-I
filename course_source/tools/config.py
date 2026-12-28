"""Settings of the course. Edit this file, then run build_course.py and build_site.py."""

COURSE = "Empirical Methods in Finance I"
# Shown in the headers and titles of the PDFs. Leave empty to print the course name only.
COURSE_CODE = ""
ACADEMIC_YEAR = "2026--2027"
# Policies of the syllabus. The section is left out as long as one of them is empty.
POLICIES = {"attendance": "", "late submission": "", "resit": "", "academic integrity": ""}
TAGLINE = "Design, Data and Inference"
AUTHOR = "Mathis Mourey"
AFFILIATION = r"The Hague University of Applied Sciences (THUAS), The Hague, The Netherlands; Universit\'e Grenoble Alpes, Grenoble, France."

# GitHub repository (owner/name). Notebooks opened in Google Colab download their workbook from it.
# On GitHub Actions, the name of the repository that runs the workflow is used instead.
REPOSITORY = "MatMou/Empirical-Methods-in-Finance-I"
BRANCH = "main"

# All weeks of the syllabus. Weeks without a folder in course_source/weeks are listed as "in preparation".
WEEKS = {
    1: "Research design and reproducibility",
    2: "Financial data and return construction",
    3: "OLS, inference and dependence",
    4: "Return predictability",
    5: "Volatility modelling",
    6: "Event studies",
    7: "The cross-section of returns I: sorts and Fama-MacBeth",
    8: "The cross-section of returns II: factor models and multiple testing",
    9: "Panel methods in corporate finance",
    10: "Difference-in-differences",
    11: "Instrumental variables and discontinuities",
    12: "Discrete outcomes and machine learning",
}

PARTS = [
    ("Design, data and inference", [1, 2, 3]),
    ("Time series", [4, 5]),
    ("Events and the cross-section of returns", [6, 7, 8]),
    ("Identification and prediction", [9, 10, 11, 12]),
]

BLURBS = {
    1: "Estimand, estimator and sample: three equity premia from one century of data, and how precisely each is known.",
    2: "From prices, dividends and filings to a research panel, and the premia that survivorship and look-ahead create.",
    3: "What a standard error estimates, and which one to report when firms and months are not independent.",
    4: "Persistent predictors, overlapping horizons and the out-of-sample test of the dividend-price ratio.",
    5: "GARCH, realised variance and the evaluation of volatility forecasts and Value-at-Risk.",
    6: "How the stock market and its industries react to the Federal Reserve's rate decisions.",
    7: "Portfolio sorts and Fama-MacBeth regressions: is there a value premium and a momentum premium?",
    8: "GRS and spanning tests, and how many published anomalies survive multiple testing.",
    9: "What determines leverage? Fixed effects and the variation that remains after them.",
    10: "Did the 2018 limit on interest deductions reduce borrowing? Parallel trends and staggered adoption.",
    11: "Two-stage least squares, weak instruments, local effects and regression discontinuity.",
    12: "Logit and hazard models for default, penalised regression and out-of-sample prediction.",
}

# Method of the week (used for the small charts).
SIGNS = {1: "estimand", 2: "compound", 3: "cluster", 4: "predict", 5: "volatility", 6: "event",
         7: "sort", 8: "zoo", 9: "within", 10: "did", 11: "iv", 12: "logit"}

# Core readings: keys of plan/references.bib (the same as in the course plan).
READINGS = {
    1: ["Harvey2017", "GentzkowShapiro2014", "Vilhuber2020", "Welch2019"],
    2: ["BaliEngleMurray2016", "Shumway1997"],
    3: ["Petersen2009", "CameronMiller2015"],
    4: ["WelchGoyal2008", "Stambaugh1999"],
    5: ["ABDL2003", "PoonGranger2003"],
    6: ["MacKinlay1997", "KothariWarner2007"],
    7: ["FamaMacBeth1973", "BaliEngleMurray2016"],
    8: ["HLZ2016", "FF2015"],
    9: ["GormleyMatsa2014", "Wooldridge2010"],
    10: ["BLW2022", "RobertsWhited2013"],
    11: ["RobertsWhited2013", "AngristPischke2009", "StockYogo2005", "LeeLemieux2010"],
    12: ["Shumway2001", "GKX2020"],
}
