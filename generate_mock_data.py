"""
Generates an enriched mock HR compensation dataset with tenure, total experience,
performance rating, location cost-of-living factor, and role/level bands.

Intentionally seeds realistic unexplained pay-equity issues to demonstrate
statistical multivariable regression modeling and cohort analysis.
"""

import csv
import random

random.seed(42)

roles = ["Software Engineer", "Product Manager", "Data Analyst", "Sales Executive", "Designer"]
levels = ["L1", "L2", "L3", "L4"]
locations = ["Bangalore", "Mumbai", "Remote"]
genders = ["Male", "Female"]

col_factors = {"Bangalore": 1.0, "Mumbai": 1.05, "Remote": 0.95}

level_exp_range = {
    "L1": (1.0, 3.0),
    "L2": (3.0, 6.0),
    "L3": (6.0, 10.0),
    "L4": (10.0, 16.0),
}

# Base annual salary bands (INR Lakhs)
base_band = {
    ("Software Engineer", "L1"): 8, ("Software Engineer", "L2"): 14,
    ("Software Engineer", "L3"): 22, ("Software Engineer", "L4"): 32,
    ("Product Manager", "L1"): 10, ("Product Manager", "L2"): 18,
    ("Product Manager", "L3"): 28, ("Product Manager", "L4"): 40,
    ("Data Analyst", "L1"): 7, ("Data Analyst", "L2"): 12,
    ("Data Analyst", "L3"): 18, ("Data Analyst", "L4"): 26,
    ("Sales Executive", "L1"): 6, ("Sales Executive", "L2"): 10,
    ("Sales Executive", "L3"): 16, ("Sales Executive", "L4"): 24,
    ("Designer", "L1"): 7, ("Designer", "L2"): 12,
    ("Designer", "L3"): 19, ("Designer", "L4"): 28,
}

employees = []
emp_id = 1

for (role, level), base in base_band.items():
    # 3-5 employees per role+level bucket
    count = random.randint(3, 5)
    for _ in range(count):
        gender = random.choice(genders)
        location = random.choice(locations)
        
        # Enriched features
        exp_min, exp_max = level_exp_range[level]
        total_experience = round(random.uniform(exp_min, exp_max), 1)
        tenure_years = round(random.uniform(0.5, min(total_experience, 6.0)), 1)
        performance_rating = round(random.uniform(2.5, 4.9), 1)
        
        # Fair salary calculation incorporating performance and experience boost
        perf_multiplier = 1.0 + (performance_rating - 3.0) * 0.08  # +/- 16% for performance
        exp_multiplier = 1.0 + (tenure_years * 0.03)                # +3% per tenure year
        col_multiplier = col_factors[location]
        
        salary = base * perf_multiplier * exp_multiplier * col_multiplier * random.uniform(0.96, 1.04)

        # Seed an unexplained pay-equity anomaly:
        # Female employees at L3/L4 with high performance (>=3.8) underpaid by 15-22%
        if gender == "Female" and level in ("L3", "L4") and random.random() < 0.4:
            salary = salary * random.uniform(0.78, 0.84)

        employees.append({
            "employee_id": f"E{emp_id:03d}",
            "role": role,
            "level": level,
            "gender": gender,
            "location": location,
            "performance_rating": performance_rating,
            "tenure_years": tenure_years,
            "total_experience_years": total_experience,
            "annual_salary_lakhs": round(salary, 2),
        })
        emp_id += 1

with open("hr_data.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=employees[0].keys())
    writer.writeheader()
    writer.writerows(employees)

print(f"Generated {len(employees)} enriched mock employee records -> hr_data.csv")
