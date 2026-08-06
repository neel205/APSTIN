from utils.helpers import safe_parse
import json
import numpy as np
import plotly.graph_objs as go
import sympy as sp

def generate_graph(query: str):
    """Generates an interactive Plotly graph for expressions containing a single variable."""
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
            try:
                parsed = parse_expr(query, transformations=transformations)
                if isinstance(parsed, tuple):
                    exprs = list(parsed)
                else:
                    exprs = [parsed]
            except Exception:
                exprs = [safe_parse(query)]
        else:
            exprs = [safe_parse(query)]
            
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
            title=f"Graph of {query}",
            xaxis_title=f"{common_var}",
            yaxis_title=f"f({common_var})",
            template='plotly_white',
            images=[],
            margin=dict(l=40, r=40, t=60, b=40),
            hovermode='x unified'
        )
        
        return json.dumps(fig.to_dict())
        
    except Exception as e:
        print(f"Graphing error: {e}")
        return None
