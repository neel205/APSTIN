import sympy as sp
import re
import statistics
from utils.helpers import to_latex
from utils.errors import ApstinError

def solve_statistics(query: str) -> dict:
    match = re.search(r'\[(.*?)\]', query)
    if not match:
        raise ApstinError("Could not find a list of data points. Use format: mean([1, 2, 3])")
    
    try:
        data = [float(x.strip()) for x in match.group(1).split(',')]
    except ValueError:
        raise ApstinError("Data points must be numbers.")
        
    lower_query = query.lower()
    n = len(data)
    if n == 0:
        raise ApstinError("Dataset cannot be empty.")

    steps = []

    # 1. Mean
    if 'mean' in lower_query or 'average' in lower_query:
        total_sum = sum(data)
        mean_val = total_sum / n

        steps.append({
            "step_number": 1,
            "title": "Identify Dataset and Sample Size (n)",
            "expression": f"\\text{{Dataset: }} [{', '.join(str(int(x) if x.is_integer() else x) for x in data)}], \\quad n = {n}",
            "explanation": f"Count total number of values n = {n}."
        })
        steps.append({
            "step_number": 2,
            "title": "State Arithmetic Mean Formula",
            "expression": "\\bar{x} = \\frac{\\sum x_i}{n} = \\frac{x_1 + x_2 + \\dots + x_n}{n}",
            "explanation": "The mean is calculated by dividing the sum of all values by the sample size."
        })
        steps.append({
            "step_number": 3,
            "title": "Sum All Data Values",
            "expression": f"\\sum x_i = {' + '.join(str(int(x) if x.is_integer() else x) for x in data)} = {int(total_sum) if total_sum.is_integer() else total_sum}",
            "explanation": "Add all numerical data points together."
        })
        steps.append({
            "step_number": 4,
            "title": "Divide Sum by Sample Size",
            "expression": f"\\bar{{x}} = \\frac{{{int(total_sum) if total_sum.is_integer() else total_sum}}}{{{n}}} = {mean_val}",
            "explanation": "Perform the division to find the average."
        })
        steps.append({
            "step_number": 5,
            "title": "Verification",
            "expression": f"\\bar{{x}} \\cdot n = {mean_val} \\times {n} = {int(total_sum) if total_sum.is_integer() else total_sum} \\quad \\checkmark",
            "explanation": "Mean multiplied by count equals total sum."
        })
        return {
            "answer": str(mean_val),
            "steps": steps
        }

    # 2. Median
    elif 'median' in lower_query:
        sorted_data = sorted(data)
        steps.append({
            "step_number": 1,
            "title": "Sort Data Points in Ascending Order",
            "expression": f"\\text{{Ordered Dataset: }} [{', '.join(str(int(x) if x.is_integer() else x) for x in sorted_data)}]",
            "explanation": "Arrange numbers from smallest to largest."
        })
        steps.append({
            "step_number": 2,
            "title": "Identify Sample Size (n)",
            "expression": f"n = {n} \\quad ({'Odd' if n % 2 != 0 else 'Even'} \\text{{ count}})",
            "explanation": f"Determine whether n is even or odd."
        })

        if n % 2 != 0:
            mid_idx = n // 2
            med_val = sorted_data[mid_idx]
            steps.append({
                "step_number": 3,
                "title": "Locate Middle Value",
                "expression": f"\\text{{Position: }} \\frac{{n + 1}}{{2}} = \\frac{{{n} + 1}}{{2}} = {mid_idx + 1}\\text{{th value}}",
                "explanation": f"For odd n, median is the exact middle value."
            })
            steps.append({
                "step_number": 4,
                "title": "Extract Median Value",
                "expression": f"\\text{{Median}} = {med_val}",
                "explanation": f"Value at position {mid_idx + 1} is {med_val}."
            })
        else:
            mid1 = sorted_data[n//2 - 1]
            mid2 = sorted_data[n//2]
            med_val = (mid1 + mid2) / 2
            steps.append({
                "step_number": 3,
                "title": "Locate Two Middle Values",
                "expression": f"x_{{{n//2}}} = {mid1}, \\quad x_{{{n//2 + 1}}} = {mid2}",
                "explanation": "For even n, take the average of the two central numbers."
            })
            steps.append({
                "step_number": 4,
                "title": "Average Middle Values",
                "expression": f"\\text{{Median}} = \\frac{{{mid1} + {mid2}}}{{2}} = {med_val}",
                "explanation": "Compute the average of the middle pair."
            })

        return {
            "answer": str(med_val),
            "steps": steps
        }

    # 3. Variance & Standard Deviation
    elif 'variance' in lower_query or 'std' in lower_query:
        mean_val = statistics.mean(data)
        sq_devs = [(x - mean_val)**2 for x in data]
        sum_sq_devs = sum(sq_devs)
        var_val = statistics.variance(data) if n > 1 else 0
        std_val = statistics.stdev(data) if n > 1 else 0

        steps.append({
            "step_number": 1,
            "title": "Calculate Mean (\\bar{x})",
            "expression": f"\\bar{{x}} = \\frac{{{sum(data)}}}{{{n}}} = {mean_val}",
            "explanation": "Find average of dataset."
        })
        steps.append({
            "step_number": 2,
            "title": "Compute Squared Deviations (x_i - \\bar{x})^2",
            "expression": "\\sum (x_i - \\bar{x})^2 = " + " + ".join(f"({x} - {mean_val})^2" for x in data[:3]) + (" + \\dots" if n > 3 else ""),
            "explanation": "Subtract mean from each value and square result."
        })
        steps.append({
            "step_number": 3,
            "title": "Sum Squared Deviations",
            "expression": f"\\text{{Sum of Squares: }} {sum_sq_devs}",
            "explanation": "Add squared differences together."
        })

        if 'std' in lower_query:
            steps.append({
                "step_number": 4,
                "title": "Compute Sample Variance (s^2)",
                "expression": f"s^2 = \\frac{{\\sum (x_i - \\bar{{x}})^2}}{{n - 1}} = \\frac{{{sum_sq_devs}}}{{{n - 1}}} = {var_val}",
                "explanation": "Divide sum of squared deviations by n - 1."
            })
            steps.append({
                "step_number": 5,
                "title": "Take Square Root for Standard Deviation (s)",
                "expression": f"s = \\sqrt{{{var_val}}} = {std_val}",
                "explanation": "Square root of variance gives standard deviation."
            })
            ans = str(std_val)
        else:
            steps.append({
                "step_number": 4,
                "title": "Compute Sample Variance (s^2)",
                "expression": f"s^2 = \\frac{{\\sum (x_i - \\bar{{x}})^2}}{{n - 1}} = \\frac{{{sum_sq_devs}}}{{{n - 1}}} = {var_val}",
                "explanation": "Divide sum of squared deviations by n - 1."
            })
            ans = str(var_val)

        return {
            "answer": ans,
            "steps": steps
        }

    else:
        raise ApstinError("Unsupported statistics operation.")
