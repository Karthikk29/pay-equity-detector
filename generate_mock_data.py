"""
Generates a mock HR compensation dataset — standing in for data that would
normally come from an HRMS/payroll system (BambooHR, Darwinbox, etc).

Intentionally seeds a few realistic pay-equity issues so the detector
downstream has something real to catch.
"""

import csv
import random

random.seed(42)

roles = ["Software Engineer", "Product Manager", "Data Analyst", "Sales Executive", "Designer"]
levels = ["L1", "L2", "L3", "L4"]
locations = ["Bangalore", "Mumbai", "Remote"]
genders = ["Male", "Female"]

# Base salary bands per role + level (INR, annual, in lakhs)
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

        # Normal variation: +/- 8%
        salary = base * random.uniform(0.92, 1.08)

        # Seed a pay-equity issue: ~15% chance a female employee at L3/L4
        # is underpaid by 15-22% relative to the band (mirrors a common
        # real-world pattern this kind of tool is meant to catch)
        if gender == "Female" and level in ("L3", "L4") and random.random() < 0.4:
            salary = base * random.uniform(0.78, 0.85)

        employees.append({
            "employee_id": f"E{emp_id:03d}",
            "role": role,
            "level": level,
            "gender": gender,
            "location": location,
            "annual_salary_lakhs": round(salary, 2),
        })
        emp_id += 1

with open("hr_data.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=employees[0].keys())
    writer.writeheader()
    writer.writerows(employees)

print(f"Generated {len(employees)} mock employee records -> hr_data.csv")
