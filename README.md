# Seqall

A **robust, automatic, cross-platform** command-line tool for downloading NCBI data —
genomes, raw sequencing reads (SRA), and sample metadata — on **Windows and Linux**.

Seqall unifies and exceeds the capabilities of [iSeq](https://github.com/BioOmics/iSeq),
[Kingfisher](https://wwood.github.io/kingfisher-download/) and
[ncbi-datasets](https://github.com/ncbi/datasets), with **multi-channel auto-failover**,
**interrupt-and-resume**, an **automatic work report**, and **environment self-check / auto-install**.

---

## Features (vs. the three reference tools)

| # | Requirement | Seqall | iSeq | Kingfisher | ncbi-datasets |
| - | --- | :---: | :---: | :---: | :---: |
| 1 | Download genomes by species/genus/taxon id, with format & status filters | ✅ | ✅ | ❌ | ✅ |
| 2 | Download raw reads by BioSample/BioProject (single id or list), fastq.gz | ✅ | partial | ✅ | ❌ |
| 3 | Fetch rich sample metadata (date, location, submitter, type, AMR…) | ✅ | partial | partial | partial |
| 4 | Multi-channel download with **auto-switch** + manual channel selection | ✅ | ❌ | ✅ | ❌ |
| 5 | Automatic work report (planned/success/failed/total size) | ✅ | ❌ | partial | ❌ |
| 6 | Environment check + dependency auto-install | ✅ | ❌ | ❌ | ❌ |
| 7 | Portable, documented, GitHub-ready | ✅ | ✅ | ✅ | ✅ |
| 8 | Interrupt-and-resume (no re-download of completed files) | ✅ | ❌ | ❌ | ❌ |

---

## Installation

### Linux / macOS
```bash
git clone https://github.com/zhangwencdc/Seqall.git
cd Seqall
chmod +x install.sh
./install.sh
```

### Windows (PowerShell)
```powershell
git clone https://github.com/zhangwencdc/Seqall.git
cd Seqall
powershell -ExecutionPolicy Bypass -File install.ps1
```

### From PyPI (after publish)
```bash
pip install seqall
```

### With conda (recommended for the bioinformatics binaries)
```bash
conda create -n seqall -c bioconda -c conda-forge python=3.10 ncbi-datasets-cli sra-tools
conda activate seqall
pip install -e .
```

After install, verify with:
```bash
seqall env
```

---

## Visual GUI (Java, Windows & Ubuntu)

Prefer clicking over typing? A dark, tech-style **Java Swing** console wraps the
`seqall` CLI so you can run every feature from a mouse-driven interface on
**Windows** and **Ubuntu / Linux**: environment checks, genome / SRA / metadata
downloads, live logs, stop button, and a completion report popup.

```bash
cd gui
./build.sh && ./run.sh     # Linux / Ubuntu
# build.bat && run.bat     # Windows
```

Requires JRE 11+ and an installed `seqall`. Full guide: [gui/README.md](gui/README.md).

---

## Quick start

### 1) Genomes by species / genus / taxon id
```bash
# Escherichia coli, only Complete genomes, FASTA only (defaults)
seqall genome --taxon "Escherichia coli" -o ecoli

# By taxon id, include protein + gff, only RefSeq, allow chromosome level
seqall genome --taxon 561 --level all --refseq --format genome --format protein --format gff -o out

# Multiple taxa
seqall genome --taxon "Salmonella enterica,Staphylococcus aureus" -o out
```

Formats: `genome` (default), `protein`, `cds`, `rna`, `gff`, `gtf`.
Levels: `complete` (default), `chromosome`, `scaffold`, `contig`, `all`.

### 2) Raw reads by BioSample / BioProject / run
```bash
# Single id
seqall sra --id SAMN12345678 -o reads

# From a list file (one id per line, # comments allowed)
seqall sra --file examples/ids.txt -o reads
```
Output is `fastq.gz` per run (paired/single detected automatically). If a run is
not mirrored on ENA and `sra-tools` is unavailable, the `aws` channel falls back
to downloading the raw `.sra` file; install `fasterq-dump` to convert it.

### 3) Sample metadata
```bash
seqall meta --id PRJNA987654 -o meta          # json (default)
seqall meta --file examples/ids.txt -o meta --format csv
seqall meta --id SRR23456789 -o meta --format text
```
Captured fields include: collection date, geographic location, broker/center
(submitter), first-public / submission date, sample type, library strategy/source,
scientific name, read/base counts, and any BioSample attributes (including
antibiotic-resistance / AMR results when present in the submission).

---

## Download channels (requirement 4)

Seqall tries channels in priority order and **automatically switches** to the next
one when a channel fails.

**Genomes**
- `ncbi-https` – direct HTTPS pull of GenBank/RefSeq FTP files (fastest, no binary needed)
- `datasets`  – NCBI `datasets` CLI (used as fallback / for bundled multi-format downloads)

**Raw reads (SRA)**
- `ena`        – direct ENA FASTQ over HTTPS (fastest, no binary needed)
- `sra-tools`  – NCBI `prefetch` + `fasterq-dump` (works for runs not mirrored on ENA)
- `aws`        – AWS Open Data Program (SRA ODP)

Manual control:
```bash
seqall sra --id ERR123456 --channels ena,sra-tools     # force order
seqall sra --id ERR123456 --exclude aws                # disable a channel
```

---

## Resume after interruption (requirement 8)

A state file `seqall_state.json` is written in the output directory. Re-running the
same command **skips already-completed downloads** automatically — only missing or
failed items are retried. Use `--force` to re-download everything.

```bash
seqall genome --taxon "Escherichia coli" -o ecoli      # run 1 (gets interrupted)
seqall genome --taxon "Escherichia coli" -o ecoli      # resumes, no re-download
seqall genome --taxon "Escherichia coli" -o ecoli --force   # redo all
```

---

## Pre-download environment check

Before any download Seqall runs a preflight that verifies:

- the output directory is writable
- required Python modules are present
- **multithreaded parallelism** is actually supported on this host (CPU count + a short concurrency self-test)
- the tools needed by the selected channels are available (a missing *optional* tool only disables that channel)
- network reachability of NCBI and/or ENA (whichever the command needs)
- **disk space**: when the total size can be estimated (e.g. SRA `fastq_bytes`) it hard-fails if free space is insufficient; otherwise it warns when free space drops below `--min-free`.

You can run the check on its own:

```bash
seqall check --kind genome -o out
seqall check --kind sra   --estimate 20G -o out
```

## Parallel downloads

Set `--max-parallel N` (>1) to download multiple assemblies / runs concurrently using threads. The preflight above confirms threading works first. The default is 1 (sequential) for safety; per-item state is still saved, so interruption + resume keep working.

```bash
seqall genome --taxon "Escherichia coli" -o ecoli --max-parallel 4
seqall sra --file ids.txt -o reads --max-parallel 4
```

---

## Work report (requirement 5)

After each run Seqall writes a timestamped report plus `seqall_report_latest.json`:
- `seqall_report_<kind>_<timestamp>.md` – human-readable summary table
- `seqall_report_<kind>_<timestamp>.json` – machine-readable

It records: planned count, success, failed, skipped (already done), total data size,
and per-item status / channel used / file count / size / error.

---

## Environment & dependencies (requirement 6)

`seqall env` checks Python and the optional bioinformatics tools. `seqall env --install`
tries to install missing ones using the best available method:
**conda > apt (Linux) / winget (Windows) > manual instructions**.

Optional tools (auto-detected, only needed for specific channels):
- `datasets`  – genome `datasets` channel
- `prefetch` / `fasterq-dump` (sra-tools) – SRA `sra-tools` channel
- `curl`      – fast resumable HTTP downloads (strongly recommended)
- `ascp`      – optional high-speed Aspera transfer

The tool works with **standard library only** for the ENA / HTTPS paths, so a basic
genome + read download works even before installing any extra binary.

Full environment-check / auto-install usage guide: [docs/env.md](docs/env.md).

---

## Project layout
```
Seqall/
  seqall/
    cli.py        # argparse entry point
    utils.py      # logging, run_cmd, resumable download, state
    download.py   # Channel registry + DownloadManager (auto-failover)
    genome.py     # genome resolution + channels
    sra.py        # SRA resolution + channels
    metadata.py   # metadata fetcher
    report.py     # work-report generator
    env.py        # environment check / install
  install.sh / install.ps1
  examples/ids.txt
  gui/                 # Java Swing visual console (Windows + Ubuntu)
  setup.py, requirements.txt, README.md, LICENSE
```

---

## Verification

Offline smoke tests cover the CLI, size parsing, channel registration, report
writing and metadata flattening:

```bash
python -m unittest discover -s tests -v
```

Live checks (require network access): `seqall env`, `seqall check --kind sra`,
`seqall meta --id SRR000001 --format text -o /tmp/seqall_check`.

---

## License

MIT — see [LICENSE](LICENSE).