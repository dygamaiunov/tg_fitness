
def calories_norm_calc(height: int, weight: float, activity: int, age: int):
    if activity > 90:
        calories_norm = 10 * weight + 6.25 * height - 5 * age + 400
        
    else:
        calories_norm = 10 * weight + 6.25 * height - 5 * age

    return calories_norm