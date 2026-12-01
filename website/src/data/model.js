// Single source of truth for the serving model's verified facts.
// Numbers come from MLflow run c35851fb285849309b4cd2a39c9c2726
// (experiment corvus-ckd-nhanes, registry version 21). Do not edit without
// re-reading the run — every UI claim about the model is sourced from here.

export const MODEL_VERSION = "21";
export const MODEL_RUN_ID = "c35851fb285849309b4cd2a39c9c2726";
export const MODEL_ALGORITHM = "LGBMClassifier";
export const MODEL_PARAMS = "learning_rate=0.1, n_estimators=300, random_state=42";
export const FEATURE_COUNT = 37;
export const DECISION_THRESHOLD = 0.2099;

export const METRICS = {
  rocAuc: 0.8138,
  rocAucCi: [0.7900, 0.8360],
  prAuc: 0.5906,
  precision: 0.4032,
  recall: 0.7064,
  f1: 0.5134,
  accuracy: 0.7674,
  brier: 0.1074,
  cvMeanAuc: 0.0,
  cvStdAuc: 0.0,
};

export const DATA_NOTES = [
  "Training data: NHANES 2007-2018, 32,361 rows, temporal split (2007-2014 train, 2015-2018 test).",
  "37 leakage-free features (creatinine/eGFR/ACR removed at build time).",
  "Labels are KDIGO-derived screening labels, not clinical diagnoses.",
  "Holdout split used for every metric shown; no test-set tuning.",
  "For precision-focused use, raise the decision threshold above 0.2099.",
];
