import re
import json
import numpy as np
import plotly.graph_objs as go
import sympy as sp
from utils.helpers import safe_parse

def normalize_graph_expression(query: str) -> str:
    """Extracts and normalizes the underlying plottable mathematical expression from user commands."""
    if not query:
        return ""
    q = str(query).strip()

    # Strip common wrapper functions: solve(...), factor(...), expand(...), diff(...), integrate(...), limit(...), plot(...), etc.
    pattern = r'^(?:solve|factor|expand|diff|integrate|limit|simplify|evaluate|plot)\s*\((.*)\)$'
    m = re.match(pattern, q, re.IGNORECASE)
    if m:
        inner = m.group(1).strip()
        # Handle comma-separated parameters like limit(sin(x)/x, x, 0)
        parts = []
        depth = 0
        curr = []
        for char in inner:
            if char in ('(', '['):
                depth += 1
            elif char in (')', ']'):
                depth -= 1
            if char == ',' and depth == 0:
                parts.append(''.join(curr).strip())
                curr = []
            else:
                curr.append(char)
        if curr:
            parts.append(''.join(curr).strip())
        if parts:
            q = parts[0]

    # Replace square root symbols
    q = q.replace('√', 'sqrt')

    # Handle equation equals sign (=)
    if '=' in q and 'Eq' not in q:
        parts = q.split('=')
        if len(parts) == 2:
            left, right = parts[0].strip(), parts[1].strip()
            if right.lower() in ('0', 'y'):
                q = left
            elif left.lower() in ('0', 'y'):
                q = right
            else:
                q = f"({left}) - ({right})"

    return q

def generate_graph(query: str):
    """Generates an interactive Plotly graph for expressions containing a single variable."""
    try:
        norm_query = normalize_graph_expression(query)
        if not norm_query:
            return None

        # Split multiple expressions by comma
        from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor
        transformations = standard_transformations + (implicit_multiplication_application, convert_xor)
        
        exprs = []
        if ',' in norm_query:
            try:
                parsed = parse_expr(norm_query, transformations=transformations)
                if isinstance(parsed, tuple):
                    exprs = list(parsed)
                else:
                    exprs = [parsed]
            except Exception:
                parsed_single = safe_parse(norm_query)
                if parsed_single is not None:
                    exprs = [parsed_single]
        else:
            parsed_single = safe_parse(norm_query)
            if parsed_single is not None:
                exprs = [parsed_single]

        if not exprs:
            return None
            
        colors = ['#2563EB', '#DC2626', '#16A34A', '#D97706', '#9333EA']
        fig = go.Figure()
        
        common_var = None
        for expr in exprs:
            symbols = list(expr.free_symbols)
            if len(symbols) == 1:
                common_var = symbols[0]
                break
            
        if not common_var:
            return None
            
        valid_plots = 0
        for i, expr in enumerate(exprs):
            symbols = list(expr.free_symbols)
            if len(symbols) > 1 or (len(symbols) == 1 and symbols[0] != common_var):
                continue
                
            f = sp.lambdify(common_var, expr, modules=['numpy', 'math'])
            
            # Smart domains
            expr_str = str(expr).lower()
            if 'log' in expr_str or 'ln' in expr_str:
                x_vals = np.linspace(0.01, 10, 400)
            elif 'sqrt' in expr_str:
                x_vals = np.linspace(0, 10, 400)
            elif 'sin' in expr_str or 'cos' in expr_str or 'tan' in expr_str:
                x_vals = np.linspace(-2*np.pi, 2*np.pi, 400)
            else:
                x_vals = np.linspace(-10, 10, 400)
                
            try:
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    y_vals = f(x_vals)
                
                if np.isscalar(y_vals):
                    y_vals = np.full_like(x_vals, y_vals, dtype=float)
                    
                y_vals = np.array(y_vals, dtype=float)
                
                # Avoid plotting undefined values and infinites
                y_vals = np.where(np.isnan(y_vals) | np.isinf(y_vals), None, y_vals)
                y_vals_list = [y if (y is not None and not np.isnan(y)) else None for y in y_vals]
                
            except Exception as e:
                print(f"Skipping term due to evaluation error: {e}")
                continue
                
            fig.add_trace(go.Scatter(
                x=x_vals.tolist(),
                y=y_vals_list,
                mode='lines',
                line=dict(color=colors[i % len(colors)], width=2.5),
                name=f'{expr}'
            ))
            valid_plots += 1
            
        if valid_plots == 0:
            return None
            
        fig.update_layout(
            title=f"Graph of {norm_query}",
            xaxis_title=f"{common_var}",
            yaxis_title=f"f({common_var})",
            template='plotly_white',
            images=[],
            margin=dict(l=40, r=40, t=60, b=40),
            hovermode='x unified'
        )
        
        return json.dumps(fig.to_dict())
        
    except Exception:
        return None
