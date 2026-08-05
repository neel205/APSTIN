import sympy as sp
import re
import statistics
from utils.helpers import to_latex, safe_parse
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
    if 'mean' in lower_query:
        result = statistics.mean(data)
        op = "Mean"
    elif 'median' in lower_query:
        result = statistics.median(data)
        op = "Median"
    elif 'variance' in lower_query:
        result = statistics.variance(data)
        op = "Variance"
    elif 'std' in lower_query:
        result = statistics.stdev(data)
        op = "Standard Deviation"
    else:
        raise ApstinError("Unsupported statistics operation.")
        
    steps = [
        {
            "title": f"Calculating {op}",
            "description": f"Applied {op.lower()} to the dataset.",
            "math": f"\\text{{{op}}} = {result}"
        }
    ]
    
    return {
        "answer": str(result),
        "steps": steps
    }
