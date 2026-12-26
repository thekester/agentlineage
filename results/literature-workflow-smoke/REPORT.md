# Local workflow integration check

The diagnostic runner evaluated two software and two CSV tasks on each of the two installed Qwen2.5 builds. The one-worker CPU run made 16 model requests across eight workflows, using zero measured model VRAM. It recorded two exact final successes and six wrong final states. Every response named a catalog operation. The blocked-stage, malformed-response and generation-limit paths are covered by controlled unit tests. The live sample verifies integration and is too small to support model rankings or repeated-trial reliability estimates.

Measured runtime on Python 3.11.9 was 39.307 seconds. [Command and scope](../../docs/literature-audit.md#reproduction) · [Recorded decisions](decisions.jsonl) · [Counts](metrics.csv) · [Model identities and settings](metadata.json)
