# Reproducibility

Python 3.11 or newer runs the simulator and sensitivity studies with the standard library. Run `python -m unittest discover -s tests -v` first. Use a fresh output directory for each command in the [README](../README.md).

The v0.1.0 reference was regenerated on Python 3.11.9 with byte-identical traces and three core CSVs on that environment. An independent Python 3.12.16 run agreed numerically to a maximum absolute difference of 2.22 × 10⁻¹⁶ on the two CSVs it compared. Compare numerical values with a tolerance when changing interpreter versions. Match rows by scenario, policy, budget and metric. The new benchmark schema adds an attribution oracle and diagnostics, so compare common fields from common policies when using v0.1.0 as a reference.

The topology audit records seeds, one-factor settings, budgets and paired outcomes. Releases preserve the bytes of generated CSV and JSONL files through Git attributes. The Python runner records its interpreter version in new metadata. The model runner records model names, digests, options, prompt variants and request counts. Exact model outputs can vary by build, device or decoding implementation. Compare `fixture.jsonl` before comparing model scores.

Install Matplotlib to render the audit figures, then run `python paper/figures.py`. Compile the short note from `paper/` with `latexmk -pdf -interaction=nonstopmode main.tex` or run `pdflatex`, `bibtex`, and `pdflatex` twice. The code benchmark itself has no plotting or TeX dependency.

To repeat the original-prompt extension, install `smollm2:360m`, `qwen2.5:1.5b-instruct`, and `qwen2.5:3b-instruct-q4_K_M` with `ollama pull`, then run:

```powershell
python -m agentlineage.model_study --output results/reproduction-extension --models smollm2:360m qwen2.5:1.5b-instruct qwen2.5:3b-instruct-q4_K_M --repeat-inputs
```
