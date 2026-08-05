# APSTIN

**Arithmetic Problem-Solving Tool for Intelligent Numbers**

APSTIN is a modern intelligent mathematics web application capable of solving arithmetic and higher-level mathematics while teaching the user through detailed step-by-step explanations.

## Features
- **Intelligent Parser**: Automatically detects the type of mathematical expression.
- **Step-by-Step Solutions**: Shows concepts used, reasoning, intermediate steps, and final answers.
- **Graphing Engine**: Automatically generates graphs for appropriate equations.
- **History**: Stores problems, answers, steps, and graphs for later review.
- **Export**: Download solutions as PDFs or copy them to clipboard.
- **MathJax**: Beautiful rendering of mathematical equations.

## Installation

1. Clone the repository and navigate to the root directory.
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the application:
   ```bash
   flask run
   ```

## Deployment
Instructions for deploying to platforms like Render, Railway, or Docker will be provided here.
