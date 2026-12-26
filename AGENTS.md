# AgentLineage contributor instructions

Read `GLOSSARY.md`, `CLAIMS.md`, and the protocol for the experiment you are changing. Use Python 3.11 or newer. Run `python -m unittest discover -s tests -v` before publishing a change.

Keep the v0.1.0 artifacts as the historical reference. Write new runs to fresh directories. Keep scenario labels out of monitoring inputs and limit streaming policies to one publication at a time. Record actual inspection counts alongside recovery outcomes. Keep unpublished confirmation seeds outside exploratory runs. Label any retrospective reuse of an already published confirmation cohort as exploratory, and record material protocol changes before collecting new results.

Code and scientific prose use English. The standard library suffices to run the simulator. Ollama, Matplotlib, and TeX support the optional model experiments and paper artifacts.
