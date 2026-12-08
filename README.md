# Figure and table data: Synaptic Delay Bounds Fault Propagation

This release holds the data behind Figs. 1–7 and Tables 2–3 of *Synaptic Delay Bounds Fault Propagation: Exact, Log-Free Detection and Recovery for GPU Spiking Network Simulations*, together with the scripts that draw the figures. `MANIFEST.json` records each file's byte count and SHA-256, with column names and data-row counts for CSV files. Paths follow the source repository.

## Contents

| Result | Files |
| --- | --- |
| Fig. 1, delay-bound and repair schematic | `paper/figures/data/snn_cone/data/window_latency.csv`, drawn by `paper/figures/TikZ_draw/fig_mechanism_svg.py` |
| Fig. 2, S1 localization | `paper/figures/data/snn_pipeline/data/pipeline.json` and `snapshot_{0,1,2}.png`, drawn by `paper/figures/TikZ_draw/fig_pipeline_svg.py` |
| Fig. 3, cone onset and growth | `paper/figures/data/snn_cone/data/cone_median.csv` and `outputs/2026-10-21_snn_detect_v5/results/cone_h_n32768/cone.csv` |
| Fig. 4, S1 fault window | `paper/figures/data/snn_c1_real_window/data/raster_full.csv`, drawn by `paper/figures/data/snn_c1_real_window/source/plot_figure.py` |
| Figs. 5–7 and Table 3 | `window_latency.csv`, `window_multi.csv`, `scale.csv`, `genn.csv`, `detect_e2e.csv` and `numbers.json` under `paper/figures/data/snn_cone/data/` |
| Table 2, S1 fault-window statistics | `outputs/2026-10-19_snn_cone/results/e7_s1_windows/window_stats.csv` (32 per-source observations) and the `s1_window_stats` block of `numbers.json` |
| Counts reported in the text | The `exactness`, `window.exactness` and `detect.exactness` blocks of `numbers.json` |

Figs. 3, 5, 6 and 7 are drawn by `paper/figures/data/snn_cone/source/plot_figures.py`.

## Rebuild the figures

Use Python 3 with NumPy and Matplotlib, plus `rsvg-convert` for the two schematics. Run from the root of this repository or of the extracted archive.

```sh
export MPLBACKEND=Agg
mkdir -p paper/figures/TikZ_draw/svg_output paper/figures/data/snn_cone/exports \
  paper/figures/data/snn_pipeline/exports paper/figures/data/snn_c1_real_window/exports
python3 paper/figures/TikZ_draw/fig_mechanism_svg.py
python3 paper/figures/TikZ_draw/fig_pipeline_svg.py
python3 paper/figures/data/snn_c1_real_window/source/plot_figure.py
python3 paper/figures/data/snn_cone/source/plot_figures.py
```

Timings were measured on NVIDIA RTX 3090 GPUs with CUDA 12.8.

## Not included

The CUDA simulation engines, the raw per-trial outputs and the S1 network inputs are not included because they form part of ongoing research. They are available from the corresponding author upon reasonable request.

## License

Data files are licensed under CC BY 4.0 (`LICENSE-DATA.txt`); scripts under the MIT License (`LICENSE-CODE.txt`).
