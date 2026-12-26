# Contributing

Start with the [glossary](GLOSSARY.md) and [research questions](docs/research-questions.md). For a policy change, give the information available at decision time, its inspection budget, and the baseline it should be compared with.

Run the unit tests and produce a small new run before committing a benchmark change. Add or update a test for any new experiment seam. Use fresh output directories and retain seeds, configuration, workload and actual cost. Include a short statement about how the new or changed result affects the [claim register](CLAIMS.md).

Run figure generation from the repository root with `python paper/figures.py`. The [reproducibility notes](docs/reproducibility.md) describe model runs and paper compilation.
