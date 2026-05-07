"""
diet_engine.py — Rule-based diet recommendation engine for IntelliBlood.

Takes a list of extracted blood parameters + user preferences and returns
a structured, personalised meal plan — no LLM call needed.
"""

from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Food databases by diet preference
# ---------------------------------------------------------------------------

IRON_RICH = {
    "vegetarian":    ["spinach", "lentils (dal)", "chickpeas", "tofu", "pumpkin seeds",
                      "fortified cereals", "dark chocolate", "kidney beans", "jaggery"],
    "eggetarian":   ["spinach", "lentils", "eggs", "chickpeas", "tofu",
                      "pumpkin seeds", "fortified cereals", "kidney beans"],
    "non-vegetarian": ["chicken liver", "red meat (lean)", "oysters", "eggs",
                       "spinach", "lentils", "chickpeas", "tuna"],
}

PROTEIN_RICH = {
    "vegetarian":    ["paneer", "Greek yogurt", "lentils", "quinoa", "chickpeas",
                      "soy milk", "almonds", "tofu", "cottage cheese"],
    "eggetarian":   ["eggs", "Greek yogurt", "paneer", "lentils", "quinoa",
                      "chickpeas", "tofu"],
    "non-vegetarian": ["chicken breast", "fish (salmon/tuna)", "eggs", "Greek yogurt",
                       "lean beef", "shrimp", "paneer"],
}

LOW_CHOLESTEROL = {
    "vegetarian":    ["oats", "barley", "flaxseeds", "walnuts", "avocado",
                      "berries", "legumes", "olive oil", "green tea"],
    "eggetarian":   ["oats", "barley", "egg whites only", "flaxseeds",
                      "walnuts", "avocado", "berries", "legumes"],
    "non-vegetarian": ["fatty fish (salmon)", "skinless chicken", "oats",
                       "flaxseeds", "walnuts", "avocado", "berries"],
}

LOW_GI = {
    "vegetarian":    ["brown rice", "oats", "sweet potato", "lentils",
                      "non-starchy vegetables", "berries", "Greek yogurt", "almonds"],
    "eggetarian":   ["brown rice", "oats", "eggs", "sweet potato",
                      "lentils", "non-starchy vegetables", "berries"],
    "non-vegetarian": ["grilled chicken/fish", "brown rice", "eggs", "oats",
                       "sweet potato", "lentils", "non-starchy vegetables"],
}

VITAMIN_D_FOODS = {
    "vegetarian":    ["fortified milk", "mushrooms (sun-exposed)", "fortified orange juice",
                      "fortified cereals", "cheese"],
    "eggetarian":   ["egg yolks", "fortified milk", "mushrooms",
                      "fortified orange juice"],
    "non-vegetarian": ["salmon", "mackerel", "tuna", "sardines", "egg yolks",
                       "fortified milk"],
}

B12_FOODS = {
    "vegetarian":    ["fortified plant milk", "nutritional yeast", "fortified cereals",
                      "dairy products (milk, curd, paneer)"],
    "eggetarian":   ["eggs", "dairy products", "fortified cereals",
                      "nutritional yeast"],
    "non-vegetarian": ["clams", "beef liver", "salmon", "tuna", "eggs",
                       "dairy products"],
}

# ---------------------------------------------------------------------------
# Calorie adjustments per fitness goal
# ---------------------------------------------------------------------------
CALORIE_NOTE = {
    "weight_loss":    "Aim for a 300–500 kcal daily deficit. Choose high-volume, low-calorie foods. Avoid processed snacks and fried items.",
    "maintenance":   "Match calorie intake to your daily energy expenditure. Focus on balanced macros: 40% carbs, 30% protein, 30% fat.",
    "weight_gain":   "Aim for a 300–500 kcal daily surplus. Add healthy calorie-dense foods like nuts, seeds, and whole grains.",
    "muscle_building": "Prioritise protein (1.6–2.2 g/kg body weight). Time protein intake around workouts. Complex carbs for energy.",
}


# ---------------------------------------------------------------------------
# Core engine
# ---------------------------------------------------------------------------

def generate_plan(
    parameters: List[Dict[str, Any]],
    diet_preference: str = "vegetarian",
    fitness_goal: str = "maintenance",
) -> Dict[str, Any]:
    """
    Generate a personalised diet plan based on blood test results.

    Args:
        parameters:      List of extracted parameter dicts with 'name', 'status', 'value_num'.
        diet_preference: 'vegetarian' | 'eggetarian' | 'non-vegetarian'
        fitness_goal:    'weight_loss' | 'maintenance' | 'weight_gain' | 'muscle_building'

    Returns:
        Structured dict with issues_detected, meal slots, avoid list, supplements, notes.
    """
    pref = diet_preference.lower().replace("-", "")
    if pref not in IRON_RICH:
        pref = "vegetarian"
    goal = fitness_goal.lower().replace(" ", "_")
    if goal not in CALORIE_NOTE:
        goal = "maintenance"

    # ── Detect issues from parameters ──────────────────────────────────────
    param_map = {(p.get("name") or "").lower(): p for p in parameters}

    def is_low(names):
        for n in names:
            p = param_map.get(n)
            if p and p.get("status") in ("abnormal", "borderline"):
                v = p.get("value_num")
                ref_low = p.get("ref_low")
                if v is not None and ref_low is not None and v < ref_low:
                    return True
        return False

    def is_high(names):
        for n in names:
            p = param_map.get(n)
            if p and p.get("status") in ("abnormal", "borderline"):
                v = p.get("value_num")
                ref_high = p.get("ref_high")
                if v is not None and ref_high is not None and v > ref_high:
                    return True
        return False

    low_iron     = is_low(["hemoglobin", "hgb", "iron", "ferritin"])
    low_protein  = is_low(["albumin"])
    high_chol    = is_high(["cholesterol", "total cholesterol", "ldl", "triglycerides"])
    high_glucose = is_high(["glucose", "hba1c"])
    low_vitd     = is_low(["vitamin d"])
    low_b12      = is_low(["vitamin b12"])
    high_uric    = is_high(["uric acid"])
    high_creat   = is_high(["creatinine", "bun"])
    high_bp_risk = is_high(["sodium"])
    low_wbc      = is_low(["wbc"])

    # Build issues list
    issues = []
    if low_iron:      issues.append("Low Iron / Anaemia detected")
    if low_protein:   issues.append("Low Protein (Albumin)")
    if high_chol:     issues.append("High Cholesterol / Triglycerides")
    if high_glucose:  issues.append("High Blood Sugar / Pre-diabetes risk")
    if low_vitd:      issues.append("Vitamin D Deficiency")
    if low_b12:       issues.append("Vitamin B12 Deficiency")
    if high_uric:     issues.append("High Uric Acid (Gout risk)")
    if high_creat:    issues.append("Kidney function concern (elevated Creatinine)")
    if high_bp_risk:  issues.append("High Sodium — watch blood pressure")
    if low_wbc:       issues.append("Low WBC — immune support needed")
    if not issues:    issues.append("No major deficiencies detected — maintain balanced diet")

    # ── Build food recommendations ─────────────────────────────────────────
    priority_foods: List[str] = []
    avoid:          List[str] = []
    supplements:    List[str] = []

    if low_iron:
        priority_foods += IRON_RICH[pref]
        supplements.append("Iron supplement (consult doctor for dosage)")
        avoid.append("Tea/coffee immediately after meals (reduces iron absorption)")

    if low_protein:
        priority_foods += PROTEIN_RICH[pref]

    if high_chol:
        priority_foods += LOW_CHOLESTEROL[pref]
        avoid += ["saturated fats", "full-fat dairy", "fried foods", "processed meats", "trans fats"]

    if high_glucose:
        priority_foods += LOW_GI[pref]
        avoid += ["white bread/rice", "sugary drinks", "sweets & desserts",
                  "fruit juices", "processed snacks"]
        supplements.append("Chromium / Bitter melon extract (consult doctor)")

    if low_vitd:
        priority_foods += VITAMIN_D_FOODS[pref]
        supplements.append("Vitamin D3 2000–4000 IU daily (consult doctor)")
        avoid.append("Excessive sunscreen if Vitamin D is critically low — get 15–20 min sun daily")

    if low_b12:
        priority_foods += B12_FOODS[pref]
        supplements.append("Vitamin B12 (methylcobalamin) 500–1000 mcg daily")

    if high_uric:
        avoid += ["red meat", "organ meats", "shellfish", "beer/alcohol",
                  "high-fructose corn syrup", "spinach in excess"]
        priority_foods += ["cherries", "low-fat dairy", "water (3L+/day)", "complex carbs"]

    if high_creat:
        avoid += ["excess protein", "high-potassium foods if recommended by doctor",
                  "NSAIDs / painkillers without doctor approval"]
        priority_foods += ["water (stay well hydrated)", "low-sodium foods",
                           "berries", "cauliflower", "cabbage"]

    if high_bp_risk:
        avoid += ["table salt", "processed/canned foods", "pickles", "papads"]
        priority_foods += ["potassium-rich foods (banana, sweet potato)",
                           "leafy greens", "oats", "garlic"]

    if low_wbc:
        priority_foods += ["citrus fruits", "garlic", "ginger", "turmeric",
                           "green tea", "yogurt/probiotics", "zinc-rich foods"]
        supplements.append("Zinc 10–15 mg daily + Vitamin C 500 mg")

    # Deduplicate
    priority_foods = list(dict.fromkeys(priority_foods))[:20]
    avoid          = list(dict.fromkeys(avoid))[:12]
    supplements    = list(dict.fromkeys(supplements))

    # ── Build meal slots ───────────────────────────────────────────────────
    breakfast, lunch, dinner, snacks = _build_meals(
        pref, goal, low_iron, high_chol, high_glucose, low_protein
    )

    return {
        "issues_detected": issues,
        "diet_preference": diet_preference,
        "fitness_goal":    fitness_goal,
        "calorie_guidance": CALORIE_NOTE[goal],
        "priority_foods":  priority_foods,
        "meal_plan": {
            "breakfast": breakfast,
            "lunch":     lunch,
            "dinner":    dinner,
            "snacks":    snacks,
        },
        "avoid":       avoid,
        "supplements": supplements,
    }


# ---------------------------------------------------------------------------
# Meal builders
# ---------------------------------------------------------------------------

def _build_meals(pref, goal, low_iron, high_chol, high_glucose, low_protein):
    """Return (breakfast, lunch, dinner, snacks) as strings."""

    if pref in ("vegetarian", "eggetarian"):
        egg_opt = " or 2 boiled eggs" if pref == "eggetarian" else ""

        if high_glucose:
            breakfast = f"Oats with chia seeds + nuts (no sugar) + green tea{egg_opt}"
            lunch     = "Brown rice or roti (2) + sabzi + dal + salad + curd"
            dinner    = "Moong dal khichdi + stir-fried vegetables + buttermilk"
            snacks    = "Handful of nuts + cucumber sticks + roasted chana"
        elif low_iron:
            breakfast = f"Spinach paratha + dahi (or curd)  + jaggery{egg_opt}"
            lunch     = "Rajma/chhole + roti + spinach sabzi + salad with lemon"
            dinner    = "Lentil soup (dal) + sautéed greens + brown rice"
            snacks    = "Pumpkin seeds + dates + fortified cereal bar"
        elif high_chol:
            breakfast = f"Oats porridge + berries + flaxseeds + green tea{egg_opt}"
            lunch     = "2 roti + sabzi (low oil) + dal + salad"
            dinner    = "Grilled/steamed vegetables + quinoa + lentil soup"
            snacks    = "Walnuts (4–5) + apple + green tea"
        elif low_protein:
            breakfast = f"Paneer bhurji + roti or moong chilla{egg_opt}"
            lunch     = "Dal + 2 roti + sabzi + Greek yogurt"
            dinner    = "Tofu stir-fry + brown rice + lentil soup"
            snacks    = "Roasted chickpeas + curd + almonds"
        elif goal == "weight_loss":
            breakfast = f"Vegetable oats upma + green tea{egg_opt}"
            lunch     = "2 roti + dal + salad (large) + curd"
            dinner    = "Soup + steamed vegetables + small portion khichdi"
            snacks    = "Cucumber + carrot sticks + buttermilk"
        elif goal == "weight_gain":
            breakfast = f"Paratha (2) + paneer + banana smoothie{egg_opt}"
            lunch     = "3 roti + dal + sabzi + rice + curd + dessert (small)"
            dinner    = "Dal + rice + sabzi + glass of milk"
            snacks    = "Peanut butter + banana + handful of mixed nuts + dates"
        elif goal == "muscle_building":
            breakfast = f"Besan chilla + paneer + milk (protein-rich){egg_opt}"
            lunch     = "Rajma / chole + 3 roti + salad + curd"
            dinner    = "Tofu/paneer stir-fry + quinoa + dal"
            snacks    = "Whey protein shake (veg) or sattu drink + roasted chana"
        else:
            breakfast = f"Poha / upma + curd + fruit{egg_opt}"
            lunch     = "2 roti + dal + sabzi + salad"
            dinner    = "Khichdi or dal + sabzi + roti"
            snacks    = "Fruit + handful of mixed nuts + buttermilk"

    else:  # non-vegetarian
        if high_glucose:
            breakfast = "Scrambled eggs (2) + multigrain toast + green tea"
            lunch     = "Grilled chicken salad + brown rice (small) + vegetables"
            dinner    = "Baked fish + steamed broccoli + quinoa"
            snacks    = "Boiled egg + nuts + cucumber sticks"
        elif low_iron:
            breakfast = "Chicken liver stir-fry or eggs (2) + spinach toast + orange juice"
            lunch     = "Chicken curry (lean) + roti + spinach sabzi + salad with lemon"
            dinner    = "Grilled fish + brown rice + lentil soup"
            snacks    = "Boiled egg + pumpkin seeds + dates"
        elif high_chol:
            breakfast = "Egg whites (3) omelette + oats + green tea"
            lunch     = "Grilled fish/chicken + brown rice + salad (large)"
            dinner    = "Steamed fish + stir-fried vegetables + quinoa"
            snacks    = "Walnuts + berries + green tea"
        elif low_protein:
            breakfast = "3 eggs (any style) + multigrain toast + milk"
            lunch     = "Grilled chicken + brown rice + dal + salad"
            dinner    = "Salmon/tuna + roasted vegetables + quinoa"
            snacks    = "Boiled eggs + Greek yogurt + almonds"
        elif goal == "weight_loss":
            breakfast = "2 boiled eggs + green tea + fruit"
            lunch     = "Grilled chicken salad + small roti"
            dinner    = "Steamed fish + vegetables + soup"
            snacks    = "Boiled egg + cucumber"
        elif goal == "weight_gain":
            breakfast = "4 eggs + multigrain paratha + banana + milk"
            lunch     = "Chicken + rice (large) + dal + salad + curd"
            dinner    = "Mutton/fish + roti + sabzi + milk"
            snacks    = "Peanut butter sandwich + boiled eggs + nuts"
        elif goal == "muscle_building":
            breakfast = "4 eggs + oats + milk + banana pre-workout"
            lunch     = "Chicken breast (200g) + brown rice + salad"
            dinner    = "Fish/shrimp + quinoa + stir-fried vegetables"
            snacks    = "Whey protein + boiled eggs + roasted nuts"
        else:
            breakfast = "2 eggs + multigrain toast + fruit + tea"
            lunch     = "Chicken curry + roti + salad + curd"
            dinner    = "Fish + brown rice + vegetables"
            snacks    = "Boiled egg + nuts + fruit"

    return breakfast, lunch, dinner, snacks
