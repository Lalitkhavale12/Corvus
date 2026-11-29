// NHANES-native schema accepted by POST /v2/predict (model v21, NHANES 2007-2018).
// 37 numeric fields, all already one-hot encoded (female, insured, race_eth_*, education_*).
// Blank numeric -> null (server-side imputer).
// Keep this list in sync with api/schemas.py:CKDRequestNative and config.yaml:nhanes_numeric_cols.
export const NHANES_GROUPS = [
  {
    title: "Demographics",
    fields: [
      { key: "age", label: "Age", unit: "years" },
      { key: "income_poverty_ratio", label: "Income-to-poverty ratio" },
      {
        key: "female",
        label: "Sex",
        options: [
          ["0", "Male"],
          ["1", "Female"],
        ],
      },
      {
        key: "insured",
        label: "Has health insurance",
        options: [
          ["0", "No"],
          ["1", "Yes"],
        ],
      },
    ],
  },
  {
    title: "Race / Ethnicity",
    fields: [
      {
        key: "race_eth_Mexican_American",
        label: "Mexican American",
        options: [["0", "No"], ["1", "Yes"]],
      },
      {
        key: "race_eth_Non_Hispanic_Black",
        label: "Non-Hispanic Black",
        options: [["0", "No"], ["1", "Yes"]],
      },
      {
        key: "race_eth_Non_Hispanic_White",
        label: "Non-Hispanic White",
        options: [["0", "No"], ["1", "Yes"]],
      },
      {
        key: "race_eth_Other_Hispanic",
        label: "Other Hispanic",
        options: [["0", "No"], ["1", "Yes"]],
      },
      {
        key: "race_eth_Other_Multiracial",
        label: "Other / Multiracial",
        options: [["0", "No"], ["1", "Yes"]],
      },
    ],
  },
  {
    title: "Education",
    fields: [
      {
        key: "education_lt_9th_grade",
        label: "Less than 9th grade",
        options: [["0", "No"], ["1", "Yes"]],
      },
      {
        key: "education_9_11th_grade",
        label: "9th–11th grade",
        options: [["0", "No"], ["1", "Yes"]],
      },
      {
        key: "education_High_school_GED",
        label: "High school / GED",
        options: [["0", "No"], ["1", "Yes"]],
      },
      {
        key: "education_Some_college",
        label: "Some college",
        options: [["0", "No"], ["1", "Yes"]],
      },
      {
        key: "education_College_graduate",
        label: "College graduate",
        options: [["0", "No"], ["1", "Yes"]],
      },
    ],
  },
  {
    title: "Blood chemistry",
    fields: [
      { key: "bun_mgdl", label: "Blood urea nitrogen", unit: "mg/dL" },
      { key: "uric_acid_mgdl", label: "Uric acid", unit: "mg/dL" },
      { key: "glucose_mgdl", label: "Glucose", unit: "mg/dL" },
      { key: "albumin_gdl", label: "Albumin", unit: "g/dL" },
      { key: "total_protein_gdl", label: "Total protein", unit: "g/dL" },
      { key: "globulin_gdl", label: "Globulin", unit: "g/dL" },
      { key: "potassium_mmolL", label: "Potassium", unit: "mmol/L" },
      { key: "sodium_mmolL", label: "Sodium", unit: "mmol/L" },
      { key: "chloride_mmolL", label: "Chloride", unit: "mmol/L" },
      { key: "bicarbonate_mmolL", label: "Bicarbonate", unit: "mmol/L" },
      { key: "calcium_mgdl", label: "Calcium", unit: "mg/dL" },
      { key: "phosphorus_mgdl", label: "Phosphorus", unit: "mg/dL" },
      { key: "osmolality_mmolkg", label: "Osmolality", unit: "mmol/kg" },
    ],
  },
  {
    title: "Lipids",
    fields: [
      { key: "cholesterol_mgdl", label: "Cholesterol", unit: "mg/dL" },
      { key: "triglycerides_mgdl", label: "Triglycerides", unit: "mg/dL" },
    ],
  },
  {
    title: "Liver enzymes",
    fields: [
      { key: "alt_UL", label: "ALT (SGPT)", unit: "U/L" },
      { key: "ast_UL", label: "AST (SGOT)", unit: "U/L" },
      { key: "alp_UL", label: "ALP", unit: "U/L" },
      { key: "ggt_UL", label: "GGT", unit: "U/L" },
      { key: "ldh_UL", label: "LDH", unit: "U/L" },
      { key: "bilirubin_mgdl", label: "Bilirubin", unit: "mg/dL" },
    ],
  },
  {
    title: "Other labs",
    fields: [
      { key: "iron_ugdl", label: "Iron", unit: "µg/dL" },
      { key: "ck_UL", label: "Creatine kinase", unit: "U/L" },
    ],
  },
];

export const NHANES_FIELDS = NHANES_GROUPS.flatMap((g) => g.fields);

export function emptyNhanes() {
  return Object.fromEntries(NHANES_FIELDS.map((f) => [f.key, ""]));
}

export function toNhanesPayload(values) {
  const payload = {};
  for (const field of NHANES_FIELDS) {
    const raw = (values[field.key] ?? "").toString().trim();
    if (raw === "") {
      payload[field.key] = null;
    } else if (field.options) {
      // Coded categoricals are validated as floats by the API,
      // so "1" must go over the wire as 1.
      const code = Number(raw);
      payload[field.key] = Number.isFinite(code) ? code : raw;
    } else {
      const num = Number(raw);
      payload[field.key] = Number.isFinite(num) ? num : null;
    }
  }
  return payload;
}
