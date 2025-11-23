import pandas as pd
from dateutil.parser import parse
from email_validator import validate_email, EmailNotValidError
from fuzzywuzzy import process

# Import LLM chain
from DataCleanerAPI.llm_chain import run_chain


def analyze_csv(df):
    issues = []

    for col in df.columns:
        for r, val in df[col].items():

            missing_terms = ["", " ", "na", "n/a", "none", "null", "nan", "-", "--"]

            # Missing value
            if val is None or pd.isna(val) or str(val).strip().lower() in missing_terms:
                issues.append(issue(r, col, val, "missing", "", "High"))
                continue

            # Invalid email
            if "email" in col.lower():
                try:
                    validate_email(str(val))
                except EmailNotValidError:
                    issues.append(issue(r, col, val, "invalid_email", fix_email(val), "High"))

            # Invalid date
            if "date" in col.lower():
                if not is_valid_date(val):
                    issues.append(issue(r, col, val, "invalid_date", "YYYY-MM-DD", "Medium"))

            # Invalid phone
            if "phone" in col.lower():
                digits = "".join(d for d in str(val) if d.isdigit())
                if len(digits) < 8 or len(digits) > 13:
                    issues.append(issue(
                        r, col, val, "invalid_phone", digits[-10:], "Medium"
                    ))

    # Outliers
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            out = detect_outliers(df[col])
            for idx in out:
                issues.append(issue(idx, col, df[col][idx], "outlier", "", "Low"))

    # Duplicates
    issues += check_duplicates(df)

    # Category typos
    issues += check_categories(df)

    return issues



# ============ ISSUE OBJECT (with AI suggestion) =============
def issue(row, col, orig, issue_type, rule_suggestion, confidence):

    # Call LLM for AI suggestion
    try:
        ai_suggestion = run_chain(col, orig)
    except:
        ai_suggestion = rule_suggestion or str(orig)

    return {
        "row": row,
        "col": col,
        "original": str(orig),
        "issue": issue_type,
        "suggestion": rule_suggestion,       # rule-based suggestion
        "ai_suggestion": ai_suggestion,      # AI suggestion
        "confidence": confidence,
    }



# ============ HELPERS =============

def is_valid_date(v):
    try:
        parse(str(v))
        return True
    except:
        return False


def detect_outliers(series):
    if series.dropna().empty:
        return []
    q1, q3 = series.quantile(0.25), series.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    return series[(series < lower) | (series > upper)].index.tolist()


def fix_email(v):
    return str(v).replace("gmial", "gmail").replace("gamil", "gmail")


def check_duplicates(df):
    dup = df[df.duplicated()]
    issues = []
    for idx in dup.index:
        issues.append({
            "row": idx,
            "col": "__row__",
            "original": "duplicate row",
            "issue": "duplicate_row",
            "suggestion": "remove",
            "ai_suggestion": "remove row",
            "confidence": "High"
        })
    return issues


def check_categories(df):
    issues = []
    for col in df.columns:
        if df[col].dtype == object:
            values = df[col].dropna().astype(str).tolist()
            for i, v in enumerate(values):
                match, score = process.extractOne(v, values)
                if match != v and score >= 90:
                    issues.append({
                        "row": i,
                        "col": col,
                        "original": v,
                        "issue": "category_typo",
                        "suggestion": match,
                        "ai_suggestion": match,
                        "confidence": "Medium",
                    })
    return issues
