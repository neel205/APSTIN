import sympy as sp
import numpy as np
import json
import plotly.graph_objs as go
import plotly.utils

def generate_graph(query: str):
    try:
        # Strip outer plot() if exists
        if query.startswith('plot(') and query.endswith(')'):
            query = query[5:-1]
            
        if '=' in query and 'Eq' not in query:
            parts = query.split('=')
            if len(parts) == 2:
                query = parts[1].strip()
                
        # Split multiple expressions by comma
        from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor
        transformations = standard_transformations + (implicit_multiplication_application, convert_xor)
        
        exprs = []
        if ',' in query:
            # simple split, might fail on Matrix or functions with commas, but sufficient for simple graphs
            try:
                # To handle tuples properly:
                parsed = parse_expr(query, transformations=transformations)
                if isinstance(parsed, tuple):
                    exprs = list(parsed)
                else:
                    exprs = [parsed]
            except:
                # Fallback
                exprs = [parse_expr(query, transformations=transformations)]
        else:
            exprs = [parse_expr(query, transformations=transformations)]
            
        colors = ['#2563EB', '#DC2626', '#16A34A', '#D97706', '#9333EA']
        
        fig = go.Figure()
        
        common_var = None
        for expr in exprs:
            symbols = list(expr.free_symbols)
            if len(symbols) != 1:
                continue
            common_var = symbols[0]
            break
            
        if not common_var:
            return None
            
        for i, expr in enumerate(exprs):
            symbols = list(expr.free_symbols)
            if len(symbols) > 1 or (len(symbols) == 1 and symbols[0] != common_var):
                continue # Skip if mismatched variables
                
            var = common_var
            f = sp.lambdify(var, expr, 'numpy')
            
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
                y_vals = f(x_vals)
                # Handle scalar return
                if np.isscalar(y_vals):
                    y_vals = np.full_like(x_vals, y_vals, dtype=float)
                    
                # Filter out complex values and infinites
                if np.iscomplexobj(y_vals):
                    y_vals = np.where(np.isreal(y_vals), np.real(y_vals), np.nan)
                    
                y_vals = np.where(np.isnan(y_vals) | np.isinf(y_vals), None, y_vals)
                # Replace nan with None
                y_vals = [y if (y is not None and not np.isnan(y)) else None for y in y_vals]
            except Exception as e:
                continue
                
            fig.add_trace(go.Scatter(
                x=x_vals.tolist(),
                y=y_vals,
                mode='lines',
                line=dict(color=colors[i % len(colors)], width=2.5),
                name=f'{expr}'
            ))
            
        if len(fig.data) == 0:
            return None
            
        fig.update_layout(
            title=f"Graph",
            xaxis_title=f"{common_var}",
            yaxis_title=f"f({common_var})",
            template='plotly_white',
            margin=dict(l=40, r=40, t=60, b=40),
            hovermode='x unified'
        )
        
        # We dump using standard json by NOT relying on PlotlyJSONEncoder for arrays
        # because PlotlyJSONEncoder might use bdata if plotly is configured so.
        # But since we use tolist(), PlotlyJSONEncoder will just output a standard list!
        res = json.dumps(fig.to_dict())
        return res
        
    except Exception as e:
        print(f"Graphing error: {e}")
        return None

if __name__ == '__main__':
    print("x^2")
    r1 = generate_graph("x^2")
    print(r1[:100] if r1 else "None")
    
    print("sin(x), cos(x)")
    r2 = generate_graph("sin(x), cos(x)")
    print(r2[:100] if r2 else "None")
