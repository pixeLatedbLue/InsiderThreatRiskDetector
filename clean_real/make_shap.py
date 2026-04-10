import joblib
import shap

# =====================================================
# LOAD TRAINED MODEL
# =====================================================

model = joblib.load("model_real.pkl")

print("✅ Model loaded successfully.")

# =====================================================
# CREATE SHAP TREE EXPLAINER
# =====================================================

explainer = shap.TreeExplainer(model)

print("✅ SHAP TreeExplainer created successfully.")

# =====================================================
# SAVE EXPLAINER
# =====================================================

joblib.dump(explainer, "shap_real.pkl")

print("✅ SHAP explainer saved as shap_real.pkl")
